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

Tier 1 (s3 hand lane).  Eighteen further class (a) arguments, one per surviving mutant of thirteen bodies, each with a
check built from the shared helpers below: the body's control-flow skeleton (every branch, jump, loop and return,
with its target), the instructions the argument quotes, every use of the registers it follows (calls counted as
clobbering a8..a15), the SAR writers and readers, and the frame facts it relies on.  Any difference fails the check.
Those arguments were written by the tier-1 hand-classification agent from read-only analysis leads, re-derived from
the disassembly; that agent may not approve them either.

Authorship.  The rfcal_rxiq argument was written by the read-only analysis agent of round 9 (its sheet reached this
branch through the coordinator); the harness worker folded the paragraph in unchanged and wrote the check.  Neither
may approve it.
"""
from .. import engines, equiv, insn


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

# ---- tier 1: shared fact helpers -----------------------------------------------------------------------------------
# Offsets are from the body's `entry` (the survivors' offsets).  Branch, jump and loop targets are given as such offsets;
# an l32r's literal address is left out (None): where the image places the pool is not a fact of the body.

_CONTROL = insn.BRANCHES | insn.LOOPS | insn.RETURNS | frozenset(("j", "jx"))
_SAR_WRITES = frozenset("ssr ssl ssa8l ssa8b ssai wsr.sar xsr.sar".split())
_SAR_READS = frozenset("srl sra sll src rsr.sar xsr.sar".split())


def _listing(code, entry):
    """{offset: (name, ops)}: targets as offsets, l32r literal addresses as None, an undecoded instruction as (None, ())."""
    formats = engines.xtemu().FORMAT
    out = {}
    for one in code:
        kinds = formats.get(one.name, "r") if one.name else ""
        out[one.pc - entry] = (one.name, tuple(None if one.name == "l32r" and i == 1 else
                                               op - entry if i < len(kinds) and kinds[i] == "t" else op
                                               for i, op in enumerate(one.ops)))
    return out


def _uses(code, entry, register):
    """Every instruction that touches address register `register`, in address order: (offset, flags) with r = reads,
    w = writes, c = a call (call8/callx8 rotate by 8, so a8..a15 are the callee's a0..a7: clobbered, a10.. its
    arguments); an undecoded instruction is "?"."""
    out = []
    for one in code:
        if one.name is None:
            out.append((one.pc - entry, "?"))
            continue
        reads, writes = insn.roles(one.name, one.ops)
        flags = ("r" if register in reads else "") + ("w" if register in writes else "") + \
                ("c" if one.name in insn.CALLS and 8 <= register <= 15 else "")
        if flags:
            out.append((one.pc - entry, flags))
    return tuple(out)


def _void_basis(fields):
    evidence = fields.get("ret_evidence") or {}
    return (fields.get("ret") == "void" and evidence.get("basis") == "callers-discard" and evidence.get("callers_reading_a10") == 0
            and evidence.get("address_taken") is False and bool(evidence.get("calls")))


def _check(code, entry, indirect, fields, *, skeleton, pinned=(), uses=None, sar=None, frame=None, escapes=None,
           frame_access=None, calls=None, void=False):
    """The facts an argument states, re-derived; the list of those that fail (empty: all hold).
      skeleton      ((offset, name, ops), ...): exactly the body's branches, jumps, loops and returns (and nothing undecoded)
      pinned        ((offset, name, ops), ...): instructions the argument quotes
      uses          {register: ((offset, flags), ...)}: exactly every use of the register (_uses)
      sar           ((writer offsets), (reader offsets)): exactly the instructions that write and read SAR
      frame         N of `entry a1, N`, a1 never written again, every instruction decoded
      escapes       False: no frame address escapes (passed to a call, stored, returned)
      frame_access  (stores, loads): exactly the body's frame stores and loads, {offset: (frame offsets, width)}
      calls         (offsets): exactly the call instructions
      void          the void basis: every pinned caller discards a10 and the address is never taken"""
    failed = []
    listing = _listing(code, entry)
    got = tuple((offset, *listing[offset]) for offset in sorted(listing) if listing[offset][0] in _CONTROL or listing[offset][0] is None)
    if got != tuple(skeleton) or any(one.name == "jx" for one in code):
        failed.append("the control flow: exactly " + ", ".join(f"{name} at +{offset:#x}" for offset, name, _ in skeleton)
                      + " (targets as stated), nothing undecoded")
    for offset, name, ops in pinned:
        if listing.get(offset) != (name, tuple(ops)):
            failed.append(f"the instruction at +{offset:#x}: {name} {tuple(ops)}")
    for register, want in (uses or {}).items():
        if _uses(code, entry, register) != tuple(want):
            failed.append(f"the uses of a{register}: exactly at " + ", ".join(f"+{offset:#x} ({flags})" for offset, flags in want))
    if sar is not None:
        writers = tuple(offset for offset in sorted(listing) if listing[offset][0] in _SAR_WRITES)
        readers = tuple(offset for offset in sorted(listing) if listing[offset][0] in _SAR_READS)
        if (writers, readers) != (tuple(sar[0]), tuple(sar[1])):
            failed.append("SAR: written only at " + ", ".join(f"+{o:#x}" for o in sar[0]) + "; read only at " + ", ".join(f"+{o:#x}" for o in sar[1]))
    # every argument here reads a call as call8/callx8 (a8..a15 are the callee's a0..a7); any other width fails (review 03)
    if any(one.name in insn.CALLS and one.name not in ("call8", "callx8") for one in code):
        failed.append("every call is call8 or callx8 (the window rotation the argument assumes)")
    if calls is not None and tuple(offset for offset in sorted(listing) if listing[offset][0] in insn.CALLS) != tuple(calls):
        failed.append("the calls: exactly at " + (", ".join(f"+{o:#x}" for o in calls) or "none"))
    if frame is not None or escapes is not None or frame_access is not None:
        facts = equiv.frame(code, entry, indirect)
        if frame is not None and (facts["size"] != frame or not facts["fixed"] or facts["unknown"]):
            failed.append(f"the frame: `entry a1, {frame}`, a1 never written again, every instruction decoded")
        if escapes is False and facts["escapes"]:
            failed.append("the frame does not escape: no frame address is passed to a call, stored or returned")
        if frame_access is not None:
            have = tuple({pc - entry: (set(offsets) if isinstance(offsets, frozenset) else offsets, width)
                          for pc, (offsets, width) in facts[kind].items()} for kind in ("stores", "loads"))
            want = tuple({offset: (set(offsets), width) for offset, (offsets, width) in table.items()} for table in frame_access)
            if have != want:
                failed.append("the frame accesses: stores " + ", ".join(f"a1+{sorted(o)} at +{p:#x}" for p, (o, _) in sorted(frame_access[0].items()))
                              + "; loads " + ", ".join(f"a1+{sorted(o)} at +{p:#x}" for p, (o, _) in sorted(frame_access[1].items())) + ", no others")
    if void and not _void_basis(fields):
        failed.append("the void basis: every pinned caller discards a10 and the address is never taken")
    return failed


def _holds(**facts):
    return lambda code, entry, indirect, fields: _check(code, entry, indirect, fields, **facts)


_BODY = "libphy.a 038ac2bc..., "


# ---- bt_txpwr_freq +0x23: or -> xor ----------------------------------------------------------------------------------
BT_TXPWR_FREQ = (
    "One-off argument (no rule; equivalent, class (a): the mutant computes the same value). Facts (bt_txpwr_freq, "
    + _BODY + "phy_tx_cal.o; offsets from `entry`): the only control instructions are `bne a4, a3, +0x8` at +0x71 and "
    "`retw.n` at +0x74. a4 is written only by `movi.n a4, 0` at +0x6 (before the loop head +0x8) and `addi.n a4, a4, 1` at "
    "+0x6d; the callx8 at +0x12 rotates the window by 8, so a4 (one of the body's a0..a7) survives it. `movi.n a3, 85` at "
    "+0x6f directly precedes the bne, so the loop runs again only while a4 != 85 after the increment: at +0x1d a4 is in "
    "0..84. Straight-line code +0x18..+0x23 (no branch lands inside): `l32i.n a8, a5, 0`; `movi a9, -256`; "
    "`addx2 a11, a4, a4` (a11 = 3*a4 in 0..252: bits 8..31 are 0); `and a8, a8, a9` (bits 0..7 of a8 are 0); "
    "`or a8, a11, a8`. a11 and a8 share no set bit, so a11 xor a8 = a11 or a8 for every MMIO value in every iteration: "
    "the mutant's a8 is retail's, and the MMIO store at +0x29 and everything after it are unchanged.")
_BT_TXPWR_FREQ = _holds(
    skeleton=((0x71, "bne", (4, 3, 0x8)), (0x74, "retw.n", ())),
    pinned=((0x6, "movi.n", (4, 0)), (0x18, "l32i.n", (8, 5, 0)), (0x1A, "movi", (9, -256)), (0x1D, "addx2", (11, 4, 4)),
            (0x20, "and", (8, 8, 9)), (0x23, "or", (8, 11, 8)), (0x6D, "addi.n", (4, 4, 1)), (0x6F, "movi.n", (3, 85))),
    uses={4: ((0x6, "w"), (0x8, "r"), (0x1D, "r"), (0x6D, "rw"), (0x71, "r"))}, calls=(0x12,))

# ---- phy_set_mac_data +0xf: srl -> sra -------------------------------------------------------------------------------
PHY_SET_MAC_DATA = (
    "One-off argument (no rule; equivalent, class (a)). Facts (phy_set_mac_data, " + _BODY + "phy_init.o; offsets from "
    "`entry`): no call; the only control instructions are `loop a8, +0x19` at +0x9 and `retw.n` at +0x19, with "
    "`movi a8, 4` at +0x6, so the loop body +0xc..+0x17 runs exactly 4 times. a9 is written only by `movi a9, 0` at +0x3 "
    "and `addi.n a9, a9, 8` at +0x15, so `ssr a9` at +0xc (the only SAR write) sets SAR = 0, 8, 16, 24 in turn; the "
    "mutated shift at +0xf is the only SAR read. a3 is never written. srl and sra of a3 by s <= 24 give the same bits "
    "0..31-s (bits s..31 of a3) and differ only in bits 32-s..31, all >= 8. a10 is written only at +0xf and read only "
    "by `s8i a10, a2, 0` at +0x12, which stores bits 0..7: the same byte to the same address. a10 is not observed at the "
    "return (a3..a15 are not compared). So every observation is retail's, for every input.")
_PHY_SET_MAC_DATA = _holds(
    skeleton=((0x9, "loop", (8, 0x19)), (0x19, "retw.n", ())),
    pinned=((0x3, "movi", (9, 0)), (0x6, "movi", (8, 4)), (0xC, "ssr", (9,)), (0xF, "srl", (10, 3)), (0x12, "s8i", (10, 2, 0)),
            (0x15, "addi.n", (9, 9, 8))),
    uses={3: ((0xF, "r"),), 9: ((0x3, "w"), (0xC, "r"), (0x15, "rw")), 10: ((0xF, "w"), (0x12, "r"))},
    sar=((0xC,), (0xF,)), calls=())

# ---- get_rfrx_sat +0x26: extui a2, a2, 0, 8 -> 0, 7 and 0, 9 -----------------------------------------------------------
GET_RFRX_SAT = (
    "One-off argument (no rule; equivalent, class (a), for both mutants extui 0,7 and 0,9 of `extui a2, a2, 0, 8`: the "
    "mask leaves a2 unchanged). Facts (get_rfrx_sat, " + _BODY + "phy_rx_cal.o; offsets from `entry`): no call; the only "
    "control instructions are `loop a9, +0x29` at +0x11, with `movi a9, 100` at +0xe (body +0x14..+0x26, exactly 100 "
    "iterations), and `retw.n` at +0x29. a2 is written only by `movi.n a2, 0` at +0x3, `add.n a2, a2, a3` at +0x24 and "
    "the extui at +0x26; a10 only by `or a10, a2, a2` at +0xb (a10 = 0); a11 only by `movi a11, 1` at +0x8; a3 only by "
    "`mov.n a3, a10` at +0x19 and `moveqz a3, a11, a8` at +0x21. So a3 is 0 or 1 at +0x24, and by induction after the "
    "k-th iteration a2 <= k <= 100 < 128 (a2 + a3 <= k already fits every mask, so retail's extui is the identity too). "
    "extui 0,7, 0,8 and 0,9 of a value below 128 return it unchanged: a2 is the same in every iteration and at the "
    "return, its only use after the loop.")
_GET_RFRX_SAT = _holds(
    skeleton=((0x11, "loop", (9, 0x29)), (0x29, "retw.n", ())),
    pinned=((0x3, "movi.n", (2, 0)), (0x8, "movi", (11, 1)), (0xB, "or", (10, 2, 2)), (0xE, "movi", (9, 100)),
            (0x19, "mov.n", (3, 10)), (0x21, "moveqz", (3, 11, 8)), (0x24, "add.n", (2, 2, 3)), (0x26, "extui", (2, 2, 0, 8))),
    uses={2: ((0x3, "w"), (0xB, "r"), (0x24, "rw"), (0x26, "rw")), 3: ((0x19, "w"), (0x21, "rw"), (0x24, "r")),
          9: ((0xE, "w"), (0x11, "r")), 10: ((0xB, "w"), (0x19, "r")), 11: ((0x8, "w"), (0x21, "r"))},
    calls=())

# ---- get_tone_sar_dout +0x27: extui a2, a2, 0, 8 -> 0, 9 -------------------------------------------------------------
GET_TONE_SAR_DOUT = (
    "One-off argument (no rule; equivalent, class (a): the mask leaves a2 unchanged). Facts (get_tone_sar_dout, " + _BODY
    + "phy_pwdet.o; offsets from `entry`): control: `j +0x2c` at +0xd, `bne a2, a4, +0x10` at +0x2c, `retw.n` at +0x35. "
    "a4 is written only by `extui a4, a2, 0, 8` at +0x5, so a4 is in 0..255 for any argument. a2 is written by "
    "`mov.n a2, a3` at +0xb (a3 = 0 from `movi.n a3, 0` at +0x3, unwritten in between), `addi a2, a2, 1` at +0x1e, the "
    "extui at +0x27, and after the loop by quou/extui at +0x2f/+0x32. The callx8 at +0x13 and +0x21 rotate by 8 and "
    "preserve a2 and a4. Invariant at +0x2c: a2 = k <= a4 (k = 0 on the first arrival). The body +0x10..+0x2a runs only "
    "if k != a4, so k < a4 and at +0x27 a2 = k + 1 <= a4 <= 255: extui 0,9, like 0,8, leaves it unchanged and the "
    "invariant holds again. So the bne, the quou at +0x2f and the result see the same a2 in both runs (a4 = 0: no "
    "iteration, the mutant never runs).")
_GET_TONE_SAR_DOUT = _holds(
    skeleton=((0xD, "j", (0x2C,)), (0x2C, "bne", (2, 4, 0x10)), (0x35, "retw.n", ())),
    pinned=((0x3, "movi.n", (3, 0)), (0x5, "extui", (4, 2, 0, 8)), (0xB, "mov.n", (2, 3)), (0x1E, "addi", (2, 2, 1)),
            (0x27, "extui", (2, 2, 0, 8)), (0x2F, "quou", (2, 3, 2))),
    uses={2: ((0x5, "r"), (0xB, "w"), (0x1E, "rw"), (0x27, "rw"), (0x2C, "r"), (0x2F, "rw"), (0x32, "rw")),
          3: ((0x3, "w"), (0xB, "r"), (0x2A, "rw"), (0x2F, "r")), 4: ((0x5, "w"), (0x2C, "r"))},
    calls=(0x13, 0x21))

# ---- phy_rfcal_data_sub +0x1e: srl -> sra ----------------------------------------------------------------------------
PHY_RFCAL_DATA_SUB = (
    "One-off argument (no rule; equivalent, class (a)). Facts (phy_rfcal_data_sub, " + _BODY + "phy_init.o; offsets from "
    "`entry`): control: `beqz.n a3, +0x2c` at +0xe, `loop a8, +0x28` at +0x16 (a8 = 4 from `movi.n a8, 4` at +0x14; body "
    "+0x19..+0x26, 4 iterations), `j +0x38` at +0x28, `bne a4, a6, +0xe` at +0x3f, `retw.n` at +0x42. a3 is written only "
    "by `extui a3, a3, 0, 8` at +0x9, so every pass of the outer loop takes the same side of the beqz.n: a run that "
    "reaches the mutated `srl a11, a11` at +0x1e (a3 != 0) never reaches the only call, at +0x33. a10 is written on the "
    "loop path only by `movi.n a10, 0` at +0x12 and `addi.n a10, a10, 8` at +0x24, so `ssr a10` at +0x1b (the only SAR "
    "write; +0x1e is the only SAR read) sets SAR = 0, 8, 16, 24. srl and sra by s <= 24 agree in bits 0..31-s, which "
    "include bits 0..7. a11 is written by `l32i.n a11, a4, 0` at +0x19 and the shift, and read only by "
    "`s8i a11, a9, 0` at +0x21 (bits 0..7: the same byte) and, as an argument register, at the call +0x33 that such a "
    "run does not reach; the next iteration reloads it at +0x19, and it is not observed at the return.")
_PHY_RFCAL_DATA_SUB = _holds(
    skeleton=((0xE, "beqz.n", (3, 0x2C)), (0x16, "loop", (8, 0x28)), (0x28, "j", (0x38,)), (0x3F, "bne", (4, 6, 0xE)),
              (0x42, "retw.n", ())),
    pinned=((0x9, "extui", (3, 3, 0, 8)), (0x12, "movi.n", (10, 0)), (0x14, "movi.n", (8, 4)), (0x19, "l32i.n", (11, 4, 0)),
            (0x1B, "ssr", (10,)), (0x1E, "srl", (11, 11)), (0x21, "s8i", (11, 9, 0)), (0x24, "addi.n", (10, 10, 8))),
    uses={3: ((0x9, "rw"), (0xE, "r")),
          10: ((0x12, "w"), (0x1B, "r"), (0x24, "rw"), (0x2E, "w"), (0x33, "c"), (0x36, "r")),
          11: ((0x19, "w"), (0x1E, "rw"), (0x21, "r"), (0x33, "c"))},
    sar=((0x1B,), (0x1E,)), calls=(0x33,))

# ---- txtone_linear_pwr +0x25: s16i -> s8i ----------------------------------------------------------------------------
TXTONE_LINEAR_PWR = (
    "One-off argument (no rule; equivalent, class (a): after the mutated store every register and byte is retail's). "
    "Facts (txtone_linear_pwr, " + _BODY + "phy_pwdet.o; offsets from `entry`): frame `entry a1, 48`, a1 never written "
    "again. Control: `bnez a8, +0x28` at +0x1f, `bnez a3, +0x8` at +0x3e, `retw.n` at +0x41; no branch lands on +0x22 or "
    "+0x25. So `s16i a8, a1, 0` at +0x25 runs only after `l16si a8, a1, 0` at +0x1c loaded 0 and the bnez fell through, "
    "with no store in between (+0x22 is `movi a8, 1`): bytes a1+0 and a1+1 are both 0. Retail stores 0x0001 there (bytes "
    "01 00); the mutant `s8i a8, a1, 0` stores 01 at a1+0, and a1+1 keeps its 00. From then on every register and every "
    "byte of memory is the same in both runs. The store itself is not observed: it is to the stack (the harness records "
    "MMIO accesses, and access widths only for arena RAM), and a1 is the caller's stack pointer (0x3FCFFF00 or "
    "0x3FCFFE00) less 48, 16-byte aligned, so neither store is an unaligned access.")
_TXTONE_LINEAR_PWR = _holds(
    skeleton=((0x1F, "bnez", (8, 0x28)), (0x3E, "bnez", (3, 0x8)), (0x41, "retw.n", ())),
    pinned=((0x1C, "l16si", (8, 1, 0)), (0x22, "movi", (8, 1)), (0x25, "s16i", (8, 1, 0))), frame=48)

# ---- rxiq_set_reg +0x14: extui a2, a2, 1, 8 -> 1, 9 ------------------------------------------------------------------
RXIQ_SET_REG = (
    "One-off argument (no rule; equivalent, class (a)). Facts (rxiq_set_reg, " + _BODY + "phy_reg.o; offsets from "
    "`entry`): no call; control: `beqz a3, +0x7c` at +0xc, `blt a8, a9, +0x32` at +0x1d, `bge a9, a10, +0x2c` at +0x26, "
    "`bnez.n a3, +0x34` at +0x2c, `j +0x5d` at +0x2e, `retw.n` at +0x59 and +0x79, `blt a8, a9, +0x5b` at +0x7e, "
    "`j +0x20` at +0x81. No branch lands in +0xf..+0x1d, so the mutated `extui a2, a2, 1, 8` at +0x14 runs only on the "
    "fall-through of the beqz, with a3 != 0; a3 is written only by `extui a3, a3, 0, 8` at +0x6 before +0x34, so on that "
    "path the bnez.n at +0x2c always goes to +0x34 and the j at +0x2e (to +0x5d) is not taken. Values: a9 = sext(a2, 7) in "
    "-128..127 (+0x9); a2 = (a9 >> 31 & 1) + a9 (+0xf, +0x12). extui 1,9 differs from 1,8 only in bit 8 of the result. "
    "Uses of a2 after +0x14 on that path: `sext a9, a2, 7` at +0x17 and +0x20 (bits 0..7 only); `mov.n a2, a8` at +0x32 "
    "(blt taken) and `extui a2, a10, 0, 8` at +0x29 (bge not taken) overwrite it; otherwise it reaches `extui a2, a2, 0, 8` "
    "at +0x37, which clears bit 8 before any other use (the MMIO store value, the result). So from +0x37, or the "
    "overwrite, both runs are identical.")
_RXIQ_SET_REG = _holds(
    skeleton=((0xC, "beqz", (3, 0x7C)), (0x1D, "blt", (8, 9, 0x32)), (0x26, "bge", (9, 10, 0x2C)), (0x2C, "bnez.n", (3, 0x34)),
              (0x2E, "j", (0x5D,)), (0x59, "retw.n", ()), (0x79, "retw.n", ()), (0x7E, "blt", (8, 9, 0x5B)), (0x81, "j", (0x20,))),
    pinned=((0x6, "extui", (3, 3, 0, 8)), (0x9, "sext", (9, 2, 7)), (0xF, "extui", (2, 9, 31, 1)), (0x12, "add.n", (2, 2, 9)),
            (0x14, "extui", (2, 2, 1, 8)), (0x17, "sext", (9, 2, 7)), (0x20, "sext", (9, 2, 7)), (0x29, "extui", (2, 10, 0, 8)),
            (0x32, "mov.n", (2, 8)), (0x37, "extui", (2, 2, 0, 8))),
    uses={2: ((0x3, "rw"), (0x9, "r"), (0xF, "w"), (0x12, "rw"), (0x14, "rw"), (0x17, "r"), (0x20, "r"), (0x29, "w"),
              (0x32, "w"), (0x37, "rw"), (0x42, "r"), (0x4E, "rw"), (0x56, "rw"), (0x5B, "w"), (0x68, "r")),
          3: ((0x6, "rw"), (0xC, "r"), (0x2C, "r"), (0x34, "w"), (0x3D, "r"), (0x54, "r"), (0x5D, "w"), (0x66, "r"), (0x77, "r"))},
    calls=())

# ---- ram_get_rate_fcc_index +0x16, +0x19, +0x29 ----------------------------------------------------------------------
_RATE_FACTS = (
    "Facts (ram_get_rate_fcc_index, " + _BODY + "phy_tx_gain.o; offsets from `entry`): no call; control: "
    "`bltu a4, a8, +0x29` at +0x1b, `j +0x37` at +0x26, `bgeui a2, 3, +0x34` at +0x29, `j +0x37` at +0x2f, `retw.n` at "
    "+0x52; +0x29 is entered only by the taken bltu (the instruction before it is the j at +0x26). `extui a2, a2, 0, 8` "
    "at +0x3 puts a2 in 0..255; a2 is next written at +0x1e or +0x37. a8 = (a2 - 3) & 0xff from `addi a8, a2, -3` at "
    "+0xd and `extui a8, a8, 0, 8` at +0x16; a4 = 8 from `movi.n a4, 8` at +0x19. ")
RATE_FCC_16 = (
    "One-off argument (no rule; equivalent, class (a)). " + _RATE_FACTS + "Mutant extui 0,9 at +0x16: for a2 >= 3 both "
    "masks give a2 - 3 (<= 252). For a2 in 0..2 retail gives 253..255 and the mutant 509..511; both exceed 8, so the bltu "
    "goes to +0x29 in both runs. The only uses of a8 after +0x16 are the bltu and `minu a2, a8, a2` at +0x43, and every "
    "path from the bltu writes a8 first (`l8ui` at +0x23, +0x2c or +0x34); +0x29 reads only a2. Same branch, same loads, "
    "same a8 at +0x43.")
RATE_FCC_19 = (
    "One-off argument (no rule; equivalent, class (a)). " + _RATE_FACTS + "Mutant `movi.n a4, 7` at +0x19: a4's only use "
    "after +0x19 is the bltu (its other uses, +0x6..+0x13, come before), and it is not observed at the return. "
    "8 <u a8 and 7 <u a8 differ only for a8 = 8, i.e. a2 = 11. Retail then falls through: `add.n a2, a5, a2`, "
    "`addi a2, a2, -3`, `l8ui a8, a2, 0` loads the byte at a5 + 8, then j +0x37. The mutant goes to +0x29: `bgeui a2, 3` "
    "with a2 = 11 is taken to `l8ui a8, a5, 8` at +0x34, the same byte at a5 + 8 (same address, width and value; no other "
    "access in between), then +0x37. There `movi a2, 100` overwrites a2; a8 is equal; a4 is dead. The stores at +0x46.. "
    "and everything else are the same.")
RATE_FCC_29 = (
    "One-off argument (no rule; equivalent, class (a)). " + _RATE_FACTS + "Mutant `bgeui a2, 4` at +0x29: +0x29 is "
    "reached only when (a2 - 3) & 0xff > 8, i.e. a2 in 0..2 or 12..255. a2 >= 3 and a2 >= 4 differ only for a2 = 3, which "
    "never reaches +0x29 ((3 - 3) & 0xff = 0 <= 8), and a2 is not written between +0x3 and +0x29 on that path. So the "
    "mutated branch goes the same way as retail's in every run that reaches it.")
_RATE_FCC = _holds(
    skeleton=((0x1B, "bltu", (4, 8, 0x29)), (0x26, "j", (0x37,)), (0x29, "bgeui", (2, 3, 0x34)), (0x2F, "j", (0x37,)),
              (0x52, "retw.n", ())),
    pinned=((0x3, "extui", (2, 2, 0, 8)), (0xD, "addi", (8, 2, -3)), (0x16, "extui", (8, 8, 0, 8)), (0x19, "movi.n", (4, 8)),
            (0x1E, "add.n", (2, 5, 2)), (0x20, "addi", (2, 2, -3)), (0x23, "l8ui", (8, 2, 0)), (0x2C, "l8ui", (8, 5, 0)),
            (0x34, "l8ui", (8, 5, 8)), (0x37, "movi", (2, 100)), (0x43, "minu", (2, 8, 2))),
    uses={2: ((0x3, "rw"), (0x6, "r"), (0xD, "r"), (0x1E, "rw"), (0x20, "rw"), (0x23, "r"), (0x29, "r"), (0x37, "w"),
              (0x3A, "r"), (0x3D, "r"), (0x40, "r"), (0x43, "rw"), (0x4F, "r")),
          4: ((0x6, "rw"), (0x8, "r"), (0x10, "r"), (0x13, "r"), (0x19, "w"), (0x1B, "r")),
          5: ((0x1E, "r"), (0x2C, "r"), (0x34, "r")),
          8: ((0x8, "w"), (0xA, "r"), (0xD, "w"), (0x16, "rw"), (0x1B, "r"), (0x23, "w"), (0x2C, "w"), (0x34, "w"), (0x43, "r"))},
    calls=())

# ---- phy_rx_band_set +0x56: extui a10, a10, 0, 16 -> 0, 15 -----------------------------------------------------------
PHY_RX_BAND_SET = (
    "One-off argument (no rule; equivalent, class (a): the mask leaves a10 unchanged). Facts (phy_rx_band_set, " + _BODY
    + "phy_api.o; offsets from `entry`): control: `bnez.n a2, +0x38` at +0xf, `retw.n` at +0x36 and +0x81, nothing else; "
    "so +0x38..+0x59 is straight-line code entered only by the bnez.n. a3 = argument 1 & 0xff from `extui a3, a3, 0, 8` "
    "at +0x6, not written again on that path before +0x47 (its other writes, +0x11..+0x29, are on the other side). "
    "Straight line from +0x38: `l8ui a8, a5, 103` (a byte p, 0..255), `movi.n a9, 19`, `addi.n a10, a8, 8` (p + 8), "
    "`addx8 a8, a10, a10` (9(p + 8)), `addx2 a8, a8, a10` (19(p + 8), in 152..4997), `l32i.n a2, a4, 0`, "
    "`minu a10, a3, a9` (d in 0..19), `quos a10, a8, a10`, `l32i.n a2, a2, 40`, `addi a10, a10, -8`, `movi.n a12, 2`, "
    "`movi.n a11, 60`, then the extui at +0x56. d = 0 raises the divide-by-zero exception before +0x56 in both runs. For "
    "d in 1..19 the quotient q = floor(19(p + 8)/d) is >= p + 8 >= 8 and <= 4997, so a10 = q - 8 is in 0..4989 < 2^15: "
    "bits 15..31 are 0 and extui 0,15 equals extui 0,16. The same a10 goes to the call at +0x59 and on.")
_PHY_RX_BAND_SET = _holds(
    skeleton=((0xF, "bnez.n", (2, 0x38)), (0x36, "retw.n", ()), (0x81, "retw.n", ())),
    pinned=((0x6, "extui", (3, 3, 0, 8)), (0x38, "l8ui", (8, 5, 103)), (0x3B, "movi.n", (9, 19)), (0x3D, "addi.n", (10, 8, 8)),
            (0x3F, "addx8", (8, 10, 10)), (0x42, "addx2", (8, 8, 10)), (0x45, "l32i.n", (2, 4, 0)), (0x47, "minu", (10, 3, 9)),
            (0x4A, "quos", (10, 8, 10)), (0x4D, "l32i.n", (2, 2, 40)), (0x4F, "addi", (10, 10, -8)), (0x52, "movi.n", (12, 2)),
            (0x54, "movi.n", (11, 60)), (0x56, "extui", (10, 10, 0, 16)), (0x59, "callx8", (2,))),
    uses={3: ((0x6, "rw"), (0x11, "w"), (0x16, "rw"), (0x21, "r"), (0x24, "w"), (0x29, "rw"), (0x33, "r"), (0x47, "r"))})

# ---- phy_i2c_init2 +0x10f: extui a4, a4, 0, 16 -> 0, 15 --------------------------------------------------------------
PHY_I2C_INIT2 = (
    "One-off argument (no rule; equivalent, class (a)). Facts (phy_i2c_init2, " + _BODY + "phy_i2c.o; offsets from "
    "`entry`): no branch and no loop (the only control instruction is `retw.n` at +0x272), so every instruction runs "
    "once, in order. The uses of a4 up to its overwrite are: `l8ui a4, a3, 109` at +0xf4 (a byte b, 0..255), "
    "`addi a4, a4, -10` at +0x104 (b - 10), the extui at +0x10f, `maxu a4, a4, a5` at +0x115, `extui a13, a4, 0, 8` at "
    "+0x1bc, and `l32i.n a4, a2, 0` at +0x1cc writes it again. a5 = 5 from `movi.n a5, 5` at +0xfc, next written at "
    "+0x118. Every call is a callx8, which rotates the window by 8: the body's a0..a7 (a4, a5) survive it, and a4 is no "
    "argument register (a10..a15) of any call. For b >= 10, b - 10 is in 0..245 and both masks keep it. For b < 10, "
    "retail has 0xFFF6 + b and the mutant 0x7FF6 + b; both exceed 5, so the maxu keeps each, and they still differ only "
    "in bit 15. The only later reader takes bits 0..7 (0xF6 + b in both) into a13, the fourth argument of the slot call at "
    "+0x1c9. So every call argument, store and the rest of the run are retail's.")
_PHY_I2C_INIT2 = _holds(
    skeleton=((0x272, "retw.n", ()),),
    pinned=((0xF4, "l8ui", (4, 3, 109)), (0xFC, "movi.n", (5, 5)), (0x104, "addi", (4, 4, -10)), (0x10F, "extui", (4, 4, 0, 16)),
            (0x115, "maxu", (4, 4, 5)), (0x1BC, "extui", (13, 4, 0, 8)), (0x1CC, "l32i.n", (4, 2, 0))),
    uses={4: ((0xF4, "w"), (0x104, "rw"), (0x10F, "rw"), (0x115, "rw"), (0x1BC, "r"), (0x1CC, "w"), (0x1D1, "rw"),
              (0x1DB, "r"), (0x1DE, "w"), (0x1E3, "rw"), (0x1ED, "r"), (0x1F0, "w"), (0x1F5, "rw"), (0x1FF, "r"), (0x202, "w"),
              (0x207, "rw"), (0x211, "r")),
          5: ((0xFC, "w"), (0x107, "r"), (0x115, "r"), (0x118, "w"), (0x11D, "rw"), (0x127, "r"), (0x12A, "w"), (0x12F, "rw"),
              (0x139, "r"), (0x13C, "w"), (0x141, "rw"), (0x14B, "r"), (0x14E, "w"), (0x153, "rw"), (0x15D, "r"), (0x160, "w"),
              (0x165, "rw"), (0x16F, "r"), (0x172, "w"), (0x177, "rw"), (0x181, "r"), (0x184, "w"), (0x189, "rw"), (0x193, "r"),
              (0x196, "w"), (0x19B, "rw"), (0x1A5, "r"), (0x1A8, "w"), (0x1AD, "rw"), (0x1B7, "r"), (0x1BA, "w"), (0x1BF, "rw"),
              (0x1C9, "r"))})

# ---- rfpll_cap_init_cal +0x88: extui a3, a3, 0, 8 -> 0, 7 and 0, 9 ---------------------------------------------------
RFPLL_CAP_INIT_CAL = (
    "One-off argument (no rule; equivalent, class (a), for both mutants extui 0,7 and 0,9 of `extui a3, a3, 0, 8`: a3 "
    "never exceeds 20, so the mask leaves it unchanged). Facts (rfpll_cap_init_cal, " + _BODY + "phy_rfpll.o; offsets "
    "from `entry`): frame `entry a1, 48`, a1 never written again, and no frame address escapes (none is passed to a call, "
    "stored or returned). Control: `j +0xa0` at +0x3c, `bnez.n a7, +0x4a` at +0x42, `bnez.n a10, +0x8e` at +0x7f, "
    "`j +0x90` at +0x8b, `bnez.n a3, +0x98` at +0x8e, `bne a14, a2, +0x40` at +0x95, `beqi a7, 2, +0xa5` at +0x9d, "
    "`j +0x40` at +0xa2, `beqz.n a3, +0xac` at +0xa7, `retw.n` at +0xc4. Calls are callx8 (rotation by 8): a2..a7 survive "
    "them, a8..a15 do not. a4 = read_pll_cap's result (`mov.n a4, a10` at +0x15), unwritten until +0xb3; "
    "a13 = (a4 + 1) & 0xffff and a14 = (a4 + 11) & 0xffff (+0x2c..+0x37), so a14 = a13 + 10 mod 2^16. a13 and a14 are "
    "stored to a1+4 and a1+8 at +0x53/+0x55 and reloaded at +0x7b/+0x7d, the only accesses to those words (the frame does "
    "not escape, so nothing else writes them), with no call between a reload and the next use or store: they keep these "
    "values. Outer loop: a7 = 0 (`mov.n a7, a3` at +0x30 after `movi.n a3, 0` at +0x27), changed only at +0x98/+0x9a "
    "(+1, extui 0,8), leaving at a7 = 2: two passes. Each pass sets a2 = a13 (+0xa0), and a2 changes in the pass only by "
    "`addi.n a2, a2, 1; extui a2, a2, 0, 16` at +0x90/+0x92 before the bne against a14 at +0x95: after k increments "
    "a2 = a13 + k mod 2^16, equal to a14 first at k = 10, so a pass runs at most 10 iterations (fewer if it leaves through "
    "+0x8e to +0x98). a3 = 0 at +0x27 and changes in the loop only by `addi.n a3, a3, 1` at +0x83 then the extui at +0x88, "
    "at most once per iteration. So at +0x88 a3 <= 20 < 128 and extui 0,7 and 0,9 return it unchanged, as 0,8 does: its "
    "readers (bnez.n at +0x8e, beqz.n at +0xa7, quos at +0xa9) see the same a3.")
_RFPLL_CAP_INIT_CAL = _holds(
    skeleton=((0x3C, "j", (0xA0,)), (0x42, "bnez.n", (7, 0x4A)), (0x7F, "bnez.n", (10, 0x8E)), (0x8B, "j", (0x90,)),
              (0x8E, "bnez.n", (3, 0x98)), (0x95, "bne", (14, 2, 0x40)), (0x9D, "beqi", (7, 2, 0xA5)), (0xA2, "j", (0x40,)),
              (0xA7, "beqz.n", (3, 0xAC)), (0xC4, "retw.n", ())),
    pinned=((0x15, "mov.n", (4, 10)), (0x27, "movi.n", (3, 0)), (0x2C, "addi.n", (13, 4, 1)), (0x2E, "addi.n", (14, 4, 11)),
            (0x30, "mov.n", (7, 3)), (0x34, "extui", (13, 13, 0, 16)), (0x37, "extui", (14, 14, 0, 16)),
            (0x53, "s32i.n", (13, 1, 4)), (0x55, "s32i.n", (14, 1, 8)), (0x7B, "l32i.n", (13, 1, 4)), (0x7D, "l32i.n", (14, 1, 8)),
            (0x83, "addi.n", (3, 3, 1)), (0x88, "extui", (3, 3, 0, 8)), (0x90, "addi.n", (2, 2, 1)), (0x92, "extui", (2, 2, 0, 16)),
            (0x98, "addi.n", (7, 7, 1)), (0x9A, "extui", (7, 7, 0, 8)), (0xA0, "mov.n", (2, 13))),
    uses={2: ((0xE, "w"), (0x12, "rw"), (0x21, "r"), (0x40, "r"), (0x44, "r"), (0x90, "rw"), (0x92, "rw"), (0x95, "r"),
              (0xA0, "w"), (0xA5, "w"), (0xA9, "w"), (0xAE, "r"), (0xC1, "rw")),
          3: ((0x27, "w"), (0x30, "r"), (0x32, "r"), (0x83, "rw"), (0x88, "rw"), (0x8E, "r"), (0xA7, "r"), (0xA9, "r"),
              (0xAC, "w"), (0xB0, "rw"), (0xB6, "r")),
          4: ((0x15, "w"), (0x24, "r"), (0x2C, "r"), (0x2E, "r"), (0xA5, "r"), (0xB3, "rw"), (0xC1, "r")),
          7: ((0x30, "w"), (0x42, "r"), (0x98, "rw"), (0x9A, "rw"), (0x9D, "r")),
          13: ((0x6, "c"), (0x17, "w"), (0x21, "c"), (0x2C, "w"), (0x34, "rw"), (0x53, "r"), (0x5A, "c"), (0x62, "c"),
               (0x71, "c"), (0x7B, "w"), (0xA0, "r"), (0xB6, "c"), (0xBE, "c")),
          14: ((0x6, "c"), (0xC, "w"), (0x17, "r"), (0x21, "c"), (0x2E, "w"), (0x37, "rw"), (0x55, "r"), (0x5A, "c"),
               (0x62, "c"), (0x71, "c"), (0x7D, "w"), (0x95, "r"), (0xB6, "c"), (0xBE, "c"))},
    calls=(0x6, 0x21, 0x5A, 0x62, 0x71, 0xB6, 0xBE), frame=48, escapes=False,
    frame_access=({0x4F: ({12}, 4), 0x51: ({0}, 4), 0x53: ({4}, 4), 0x55: ({8}, 4)},
                  {0x77: ({12}, 4), 0x79: ({0}, 4), 0x7B: ({4}, 4), 0x7D: ({8}, 4)}))

# ---- rxiq_get_mis +0x11: extui a2, a2, 0, 8 -> 0, 7 and 0, 9 ---------------------------------------------------------
RXIQ_GET_MIS = (
    "One-off argument (no rule; equivalent, class (a), for both mutants extui 0,7 and 0,9 of `extui a2, a2, 0, 8`; "
    "conditional on the void basis). Facts (rxiq_get_mis, " + _BODY + "phy_rx_cal.o; offsets from `entry`): the uses of "
    "a2 are exactly the extui at +0x11, `addi a8, a2, -2` at +0x21, `addi a2, a2, -3` at +0xfa and `ssr a2` at +0x108; "
    "a2 is no argument register of the calls (+0xc1, +0xe1, +0x111: callx8, arguments in a10..a15). The a8 written at "
    "+0x21 is read only by `ssr a8` at +0x29, +0x2f, +0x35, +0x3b before a8 is written again at +0x44 (straight-line code: "
    "the first branch is at +0x5e). SAR is written only by those five ssr and read only by the sra at +0x2c, +0x32, "
    "+0x38, +0x3e, +0x10b. ssr loads SAR from bits 0..4 of its register. Retail has x = a2 & 0xff; the mutants have "
    "a2 & 0x7f (x, less 128 if bit 7 is set) or a2 & 0x1ff (x, plus 256 if bit 8 is set): congruent to x mod 32, so "
    "x - 2 and x - 3 give the same SAR, and every sra result, the __divdi3 arguments, the two stores through a3 and the "
    "phy_printf arguments are retail's. The only remaining difference is a2 at the return (x' or x' - 3), and "
    "rxiq_get_mis is void: every pinned caller discards a10 and its address is never taken, so the result is not "
    "compared. If that void basis is withdrawn the survivor stays held.")
_RXIQ_GET_MIS = _holds(
    skeleton=((0x5E, "bltu", (10, 6, 0x64)), (0x7B, "bltu", (12, 10, 0x81)), (0x97, "bltu", (14, 12, 0x9C)),
              (0xA3, "bnez.n", (9, 0xA9)), (0xF5, "beqz.n", (4, 0x114)), (0x114, "retw.n", ())),
    pinned=((0x11, "extui", (2, 2, 0, 8)), (0x21, "addi", (8, 2, -2)), (0x29, "ssr", (8,)), (0x2F, "ssr", (8,)),
            (0x35, "ssr", (8,)), (0x3B, "ssr", (8,)), (0x44, "sub", (8, 12, 10)), (0xFA, "addi", (2, 2, -3)), (0x108, "ssr", (2,))),
    uses={2: ((0x11, "rw"), (0x21, "r"), (0xFA, "rw"), (0x108, "r")),
          8: ((0x21, "w"), (0x29, "r"), (0x2F, "r"), (0x35, "r"), (0x3B, "r"), (0x44, "w"), (0x4E, "r"), (0x59, "r"), (0x69, "r"),
              (0x76, "r"), (0x84, "r"), (0x92, "rw"), (0x9C, "rw"), (0xA1, "rw"), (0xB9, "r"), (0xBE, "w"), (0xC1, "rc"),
              (0xC6, "w"), (0xCE, "rw"), (0xDB, "r"), (0xDE, "w"), (0xE1, "rc"), (0x10E, "w"), (0x111, "rc"))},
    sar=((0x29, 0x2F, 0x35, 0x3B, 0x108), (0x2C, 0x32, 0x38, 0x3E, 0x10B)), calls=(0xC1, 0xE1, 0x111), void=True)

# ---- ram_wifi_get_tx_gain +0x34: sext a2, a2, 15 -> 14 ---------------------------------------------------------------
RAM_WIFI_GET_TX_GAIN = (
    "One-off argument (no rule; equivalent, class (a): the mutant computes the same a2). Facts (ram_wifi_get_tx_gain, "
    + _BODY + "phy_tx_gain.o; offsets from `entry`): control: `blti a10, 1, +0xa8` at +0x99, `beqz.n a8, +0xe5` at +0xc2, "
    "`beq a3, a2, +0xf5` at +0xef, `j +0x49` at +0xf2, `retw.n` at +0xf5; no branch lands in +0x28..+0x37, so after the "
    "slot call at +0x25 the code runs straight: `sext a10, a10, 7` (+0x28: a10 in -128..127, whatever the callee "
    "returns), `extui a5, a10, 0, 16` (+0x2b: a5 in 0..127 or 0xFF80..0xFFFF), `l32i a12, a1, 72`, `neg a2, a5` (+0x31) "
    "and the sext at +0x34. The low 16 bits of -a5, read as a signed number, are -a5 for a5 in 0..127 (-127..0) and "
    "0x10000 - a5 for a5 in 0xFF80..0xFFFF (1..128): always in -127..128, which fits in 15 bits signed (-16384..16383). "
    "sext from bit 14 and sext from bit 15 of such a value give the same 32-bit result, so a2 is the same in both runs "
    "from +0x34 on, for every callee result and every input.")
_RAM_WIFI_GET_TX_GAIN = _holds(
    skeleton=((0x99, "blti", (10, 1, 0xA8)), (0xC2, "beqz.n", (8, 0xE5)), (0xEF, "beq", (3, 2, 0xF5)), (0xF2, "j", (0x49,)),
              (0xF5, "retw.n", ())),
    pinned=((0x25, "callx8", (5,)), (0x28, "sext", (10, 10, 7)), (0x2B, "extui", (5, 10, 0, 16)), (0x2E, "l32i", (12, 1, 72)),
            (0x31, "neg", (2, 5)), (0x34, "sext", (2, 2, 15))))

_TIER1 = "the tier-1 hand-classification agent (s3 hand lane), from a read-only analysis lead, re-derived from the disassembly"


def _one(at, mutant, was, now, argument, holds):
    return dict(at=at, mutant=mutant, was=was, now=now, cls="equivalent", argument=argument, holds=holds, author=_TIER1)


# function -> [dict(at=<offset of the mutated instruction>, mutant=<replacement bytes, hex>, was, now: the instruction
# texts as sweep.mutations gives them, cls, argument, holds=<the check>, author=<who wrote the argument>)]
ENTRIES = {
    "rfcal_rxiq": [dict(at=0x5E, mutant="221100", was="l8ui a2, a1, 0", now="l16ui a2, a1, 0", cls="equivalent",
                        argument=RFCAL_RXIQ, holds=_rfcal_rxiq,
                        author="the read-only analysis agent of round 9, passed on by the coordinator")],
    "bt_txpwr_freq": [_one(0x23, "808b30", "or a8, a11, a8", "xor a8, a11, a8", BT_TXPWR_FREQ, _BT_TXPWR_FREQ)],
    "get_rfrx_sat": [_one(0x26, "202064", "extui a2, a2, 0, 8", "extui a2, a2, 0, 7", GET_RFRX_SAT, _GET_RFRX_SAT),
                     _one(0x26, "202084", "extui a2, a2, 0, 8", "extui a2, a2, 0, 9", GET_RFRX_SAT, _GET_RFRX_SAT)],
    "get_tone_sar_dout": [_one(0x27, "202084", "extui a2, a2, 0, 8", "extui a2, a2, 0, 9", GET_TONE_SAR_DOUT, _GET_TONE_SAR_DOUT)],
    "phy_i2c_init2": [_one(0x10F, "4040e4", "extui a4, a4, 0, 16", "extui a4, a4, 0, 15", PHY_I2C_INIT2, _PHY_I2C_INIT2)],
    "phy_rfcal_data_sub": [_one(0x1E, "b0b0b1", "srl a11, a11", "sra a11, a11", PHY_RFCAL_DATA_SUB, _PHY_RFCAL_DATA_SUB)],
    "phy_rx_band_set": [_one(0x56, "a0a0e4", "extui a10, a10, 0, 16", "extui a10, a10, 0, 15", PHY_RX_BAND_SET, _PHY_RX_BAND_SET)],
    "phy_set_mac_data": [_one(0xF, "30a0b1", "srl a10, a3", "sra a10, a3", PHY_SET_MAC_DATA, _PHY_SET_MAC_DATA)],
    "ram_get_rate_fcc_index": [
        _one(0x16, "808084", "extui a8, a8, 0, 8", "extui a8, a8, 0, 9", RATE_FCC_16, _RATE_FCC),
        _one(0x19, "0c74", "movi.n a4, 8", "movi.n a4, 7", RATE_FCC_19, _RATE_FCC),
        _one(0x29, "f64207", "bgeui a2, 3, 0x40380034", "bgeui a2, 4, 0x40380034", RATE_FCC_29, _RATE_FCC)],
    "ram_wifi_get_tx_gain": [_one(0x34, "702223", "sext a2, a2, 15", "sext a2, a2, 14", RAM_WIFI_GET_TX_GAIN, _RAM_WIFI_GET_TX_GAIN)],
    "rfpll_cap_init_cal": [_one(0x88, "303064", "extui a3, a3, 0, 8", "extui a3, a3, 0, 7", RFPLL_CAP_INIT_CAL, _RFPLL_CAP_INIT_CAL),
                           _one(0x88, "303084", "extui a3, a3, 0, 8", "extui a3, a3, 0, 9", RFPLL_CAP_INIT_CAL, _RFPLL_CAP_INIT_CAL)],
    "rxiq_get_mis": [_one(0x11, "202064", "extui a2, a2, 0, 8", "extui a2, a2, 0, 7", RXIQ_GET_MIS, _RXIQ_GET_MIS),
                     _one(0x11, "202084", "extui a2, a2, 0, 8", "extui a2, a2, 0, 9", RXIQ_GET_MIS, _RXIQ_GET_MIS)],
    "rxiq_set_reg": [_one(0x14, "202184", "extui a2, a2, 1, 8", "extui a2, a2, 1, 9", RXIQ_SET_REG, _RXIQ_SET_REG)],
    "txtone_linear_pwr": [_one(0x25, "824100", "s16i a8, a1, 0", "s8i a8, a1, 0", TXTONE_LINEAR_PWR, _TXTONE_LINEAR_PWR)],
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
