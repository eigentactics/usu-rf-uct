# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Path-sensitive libmesh domain labels (review 45 R1; coordinator approval 2026-12-20).

Screens (i)-(iii) (targets._w5x_stub_domain) used to label a case from its static memory: by whether the
body could call an out-of-set stub, read an out-of-set global field, or read an argument no call site
passes. Now they attach *conditions* to the case, and the retail run decides which happen. Only a
realized condition labels the case (domain_label.py), and only a realized label excuses a mismatch.

Conditions (dicts, `domain_label.conditions_of(memory)`):
- {"kind": "stub", "cb", "real"}: the stub delivers an a0 (after RET_MAP, ret_by_cb scripts and feeds:
  review 45 R4) not in `real`, and the body uses it (review 47 R-A: a delivered value the body discards
  realizes nothing). The delivered a0 (and a1, for a 64-bit result) is tagged and tracked like an argument.
  A stub called from outside the body (by another function the body called) cannot be tracked: it
  realizes on delivery, as before;
- {"kind": "global", "name", "off", "at", "width", "values"} (or "exclude": the listed values are the out-of-domain
  ones, audit A-1222-full): a body load from the field (arena offset
  `at`, `width` bytes, any overlap) while its value is not in `values`, and the body uses the loaded
  register (R-A; a log-only use is not a use). A load outside the body realizes on the load, as before;
- {"kind": "arg", "wrong": [[reg, ...], ...]}: one list per real call site of the registers in which the
  case differs from that site. Realized when, for every site, the body uses one of those registers'
  incoming values.
- {"kind": "ptrfield", "name", "reg", "base", "span", "offsets": {"<o>": [byte values]}} (libphy pointer-field
  screen, phy-ptrscreen 2026-12-22): a body load of byte base+o (absolute address: arena or stack) while it
  still holds its entry value and that value is not in offsets[o], and the body uses the loaded register.
  A byte stops being checked once anything stores to it, and the whole object once an address in
  [base, base + span) is handed to a callee (an argument register at a call or tail call) or stored to
  memory: a callee may then write it, so later loads see callee output, not the caller's entry value.

A use is any instruction that consumes the value other than a copy, a spill to the stack or a reload, or
an argument to a log call (wifi_log, mesh_printf, the _log_write slot: review 45 R5): a branch, an address,
arithmetic, a store outside the stack, an argument the callee reads, or the return value. Review 47 R-B:
at a call, only the callee's live argument registers are uses (mesh_live_args.json; a callee with no
record counts as reading a0..a7, and such calls are counted); at a return, a0 only for a non-void body
and a1 only for a 64-bit one. R-F: a callee passed a stack address uses every tracked stack byte at or
above it (an aggregate the callee may read). Values are tracked by register provenance (copies, stack
spills and reloads keep it, byte by byte, so a partial reload keeps the bytes it covers; any other write
ends it), not by value equality.

