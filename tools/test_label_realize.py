# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Path-sensitive libmesh labels (oracle/rv32/label_realize.py; review 45 R1/R4/R5).

Tier 1: the argument-provenance Realizer on hand-encoded instruction sequences, the condition helpers,
and source mutants each fact must catch. Tier 2 (needs ESP-IDF): the decoder against objdump over every
instruction of the pinned libmesh.a.
"""
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Set by tools/check.sh for tier 2's unit-test pass: the tests that need tier 2's build products run only
# then, and fail loudly when one is missing (IDF_PATH alone is also set when tier 1 runs with ESP-IDF sourced)
TIER2 = os.environ.get("C3_CHECK_TIER") == "2"
SOURCE = ROOT / "oracle/rv32/label_realize.py"
A0, A1, A2, A4, S0, S1, SP, RA, T1, A5 = 10, 11, 12, 14, 8, 9, 2, 1, 6, 15
STACK, BODY, LOG, STUB = (0x7F00, 0x8000), (0x1000, 0x2000), 0x5000, 0x5010


def load(text=None):
    mod = types.ModuleType("label_realize_under_test")
    exec(compile(text or SOURCE.read_text(), str(SOURCE), "exec"), mod.__dict__)
    return mod


def i_type(op, f3, rd, rs1, imm):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op).to_bytes(4, "little")


def lw(rd, rs1, imm=0):
    return i_type(0x03, 2, rd, rs1, imm)


def addi(rd, rs1, imm):
    return i_type(0x13, 0, rd, rs1, imm)


def sw(rs2, rs1, imm=0):
    return ((imm >> 5 & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | 2 << 12 | (imm & 31) << 7 | 0x23).to_bytes(4, "little")


def beq(rs1, rs2):
    return (rs2 << 20 | rs1 << 15 | 0x63).to_bytes(4, "little")


def jalr(rd, rs1, imm=0):
    return i_type(0x67, 0, rd, rs1, imm)


def c_mv(rd, rs2):
    return (0b100 << 13 | rd << 7 | rs2 << 2 | 0b10).to_bytes(2, "little") + b"\0\0"


def lh(rd, rs1, imm=0):
    return i_type(0x03, 1, rd, rs1, imm)


def add(rd, rs1, rs2):
    return (rs2 << 20 | rs1 << 15 | rd << 7 | 0x33).to_bytes(4, "little")


def jal(rd, off):
    imm = off & 0x1FFFFF
    return ((imm >> 20 & 1) << 31 | (imm >> 1 & 0x3FF) << 21 | (imm >> 11 & 1) << 20 | (imm >> 12 & 0xFF) << 12
            | rd << 7 | 0x6F).to_bytes(4, "little")


def realizer(m, flagged, program, regs=None, **kw):
    """PROGRAM: [(insn bytes, {reg: value} before it)]; returns the Realizer after it."""
    r = m.Realizer(flagged, STACK, {LOG}, BODY, **kw)
    pc = BODY[0]
    for insn, values in program:
        state = {**(regs or {}), **values}
        r.step(pc, insn, lambda n: state.get(n, 0))
        pc += 4
    return r


def run(m, flagged, program, regs=None, **kw):
    """The used origins after PROGRAM."""
    return realizer(m, flagged, program, regs, **kw).used


def f_copy_then_branch(m):
    return run(m, [A0], [(c_mv(S0, A0), {}), (beq(S0, 0), {})]) == {A0}


def f_log_only_not_used(m):
    # R5: esp_mesh_txupQ_pending's __LINE__ argument reaches only the log call
    used = run(m, [A4], [(c_mv(A2, A4), {}), (jalr(RA, T1), {T1: LOG}), (addi(A4, 0, 5), {}), (beq(A4, 0), {})])
    return used == set()


def f_spill_and_reload(m):
    used = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (addi(A0, 0, 1), {}), (lw(S1, SP, 8), {SP: 0x7F80}),
                         (beq(S1, 0), {})])
    spill_only = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (addi(A0, 0, 1), {})])
    return used == {A0} and spill_only == set()


def f_overwritten_first(m):
    return run(m, [A0], [(addi(A0, 0, 5), {}), (beq(A0, 0), {})]) == set()


def f_call_and_return_use(m):
    call = run(m, [A1], [(jalr(RA, T1), {T1: STUB})]) == {A1}
    ret = run(m, [A0], [(jalr(0, RA), {RA: 0x9000})]) == {A0}
    clobbered = run(m, [A2], [(jalr(RA, T1), {T1: LOG}), (beq(A2, 0), {})]) == set()
    return call and ret and clobbered


def f_pointer_and_store_use(m):
    ptr = run(m, [A0], [(lw(A5, A0, 92), {A0: 0x402800})]) == {A0}
    store = run(m, [A1], [(sw(A1, A0, 4), {A0: 0x402800})]) == {A1}
    return ptr and store


def f_jump_within_body(m):
    jal_local = (0x100 << 21 | 0x6F).to_bytes(4, "little")          # jal x0, +0x200 (inside BODY)
    return run(m, [A1], [(jal_local, {})]) == set()


def f_sites(m):
    cond = {"wrong": [[A0], [A1, A2]]}
    return (m.arg_realized(cond, {A0, A2}) and not m.arg_realized(cond, {A0}) and not m.arg_realized(cond, {A1})
            and m.stub_realized({"real": [0, 1]}, 2) and not m.stub_realized({"real": [0, 1]}, 1)
            and m.stub_realized({"real": [0]}, -1) and m.global_realized({"values": [0]}, 3)
            and not m.global_realized({"values": [0, 3]}, 3))


def f_decode16(m):
    d = m.decode
    c_lw = (0b010 << 13 | (A1 - 8) << 7 | (A4 - 8) << 2).to_bytes(2, "little") + b"\0\0"
    c_swsp = (0b110 << 13 | (2 << 9) | S0 << 2 | 0b10).to_bytes(2, "little") + b"\0\0"    # sw s0,8(sp)
    c_jr = (0b100 << 13 | RA << 7 | 0b10).to_bytes(2, "little") + b"\0\0"
    return (d(c_mv(S0, A0))[:4] == (2, "copy", S0, [A0]) and d(c_lw)[1:5] == ("load", A4, [A1], (A1, 0, 4))
            and d(c_swsp)[1:5] == ("store", 0, [SP, S0], (SP, 8, 4)) and d(c_jr)[1:5] == ("jump", 0, [RA], (RA, 0)))


# ---- review 47 R-A, R-B, R-F and its surviving mutants (M2, M4, M5, M9-M11, M13, M14, M17) ----

def f_copy32(m):
    # M2: a 32-bit `addi rd,rs,0` is a copy (no use by itself; the copy carries the value)
    return run(m, [A0], [(addi(S0, A0, 0), {})]) == set() and run(m, [A0], [(addi(S0, A0, 0), {}), (beq(S0, 0), {})]) == {A0}


def f_log_callees(m):
    # M4: the log callees whose arguments are not uses (review 45 R5): wifi_log, mesh_printf and the _log_write
    # slot (osi_slot_332), each a wave51 fixture callback
    text = (ROOT / "oracle/rv32/wave51_callbacks.py").read_text()
    names = set(text.split("CALLBACKS = [", 1)[1].split("]", 1)[0].replace("'", "").replace(" ", "").split(","))
    return set(m.LOG_CALLEES) == {"wifi_log", "mesh_printf", "osi_slot_332"} and set(m.LOG_CALLEES) <= names


def f_return_registers(m):
    # M5 / R-B: a return uses a0 only for a non-void body and a1 only for a 64-bit one
    ret = [(jalr(0, RA), {RA: 0x9000})]
    return (run(m, [A0], ret, returns=()) == set() and run(m, [A1], ret, returns=(10,)) == set()
            and run(m, [A1], ret, returns=(10, 11)) == {A1} and run(m, [A0], ret, returns=(10,)) == {A0}
            and m.returns_of("void") == () and m.returns_of("uint64_t") == (10, 11)
            and m.returns_of("const uint8_t *") == (10,) and m.returns_of("int") == (10,))


def f_callee_arity(m):
    # R-B: at a call only the callee's live registers are uses; a callee with no record reads a0..a7 and is
    # counted (candidate_monitor_timer_start +0x14 tail-calls mesh_disable_parent_switch_monitor, arity 0)
    call = [(jalr(RA, T1), {T1: STUB})]
    tail = [(jalr(0, T1), {T1: STUB})]
    r = realizer(m, [A0, A1], call, arity={})
    return (run(m, [A0, A1], tail, arity={STUB: ()}) == set() and run(m, [A0, A1], call, arity={STUB: (10,)}) == {A0}
            and r.used == {A0, A1} and r.unknown_calls == 1 and run(m, [A0], call) == {A0})


def f_indirect_target(m):
    # M9: the register holding an indirect call's target is a use, whatever the callee reads
    return run(m, [A0], [(jalr(RA, A0), {A0: STUB})], arity={STUB: ()}) == {A0}


def f_store_base(m):
    # M10: a flagged register used as a store base (an address) is a use
    return run(m, [A0], [(sw(A5, A0, 4), {A0: 0x402800})]) == {A0}


def f_load_result_fresh(m):
    # M11: a load's result does not inherit the base's provenance (a value read through a pointer is new)
    r = realizer(m, [A0], [(lw(A5, A0, 0), {A0: 0x402800})])
    return A5 not in r.origins


def f_body_end(m):
    # M13: a jump to the body's end or beyond is a call (tail call), not a jump within the body
    end = BODY[1] - BODY[0]
    return run(m, [A0], [(jal(0, end), {})]) == {A0} and run(m, [A0], [(jal(0, end - 4), {})]) == set()


def f_second_operand(m):
    # M14: both ALU operands are uses
    return run(m, [A0], [(add(A5, S0, A0), {})]) == {A0} and run(m, [A0], [(add(A5, A0, S0), {})]) == {A0}


def f_copy_replaces(m):
    # M17: a copy replaces the destination's provenance (no stale merge)
    return run(m, [A0, A1], [(c_mv(A1, A0), {}), (beq(A1, 0), {})]) == {A0}


def f_stack_aggregate(m):
    # R-F: a flagged value stored into a stack slot whose address is passed to a callee is a use; a partial
    # reload keeps the bytes it covers
    agg = realizer(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (jalr(RA, T1), {T1: STUB, A1: 0x7F80})], arity={STUB: (11,)})
    below = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (jalr(RA, T1), {T1: STUB, A1: 0x7F90})], arity={STUB: (11,)})
    part = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (lh(S1, SP, 10), {SP: 0x7F80}), (beq(S1, 0), {})])
    miss = run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (lh(S1, SP, 12), {SP: 0x7F80}), (beq(S1, 0), {})])
    return agg.used == {A0} and agg.aggregates == 1 and below == set() and part == {A0} and miss == set()


def session(m, conds, arity=None, returns=(10,)):
    return m.Session(conds, STACK, {LOG}, BODY, arity, returns)


def drive(m, s, program, regs=None):
    pc = BODY[0]
    for item in program:
        if callable(item):
            item(s)
            continue
        insn, values = item
        state = {**(regs or {}), **values}
        s.step(pc, insn, lambda n: state.get(n, 0))
        pc += 4
    return s.finish()


STUB_COND = {"kind": "stub", "cb": "esp_mesh_ap_list_clear", "real": [0]}
GLOBAL_COND = {"kind": "global", "name": "g", "off": 0, "at": 0x100, "width": 2, "values": [0]}


def f_stub_consumed(m):
    # R-A (M1's rule): an out-of-set delivered a0 realizes only when the body uses it; discarded (overwritten)
    # or in-set, it does not; from outside the body (RA outside) it realizes on delivery
    def deliver(v, ra=BODY[0] + 8):
        return lambda s: s.on_stub("esp_mesh_ap_list_clear", v, ra)
    call = (jalr(RA, T1), {T1: STUB})
    used = drive(m, session(m, [STUB_COND]), [call, deliver(1), (beq(A0, 0), {})])
    dead = drive(m, session(m, [STUB_COND]), [call, deliver(1), (addi(A0, 0, 0x5), {}), (beq(A0, 0), {})])
    inset = drive(m, session(m, [STUB_COND]), [call, deliver(0), (beq(A0, 0), {})])
    outside = drive(m, session(m, [STUB_COND]), [call, deliver(1, 0x9000)])
    return (used == (["esp_mesh_ap_list_clear returned 0x1, not one the callee returns"], [])
            and dead == ([], ["stub esp_mesh_ap_list_clear"]) and inset[0] == [] and len(outside[0]) == 1)


def f_global_overlap(m):
    # R-A (M6, M16's rule): any load overlapping the field realizes, whatever its width or address, when its
    # value is out of set and the loaded register is used (not log-only)
    def read(off, size):
        return lambda s: s.on_read(off, size, lambda at, w: 3, BODY[0], lw(A5, A0, 0))
    branch = (beq(A5, 0), {})
    ok = all(drive(m, session(m, [GLOBAL_COND]), [read(off, size), branch])[0] for off, size in
             ((0x100, 2), (0x100, 4), (0xFE, 4), (0x101, 1), (0x100, 1)))
    ok &= not drive(m, session(m, [GLOBAL_COND]), [read(0x102, 2), branch])[0]
    ok &= not drive(m, session(m, [GLOBAL_COND]), [read(0x100, 2), (c_mv(A2, A5), {}), (jalr(RA, T1), {T1: LOG})])[0]
    return bool(ok)


# ---- review 49: the under-realization mutants it found uncaught (U1, U4-U7, U11, U15, U16, U18) ----

def sb(rs2, rs1, imm=0):
    return ((imm >> 5 & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | 0 << 12 | (imm & 31) << 7 | 0x23).to_bytes(4, "little")


def lbu(rd, rs1, imm=0):
    return i_type(0x03, 4, rd, rs1, imm)


def f_reload_any_base(m):
    # U1: a spill reloaded through another base register (s0 = sp) keeps its provenance
    return run(m, [A0], [(sw(A0, SP, 8), {SP: 0x7F80}), (lw(S1, S0, 8), {S0: 0x7F80}), (beq(S1, 0), {})]) == {A0}


def f_log_keeps_tracking(m):
    # U4: a log call does not end tracking: a value kept in s0, logged, then branched on is used
    return run(m, [A0], [(c_mv(S0, A0), {}), (c_mv(A2, S0), {}), (jalr(RA, T1), {T1: LOG}), (beq(S0, 0), {})]) == {A0}


def f_callee_saved_survive(m):
    # U6: a value kept in a callee-saved register survives a call (only caller-saved registers are clobbered)
    return run(m, [A0], [(c_mv(S0, A0), {}), (jalr(RA, T1), {T1: STUB}), (beq(S0, 0), {})], arity={STUB: ()}) == {A0}


def f_partial_reload_bytes(m):
    # U7: a wider reload takes every byte it covers: a byte stored at 9(sp), reloaded by lw 8(sp)
    return run(m, [A0], [(sb(A0, SP, 9), {SP: 0x7F80}), (lw(S1, SP, 8), {SP: 0x7F80}), (beq(S1, 0), {})]) == {A0}


def f_wide_tags_a1(m):
    # U5: a 64-bit stub's a1 is tagged too, so a body that uses only the high word realizes
    s = m.Session([dict(STUB_COND, cb="hal_get_tsf_time")], STACK, {LOG}, BODY, None, (10,), ("hal_get_tsf_time",))
    drive(m, s, [(jalr(RA, T1), {T1: STUB}), lambda x: x.on_stub("hal_get_tsf_time", 1, BODY[0] + 8), (beq(A1, 0), {})])
    return bool(s.finish()[0]) and "osi_slot_264" in m.WIDE_STUBS


def f_outside_load_direct(m):
    # U11: a global loaded outside the body (by a callee the body called) realizes on the load
    s = session(m, [GLOBAL_COND])
    return bool(drive(m, s, [lambda x: x.on_read(0x100, 2, lambda at, w: 3, 0x9000, lw(A5, A0, 0))])[0])


def f_arity_map(m):
    # U15: the address -> registers map: live indexes become x10+k, recorded ones are added, image symbols
    # fill in callees the fixture does not stub, and a callee without a record is left out (unknown)
    live = {"cb": [0, 2], "memset": [0, 1, 2], "rec": [0]}
    out = m.arity_map({"cb": 0x100, "rec": 0x200, "none": 0x300}, live, lambda cb: [1] if cb == "rec" else [],
                      [(0x400, "memset"), (0x100, "memset")])
    return out == {0x100: (10, 12), 0x200: (10, 11), 0x400: (10, 11, 12)}


def f_step_range(m):
    # U16: the step hook covers the whole body (Unicorn's end is inclusive)
    return m.step_range(0x1000, 0x40) == (0x1000, 0x103F)


def f_narrow_load_tagged(m):
    # U18: a load narrower than the field tags its result too
    # and is tracked like any other: overwritten before use, it realizes nothing
    read = lambda x: x.on_read(0x101, 1, lambda at, w: 3, BODY[0], lbu(A5, A0, 1))
    used = drive(m, session(m, [GLOBAL_COND]), [read, (beq(A5, 0), {})])[0]
    dead = drive(m, session(m, [GLOBAL_COND]), [read, (addi(A5, 0, 1), {}), (beq(A5, 0), {})])[0]
    return bool(used) and not dead


FACTS = {n[2:]: f for n, f in globals().items() if n.startswith("f_")}
MUTANTS = [
    ("copy_then_branch", '        if kind == "copy":\n            self._set(rd, self._of(srcs))', '        if kind == "copy":\n            self._set(rd, set())'),
    ("log_only_not_used", "        if target in self.log_targets:\n            return", "        if False:\n            return"),
    ("spill_and_reload", "            if self._in_stack(addr):\n                o = self._of([value])",
     "            if False:\n                o = self._of([value])"),
    ("overwritten_first", "            self._set(rd, set())", "            pass"),
    ("call_and_return_use", "                self.used |= self._of(self.returns)", "                pass"),
    ("pointer_and_store_use", "            else:\n                self.used |= self._of([value])", "            else:\n                pass"),
    ("jump_within_body", '            if kind == "jump" and self.body[0] <= target < self.body[1]:', '            if False:'),
    ("sites", '    return all(any(k in used for k in wrong) for wrong in condition["wrong"])',
     '    return any(any(k in used for k in wrong) for wrong in condition["wrong"])'),
    ("decode16", "            return \"load\", rdp, [rs1p], (rs1p, off, 4)                        # c.lw",
     "            return \"load\", rs1p, [rdp], (rdp, off, 4)                        # c.lw"),
    ("copy32", '        if f3 == 0 and (w >> 20) == 0:\n            return 4, "copy", rd, [rs1], None', '        if False:\n            return 4, "copy", rd, [rs1], None'),
    ("log_callees", 'LOG_CALLEES = ("wifi_log", "mesh_printf", "osi_slot_332")', 'LOG_CALLEES = ()'),
    ("return_registers", "                self.used |= self._of(self.returns)", "                self.used |= self._of([10, 11])"),
    ("callee_arity", "            live = self.arity[target]", "            live = ARG_REGS"),
    ("indirect_target", "            if treg is not None:\n                self.used |= self._of([treg])", "            if False:\n                self.used |= self._of([treg])"),
    ("store_base", "            base, value = srcs\n            self.used |= self._of([base])", "            base, value = srcs"),
    ("load_result_fresh", "            self._set(rd, o)", "            self._set(rd, o | self._of([base]))"),
    ("body_end", '            if kind == "jump" and self.body[0] <= target < self.body[1]:', '            if kind == "jump" and self.body[0] <= target <= self.body[1] + 0x1000:'),
    ("second_operand", "            self.used |= self._of(srcs)\n            self._set(rd, set())", "            self.used |= self._of(srcs[:1])\n            self._set(rd, set())"),
    ("copy_replaces", '        if kind == "copy":\n            self._set(rd, self._of(srcs))', '        if kind == "copy":\n            self._set(rd, self._of(srcs) | self.origins.get(rd, set()))'),
    ("stack_aggregate", "                    if b >= a:", "                    if False:"),
    ("stub_consumed", "            elif i in self.reasons and (i in self.direct or tag_of(i) in used):", "            elif i in self.reasons:"),
    ("global_overlap", '    return off < condition["at"] + condition["width"] and off + size > condition["at"]', '    return off == condition["at"] and size == condition["width"]'),
    ("reload_any_base", "            if self._in_stack(addr):\n                for b in range(addr, addr + width):",
     "            if self._in_stack(addr) and base == SP:\n                for b in range(addr, addr + width):"),
    ("log_keeps_tracking", "        if target in self.log_targets:\n            return",
     "        if target in self.log_targets:\n            self.origins.clear()\n            return"),
    ("callee_saved_survive", "                for r in CALLER_SAVED:\n                    self.origins.pop(r, None)",
     "                for r in list(self.origins):\n                    self.origins.pop(r, None)"),
    ("partial_reload_bytes", "                for b in range(addr, addr + width):\n                    o |= self.slots.get(b, set())",
     "                for b in range(addr, addr + 1):\n                    o |= self.slots.get(b, set())"),
    ("wide_tags_a1", "                    if cb in self.wide:", "                    if False:"),
    ("outside_load_direct", "                    self.realizer.tag(decode(insn)[2], tag_of(i))\n                else:\n                    self.direct.add(i)",
     "                    self.realizer.tag(decode(insn)[2], tag_of(i))\n                else:\n                    pass"),
    ("arity_map", "            regs = {10 + k for k in live[cb]}", "            regs = {11 + k for k in live[cb]}"),
    ("step_range", "    return entry, entry + size - 1", "    return entry, entry + size // 2"),
    ("narrow_load_tagged", "                if self._in_body(pc):\n                    self.realizer.tag(decode(insn)[2], tag_of(i))",
     "                if self._in_body(pc) and size == c[\"width\"]:\n                    self.realizer.tag(decode(insn)[2], tag_of(i))"),
]


class Facts(unittest.TestCase):
    pass


for _n, _f in FACTS.items():
    setattr(Facts, f"test_{_n}", (lambda f: lambda self: self.assertTrue(f(load())))(_f))


class Wiring(unittest.TestCase):
    """How verify.py uses the realization (review 47 R-D, M18): the label comes from domain_label.case_label,
    fed only the realized conditions' reasons, and a code load comes first."""

    def test_verify_passes_only_realized_reasons(self):
        import ast
        tree = ast.parse((ROOT / "oracle/rv32/verify.py").read_text())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "case_label"]
        self.assertEqual(len(calls), 1)
        self.assertEqual([ast.unparse(a) for a in calls[0].args], ["beyond", "realized", "cond_reasons"])
        ends = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == "conditions_end"]
        self.assertEqual([ast.unparse(t) for t in ends[0].targets], ["(cond_reasons, cond_unrealized, cond_stats)"])

    def test_verify_uses_the_pure_helpers(self):
        # review 49 U15/U16/U5: verify.py's hook range, callee map and wide set come from label_realize and
        # the generated tables, not from inline copies
        text = (ROOT / "oracle/rv32/verify.py").read_text()
        self.assertIn("begin, end = label_realize.step_range(self.entry, self.size)", text)
        self.assertIn("self._cond_step, begin=begin, end=end)", text)
        self.assertIn("label_realize.arity_map(module.ADDR_MAP, live,", text)
        self.assertIn('json.loads((HERE / "mesh_wide_results.json").read_text())', text)
        self.assertIn("(lambda cb: recorded(self, cb)) if recorded else None, symbols)", text)
        self.assertIn("self._wide = tuple(sorted(cb for cb in module.ADDR_MAP if cb in wide))", text)

    def test_case_label_order(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("dl_t", ROOT / "oracle/rv32/domain_label.py")
        dl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dl)
        self.assertEqual(dl.case_label("static", "load", ["cond"]), "static")
        self.assertEqual(dl.case_label(None, "load", ["cond"]), "load")
        self.assertEqual(dl.case_label(None, None, ["cond", "other"]), "cond")
        self.assertIsNone(dl.case_label(None, None, []))


