# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Path-sensitive libmesh domain labels (review 45 R1; coordinator approval 2026-12-20).

Screens (i)-(iii) (targets._w5x_stub_domain) used to label a case from its static memory: by whether the
body could call an out-of-set stub, read an out-of-set global field, or read an argument no call site
passes. Now they attach *conditions* to the case, and the retail run decides which happen. Only a
realized condition labels the case (domain_label.py), and only a realized label excuses a mismatch.

Conditions (dicts, `domain_label.conditions_of(memory)`):
- {"kind": "stub", "cb", "real"}: realized when the stub is called and the a0 it delivers at its `ret`
  (after RET_MAP, ret_by_cb scripts and feeds: review 45 R4) is not in `real`;
- {"kind": "global", "name", "off", "at", "width", "values"}: realized when retail loads from the field
  (arena offset `at`, `width` bytes) and the field's value then is not in `values`;
- {"kind": "arg", "wrong": [[reg, ...], ...]}: one list per real call site of the registers in which the
  case differs from that site. Realized when, for every site, the body uses one of those registers'
  incoming values. A use is any instruction that consumes the value other than a copy, a spill to the
  stack or a reload, or an argument to a log call (wifi_log, mesh_printf, the _log_write slot: review 45
  R5): a branch, an address, arithmetic, a store outside the stack, an argument to any other callee, or
  the return value. Values are tracked by register provenance (copies, stack spills and reloads keep
  it; any other write ends it), not by value equality.

