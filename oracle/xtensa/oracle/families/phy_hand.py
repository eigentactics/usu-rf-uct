# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand-written survivor classifications for the automatic libphy fixtures (round 9).

phy_prepare.search classifies a surviving retail mutant with the prover (equiv.py) or kills it with a case; a
mutant it can do neither with holds the fixture.  2a's round 8 decision for rfcal_rxiq: no new prover rule for one
case, a hand-written class (a) argument instead, reviewed like any other survivor.

An entry here is consulted only for a mutant that survived the whole search (the kept cases, the prover, the pool
cases on its path, the one-bit trials and the memory trials), and only while its `holds` check passes.  The check
re-derives, from the pinned body and the fixture, every structural fact the argument states; if one fails, the
entry is dropped, the mutant stays unclassified and the fixture stays held.  Nothing here approves anything: the
classification goes to the review sheet with the rule label "hand-written" and approval pending, and an approval
stays bound to the SHA-256 of the argument text in survivor-approvals.json, as for every survivor.

Authorship.  The rfcal_rxiq argument was written by the read-only analysis agent of round 9 (its sheet reached this
branch through the coordinator); the harness worker folded the paragraph in unchanged and wrote the check.  Neither
may approve it.
"""
from .. import equiv, insn


def _rfcal_rxiq(code, entry, indirect, fields):
    """What the rfcal_rxiq argument rests on that no longer holds (empty: all of it holds).  `code` is the body's
    instructions, `entry` its address, `indirect` its jump-table targets, `fields` the derived fixture fields."""
    failed = []
    at = {one.pc - entry: one for one in code}
    frame = equiv.frame(code, entry, indirect)
    if frame["size"] != 48 or not frame["fixed"] or frame["unknown"]:
        failed.append("the frame: `entry a1, 48`, a1 never written again, every instruction decoded")
    loop_back = {one.ops[-1]: one.pc + one.size for one in code if one.name in insn.LOOPS}
    straight = all(equiv.successors(one, loop_back, indirect) == ([] if one.name in insn.RETURNS else [one.pc + one.size]) for one in code)
    if indirect or loop_back or not straight or sum(one.name in insn.RETURNS for one in code) != 1:
        failed.append("no branch: one path from the entry to the one return")
    tail = [(0x58, "l8ui", (2, 1, 1)), (0x5E, "l8ui", (2, 1, 0)), (0x61, "s8i", (2, 5, 1))]
    if any(offset not in at or (at[offset].name, tuple(at[offset].ops)) != (name, ops) for offset, name, ops in tail):
        failed.append("the tail: l8ui a2, a1, 1 at +0x58 (retail reads the extra byte itself), l8ui a2, a1, 0 at +0x5e, s8i a2, a5, 1 at +0x61")
    if 0x64 not in at or at[0x64].name not in insn.RETURNS or (0x61 in at and at[0x61].pc + at[0x61].size != entry + 0x64):
        failed.append("the return at +0x64, straight after the s8i")
    evidence = fields.get("ret_evidence") or {}
    if (fields.get("ret") != "void" or evidence.get("basis") != "callers-discard" or evidence.get("callers_reading_a10") != 0
            or evidence.get("address_taken") is not False or not evidence.get("calls")):
        failed.append("the void basis: every pinned caller discards a10 and the address is never taken")
    return failed


RFCAL_RXIQ = (
    "One-off argument (no rule; equivalent, class (a), conditional on the void basis). Facts: rfcal_rxiq "
    "(libphy.a 038ac2bc..., phy_rx_cal.o .text.rfcal_rxiq+0x18, 102 bytes) has no branch, so +0x5e lies on its only "
    "path; a1 is written only by `entry a1, 48` (libphy.a holds no movsp and no other write of a1), so at +0x5e a1 is "
    "the caller's stack pointer less 48. The windowed ABI keeps the stack pointer 16-byte aligned (ESP-IDF v6.1.1 "
    "portmacro.h portBYTE_ALIGNMENT 16), every entry in libphy.a allocates a multiple of 16, and the oracle starts the "
    "caller at 0x3FCFFF00 (clean) or 0x3FCFFE00 (deep, forced); so a1 + 0 is 16-aligned and the l16ui is an aligned "
    "access, which the harness records no differently from the l8ui (the S3 does not fault on unaligned loads, but the "
    "harness compares unaligned accesses by address and size, so alignment is what keeps the two runs' observations "
    "the same). The one extra byte read, a1 + 1, lies in the body's own frame on the stack (DRAM, not MMIO), and retail "
    "reads that same byte with `l8ui a2, a1, 1` at +0x58 on the same path; a load from it has no effect. Little-endian, "
    "the two loads give the same bits 0..7 and differ only in bits 8..15 of a2. The only later reader of a2 is "
    "`s8i a2, a5, 1` at +0x61, which stores bits 0..7; a2 then reaches `retw.n` at +0x64 unmodified, and rfcal_rxiq is "
    "void under the round 8 decision (its only caller, get_rfcal_rxiq_data, discards a10; its address is never taken). "
    "Sound because the mutant reads only memory retail reads, at an aligned address, stores the same byte to the same "
    "place, and differs only in bits of a return register that no caller reads. If the void decision is withdrawn the "
    "survivor stays held.")

# function -> [dict(at=<offset of the mutated instruction>, mutant=<replacement bytes, hex>, was, now: the instruction
# texts as sweep.mutations gives them, cls, argument, holds=<the check>, author=<who wrote the argument>)]
ENTRIES = {
    "rfcal_rxiq": [dict(at=0x5E, mutant="221100", was="l8ui a2, a1, 0", now="l16ui a2, a1, 0", cls="equivalent",
                        argument=RFCAL_RXIQ, holds=_rfcal_rxiq,
                        author="the read-only analysis agent of round 9, passed on by the coordinator")],
}


def classification(name, mutation, code, entry, indirect, fields):
    """For a mutant that survived the whole search: (dict(mutant, cls, argument) or None, why an entry was dropped).
    An entry applies to exactly one mutant, named by offset, replacement bytes and both instruction texts."""
    for one in ENTRIES.get(name, ()):
        if (one["at"], one["mutant"], one["was"], one["now"]) == (mutation["at"], mutation["key"], mutation["was"], mutation["now"]):
            failed = one["holds"](code, entry, indirect, fields)
            if failed:
                return None, [f"{name} {one['at']:#x} {one['mutant']}: {reason}" for reason in failed]
            return dict(mutant=one["mutant"], cls=one["cls"], argument=one["argument"]), []
    return None, []