class NegativeControls(unittest.TestCase):
    def test_every_fact_has_a_mutant(self):
        self.assertEqual({m[0] for m in MUTANTS}, set(FACTS))

    def test_each_mutant_fails_its_fact(self):
        text = SOURCE.read_text()
        for fact, find, repl in MUTANTS:
            with self.subTest(fact=fact):
                self.assertEqual(text.count(find), 1, "mutation anchor not unique")
                try:
                    holds = FACTS[fact](load(text.replace(find, repl)))
                except Exception:
                    holds = False
                self.assertFalse(holds, f"mutant not caught: {fact}")


REG = {n: i for i, n in enumerate("zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 "
                                  "s10 s11 t3 t4 t5 t6".split())}


WIDTH = {"lw": 4, "sw": 4, "lh": 2, "sh": 2, "lb": 1, "sb": 1}
TWO_OPERAND = ("c.addi", "c.slli", "c.srli", "c.srai", "c.andi", "c.add", "c.sub", "c.xor", "c.or", "c.and")


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-objdump"), "needs ESP-IDF (tier 2)")
class DecoderAgainstObjdump(unittest.TestCase):
    """Every instruction in the pinned libmesh.a: the decoder's kind, destination, source registers and
    load/store width agree with objdump's reading (review 47 R-H adds ALU rd and srcs, as its deccheck.py)."""

    def test_libmesh(self):
        m = load()
        lib = Path(os.environ["IDF_PATH"], "components/esp_wifi/lib/esp32c3/libmesh.a")
        text = subprocess.run(["riscv32-esp-elf-objdump", "-d", "-M", "no-aliases", str(lib)], capture_output=True,
                              text=True, check=True).stdout
        checked = alu = 0
        for line in text.splitlines():
            mm = re.match(r"\s+[0-9a-f]+:\s+([0-9a-f]{4}(?:[0-9a-f]{4})?)\s+(\S+)\s*(.*)$", line)
            if not mm:
                continue
            raw, mnem, ops = mm.group(1), mm.group(2), mm.group(3).split("#")[0].strip()
            word = int(raw, 16)
            insn = word.to_bytes(len(raw) // 2, "little") + b"\0\0"
            size, kind, rd, srcs, extra = m.decode(insn)
            args = [o.strip() for o in ops.split(",")] if ops else []
            with self.subTest(line=line.strip()):
                self.assertEqual(size, len(raw) // 2)
                if mnem in ("lw", "lh", "lhu", "lb", "lbu", "c.lw", "c.lwsp"):
                    base = re.match(r"(-?\d+)\((\w+)\)", args[1])
                    self.assertEqual((kind, rd, extra), ("load", REG[args[0]], (REG[base.group(2)], int(base.group(1)),
                                                                              WIDTH[mnem.replace("c.", "")[:2]])))
                elif mnem in ("sw", "sh", "sb", "c.sw", "c.swsp"):
                    base = re.match(r"(-?\d+)\((\w+)\)", args[1])
                    self.assertEqual((kind, srcs, extra[1:]), ("store", [REG[base.group(2)], REG[args[0]]],
                                                              (int(base.group(1)), WIDTH[mnem.replace("c.", "")[:2]])))
                elif mnem == "c.mv":
                    self.assertEqual((kind, rd, srcs), ("copy", REG[args[0]], [REG[args[1]]]))
                elif mnem in ("beq", "bne", "blt", "bge", "bltu", "bgeu"):
                    self.assertEqual((kind, srcs), ("branch", [REG[args[0]], REG[args[1]]]))
                elif mnem in ("c.beqz", "c.bnez"):
                    self.assertEqual((kind, srcs), ("branch", [REG[args[0]]]))
                elif mnem in ("jal", "c.jal", "jalr", "c.jalr", "c.jr", "c.j"):
                    self.assertIn(kind, ("call", "jump"))
                elif mnem in ("c.nop", "c.ebreak", "ebreak", "ecall", "fence", "fence.i"):
                    continue
                else:
                    # ALU: rd is the first register operand; the sources are the other register operands, and
                    # for the two-operand compressed forms the first one too (it is read and written)
                    regs = [REG[a] for a in args if a in REG]
                    want_rd, want_srcs = regs[0], regs[1:]
                    if mnem in TWO_OPERAND:
                        want_srcs = regs
                    elif mnem == "c.addi4spn":
                        want_srcs = [REG["sp"]]
                    elif mnem == "c.addi16sp":
                        want_rd, want_srcs = REG["sp"], [REG["sp"]]
                    self.assertIn(kind, ("other", "copy"))
                    self.assertEqual((rd, sorted(set(srcs) - {0})), (want_rd, sorted(set(want_srcs) - {0})))
                    alu += 1
                checked += 1
        self.assertGreater(checked, 60000)      # 62,687 at the pinned archive
        self.assertGreater(alu, 25000)          # 26,344


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("riscv32-esp-elf-gcc"), "needs ESP-IDF (tier 2)")
class Integration(unittest.TestCase):
    """The realization end to end on a real body (base cases only, so no generated pools are needed)."""

    @unittest.skipUnless((ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                         "needs the generated calleeargs tables (oracle/rv32/calleeargs_live.json)")
    def test_mesh_select_parent_empty_list_is_in_domain(self):
        # review 45's counterexample: base case 2 has an empty candidate list; retail reads it, returns 0 and
        # calls nothing, so its s_layer_backoff_times condition is attached but never realized
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["python3", "-B", str(ROOT / "tools/regress.py"), "mesh_select_parent", "--receipts", d,
                                "--report", str(Path(d, "report.json"))], capture_output=True, text=True, timeout=900)
            r = __import__("json").loads(Path(d, "mesh_select_parent.json").read_text())
        labelled = {c["case"] for c in r.get("beyond_domain_cases") or []}
        unrealized = {u["case"]: u["conditions"] for u in r.get("unrealized_conditions") or []}
        self.assertEqual(r["outcome"], "accepted", p.stdout[-2000:])
        self.assertNotIn(2, labelled)
        self.assertIn("global s_layer_backoff_times+0", unrealized.get(2, []))

    def regress(self, name):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["python3", "-B", str(ROOT / "tools/regress.py"), name, "--receipts", d,
                                "--report", str(Path(d, "report.json"))], capture_output=True, text=True, timeout=1800)
            path = Path(d, f"{name}.json")
            self.assertTrue(path.is_file(), p.stdout[-2000:] + p.stderr[-2000:])
            return __import__("json").loads(path.read_text())

    @unittest.skipUnless(TIER2, "tier 2: needs the C3 diagnostic ELF and the pools tier 2 makes")
    def test_tail_call_reads_no_arguments(self):
        # review 47 R-B, Mutant B's site: candidate_monitor_timer_start tail-calls
        # mesh_disable_parent_switch_monitor (+0x14), which reads no register (mesh_live_args.json: []), so
        # cases 26, 28, 42 and 44 are no longer labelled "arguments ... the body uses them"
        _prepare_tier2()
        r = self.regress("candidate_monitor_timer_start")
        args = {c["case"] for c in r.get("beyond_domain_cases") or [] if c["reason"].startswith("arguments")}
        self.assertFalse(args & {26, 28, 42, 44}, sorted(args))
        self.assertIn("unknown_callee_calls", r.get("realization") or {})
        self.assertNotIn("twins_realized", r)

    @unittest.skipUnless(TIER2, "tier 2: needs the C3 diagnostic ELF and the tables tier 2 makes")
    def test_a1_is_not_returned(self):
        # review 47 R-B: esp_mesh_get_conflict_root_state returns a 32-bit value; base case 4 returns 2 without
        # reading a1, so a1 still holding its incoming value at `ret` is not a use
        _prepare_tier2()
        r = self.regress("esp_mesh_get_conflict_root_state")
        reasons = {c["case"]: c["reason"] for c in r.get("beyond_domain_cases") or []}
        self.assertFalse(reasons.get(4, "").startswith("arguments a1"), reasons.get(4))

    def test_image_load_ranges_from_a_built_image(self):
        # review 45 R6: from_elf on a linked retail image: its executable sections are code
        import importlib.util
        spec = importlib.util.spec_from_file_location("image_load_t", ROOT / "oracle/rv32/image_load.py")
        il = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(il)
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, "t.S")
            src.write_text(".section .text.f\n.globl f\nf: ret\n.section .rodata.k\nk: .word 1\n.section .data.v\nv: .word 2\n")
            subprocess.run(["riscv32-esp-elf-gcc", "-march=rv32imc", "-mabi=ilp32", "-nostdlib", "-Wl,-Ttext=0x10000",
                            "-Wl,-e,f", "-o", str(Path(d, "t.elf")), str(src)], check=True)
            s = il.ImageLoads.from_elf(Path(d, "t.elf"), window=(0x10000, 0x30000))
        kinds = {k for _, _, k in s.ranges}
        self.assertEqual(kinds, {il.CODE, il.RO})
        self.assertIsNotNone(s.decide(0x10000))
        ro = next(lo for lo, _, k in s.ranges if k == il.RO)
        self.assertIsNone(s.decide(ro))