The decoder covers RV32IMC, the libmesh retail encoding.
"""
LOG_CALLEES = ("wifi_log", "mesh_printf", "osi_slot_332")
RA, SP = 1, 2
CALLER_SAVED = (1, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 17, 28, 29, 30, 31)


def _sext(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(insn):
    """INSN: the first 4 bytes at pc. Returns (size, kind, rd, srcs, extra):
    kind is copy | load | store | branch | call | jump | other; for load/store, extra = (base, imm) and
    srcs = [base] (load) or [base, value] (store); for call/jump, extra = (target register or None, imm)
    with rd the link register (0 for a plain jump)."""
    half = int.from_bytes(insn[:2], "little")
    if half & 3 != 3:
        return (2,) + _decode16(half)
    w = int.from_bytes(insn[:4], "little")
    op, rd, f3, rs1, rs2 = w & 0x7F, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x03:
        return 4, "load", rd, [rs1], (rs1, _sext(w >> 20, 12))
    if op == 0x23:
        return 4, "store", 0, [rs1, rs2], (rs1, _sext(((w >> 25) << 5) | ((w >> 7) & 31), 12))
    if op == 0x63:
        return 4, "branch", 0, [rs1, rs2], None
    if op == 0x13:
        if f3 == 0 and (w >> 20) == 0:
            return 4, "copy", rd, [rs1], None
        return 4, "other", rd, [rs1], None
    if op in (0x33, 0x2F):
        return 4, "other", rd, [rs1, rs2], None
    if op in (0x37, 0x17):
        return 4, "other", rd, [], None
    if op == 0x6F:
        imm = _sext(((w >> 31) << 20) | (((w >> 12) & 0xFF) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 0x3FF) << 1), 21)
        return 4, ("call" if rd else "jump"), rd, [], (None, imm)
    if op == 0x67:
        return 4, ("call" if rd else "jump"), rd, [rs1], (rs1, _sext(w >> 20, 12))
    return 4, "other", 0, [], None


def _decode16(h):
    q, f3 = h & 3, h >> 13
    rdp, rs2p, rs1p = ((h >> 2) & 7) + 8, ((h >> 2) & 7) + 8, ((h >> 7) & 7) + 8
    r, r2 = (h >> 7) & 31, (h >> 2) & 31
    if q == 0:
        if f3 == 0b000:
            return "other", rdp, [SP], None                                   # c.addi4spn
        if f3 == 0b010:
            off = (((h >> 10) & 7) << 3) | (((h >> 6) & 1) << 2) | (((h >> 5) & 1) << 6)
            return "load", rdp, [rs1p], (rs1p, off)                           # c.lw
        if f3 == 0b110:
            off = (((h >> 10) & 7) << 3) | (((h >> 6) & 1) << 2) | (((h >> 5) & 1) << 6)
            return "store", 0, [rs1p, rs2p], (rs1p, off)                      # c.sw
        return "other", 0, [], None
    if q == 1:
        if f3 == 0b000:                                                       # c.addi / c.nop
            imm = _sext((((h >> 12) & 1) << 5) | ((h >> 2) & 31), 6)
            return ("copy" if imm == 0 else "other"), r, [r], None
        if f3 in (0b001, 0b101):                                              # c.jal / c.j
            imm = ((((h >> 12) & 1) << 11) | (((h >> 11) & 1) << 4) | (((h >> 9) & 3) << 8) | (((h >> 8) & 1) << 10)
                   | (((h >> 7) & 1) << 6) | (((h >> 6) & 1) << 7) | (((h >> 3) & 7) << 1) | (((h >> 2) & 1) << 5))
            return ("call", RA, [], (None, _sext(imm, 12))) if f3 == 0b001 else ("jump", 0, [], (None, _sext(imm, 12)))
        if f3 == 0b010:
            return "other", r, [], None                                       # c.li
        if f3 == 0b011:
            return ("other", SP, [SP], None) if r == SP else ("other", r, [], None)   # c.addi16sp / c.lui
        if f3 == 0b100:
            sub = (h >> 10) & 3
            if sub == 0b11:
                return "other", rs1p, [rs1p, rs2p], None                      # c.sub/xor/or/and
            return "other", rs1p, [rs1p], None                                # c.srli/srai/andi
        return "branch", 0, [rs1p], None                                      # c.beqz / c.bnez
    if f3 == 0b000:
        return "other", r, [r], None                                          # c.slli
    if f3 == 0b010:
        off = (((h >> 12) & 1) << 5) | (((h >> 4) & 7) << 2) | (((h >> 2) & 3) << 6)
        return "load", r, [SP], (SP, off)                                     # c.lwsp
    if f3 == 0b100:
        if not (h >> 12) & 1:
            if r2 == 0:
                return "jump", 0, [r], (r, 0)                                 # c.jr
            return "copy", r, [r2], None                                      # c.mv
        if r == 0 and r2 == 0:
            return "other", 0, [], None                                       # c.ebreak
        if r2 == 0:
            return "call", RA, [r], (r, 0)                                    # c.jalr
        return "other", r, [r, r2], None                                      # c.add
    if f3 == 0b110:
        off = (((h >> 9) & 15) << 2) | (((h >> 7) & 3) << 6)
        return "store", 0, [SP, r2], (SP, off)                                # c.swsp
    return "other", 0, [], None


class Realizer:
    """Argument-condition tracking for one run. `origins`: register -> set of flagged argument registers
    whose incoming value it holds; `slots`: stack address -> the same, for spilled values."""

    def __init__(self, flagged, stack, log_targets, body):
        self.origins = {r: {r} for r in flagged}
        self.slots, self.used = {}, set()
        self.stack, self.log_targets, self.body = stack, set(log_targets), body

    def _of(self, regs):
        out = set()
        for r in regs:
            out |= self.origins.get(r, set())
        return out

    def _set(self, rd, origins):
        if rd:
            if origins:
                self.origins[rd] = set(origins)
            else:
                self.origins.pop(rd, None)

    def step(self, pc, insn, reg):
        """Account one instruction at PC; REG(n) reads x<n> before it executes."""
        if not self.origins and not self.slots:
            return
        _, kind, rd, srcs, extra = decode(insn)
        if kind == "copy":
            self._set(rd, self._of(srcs))
        elif kind == "load":
            base, imm = extra
            self.used |= self._of([base])
            addr = (reg(base) + imm) & 0xFFFFFFFF
            self._set(rd, self.slots.get(addr, set()) if self.stack[0] <= addr < self.stack[1] else set())
        elif kind == "store":
            base, value = srcs
            self.used |= self._of([base])
            addr = (reg(base) + extra[1]) & 0xFFFFFFFF
            if self.stack[0] <= addr < self.stack[1]:
                o = self._of([value])
                if o:
                    self.slots[addr] = o
                else:
                    self.slots.pop(addr, None)
            else:
                self.used |= self._of([value])
        elif kind in ("call", "jump"):
            treg, imm = extra
            if treg is not None:
                target = (reg(treg) + imm) & 0xFFFFFFFF
            else:
                target = (pc + imm) & 0xFFFFFFFF
            if treg is not None:
                self.used |= self._of([treg])                                 # an indirect target
            if kind == "jump" and treg == RA:                                 # return: a0/a1 leave the body
                self.used |= self._of([10, 11])
                return
            if kind == "jump" and self.body[0] <= target < self.body[1]:
                return                                                        # a jump within the body
            if target not in self.log_targets:
                self.used |= self._of(range(10, 18))
            if kind == "call":
                for r in CALLER_SAVED:
                    self.origins.pop(r, None)
        else:
            self.used |= self._of(srcs)
            self._set(rd, set())


def arg_realized(condition, used):
    """An argument condition is realized when, for every real call site, the body used the incoming value
    of one of the registers in which the case differs from that site."""
    return all(any(k in used for k in wrong) for wrong in condition["wrong"])


def stub_realized(condition, a0):
    return (a0 & 0xFFFFFFFF) not in set(condition["real"])


def global_realized(condition, value):
    return value not in set(condition["values"])