The decoder covers RV32IMC, the libmesh retail encoding.
"""
LOG_CALLEES = ("wifi_log", "mesh_printf", "osi_slot_332")
ARG_REGS = tuple(range(10, 18))
# Variadic fixture callees: they read a0..a7 as their format demands, so every argument register counts,
# but they are not unknown (int sprintf(char *, const char *, ...), C library)
VARIADIC_CALLEES = ("sprintf", "snprintf")
# Fixture callees with a 64-bit result (a0:a1) beyond the a1-consumption scan (mesh_wide_results.json, which
# finds hal_get_tsf_time and __extendsfdf2): osi_slot_264, the OS adapter's esp_timer_get_time (int64_t),
# is called through the adapter table (review 49)
WIDE_STUBS = ("osi_slot_264",)
LOAD_WIDTH = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2}
STORE_WIDTH = {0: 1, 1: 2, 2: 4}
RA, SP = 1, 2
CALLER_SAVED = (1, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 17, 28, 29, 30, 31)


def _sext(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(insn):
    """INSN: the first 4 bytes at pc. Returns (size, kind, rd, srcs, extra):
    kind is copy | load | store | branch | call | jump | other; for load/store, extra = (base, imm, width) and
    srcs = [base] (load) or [base, value] (store); for call/jump, extra = (target register or None, imm)
    with rd the link register (0 for a plain jump)."""
    half = int.from_bytes(insn[:2], "little")
    if half & 3 != 3:
        return (2,) + _decode16(half)
    w = int.from_bytes(insn[:4], "little")
    op, rd, f3, rs1, rs2 = w & 0x7F, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x03:
        return 4, "load", rd, [rs1], (rs1, _sext(w >> 20, 12), LOAD_WIDTH.get(f3, 4))
    if op == 0x23:
        return 4, "store", 0, [rs1, rs2], (rs1, _sext(((w >> 25) << 5) | ((w >> 7) & 31), 12), STORE_WIDTH.get(f3, 4))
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
            return "load", rdp, [rs1p], (rs1p, off, 4)                        # c.lw
        if f3 == 0b110:
            off = (((h >> 10) & 7) << 3) | (((h >> 6) & 1) << 2) | (((h >> 5) & 1) << 6)
            return "store", 0, [rs1p, rs2p], (rs1p, off, 4)                   # c.sw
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
        return "load", r, [SP], (SP, off, 4)                                  # c.lwsp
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
        return "store", 0, [SP, r2], (SP, off, 4)                             # c.swsp
    return "other", 0, [], None


class Realizer:
    """Use tracking for one run. `origins`: register -> set of tags whose value it holds (an argument
    register number for an incoming argument, or a condition's tag for a stub result or a global load);
    `slots`: stack byte address -> the same, for spilled values. ARITY: callee address -> its live argument
    registers (None: every callee reads a0..a7); RETURNS: the registers the body returns."""

    def __init__(self, flagged, stack, log_targets, body, arity=None, returns=(10, 11)):
        self.origins = {r: {r} for r in flagged}
        self.slots, self.used = {}, set()
        self.stack, self.log_targets, self.body = stack, set(log_targets), body
        self.arity, self.returns = arity, tuple(returns)
        self.unknown_calls, self.unknown_targets, self.aggregates = 0, set(), 0

    def tag(self, reg, t):
        """REG also holds the value tagged T (a stub's delivered result, a loaded global)."""
        if reg:
            self.origins.setdefault(reg, set()).add(t)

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

    def _in_stack(self, addr):
        return self.stack[0] <= addr < self.stack[1]

    def _call(self, target, reg):
        """A call or tail call to TARGET outside the body: the registers the callee reads are uses."""
        if target in self.log_targets:
            return
        if self.arity is None:
            live = ARG_REGS
        elif target in self.arity:
            live = self.arity[target]
        else:
            live = ARG_REGS
            self.unknown_calls += 1
            self.unknown_targets.add(target)
        self.used |= self._of(live)
        for r in live:                                                        # R-F: a stack aggregate
            a = reg(r) & 0xFFFFFFFF
            if self._in_stack(a):
                seen = set()
                for b, o in self.slots.items():
                    if b >= a:
                        seen |= o
                if seen:
                    self.aggregates += 1
                    self.used |= seen

    def step(self, pc, insn, reg):
        """Account one instruction at PC; REG(n) reads x<n> before it executes."""
        if not self.origins and not self.slots:
            return
        _, kind, rd, srcs, extra = decode(insn)
        if kind == "copy":
            self._set(rd, self._of(srcs))
        elif kind == "load":
            base, imm, width = extra
            self.used |= self._of([base])
            addr = (reg(base) + imm) & 0xFFFFFFFF
            o = set()
            if self._in_stack(addr):
                for b in range(addr, addr + width):
                    o |= self.slots.get(b, set())
            self._set(rd, o)
        elif kind == "store":
            base, value = srcs
            self.used |= self._of([base])
            addr = (reg(base) + extra[1]) & 0xFFFFFFFF
            if self._in_stack(addr):
                o = self._of([value])
                for b in range(addr, addr + extra[2]):
                    if o:
                        self.slots[b] = o
                    else:
                        self.slots.pop(b, None)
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
            if kind == "jump" and treg == RA:                                 # return: the returned registers
                self.used |= self._of(self.returns)
                return
            if kind == "jump" and self.body[0] <= target < self.body[1]:
                return                                                        # a jump within the body
            self._call(target, reg)
            if kind == "call":
                for r in CALLER_SAVED:
                    self.origins.pop(r, None)
        else:
            self.used |= self._of(srcs)
            self._set(rd, set())


def step_range(entry, size):
    """The code-hook range that covers a body of SIZE bytes at ENTRY: every instruction of it (Unicorn's end
    is inclusive)."""
    return entry, entry + size - 1


def arity_map(addr_map, live, recorded=None, symbols=()):
    """Callee address -> the argument registers it reads (x10..x17), for the Realizer.
    ADDR_MAP: fixture callee -> address; LIVE: mesh_live_args.json (callee -> argument indexes); RECORDED(cb):
    the indexes the fixture records (graded, so uses too: review 49); SYMBOLS: (address, name) of the image's
    functions (memset, strnlen, ...). A callee with no live record is left out (unknown: reads a0..a7)."""
    out = {}
    for cb, address in addr_map.items():
        if cb in live:
            regs = {10 + k for k in live[cb]}
            if recorded is not None:
                regs |= {10 + k for k in recorded(cb)}
            out[address] = tuple(sorted(regs))
    for address, name in symbols:
        if name in live and address not in out:
            out[address] = tuple(10 + k for k in live[name])
    return out


def returns_of(rtype):
    """The registers a body of return type RTYPE (catalog TARGETS[name][1]) returns."""
    t = " ".join(rtype.replace("const", " ").split())
    if t == "void":
        return ()
    if t in ("int64_t", "uint64_t", "long long", "unsigned long long", "long long int", "double", "s64", "u64"):
        return (10, 11)
    return (10,)


def arg_realized(condition, used):
    """An argument condition is realized when, for every real call site, the body used the incoming value
    of one of the registers in which the case differs from that site."""
    return all(any(k in used for k in wrong) for wrong in condition["wrong"])


def stub_realized(condition, a0):
    """The delivered value is out of the callee's set (realized once the body uses it: tag_of)."""
    return (a0 & 0xFFFFFFFF) not in set(condition["real"])


def tag_of(index):
    """The Realizer tag of condition INDEX (a stub result or a global load)."""
    return ("cond", index)


def global_realized(condition, value):
    """The field holds a value outside the condition's set, or (an "exclude" condition, audit A-1222-full) one of
    its excluded values."""
    if "exclude" in condition:
        return value in set(condition["exclude"])
    return value not in set(condition["values"])


def overlaps(off, size, condition):
    """A load of SIZE bytes at arena offset OFF touches the global condition's field (any overlap)."""
    return off < condition["at"] + condition["width"] and off + size > condition["at"]


def ptrfield_bad(condition, address, size, byte, written):
    """The out-of-set bytes a load of SIZE bytes at ADDRESS reads from the pointer-field condition's object:
    [(offset, value)] for bytes still holding their entry value. BYTE(addr) reads one byte."""
    out = []
    for a in range(address, address + size):
        o = a - condition["base"]
        if str(o) in condition["offsets"] and a not in written:
            v = byte(a)
            if v not in condition["offsets"][str(o)]:
                out.append((o, v))
    return out


class Session:
    """One retail run's conditions (domain_label.conditions_of). The machine's hooks report to it: on_stub
    when a stub has delivered its result, on_read for an arena load, step for every body instruction.
    finish() decides which conditions were realized (review 47 R-A/R-B)."""

    def __init__(self, conds, stack, log_targets, body, arity=None, returns=(10, 11), wide_stubs=()):
        self.conds, self.body, self.wide = list(conds), body, set(wide_stubs)
        flagged = sorted({k for c in self.conds if c["kind"] == "arg" for w in c["wrong"] for k in w})
        self.realizer = Realizer(flagged, stack, log_targets, body, arity, returns)
        self.reasons, self.direct, self.outside = {}, set(), 0
        self.written, self.escaped = set(), set()     # pointer-field bytes stored to; objects passed on

    def _in_body(self, pc):
        return self.body[0] <= pc < self.body[1]

    def on_stub(self, cb, a0, ra):
        """Stub CB has delivered A0 and will return to RA."""
        for i, c in enumerate(self.conds):
            if c["kind"] == "stub" and c["cb"] == cb and stub_realized(c, a0):
                self.reasons.setdefault(i, f"{cb} returned {a0 & 0xFFFFFFFF:#x}, not one the callee returns")
                if self._in_body(ra):
                    self.realizer.tag(10, tag_of(i))
                    if cb in self.wide:
                        self.realizer.tag(11, tag_of(i))
                else:
                    self.direct.add(i)
                    self.outside += 1

    def on_read(self, off, size, field, pc, insn):
        """A load of SIZE bytes at arena offset OFF by the instruction INSN at PC; FIELD(at, width) reads a
        field's current value."""
        for i, c in enumerate(self.conds):
            if c["kind"] == "global" and overlaps(off, size, c):
                v = field(c["at"], c["width"])
                if not global_realized(c, v):
                    continue
                self.reasons.setdefault(i, f"global {c['name']}+{c['off']} = {v:#x} read: "
                                           + (c.get("why") or "no in-domain writer stores it"))
                if self._in_body(pc):
                    self.realizer.tag(decode(insn)[2], tag_of(i))
                else:
                    self.direct.add(i)
                    self.outside += 1

    def on_read_abs(self, address, size, byte, pc, insn):
        """A load of SIZE bytes at absolute ADDRESS (arena or stack) by INSN at PC: pointer-field conditions."""
        for i, c in enumerate(self.conds):
            if c["kind"] != "ptrfield" or i in self.escaped:
                continue
            bad = ptrfield_bad(c, address, size, byte, self.written)
            if not bad:
                continue
            o, v = bad[0]
            self.reasons.setdefault(i, f"{c['name']} a{c['reg'] - 10}+{o} = {v:#x} read: "
                                       + (c.get("why") or "no in-domain caller stores it"))
            if self._in_body(pc):
                self.realizer.tag(decode(insn)[2], tag_of(i))
            else:
                self.direct.add(i)
                self.outside += 1

    def on_write_abs(self, address, size):
        """A store of SIZE bytes at absolute ADDRESS: those bytes no longer hold their entry value."""
        if any(c["kind"] == "ptrfield" for c in self.conds):
            self.written.update(range(address, address + size))

    def step(self, pc, insn, reg):
        if any(c["kind"] == "ptrfield" for c in self.conds) and self._in_body(pc):
            _, kind, rd, srcs, extra = decode(insn)
            leaves = kind == "call"
            if kind == "jump":
                treg, imm = extra
                if treg is not None and treg != RA:
                    leaves = True                                              # an indirect tail call
                elif treg is None:
                    leaves = not self._in_body((pc + imm) & 0xFFFFFFFF)       # a direct tail call
            # a callee given an address in the object, or the address stored to memory, may write it
            regs = ARG_REGS if leaves else (srcs[1:] if kind == "store" else ())
            for i, c in enumerate(self.conds):
                if c["kind"] == "ptrfield" and any(
                        c["base"] <= (reg(r) & 0xFFFFFFFF) < c["base"] + c["span"] for r in regs):
                    self.escaped.add(i)
        self.realizer.step(pc, insn, reg)

    def finish(self):
        """(the realized labels' reasons in condition order, the unrealized conditions' descriptions)."""
        used = self.realizer.used
        reasons, unrealized = [], []
        for i, c in enumerate(self.conds):
            if c["kind"] == "arg":
                if arg_realized(c, used):
                    regs = sorted({k for w in c["wrong"] for k in w if k in used})
                    reasons.append("arguments " + ", ".join(f"a{k - 10} = {c['values'][str(k)]:#x}" for k in regs)
                                   + ": " + (c.get("why") or "no real call site passes them") + ", and the body uses them")
                else:
                    unrealized.append("arguments " + "/".join(",".join(f"a{k - 10}" for k in w) for w in c["wrong"]))
            elif i in self.reasons and (i in self.direct or tag_of(i) in used):
                reasons.append(self.reasons[i])
            elif c["kind"] == "stub":
                unrealized.append(f"stub {c['cb']}")
            elif c["kind"] == "ptrfield":
                unrealized.append(f"ptrfield {c['name']} a{c['reg'] - 10}")
            else:
                unrealized.append(f"global {c['name']}+{c['off']}")
        return reasons, unrealized

    def stats(self):
        r = self.realizer
        return {"unknown_callee_calls": r.unknown_calls, "unknown_callees": len(r.unknown_targets),
                "stack_aggregates": r.aggregates, "realized_outside_body": self.outside}