RATE = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
# Review 47's candidate mutants: real C bugs whose mismatches fall only on cases with over-realized labels.
# They must FAIL (mismatch_fails excuses only realized code loads until R-A/R-B/R-C land).
CANDIDATE_MUTANTS = [
    ("A", "mesh_nwk_process_nvs_settings", "    esp_mesh_ap_list_clear(s_parent_root_children_list);\n", ""),
    ("B", "candidate_monitor_timer_start", "        return mesh_disable_parent_switch_monitor(event, switched);\n",
     "        return 0x5a5a;\n"),
]


UV_PY = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python", "-B"]
OSI_ELF = ROOT / "local/cumulative-check/removed/c3_diagnostic.elf"


def _prepare_tier2():
    """Tier 2: make the generated tables and the two searched pools these controls need, deterministically
    (oracle/regenerate-cases.py, PYTHONHASHSEED=0). Raises AssertionError when anything is missing: a negative
    control must not skip silently in CI (coordinator ruling, 2026-12-20)."""
    if not shutil.which("uv"):
        raise AssertionError("tier 2: uv is required to run the Mutant A/B controls")
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    if not (ROOT / "oracle/rv32/calleeargs_live.json").is_file():
        if not OSI_ELF.is_file():
            raise AssertionError(f"tier 2: {OSI_ELF} missing (tier 2's C3 diagnostic build makes it)")
        for cmd in (["oracle/rv32/calleeargs_live.py", "--osi-elf", str(OSI_ELF)],
                    ["oracle/rv32/btdm_live_args.py", "--calleeargs"], ["oracle/rv32/table_links.py"]):
            p = subprocess.run(UV_PY + cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600, env=env)
            if p.returncode:
                raise AssertionError(f"tier 2: {cmd[0]} failed: {p.stderr[-1500:]}")
    for _, name, _, _ in CANDIDATE_MUTANTS:
        if not (ROOT / f"oracle/rv32/mesh_cases/{name}.json").is_file():
            p = subprocess.run(UV_PY + ["oracle/regenerate-cases.py", "--target", "rv32", "--only", name, "--no-tables"],
                               cwd=ROOT, capture_output=True, text=True, timeout=7200, env=env)
            if p.returncode or not (ROOT / f"oracle/rv32/mesh_cases/{name}.json").is_file():
                raise AssertionError(f"tier 2: regenerating the {name} pool failed: {p.stdout[-800:]} {p.stderr[-800:]}")


@unittest.skipUnless(os.environ.get("IDF_PATH") and shutil.which("uv"), "tier 2: needs uv (unicorn)")
class GlueOnUnicorn(unittest.TestCase):
    """verify.py's hooks on a real Unicorn run (tools/label_realize_glue.py; review 47 R-H: M1, M6, M16)."""

    def test_hooks_report_what_the_body_sees(self):
        p = subprocess.run(UV_PY + [str(ROOT / "tools/label_realize_glue.py")], capture_output=True, text=True,
                           timeout=600, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = __import__("json").loads(p.stdout)
        # the delivered a0 (a fixture hook added first), not the RET slot
        self.assertEqual(out["stub"], ["esp_mesh_ap_list_clear returned 0x55, not one the callee returns"])
        self.assertEqual(out["stub_dead"], [])
        # the loading instruction's PC, and any overlap with the field
        for k in ("global_word", "global_byte"):
            self.assertEqual(out[k], ["global g+0 = 0x3 read: no in-domain writer stores it"], k)
        self.assertEqual(out["global_miss"], [])
        # the value is copied to s0, then branched on 13 instructions later, past the body's first half
        self.assertEqual(out["late_use"], ["esp_mesh_ap_list_clear returned 0x55, not one the callee returns"])


@unittest.skipUnless(TIER2, "tier 1: the Mutant A/B controls run at tier 2 (they need ESP-IDF, the C3 diagnostic "
                     "ELF, the generated calleeargs tables and the searched libmesh pools, which tier 2 makes)")
class CandidateMutantsFail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _prepare_tier2()

    def test_each_mutant_fails(self):
        for mid, name, find, repl in CANDIDATE_MUTANTS:
            with self.subTest(mutant=mid):
                src = (RATE / f"{name}.c").read_text()
                self.assertEqual(src.count(find), 1)
                with tempfile.TemporaryDirectory() as d:
                    c = Path(d, f"{name}.c")
                    c.write_text(src.replace(find, repl))
                    r = Path(d, "r.json")
                    p = subprocess.run(["uv", "run", "-q", "--script", str(ROOT / "oracle/rv32/verify.py"), name, str(c),
                                        "--receipt", str(r)], cwd=ROOT, capture_output=True, text=True, timeout=900)
                    self.assertTrue(r.is_file(), p.stderr[-2000:])
                    outcome = __import__("json").loads(r.read_text())["outcome"]
                self.assertNotEqual(outcome, "accepted", f"mutant {mid} accepted")


if __name__ == "__main__":
    unittest.main()
