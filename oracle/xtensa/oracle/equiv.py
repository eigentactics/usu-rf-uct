# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mechanical arguments that a surviving retail mutation is equivalent (survivor class (a)).

Two small dataflow analyses over the body, both conservative: when in doubt they say "not proven"
and the survivor stays a fixture gap or a manual review item.  A proof is offered as the argument
of a class (a) survivor; like any argument it needs a reviewer's approval (survivors.py).

  possible ones   For every register at every instruction, a mask of the bits that may be 1 in the
                  retail run (forward, joined by OR; unknown is all ones).  Constants, zero-extending
                  loads, extui, shifts by a constant, and/or/xor and moves are followed exactly;
                  anything else gives all ones.
  differing bits  From the mutated instruction on, a mask per register of the bits that may differ
                  between the retail and the mutant run.  The mutant is equivalent if no differing bit
                  ever reaches a use that matters: a branch condition, a load or store address, a
                  stored value, a call (target or a10..a15), the result register at a return, or any
                  instruction this file does not follow bit by bit.

Rules for the mutated instruction itself:
  * bltu/blt, bgeu/bge and their immediate forms with the same operands agree when bit 31 cannot be
    set in either register operand (and the immediate is not negative).
  * or/xor with the same operands differ only in bits both operands may have set.
  * a pure register computation whose destination is unchanged differs at most in the bits either
    result may have set (for movi: exactly the bits of c ^ c').
  * a pure register computation whose destination changed leaves both destinations fully different.
Nothing else is attempted (loads, stores, calls, other branch changes).

Round 11 adds rules R6 to R9 (RULES), tried only where R1 to R5 give no argument in every domain and under
every domain limit the preparers try, so no earlier classification changes.  They read a second dataflow
(`facts`: intervals that may wrap, possible and certain ones, SAR) and what sweep.prover_context hands over with
each mutant (the argument registers each callee reads, the pinned read-only bytes, the limits).  Round 11 also
added a check to the differing-bits walk shared by R3, R5 and R6: a differing a0 or a1 ends the proof (a wild
return address or stack pointer).  It only refuses; every argument R3 and R5 give is unchanged.

tests: every mutant the pilot's cases CATCH must come back "not proven" (test_oracle.py).
"""
import collections
import re

from . import engines, insn
from .layout import M32

_RULE_CITED = re.compile(r"\bRule (R\d) \(")

# The rule set a reviewer approves.  Every argument this file produces starts with its rule and lists the facts it used.
RULES = {
    "R1": ("no-differing-bit",
           "Retail and mutant are pure register computations that write the same register, and the set of bits in which their "
           "results can differ is empty: for or/xor with the same operands that set is the intersection of the operands' "
           "possible-ones masks; for two constants it is their xor; otherwise it is the union of the possible ones of both results. "
           "Sound because possible ones over-approximate every value the retail run can hold (forward dataflow from all-ones at "
           "entry, exact for constants, zero-extending loads, extui, constant shifts, and/or/xor, moves and bounded for add; "
           "joined by OR; everything else gives all ones).  On the edge of a branch that fixes its register (beqz taken, bnez not "
           "taken: 0; beqi taken, bnei not taken: the immediate; bltui taken, bgeui not taken: below the immediate) the "
           "possible ones of that register and of its unmodified mov.n copies are narrowed accordingly."),
    "R2": ("non-negative-compare",
           "bltu/blt, bgeu/bge, bltui/blti or bgeui/bgei with identical operands, where bit 31 is not a possible one of any "
           "register operand and an immediate is not negative.  On non-negative 32-bit values the signed and the unsigned order "
           "are the same, so the branch goes the same way in every run."),
    "R4": ("same-over-range",
           "Tried only where R1 to R3 give no argument.  Each register the two instructions read lies in a known interval of "
           "unsigned 32-bit values just before the mutated instruction, the intervals together hold at most 65,536 "
           "combinations, and for every combination retail and mutant write the same value to the same register, or (two "
           "branches with one target) go the same way.  The check runs the two instructions on every combination; it covers "
           "register computations and conditional branches only, never loads, stores or calls.  One pair is settled without "
           "running anything: loop and loopnez with the same count register and end differ only for a count of 0, so they are "
           "the same where the count's interval starts at 1 or more.  "
           "The intervals come from a forward dataflow over the retail body.  A register is 'any value' at entry, after a "
           "32-bit or sign-extending load, in a8..a15 after a call8/callx8 (every register after any other call), and after "
           "every instruction not named here.  Named: a constant (movi, l32r) is exact; l8ui and l16ui give [0, 255] and "
           "[0, 65535]; extui gives [0, 2^w - 1], or its source's interval where the field starts at bit 0 and holds it; mov.n "
           "copies; addi, addmi, add, sub and slli move the end points only where the result cannot wrap, else 'any value'; "
           "srli, and srai of a value below 2^31, shift both end points; and gives [0, the smaller upper end]; or and xor give "
           "[0, 2^n - 1] for the longer upper end of n bits; a conditional move gives the smallest interval that holds both "
           "candidates.  At a join the smallest interval that holds both is taken.  On the edge of a branch the compared "
           "registers are narrowed.  Equal to a constant (beqz taken, bnez not taken, beqi taken, bnei not taken): that "
           "constant.  Not equal to it: an end point that is the constant is dropped.  beq taken or bne not taken: both "
           "registers to the overlap of their intervals; the other outcome drops an end point only against a register whose "
           "interval is one value.  bltui taken or bgeui not taken: below the immediate; the other outcome: from the "
           "immediate up.  bltu taken or bgeu not taken (first < second): the first below the second's upper end, the second "
           "above the first's lower end; the other outcome: the first from the second's lower end, the second up to the "
           "first's upper end.  blti, bgei, blt and bge are treated like their unsigned forms only where every compared "
           "value is below 2^31 (and the immediate is not negative).  An edge whose outcome no value in the intervals allows "
           "is not followed.  An interval that is still growing at a join "
           "after 600 changes is replaced by 'any value', so a counter is bounded only if a branch bounds it, or the loop "
           "clause below.  Loop clause (round 10), for a register stepped in the body of a zero-overhead loop: loop, "
           "loopnez or loopgtz with count register c and body [B, E) (B the instruction after it, E its end).  The body "
           "is decoded, with no bytes that are not instructions except padding after an unconditional jump or a return; "
           "it holds no call, no loop instruction, no indirect jump, no write of LCOUNT, LBEG "
           "or LEND, and no branch or jump back to an address in the body at or before itself (each pass runs forward); "
           "no edge enters it except from the loop instruction to B (none from an indirect jump, and it does not hold "
           "the function entry); no "
           "other loop instruction ends at E; and c is not written in it.  A register r (not a1) is an induction register "
           "where exactly one instruction I of the body writes it, an addi or addi.n of r itself and a constant s.  With "
           "c in [c_lo, c_hi] and r in [r_lo, r_hi] just before the loop instruction (both from this dataflow, so for an "
           "inner loop they hold on every pass of the outer one), the body runs n times, n at most c_hi: loop only where "
           "c_lo is 1 or more (a count of 0 runs it 2^32 times: no fact); loopgtz only where c_lo is 1 or more and c_hi "
           "is below 2^31 (no fact otherwise); loopnez with any count, a count of 0 skipping the body.  On every edge out "
           "of the loop instruction or out of a body instruction, r is narrowed to the overlap with r_lo + s*k .. "
           "r_hi + s*k for k from 0 to c_hi - 1 where the edge goes to an address in [B, I] (I not yet run in this pass), "
           "and to c_hi where it goes anywhere else (after I, past E, or out of the body early: an early exit only "
           "shortens the run; k = 0 covers loopnez's skip, the join with the value before the loop).  An edge into [B, I] "
           "with c_hi = 0 is not followed.  Where r_lo + s*k could fall below 0 or r_hi + s*k pass 2^32 - 1 there is no "
           "fact.  Each time the state at the loop instruction grows, the body is visited again under the new bound.  "
           "The same clause bounds a frame address a1 + k stepped by its own addi in such a body (the stack-word "
           "count of round 9, equiv.frame_bounds), with c's interval from this dataflow.  "
           "Where an argument or a callee result has a documented domain, its interval "
           "starts as that domain and the survivor is class (b) under that limit."),
    "R5": ("dead-frame-store",
           "Retail and mutant are both a load or a store with base a1 and a constant offset, of the same length, and at least "
           "one is a store (another value register, another slot or width, or the store turned into the load of the same slot "
           "or the reverse).  The two runs then differ in the frame bytes either store writes, and in the register a load form "
           "writes.  The mutant is equivalent where all of this holds.  (1) The body starts with `entry a1, N` and a1 is the "
           "entry stack pointer throughout: no later instruction writes a1 (no movsp, no arithmetic on a1).  (2) No address "
           "of the frame leaves the function.  The registers that may hold a1 + k are followed through the whole body: a1 "
           "itself; addi and addmi move k; mov.n and conditional moves copy; any other instruction that reads such a register "
           "leaves 'a frame address with an unknown offset' in the register it writes.  None of them is stored as a value, "
           "passed in a10..a15 at a call, used as a call target, returned in a2, or read by an instruction that writes no "
           "register and is not a load, a store or a branch; and the mutated instruction neither stores a1 nor loads into it.  "
           "This is checked for the whole body, not per slot: an escaped address would reach its whole object, whose extent "
           "the code does not show.  (3) Every load that can run after the instruction, through a1 or through a followed copy "
           "of it, at any width, is a read of the bytes it covers, and none overlaps a byte either store writes.  A copy "
           "whose offset is not known reads every byte.  Later stores do not end the search (no kill analysis), and a loop "
           "makes earlier loads later ones.  (4) The written bytes lie in the function's own locals: at or above the "
           "outgoing-argument area and below the register save areas.  The frame is [a1, a1 + N).  Outgoing arguments past "
           "the sixth word are at [a1, a1 + 4*w): the callee finds them just above its own frame.  w is the largest number "
           "of such words any callee of the body can access, taken from each callee's own code (a pinned body, the ROM "
           "function, both for a function-table slot; memcpy, memmove and memset take three register arguments).  Where a "
           "callee is not resolved at the call, is variadic, or its code gives away or computes with its own stack pointer, w "
           "is not known and the rule gives no argument; a body without calls has no such area.  The save areas are the top "
           "32 bytes: [a1 + N - 16, a1 + N) is the base save area that receives a0..a3 of the caller's caller when that "
           "frame's window is spilled, and [a1 + N - 32, a1 + N - 16) is the extra save area that receives this function's "
           "own a4..a7 when its window is spilled during a call8.  Only bodies whose calls are all call8/callx8 are handled, "
           "so no larger extra area exists.  ABI: the windowed register option of the Xtensa ISA Reference Manual (window "
           "overflow and underflow to and from the stack, and the windowed procedure-call protocol with its base and extra "
           "save areas and stack arguments at the caller's sp), as executed by the pinned ESP-IDF v6.1.1, "
           "components/xtensa/xtensa_vectors.S, _WindowOverflow8: `s32e a0..a3, a9, -16..-4` (a9 is the callee's sp), then "
           "`l32e a0, a1, -12` and `s32e a4..a7, a0, -32..-20` (a0 is then the caller's sp); Zephyr's "
           "arch/xtensa/core/README_WINDOWS.rst describes the same placement.  GCC lays the frame out the same way: outgoing "
           "arguments at sp + 0, then locals, then 32 reserved bytes (measured on the pinned toolchain: "
           "test_gcc_frame_layout_puts_stack_arguments_below_the_locals).  Sound "
           "because the differing bytes are read by no instruction of the body, by no callee (no address of the frame is "
           "given out, and they are not stack arguments) and by no window underflow (they are outside both save areas, "
           "which are also the only frame bytes an overflow writes), and the frame is released at the return.  (5) A "
           "register that differs (the destination of a load form) is followed as in R3 and must die."),
    "R3": ("differing-bits-die",
           "The two results can differ in a known set of bits (as in R1, but not empty; or two different destination registers, "
           "each then differing in every bit).  Those bits are followed forward along every path (join by OR) through moves, "
           "constant shifts, extui and and/or/xor bit by bit, through sums, differences and products as 'the lowest differing "
           "bit and every bit above it' (carries only move up), and through other arithmetic as 'every bit'.  A sext at sign "
           "bit b reads only bits 0..b of its source: where the source differs only above bit b, the result does not differ "
           "(any other differing source makes every bit of the result differ).  The proof holds only if no "
           "differing bit reaches a branch condition, a load or store address, a stored value (within the store's width), a call "
           "target or a10..a15 at a call, a2 at a return (unless the function is void), an indirect jump, the mutated "
           "instruction again, or any instruction not in the followed set, before it is shifted out, masked or overwritten.  "
           "An or with a register that certainly has a bit set (certain ones: exact for constants, carried through moves, "
           "and/or, extui and constant shifts, joined by AND, nothing otherwise), and that does not itself differ in that bit, "
           "ends a differing bit there: the result bit is 1 in both runs.  "
           "For a literal mutant the two results are the two words, in the register of every l32r that loads the literal.  "
           "Where an argument's documented domain is its low N bits (arg_basis), the possible ones of that register at entry "
           "are those N bits, and the survivor is class (b) under that limit instead of class (a); likewise the possible "
           "ones of a10 after a call whose callee has a documented result domain (the callee is the one whose address the "
           "call register holds: a literal, or a slot of the function table).  At a return only a2 is observed (no S3 target "
           "has a 64-bit result; one would need a3 checked too): a3..a7 may still differ there, because under the windowed call8 ABI they are the caller's "
           "a11..a15, which the caller does not keep across the call.  That holds for callers using call8/callx8: the only "
           "call forms in the pinned libphy and libcoexist (oracle-proto/MEMO.md survey: no call4, call12 or call0) and the "
           "only ones GCC emits under the windowed ABI; inside a "
           "body the walk refuses any other call form."),
    # Round 11.  Rules R6 to R9 are tried only where R1 to R5 give no argument, neither in every domain nor under any
    # domain limit the preparers try (equiv.prove), so no classification R1 to R5 give changes.
    "R6": ("differing-bits-die-2",
           "Tried only where R1 to R5 give no argument, in every domain and under every domain limit the preparers try "
           "(sweep.prover_context lists them).  A differing a0 or a1 anywhere ends the proof (a wild return address, or "
           "a stack pointer an interrupt or a window underflow would use), as it now does for R3 and R5 too.  As in R3, only "
           "a2 is observed at a return and a callee is taken to read only the argument registers its own code reads (the "
           "call8 ABI view: a10..a15 it does not read are dead to it).  R3 with "
           "the clauses below; the argument names the clauses it used.  "
           "Facts: the possible and certain ones of every register before every instruction come from R7's dataflow "
           "(below), not from R1's.  Start, for two register computations that write one register: (known-bits) a bit "
           "can differ only where it is not known with the same value in both results (known: certain or impossible in "
           "the fact of that result, which is computed from the facts before the instruction, so it holds in both runs: "
           "the mutant runs the instruction on the same inputs as long as nothing that matters has differed); "
           "(add-delta) addi, addi.n or addmi of the same register with constants c and c': where the low k bits of "
           "the retail result are known to be v and 0 <= v + (c' - c) < 2^k, the results differ only below bit k, "
           "because the mutant result is the retail one with its low k bits replaced by v + (c' - c), no carry or "
           "borrow crossing bit k; (sext-pair) sext of the same register at sign bits b and b' copies bits 0..min(b, b') "
           "in both; (shift-pair) srai and srli of the same register by the same amount differ only in the bits shifted "
           "in.  Two loads with the same base "
           "register and offset (load-width): l16ui and l16si into one register differ only in bits 16..31; loads of two "
           "widths into one register only above the narrower width, and only where the base is a1, the body starts with "
           "`entry a1, N`, never writes a1 again, and the wider access lies in [0, N) at an offset that is a multiple of "
           "its width: it then reads only the body's own frame, ordinary RAM with no side effect of a read, aligned (the "
           "windowed ABI keeps a1 16-byte aligned); or where the base register is one known value and the wider access, "
           "aligned to its width, lies in pinned read-only data (R7's rodata_bases), ordinary internal RAM with no side effect of a read either: the "
           "values of both loads are then known, and the bits known equal in both do not differ; into two registers, "
           "both differ in every bit (same width, or one of those conditions).  (store-same-value) Two stores of one "
           "width with the same base register and offset, whose value registers are known in every stored bit and "
           "agree there: both write the same bytes to the same address, so nothing differs.  Two register computations that write two registers: both differ in every bit.  Following, besides R3: sext at bit b moves the differing bits 0..b to themselves and makes "
           "every bit above b differ where bit b does; mull by a register that does not differ moves the lowest "
           "differing bit up by that register's trailing certain zeros (product-zeros: x*y and x'*y with x, x' equal "
           "below bit l and y a multiple of 2^z are equal below bit l + z; nothing differs where l + z >= 32); ssr and "
           "ssl make SAR differ where bits 0..4 of their register differ, ssa8l and ssa8b where bits 0..1 do, ssai never; "
           "sll, srl and sra by a SAR that does not differ move the differing bits by every amount the facts allow for "
           "SAR (sra also fills from a differing bit 31; xtemu: sll shifts left by 32 - SAR, srl and sra right by SAR) "
           "(shift-by-sar); a differing SAR at a shift, a call or wsr/xsr.sar ends the proof.  (zero-test) Each register "
           "also carries witness bits: bits that are 1 in both runs whenever the register differs (all bits where it "
           "does not differ; joined by AND).  At the start they are the certain ones of both results (of both words for "
           "a literal); mov.n, extui, slli, srli and sext carry them like the value bits, and and/or with a register "
           "that does not differ give the witness AND / OR that register's certain ones; any other write clears them.  "
           "A beqz/bnez (or .n) on a differing register with a witness bit, and moveqz/movnez decided by it, go the same "
           "way in both runs: both values are non-zero wherever they differ.  movltz/movgez decided by a register whose "
           "bit 31 does not differ go the same way.  (dead-argument) At a call8/callx8 whose callee is resolved, only "
           "a10 .. a(9 + n) must not differ, n the number of argument registers the callee can read: from its own code "
           "(insn.args_read in its strict form: registers a2..a7 read before written; complete only where every "
           "instruction is decoded, no control leaves the decoded code, every indirect jump has recorded targets and no "
           "rotw is reached) for the body the firmware link runs for that name (sweep.linked_body): the one definition "
           "in all pinned archives, in the caller's archive, as a global (strong) symbol; for a g_phyFuns slot the "
           "larger count of its ROM function (the table's reset contents) and its libphy override (itself such a "
           "body), and only where nothing else can write the slot (rom.slot_writers, as for its result domain); "
           "memcpy, memmove and memset read three.  No count (all six must not differ) where the callee is not "
           "resolved, is printf-style, is a slot of any other function table, is defined weak (ESP-IDF overrides some "
           "weak libphy symbols, e.g. phy_set_pwdet_power in esp_phy/src/phy_override.c), more than once, or only in "
           "another archive, has no pinned body (no ROM function is taken by its name), makes a call other than "
           "call8/callx8 (call0 and call4 would pass its own a2..a7 on), or its analysis is incomplete.  The callee is resolved as in "
           "call_targets (a literal holding a stub's address; a slot of a function table through the variable that "
           "points to it), by a forward dataflow in which a register keeps its tag only if it has it on every path "
           "(sweep.resolved_calls), or by a direct call8.  Sound because a callee that never reads a register before "
           "writing it behaves the same in both runs; after the call a10..a15 hold either what the callee wrote (the "
           "same in both runs) or the unread value, so they keep their differing bits; a8 and a9 become the return "
           "address and the callee's stack pointer, the same in both runs.  A window overflow or underflow only moves "
           "registers to their save areas and back (ESP-IDF v6.1.1 xtensa_vectors.S, as cited in R5)."),
    "R7": ("same-over-range-2",
           "Tried after R8 where R1 to R5 give no argument in every domain and under every domain limit.  R4's check "
           "over a richer fact: before the mutated instruction, every register the two instructions read (and SAR, for "
           "a shift by SAR) has a fact (an interval that may wrap, its possible ones, its certain ones); the values that "
           "agree with all three are at most 65,536 combinations; for each, retail and mutant (evaluate2: evaluate, and "
           "clamps, neg, abs, mull, mulsh, muluh, ssr, ssl, ssai, ssa8l, ssa8b and sll/srl/sra by SAR, with xtemu's "
           "semantics) write the same value to the same register, or (two branches with one target) go the same way.  "
           "The facts are a forward dataflow over the retail body like R4's.  An interval is a set {x mod 2^32 : lo <= "
           "x <= hi}, kept unsigned (0 <= lo <= hi < 2^32) where it does not wrap through 0 and else signed (-2^31 <= "
           "lo < 0 <= hi < 2^31), else any value; the possible and certain ones narrow it and are narrowed by it (an "
           "unsigned value lies in [certain ones, possible ones]; the bits above the highest bit in which lo and hi "
           "differ are fixed).  Any value at entry, after a 32-bit load, in a8..a15 after a call8/callx8 (and SAR after "
           "any call), after every instruction not named here.  Constants (movi, and l32r of a plain constant) exact; an "
           "l32r of a word that holds an address (relocated) any value, because the fixture's layout is not the "
           "firmware's; l8ui, l16ui, l16si [0, "
           "255], [0, 65535], [-32768, 32767]; a load from pinned read-only data (every byte in the storage the body's "
           "literals point into, no word that holds an address) whose base register holds a known address of it on every "
           "path (rodata_bases: an l32r of that address, moved by addi/addmi, copied by mov.n) gives the bytes there, "
           "and (only where no address is opaque, as in R9's own use) one whose base has an unsigned interval of at most "
           "256 values every address of which, aligned or not, is such data gives the join of what each of them holds.  "
           "Read-only data: libphy's .rodata is placed in internal RAM (esp_phy/linker.lf maps it as noflash_data to "
           "dram0_data), not flash, so nothing in the hardware prevents a store; the bytes are C const objects, and the "
           "rule assumes, as the data-mutation class of the gate does, that the firmware writes no store to them.  mov.n copies; extui as in R4, bits shifted and masked; sext at bit b "
           "the source where its signed interval lies in [-2^b, 2^b - 1], else that range, bits 0..b copied and the "
           "bits above b following bit b; clamps the source clamped to that range; slli, srli and srai shift the "
           "interval where it does not overflow (srai in the signed view), and the bits (srai filling from bit 31); "
           "add, sub, addi, addmi, addx and subx add the end points (the result is any value where the sum spans 2^32 "
           "values or more) and keep the low bits that are known in both operands; and, or, xor give the bits exactly "
           "and [0, the smaller unsigned upper end], [the larger lower end, 2^n - 1], [0, 2^n - 1]; neg negates the "
           "interval; abs, min, max (signed view) and minu, maxu (unsigned view) the obvious end points; mull the "
           "smallest and largest product of end points, and trailing zeros adding up; mulsh and muluh those products "
           "shifted right by 32 (floor); nsa/nsau [0, 32]; salt/saltu [0, 1]; a conditional move the join of both "
           "candidates; ssr, ssl, ssa8l, ssa8b, ssai give SAR's interval from bits 0..4 (0..1) of their register.  On "
           "a branch edge the compared registers are narrowed: beqz, bnez, beqi, bnei, bltui, bgeui as in R4; bltz, "
           "bgez, blti, bgei, blt, bge in the signed view and bltu, bgeu in the unsigned view against the other "
           "operand's end points; beq to the overlap (and the bits of both); bbci/bbsi fix the tested bit; bnone (bany "
           "not taken) with a one-value operand clears its bits in the other.  An edge no value allows is not followed.  "
           "At a join the smaller of the unsigned and signed hulls is taken, possible ones by OR and certain ones by "
           "AND; an interval still growing after 600 changes becomes any value.  R4's loop clause applies to the "
           "unsigned view.  Documented argument and callee result domains narrow the entry and a10 after the call as "
           "in R4 (class b)."),
    "R8": ("redundant-spill",
           "Retail and mutant are `s32i r, a1, k` and `l32i r, a1, k` (either way round, or their .n forms; r not a1), "
           "and on every path to the instruction the word at a1 + k certainly equals r: a must-dataflow (joined by "
           "intersection) in which `l32i r, a1, k` and `s32i r, a1, k` make the fact, and a write of r (a call: of every "
           "register it can change), or a store that may overlap the word, ends it.  Then the store writes the value "
           "already there and the load sets r to the value it already holds: both runs are in the same state after "
           "it.  Required: the body starts with `entry a1, N` and never writes a1 again; no instruction is undecoded; "
           "no frame address is stored, returned, used as a call target or read by an instruction that is not followed "
           "(`frame`).  Overlapping stores are found through a1 and through every register that may hold a frame "
           "address (`frame`; an unknown offset overlaps everything).  Where frame addresses are passed to callees, "
           "or the body makes calls and the word is not shown to lie in its own locals (at or above the outgoing-argument "
           "area its callees can read, and below the 32 bytes of save areas, as in R5), every call ends every fact "
           "and so does a store through a register `frame` does not follow; otherwise calls end only the facts of the "
           "registers they change, because no callee and no window spill can write the word (R5's argument)."),
    "R9": ("unread-read-only-data",
           "A data mutant (one bit of a byte of read-only storage the body's literals point into) is equivalent where "
           "no memory read of any retail run of the body can touch the byte.  Only with a context (sweep.prover_context; "
           "none: no argument), and the byte must lie in an object the body names: an object is the section a literal "
           "word's relocation names, or the symbol it names where the symbol's size is known, at its fixture address "
           "(\"objects\").  Every instruction the facts dataflow of R7 reaches is checked; those facts take what an l32r of a "
           "relocated word loads as any value (context \"opaque\"), so no index or offset rests on the fixture's "
           "distance between two addresses.  (1) A load whose base is a1 "
           "(never written after `entry a1, N`), or a register that holds a1 + k on every path (a must-dataflow: a1, "
           "addi/addmi, mov.n, add of an unsigned interval of at most 65,536 values) with the whole access inside [a1, "
           "a1 + N), reads the stack.  (2) Any other load must go through a register that holds start + k on every "
           "path for an object [start, start + size) the body names (object_pointers: an l32r of a word naming it, "
           "addi/addmi, mov.n, add/addx of and sub of an unsigned interval of at most 65,536 values of a register that "
           "holds no such address; a join keeps it only for the same object), and the whole access [k + offset, k + "
           "offset + width) must lie in [0, size): it then reads only that object, which is not the byte's object "
           "unless it is the same, where the offsets are compared directly.  An access that may leave its object gives "
           "no argument: a RAM pointer minus an index can reach internal-RAM rodata.  (3) A call is allowed only to "
           "memcpy or memmove (resolved as in R6), whose source a11 is such a register and whose length a12 has an "
           "unsigned interval, the copy [k, k + length) inside the object and not holding the byte; or to memset, which "
           "reads nothing.  Any other call, an unresolved one, a call that is not call8/callx8, a window rotation, an "
           "undecoded instruction or any other instruction that reads memory (l32ai, l32e, lsi, lsx, s32c1i, ...) "
           "gives no argument.  l32r reads the literal pool, which is code.  (4) No address the body takes leaves it: "
           "a may-dataflow from every l32r in which any instruction that reads a marked register marks everything it "
           "writes (SAR too), except the value a load writes (memory contents, not the address); a call8 keeps the "
           "marks of a10..a15 (the callee may leave them) and clears a8, a9.  No marked value is moved to an FP, special "
           "or user register (wfr, float.s, ufloat.s, wsr, xsr, wur), stored, in a2 at a "
           "return (even of a void function), or in a10..a15 at a call other than the source a11 of memcpy/memmove.  "
           "Sound because the byte then reaches no register and no callee in any run, so every run computes and "
           "stores the same values; the claim is about this body only (callers that read the storage have it in their "
           "own fixtures)."),
}
# Labels for sheets and statistics.  R4-loop is the loop/loopnez clause of R4, counted apart so that a reviewer can
# sample it on its own; its arguments start "Rule R4" like the others (the text is what an approval is bound to).
# The clause covers loop against loopnez only.  loopgtz is left out: it also skips the body for a count with bit 31
# set, and the intervals are unsigned, so "the count is at least 1" does not make it the same as loop.
LOOP_CLAUSE = "differ only for a count of 0"
LABELS = {"R4-loop": ("same-over-range, loop/loopnez clause",
                      "The clause of R4 that is settled without running anything, counted apart from the rest of R4: `loop` and "
                      "`loopnez` with the same count register and end differ only for a count of 0 (loopnez then skips the body, "
                      "loop runs it 2^32 times), and the count's interval starts at 1 or more.  Only this pair: a pairing with "
                      "loopgtz is never proven, because loopgtz also skips for a count with bit 31 set and the intervals are unsigned.")}


def rule_of(argument):
    """The label of the rule a mechanical argument cites ("R1" .. , or "R4-loop" for R4's loop/loopnez clause);
    None for a hand-written argument.  A class (b) argument names its domain limit before the rule."""
    cited = _RULE_CITED.search(argument[:260])
    if not cited or cited.group(1) not in RULES:
        return None
    return "R4-loop" if cited.group(1) == "R4" and LOOP_CLAUSE in argument else cited.group(1)


# The only calls whose register effects this file models: the callee's window starts at a8, so its arguments are
# the caller's a10..a15 and it can change the caller's a8..a15 only.  call4/callx4 (arguments from a6, a4..a15
# not preserved), call12/callx12 (arguments from a14) and call0/callx0 (another ABI) are not modelled: a body
# that has one is never proven, and in the dataflows such a call makes every register unknown.
CALL8 = frozenset(("call8", "callx8"))


def unmodelled_call(body):
    """The first call of the body that is not call8/callx8, or None."""
    return next((one for one in body if one.name in insn.CALLS and one.name not in CALL8), None)


PURE = frozenset("movi movi.n mov.n or xor and add add.n addi addi.n addmi sub neg extui slli srli srai sext "
                 "addx2 addx4 addx8 subx2 subx4 subx8 moveqz movnez movltz movgez mull min max minu maxu abs".split())
SIGNED_PAIRS = {("bltu", "blt"), ("blt", "bltu"), ("bgeu", "bge"), ("bge", "bgeu")}
SIGNED_IMM_PAIRS = {("bltui", "blti"), ("blti", "bltui"), ("bgeui", "bgei"), ("bgei", "bgeui")}
LOADS = {"l8ui": 0xFF, "l16ui": 0xFFFF, "l16si": M32, "l32i": M32, "l32i.n": M32}
STORES = {"s8i": 0xFF, "s16i": 0xFFFF, "s32i": M32, "s32i.n": M32}
CMOVES = frozenset("moveqz movnez movltz movgez".split())
CARRY = frozenset("add add.n addi addi.n addmi sub neg addx2 addx4 addx8 subx2 subx4 subx8 mull".split())
ARITH = frozenset("add add.n addi addi.n addmi sub neg addx2 addx4 addx8 subx2 subx4 subx8 mull min max minu maxu abs sext "
                  "muluh mulsh mul16u mul16s quou quos remu rems nsa nsau clamps salt saltu".split())


def _regs(one):
    fmt = engines.xtemu().FORMAT.get(one.name, "r")
    return [op for kind, op in zip(fmt, one.ops) if kind == "r"]


def successors(one, loop_back, indirect=()):
    fall = one.pc + one.size
    if one.name in insn.RETURNS:
        out = []
    elif one.name == "jx":
        out = list(indirect)                # a jump table: every recorded target
    elif one.name == "j":
        out = [one.ops[-1]]
    elif one.name in insn.BRANCHES or one.name in insn.LOOPS:
        out = [fall, one.ops[-1]]
    else:
        out = [fall]
    if fall in loop_back and one.name not in insn.RETURNS and one.name != "j":
        out.append(loop_back[fall])
    return out


def _value(one, ones, literal):
    """Possible ones of the register a pure instruction writes, given possible ones of all registers."""
    name, ops = one.name, one.ops
    if name in ("movi", "movi.n"):
        return ops[1] & M32
    if name == "l32r":
        return literal(ops[1])
    if name in LOADS:
        return LOADS[name]
    if name == "extui":
        return (ones[ops[1]] >> ops[2]) & ((1 << ops[3]) - 1)
    if name == "slli":
        return (ones[ops[1]] << ops[2]) & M32
    if name == "srli":
        return ones[ops[1]] >> ops[2]
    if name == "srai":
        value = ones[ops[1]]
        return (value >> ops[2]) | ((M32 << (32 - ops[2])) & M32 if value >> 31 and ops[2] else 0)
    if name == "and":
        return ones[ops[1]] & ones[ops[2]]
    if name in ("or", "xor"):
        return ones[ops[1]] | ones[ops[2]]
    if name == "mov.n":
        return ones[ops[1]]
    if name in CMOVES:
        return ones[ops[0]] | ones[ops[1]]
    # a sum of two values is at most the sum of their possible-ones masks, which bounds its bits
    if name in ("add", "add.n") and not (ones[ops[1]] + ones[ops[2]]) >> 32:
        return (1 << (ones[ops[1]] + ones[ops[2]]).bit_length()) - 1
    if name in ("addi", "addi.n") and ops[2] >= 0 and not (ones[ops[1]] + ops[2]) >> 32:
        return (1 << (ones[ops[1]] + ops[2]).bit_length()) - 1
    return M32


_FACTS = {}


def _cached(kind, compute, body, entry, literal, indirect, entry_ones, call_ones):
    """One dataflow result per retail body, literal function and domain limit: every mutant of the body asks for
    the same facts.  The body list and the literal function are kept with the result, so neither identity can be
    reused while the entry is alive: the same instructions with other literal words never share a result."""
    key = (kind, id(body), id(literal), entry, tuple(indirect), tuple(sorted((entry_ones or {}).items())),
           tuple(sorted((call_ones or {}).items())))
    found = _FACTS.get(key)
    if found is None or found[0] is not body or found[1] is not literal:
        if len(_FACTS) > 64:
            _FACTS.clear()
        found = _FACTS[key] = (body, literal, compute())
    return found[2]


def possible_ones(body, entry, literal, indirect=(), entry_ones=None, call_ones=None):
    return _cached("ones", lambda: _possible_ones(body, entry, literal, indirect, entry_ones, call_ones),
                   body, entry, literal, indirect, entry_ones, call_ones)


def _possible_ones(body, entry, literal, indirect=(), entry_ones=None, call_ones=None):
    """{pc: [mask for a0..a15]} before each instruction.  `entry_ones` {register: mask} narrows what a
    register may hold at entry: an argument whose documented domain is its low N bits.  `call_ones`
    {pc of a call: mask} narrows a10 after that call: a callee whose result domain is known."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    first = [M32] * 16
    for register, mask in (entry_ones or {}).items():
        first[register] = mask & M32
    # `same[r]`: the registers known to hold the value of r (copies by mov.n, until either is written), so that
    # what a branch tells about one register holds for its copies.
    state, same, work = {entry: first}, {entry: [frozenset((r,)) for r in range(16)]}, [entry]

    def detach(copies, register):
        for other in copies[register]:
            if other != register:
                copies[other] = copies[other] - {register}
        copies[register] = frozenset((register,))

    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        after, copies = list(state[pc]), list(same[pc])
        reads, writes = insn.roles(one.name, one.ops)
        if one.name in insn.CALLS:
            for register in range(8 if one.name in CALL8 else 0, 16):
                after[register] = M32
                detach(copies, register)
            if one.name in CALL8:
                after[10] = (call_ones or {}).get(pc, M32)
        elif one.name == "l32r" or one.name in LOADS or one.name in PURE:
            moved = one.ops[1] if one.name == "mov.n" or (one.name == "or" and one.ops[1] == one.ops[2]) else None
            for register in writes:
                after[register] = _value(one, state[pc], literal)
                if moved is not None and moved != register:
                    detach(copies, register)
                    group = copies[moved] | {register}
                    for other in group:
                        copies[other] = group
                elif moved is None:
                    detach(copies, register)
        else:
            for register in writes:
                after[register] = M32
                detach(copies, register)
        fall = pc + one.size
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            edge = after
            # what the branch outcome on this edge says about its register (and the copies of it)
            if one.name in insn.BRANCHES and nxt != fall or one.name in insn.BRANCHES and nxt == fall and one.ops[-1] != fall:
                taken = nxt == one.ops[-1] and nxt != fall
                known = None
                if one.name in ("beqz", "beqz.n") and taken or one.name in ("bnez", "bnez.n") and not taken:
                    known = 0
                elif one.name == "beqi" and taken or one.name == "bnei" and not taken:
                    known = one.ops[1] & M32
                elif (one.name == "bltui" and taken or one.name == "bgeui" and not taken) and 0 < one.ops[1] < 0x80000000:
                    known = (1 << (one.ops[1] - 1).bit_length()) - 1          # below the immediate: its higher bits are 0
                if known is not None:
                    edge = list(after)
                    for register in copies[one.ops[0]]:
                        edge[register] &= known
            merged = edge if nxt not in state else [x | y for x, y in zip(state[nxt], edge)]
            joined = copies if nxt not in same else [x & y for x, y in zip(same[nxt], copies)]
            if nxt not in state or merged != state[nxt] or joined != same[nxt]:
                state[nxt], same[nxt] = merged, joined
                work.append(nxt)
    return state


def certain_ones(body, entry, literal, indirect=()):
    return _cached("sure", lambda: _certain_ones(body, entry, literal, indirect), body, entry, literal, indirect, None, None)


def _certain_ones(body, entry, literal, indirect=()):
    """{pc: [mask for a0..a15]} of the bits that are 1 in every retail run, before each instruction:
    exact for constants (movi, l32r), carried through moves, and/or, extui and constant shifts,
    nothing for anything else; joined by AND."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    state, work = {entry: [0] * 16}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        before, after = state[pc], list(state[pc])
        name, ops = one.name, one.ops
        _, writes = insn.roles(name, ops)
        if name in insn.CALLS:
            for register in range(8 if name in CALL8 else 0, 16):
                after[register] = 0
        else:
            if name in ("movi", "movi.n"):
                value = ops[1] & M32
            elif name == "l32r":
                value = literal(ops[1])
            elif name == "mov.n":
                value = before[ops[1]]
            elif name == "and":
                value = before[ops[1]] & before[ops[2]]
            elif name == "or":
                value = before[ops[1]] | before[ops[2]]
            elif name == "extui":
                value = (before[ops[1]] >> ops[2]) & ((1 << ops[3]) - 1)
            elif name == "slli":
                value = (before[ops[1]] << ops[2]) & M32
            elif name == "srli":
                value = before[ops[1]] >> ops[2]
            else:
                value = 0
            for register in writes:
                after[register] = value
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            merged = after if nxt not in state else [x & y for x, y in zip(state[nxt], after)]
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return state


def _step(one, taint, ones, result_observed=True, sure=None):
    """Differing bits after one instruction; raises ValueError where a differing bit matters.
    `sure`: the certain ones of the registers before the instruction (certain_ones)."""
    name, ops = one.name, one.ops
    out = list(taint)
    may = [a | b for a, b in zip(ones, taint)]            # bits that may be 1 in either run

    def fail(why):
        raise ValueError(f"{one.pc:#x} `{one.text}`: {why}")
    if name is None:
        fail("an instruction xtemu does not model")
    regs = _regs(one)
    if name == "jx" and any(taint):
        fail("an indirect jump is reached with a differing register")
    if name in insn.RETURNS:
        if taint[2] and result_observed:
            fail("the result register differs at the return")
        return out
    if name in insn.CALLS:
        if name not in CALL8:
            fail("a call whose window is not modelled (only call8 and callx8 are)")
        if any(taint[r] for r in regs) or any(taint[10:16]):
            fail("a call target or an outgoing argument register differs")
        for register in range(8, 16):
            out[register] = 0
        return out
    if name in insn.BRANCHES:
        if name in ("bbci", "bbsi"):
            bad = taint[ops[0]] >> ops[1] & 1
        elif name in ("bltz", "bgez"):
            bad = taint[ops[0]] >> 31
        elif name in ("bany", "bnone", "ball", "bnall"):
            bad = (taint[ops[0]] & may[ops[1]]) | (taint[ops[1]] & may[ops[0]])
        else:
            bad = any(taint[r] for r in regs)
        if bad:
            fail("a branch condition depends on a differing bit")
        return out
    if name in LOADS:
        if taint[ops[1]]:
            fail("a load address differs")
        out[ops[0]] = 0
        return out
    if name in STORES:
        if taint[ops[1]]:
            fail("a store address differs")
        if taint[ops[0]] & STORES[name]:
            fail("a stored value differs")
        return out
    if name in ("movi", "movi.n", "l32r"):
        out[ops[0]] = 0
    elif name == "mov.n":
        out[ops[0]] = taint[ops[1]]
    elif name == "extui":
        out[ops[0]] = (taint[ops[1]] >> ops[2]) & ((1 << ops[3]) - 1)
    elif name == "slli":
        out[ops[0]] = (taint[ops[1]] << ops[2]) & M32
    elif name == "srli":
        out[ops[0]] = taint[ops[1]] >> ops[2]
    elif name == "srai":
        value = taint[ops[1]]
        out[ops[0]] = (value >> ops[2]) | ((M32 << (32 - ops[2])) & M32 if value >> 31 and ops[2] else 0)
    elif name == "and":
        out[ops[0]] = (taint[ops[1]] & may[ops[2]]) | (taint[ops[2]] & may[ops[1]])
    elif name == "or":
        # a bit that one operand certainly has set, and in which that operand does not differ, is 1 in both runs
        fixed = ((sure[ops[1]] & ~taint[ops[1]]) | (sure[ops[2]] & ~taint[ops[2]])) if sure else 0
        out[ops[0]] = (taint[ops[1]] | taint[ops[2]]) & ~fixed
    elif name == "xor":
        out[ops[0]] = taint[ops[1]] | taint[ops[2]]
    elif name in CMOVES:
        out[ops[0]] = M32 if taint[ops[2]] else taint[ops[0]] | taint[ops[1]]
    elif name in CARRY and any(taint[r] for r in regs[1:]):
        # a sum, difference or product of values that agree in their low k bits agrees in its low k bits:
        # the differing bits can only move up (carries), never down
        shift = {"addx2": 1, "addx4": 2, "addx8": 3, "subx2": 1, "subx4": 2, "subx8": 3}.get(name, 0)
        lows = [(taint[r] & -taint[r]).bit_length() - 1 + (shift if index == 1 else 0)
                for index, r in enumerate(regs[1:], 1) if taint[r]]
        out[ops[0]] = M32 & ~((1 << min(min(lows), 32)) - 1)
    elif name == "sext" and not taint[ops[1]] & ((2 << ops[2]) - 1):
        out[ops[0]] = 0                                   # only bits above the sign position differ: the result does not
    elif name in ARITH:
        out[ops[0]] = M32 if any(taint[r] for r in regs[1:]) else 0
    elif name in ("nop", "nop.n", "memw", "extw", "isync", "rsync", "esync", "dsync", "entry"):
        pass
    else:
        if any(taint[r] for r in regs):
            fail("a differing register reaches an instruction that is not followed bit by bit")
        _, writes = insn.roles(name, ops)
        for register in writes:
            out[register] = 0
    return out


def _follow(by_pc, entry, ones, state, work, special, loop_back, indirect, result_observed, sure=None):
    """Carry differing bits forward from the given start states until none is left; the trace of the
    steps that changed them.  ValueError where a differing bit matters.  `special(at, current)` gives
    the state after a mutated instruction (None: an ordinary instruction)."""
    trace = []
    while work:
        at = work.pop()
        one = by_pc.get(at)
        current = state[at]
        if not any(current):
            continue
        if one is None:
            raise ValueError(f"{at:#x}: control leaves the decoded body with a differing register")
        if current[0] or current[1]:
            raise ValueError(f"{at:#x}: a0 or a1 differs")       # a wild return address or stack pointer (round 11 check)
        after = special(at, current)
        if after is None:
            after = _step(one, current, ones.get(at, [M32] * 16), result_observed, (sure or {}).get(at))
        if after[0] or after[1]:
            raise ValueError(f"{at:#x}: a0 or a1 differs")
        if after != current and len(trace) < 12:
            changed = ", ".join(f"a{r} {current[r]:#x}->{after[r]:#x}" for r in range(16) if current[r] != after[r])
            trace.append(f"{at - entry:#x} `{one.text.split(', 0x4038')[0]}`: {changed}")
        for nxt in successors(one, loop_back, indirect):
            merged = after if nxt not in state else [a | b for a, b in zip(state[nxt], after)]
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return trace


def prove_literal(body, entry, uses, old, new, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None):
    """None if not proven; else the argument that replacing the literal word `old` by `new` changes
    nothing observable.  `uses` are the pcs of the l32r instructions that load the word."""
    if unmodelled_call(body):
        return None
    by_pc = {one.pc: one for one in body}
    ones = possible_ones(body, entry, literal, indirect, entry_ones, call_ones)
    differ = (old ^ new) & M32
    loads = {pc: by_pc[pc].ops[0] for pc in uses if pc in by_pc and by_pc[pc].name == "l32r"}
    if not differ or len(loads) != len(uses):
        return None
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    state, work = {}, []
    for pc, register in sorted(loads.items()):
        if pc not in ones:
            continue                                  # an l32r no path reaches
        taint = [0] * 16
        taint[register] = differ
        for nxt in successors(by_pc[pc], loop_back, indirect):
            state[nxt] = taint if nxt not in state else [a | b for a, b in zip(state[nxt], taint)]
            work.append(nxt)

    def special(at, current):
        if at not in loads:
            return None
        after = list(current)
        after[loads[at]] = differ                     # the load itself gives the differing word again
        return after
    try:
        trace = _follow(by_pc, entry, ones, state, work, special, loop_back, indirect, result_observed,
                        certain_ones(body, entry, literal, indirect))
    except ValueError:
        return None
    where = ", ".join(f"a{register} after the l32r at {pc - entry:#x}" for pc, register in sorted(loads.items()))
    tail = "" if result_observed else " (The function is void: a2 at its return is not a result.)"
    return (f"Rule R3 (differing-bits-die). Facts: the literal words {old:#010x} and {new:#010x} differ in bits {differ:#x} of {where}. "
            f"Followed along every path from each load, the differing bits reach no branch condition, address, stored value, call "
            f"or result before they are shifted out, masked or overwritten: " + ("; ".join(trace) or "no instruction reads them") + "." + tail)


def prove(body, entry, pc, mutant, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None, outgoing=None,
          context=None):
    """None if not proven; else the argument text for the mutation of the instruction at `pc` into
    the Insn `mutant`.  `literal(address)` gives the word an l32r at that address loads; `indirect` lists the addresses an
    indirect jump may reach (catalog.branch_targets, relocated).  result_observed False (a void
    function) lets a2 differ at the return.  `entry_ones`: see possible_ones.
    Rules R1 to R3 are tried first, so an argument they give never changes; R4 only where they give none, R5 after R4.
    `outgoing`: the bytes of the body's outgoing-argument area (rule R5), None where it is not known.
    Rules R8, R7 and R6 (round 11) only with a `context` (sweep.prover_context: the argument registers each call's
    callee reads, the pinned read-only bytes, the domain limits the preparers try), and only where R1 to R5 give no
    argument, neither in every domain nor under any of those limits: no classification R1 to R5 give changes."""
    if unmodelled_call(body):
        return None
    found = _prove_old(body, entry, pc, mutant, literal, indirect, result_observed, entry_ones, call_ones, outgoing)
    if found or context is None or any(one.name in insn.WINDOW_MOVES for one in body):
        return found                                  # no new rule for a body that rotates its window
    if any(limit is None or _prove_old(body, entry, pc, mutant, literal, indirect, result_observed, limit[0], limit[1], outgoing)
           for limit in context.get("limits", [None])):
        return None                                   # R1 to R5 classify it under a domain limit: that stays as it is
    return (prove_spill(body, entry, pc, mutant, indirect, outgoing)
            or prove_range2(body, entry, pc, mutant, literal, indirect, entry_ones, call_ones, context.get("rodata"),
                            context.get("opaque", ()))
            or prove_bits2(body, entry, pc, mutant, literal, indirect, result_observed, entry_ones, call_ones, context))


def _prove_old(body, entry, pc, mutant, literal, indirect, result_observed, entry_ones, call_ones, outgoing):
    """Rules R1 to R5, in their order."""
    return (_prove_bits(body, entry, pc, mutant, literal, indirect, result_observed, entry_ones, call_ones)
            or prove_range(body, entry, pc, mutant, literal, indirect, entry_ones, call_ones)
            or prove_frame(body, entry, pc, mutant, literal, indirect, result_observed, entry_ones, call_ones, outgoing))


def _prove_bits(body, entry, pc, mutant, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None):
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name is None or mutant.name is None:
        return None
    ones = possible_ones(body, entry, literal, indirect, entry_ones, call_ones)
    if pc not in ones:
        return None
    here = ones[pc]
    pair = (retail.name, mutant.name)
    if pair in SIGNED_PAIRS and retail.ops == mutant.ops:
        s, t = retail.ops[0], retail.ops[1]
        if not here[s] >> 31 and not here[t] >> 31:
            return (f"Rule R2 (non-negative-compare). Facts: possible ones of a{s} = {here[s]:#x} and of a{t} = {here[t]:#x}; bit 31 is in "
                    f"neither, so both operands are non-negative and the signed and unsigned comparisons are the same predicate.")
        return None
    if pair in SIGNED_IMM_PAIRS and retail.ops == mutant.ops:
        s, immediate = retail.ops[0], retail.ops[1]
        if not here[s] >> 31 and 0 <= immediate < 0x80000000:
            return (f"Rule R2 (non-negative-compare). Facts: possible ones of a{s} = {here[s]:#x}, without bit 31; the immediate is "
                    f"{immediate}, not negative; so the signed and unsigned comparisons are the same predicate.")
        return None
    if retail.name not in PURE or mutant.name not in PURE:
        return None
    _, wrote = insn.roles(retail.name, retail.ops)
    _, writes = insn.roles(mutant.name, mutant.ops)
    taint = [0] * 16
    if wrote == writes and len(wrote) == 1:
        register = next(iter(wrote))
        if pair in (("or", "xor"), ("xor", "or")) and retail.ops == mutant.ops:
            differ = here[retail.ops[1]] & here[retail.ops[2]]
            first = (f"or and xor of a{retail.ops[1]} (possible ones {here[retail.ops[1]]:#x}) and a{retail.ops[2]} "
                     f"({here[retail.ops[2]]:#x}) can differ only in the bits both may have set: {differ:#x}")
        elif retail.name in ("movi", "movi.n") and mutant.name in ("movi", "movi.n"):
            differ = (retail.ops[1] ^ mutant.ops[1]) & M32
            first = f"the two constants differ in bits {differ:#x} of a{register}"
        elif pair == ("extui", "extui") and retail.ops[:3] == mutant.ops[:3]:
            narrow, wide = sorted((retail.ops[3], mutant.ops[3]))
            source = here[retail.ops[1]]
            differ = (source >> retail.ops[2]) & ((1 << wide) - 1) & ~((1 << narrow) - 1)
            first = (f"the two fields start at bit {retail.ops[2]} of a{retail.ops[1]} (possible ones {source:#x}) and are "
                     f"{retail.ops[3]} and {mutant.ops[3]} bits wide, so the results differ only in bits {differ:#x} of a{register}")
        else:
            differ = _value(retail, here, literal) | _value(mutant, here, literal)
            first = f"the two results can differ at most in the bits either may have set: {differ:#x} of a{register}"
        taint[register] = differ
    else:
        for register in wrote | writes:
            taint[register] = M32
        first = "the two instructions write different registers (" + ", ".join(f"a{r}" for r in sorted(wrote | writes)) + "), so each may differ in every bit"
    if not any(taint):
        return f"Rule R1 (no-differing-bit). Facts: {first}. So no register differs after the instruction."
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    state, work = {}, []
    for nxt in successors(retail, loop_back, indirect):
        state[nxt] = list(taint)
        work.append(nxt)

    def special(at, current):
        if at != pc:
            return None
        reads, _ = insn.roles(retail.name, retail.ops)
        more, _ = insn.roles(mutant.name, mutant.ops)
        if any(current[r] for r in reads | more):
            raise ValueError("the mutated instruction runs again on a differing input")
        after = [a | b for a, b in zip(current, taint)]
        for register in wrote | writes:
            after[register] = taint[register]
        return after
    try:
        trace = _follow(by_pc, entry, ones, state, work, special, loop_back, indirect, result_observed,
                        certain_ones(body, entry, literal, indirect))
    except ValueError:
        return None
    tail = "" if result_observed else " (The function is void: a2 at its return is not a result.)"
    return (f"Rule R3 (differing-bits-die). Facts: {first}. Followed along every path from the mutated instruction, the differing "
            f"bits reach no branch condition, address, stored value, call or result before they are shifted out, masked or "
            f"overwritten: " + "; ".join(trace) + "." + tail)


def prove_mutation(body, entry, mutation, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None, outgoing=None):
    """The argument for one mutant of the gate (a row of sweep.mutations), or None: an instruction
    or immediate mutant by prove, a literal mutant by prove_literal (then rule R6), a data byte by rule R9 only (no
    domain limit applies to it).  The row's "context" (sweep.prover_context) carries what rules R6 to R9 need."""
    context = mutation.get("context")
    if mutation["kind"] in ("instruction", "immediate"):
        mutant = insn.decode_at(bytes.fromhex(mutation["replacement"]) + b"\0\0", 0, mutation["pc"])
        return prove(body, entry, mutation["pc"], mutant, literal, indirect, result_observed, entry_ones, call_ones, outgoing,
                     context)
    if mutation["kind"] == "literal":
        old = lambda ones, calls: prove_literal(body, entry, mutation["uses"], mutation["value"], mutation["new"], literal, indirect,
                                                result_observed, ones, calls)
        found = old(entry_ones, call_ones)
        if found or context is None or unmodelled_call(body) or any(one.name in insn.WINDOW_MOVES for one in body):
            return found
        if any(limit is None or old(*limit) for limit in context.get("limits", [None])):
            return None                               # R3 classifies it under a domain limit: that stays as it is
        return prove_literal2(body, entry, mutation["uses"], mutation["value"], mutation["new"], literal, indirect,
                              result_observed, entry_ones, call_ones, context)
    if mutation["kind"] == "data" and entry_ones is None and call_ones is None:
        return prove_unread(body, entry, mutation, literal, indirect, context)
    return None


# ---- R4: the same result for every value the registers can hold ------------------------------------------------
TOP = (0, M32)
RANGE_COMBINATIONS = 65536
RANGE_CHANGES = 600


def _signed(value):
    return value - (1 << 32) if value >> 31 else value


def evaluate(one, values):
    """What a register computation or a conditional branch does for the given register values:
    ("write", register, value), ("branch", taken), or None for an instruction this rule does not run."""
    name, ops = one.name, one.ops
    get = lambda register: values[register]
    if name in ("movi", "movi.n"):
        return ("write", ops[0], ops[1] & M32)
    if name == "mov.n":
        return ("write", ops[0], get(ops[1]))
    if name == "extui":
        return ("write", ops[0], (get(ops[1]) >> ops[2]) & ((1 << ops[3]) - 1))
    if name == "sext":
        low = get(ops[1]) & ((2 << ops[2]) - 1)
        return ("write", ops[0], (low | (M32 & ~((2 << ops[2]) - 1))) if low >> ops[2] else low)
    if name == "slli":
        return ("write", ops[0], (get(ops[1]) << ops[2]) & M32)
    if name == "srli":
        return ("write", ops[0], get(ops[1]) >> ops[2])
    if name == "srai":
        return ("write", ops[0], (_signed(get(ops[1])) >> ops[2]) & M32)
    if name in ("addi", "addi.n", "addmi"):
        return ("write", ops[0], (get(ops[1]) + ops[2]) & M32)
    if name in ("add", "add.n"):
        return ("write", ops[0], (get(ops[1]) + get(ops[2])) & M32)
    if name == "sub":
        return ("write", ops[0], (get(ops[1]) - get(ops[2])) & M32)
    if name in ("addx2", "addx4", "addx8"):
        return ("write", ops[0], ((get(ops[1]) << {"2": 1, "4": 2, "8": 3}[name[-1]]) + get(ops[2])) & M32)
    if name in ("subx2", "subx4", "subx8"):
        return ("write", ops[0], ((get(ops[1]) << {"2": 1, "4": 2, "8": 3}[name[-1]]) - get(ops[2])) & M32)
    if name == "and":
        return ("write", ops[0], get(ops[1]) & get(ops[2]))
    if name == "or":
        return ("write", ops[0], get(ops[1]) | get(ops[2]))
    if name == "xor":
        return ("write", ops[0], get(ops[1]) ^ get(ops[2]))
    if name in ("min", "max"):
        pick = min if name == "min" else max
        return ("write", ops[0], pick(_signed(get(ops[1])), _signed(get(ops[2]))) & M32)
    if name in ("minu", "maxu"):
        return ("write", ops[0], (min if name == "minu" else max)(get(ops[1]), get(ops[2])))
    if name in ("beqz", "beqz.n"):
        return ("branch", get(ops[0]) == 0)
    if name in ("bnez", "bnez.n"):
        return ("branch", get(ops[0]) != 0)
    if name == "bltz":
        return ("branch", _signed(get(ops[0])) < 0)
    if name == "bgez":
        return ("branch", _signed(get(ops[0])) >= 0)
    if name == "beqi":
        return ("branch", get(ops[0]) == ops[1] & M32)
    if name == "bnei":
        return ("branch", get(ops[0]) != ops[1] & M32)
    if name == "bltui":
        return ("branch", get(ops[0]) < ops[1] & M32)
    if name == "bgeui":
        return ("branch", get(ops[0]) >= ops[1] & M32)
    if name == "blti":
        return ("branch", _signed(get(ops[0])) < ops[1])
    if name == "bgei":
        return ("branch", _signed(get(ops[0])) >= ops[1])
    if name == "beq":
        return ("branch", get(ops[0]) == get(ops[1]))
    if name == "bne":
        return ("branch", get(ops[0]) != get(ops[1]))
    if name == "bltu":
        return ("branch", get(ops[0]) < get(ops[1]))
    if name == "bgeu":
        return ("branch", get(ops[0]) >= get(ops[1]))
    if name == "blt":
        return ("branch", _signed(get(ops[0])) < _signed(get(ops[1])))
    if name == "bge":
        return ("branch", _signed(get(ops[0])) >= _signed(get(ops[1])))
    if name == "bbci":
        return ("branch", not get(ops[0]) >> ops[1] & 1)
    if name == "bbsi":
        return ("branch", bool(get(ops[0]) >> ops[1] & 1))
    return None


def _range_after(one, before, literal, call_ones):
    """The intervals after one instruction (not a branch refinement)."""
    name, ops = one.name, one.ops
    after = list(before)
    _, writes = insn.roles(name, ops)
    if name in insn.CALLS:
        for register in range(8 if name in CALL8 else 0, 16):
            after[register] = TOP
        if name in CALL8 and call_ones and one.pc in call_ones:
            after[10] = (0, call_ones[one.pc])        # every value in the domain has its ones inside the mask
        return after
    lo, hi = TOP
    source = before[ops[1]] if name in ("mov.n", "extui", "srli", "srai", "slli", "addi", "addi.n", "addmi") else TOP
    if name in ("movi", "movi.n"):
        lo = hi = ops[1] & M32
    elif name == "l32r":
        word = literal(ops[1])                    # None: a word the code does not fix (a relocated literal): any value
        if word is not None:
            lo = hi = word & M32
    elif name == "l8ui":
        lo, hi = 0, 0xFF
    elif name == "l16ui":
        lo, hi = 0, 0xFFFF
    elif name == "mov.n":
        lo, hi = source
    elif name == "extui":
        width = (1 << ops[3]) - 1
        lo, hi = (source if ops[2] == 0 and source[1] <= width else (0, min(width, source[1] >> ops[2])))
    elif name == "srli":
        lo, hi = source[0] >> ops[2], source[1] >> ops[2]
    elif name == "srai" and source[1] < 0x80000000:
        lo, hi = source[0] >> ops[2], source[1] >> ops[2]
    elif name == "slli" and source[1] << ops[2] <= M32:
        lo, hi = source[0] << ops[2], source[1] << ops[2]
    elif name in ("addi", "addi.n", "addmi") and source[0] + ops[2] >= 0 and source[1] + ops[2] <= M32:
        lo, hi = source[0] + ops[2], source[1] + ops[2]
    elif name in ("add", "add.n") and before[ops[1]][1] + before[ops[2]][1] <= M32:
        lo, hi = before[ops[1]][0] + before[ops[2]][0], before[ops[1]][1] + before[ops[2]][1]
    elif name == "sub" and before[ops[1]][0] >= before[ops[2]][1]:
        lo, hi = before[ops[1]][0] - before[ops[2]][1], before[ops[1]][1] - before[ops[2]][0]
    elif name == "and":
        lo, hi = 0, min(before[ops[1]][1], before[ops[2]][1])
    elif name in ("or", "xor"):
        lo, hi = 0, (1 << max(before[ops[1]][1].bit_length(), before[ops[2]][1].bit_length())) - 1
    elif name in CMOVES:
        lo, hi = min(before[ops[0]][0], before[ops[1]][0]), max(before[ops[0]][1], before[ops[1]][1])
    for register in writes:
        after[register] = (lo, hi)
    return after


def _refine(one, after, taken):
    """`after` with what this outcome of the branch `one` says about the registers it compares; None if the
    outcome cannot happen for any value in the intervals."""
    name, ops = one.name, one.ops
    out = list(after)

    def keep(register, lo, hi):
        lo, hi = max(lo, out[register][0]), min(hi, out[register][1])
        if lo > hi:
            return False
        out[register] = (lo, hi)
        return True

    def differs(register, value):                 # the register is not `value`: an end point can be dropped
        lo, hi = out[register]
        if lo == hi == value:
            return False
        out[register] = (lo + (lo == value), hi - (hi == value))
        return True

    first = ops[0]
    small = lambda register: out[register][1] < 0x80000000
    if name in ("beqz", "beqz.n", "bnez", "bnez.n"):
        equal = taken == (name in ("beqz", "beqz.n"))
        ok = keep(first, 0, 0) if equal else differs(first, 0)
    elif name in ("beqi", "bnei"):
        equal = taken == (name == "beqi")
        ok = keep(first, ops[1] & M32, ops[1] & M32) if equal else differs(first, ops[1] & M32)
    elif name in ("bltui", "bgeui") or (name in ("blti", "bgei") and small(first) and 0 <= ops[1]):
        below, bound = taken == (name in ("bltui", "blti")), ops[1] & M32
        ok = (bound > 0 and keep(first, 0, bound - 1)) if below else keep(first, bound, M32)
    elif name in ("beq", "bne"):
        equal, second = taken == (name == "beq"), ops[1]
        if equal:
            lo, hi = max(out[first][0], out[second][0]), min(out[first][1], out[second][1])
            ok = keep(first, lo, hi) and keep(second, lo, hi)
        else:
            ok = True
            if out[second][0] == out[second][1]:
                ok = differs(first, out[second][0])
            elif out[first][0] == out[first][1]:
                ok = differs(second, out[first][0])
    elif name in ("bltu", "bgeu") or (name in ("blt", "bge") and small(first) and small(ops[1])):
        below, second = taken == (name in ("bltu", "blt")), ops[1]
        if below:                                  # first < second
            ok = out[second][1] > 0 and keep(first, 0, out[second][1] - 1) and keep(second, out[first][0] + 1, M32)
        else:                                      # first >= second
            ok = keep(first, out[second][0], M32) and keep(second, 0, out[first][1])
    else:
        ok = True
    return out if ok else None


def ranges(body, entry, literal, indirect=(), entry_ones=None, call_ones=None):
    return _cached("ranges", lambda: _ranges(body, entry, literal, indirect, entry_ones, call_ones),
                   body, entry, literal, indirect, entry_ones, call_ones)


LOOP_SPECIAL = ("lcount", "lbeg", "lend")         # a body that writes these special registers has no loop fact


def loop_facts(body, entry, indirect=()):
    """{pc of a loop/loopnez/loopgtz: (count register, kind, first pc of the body, end, {induction register:
    (step, pc of its addi)})} for each zero-overhead loop whose body [start, end) has the shape rule R4's loop
    clause needs: decoded, its only bytes that are not instructions following a jump or a return; no call, loop instruction, indirect jump, write of LCOUNT/LBEG/LEND,
    or branch or jump back to an address in the body at or before itself; reached from outside only through the
    loop instruction (no other edge into the body, an indirect jump's included, and not the function entry); the only loop
    instruction that ends there; and the count register not written in the body.  An induction register (not
    a1) is written in the body by exactly one instruction, an addi or addi.n of itself and a constant."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    ends = collections.Counter(one.ops[-1] for one in body if one.name in insn.LOOPS)
    out = {}
    for head in body:
        if head.name not in insn.LOOPS:
            continue
        count, start, end = head.ops[0], head.pc + head.size, head.ops[-1]
        if ends[end] != 1 or end <= start or start <= entry < end:
            continue
        inside, at = [], start
        while at < end:
            one = by_pc.get(at)
            if one is None and inside and (inside[-1].name == "j" or inside[-1].name in insn.RETURNS):
                one = next((by_pc[later] for later in sorted(by_pc) if at < later < end), None)   # padding after a jump
            if one is None or one.name is None:
                break
            inside.append(one)
            at = one.pc + one.size
        if at != end:
            continue
        ok, writers = True, {}
        for one in inside:
            name = one.name
            if (name in insn.CALLS or name in insn.LOOPS or name == "jx"
                    or (name.split(".", 1)[0] in ("wsr", "xsr") and name.split(".", 1)[-1] in LOOP_SPECIAL)):
                ok = False
                break
            if (name in insn.BRANCHES or name == "j") and start <= one.ops[-1] <= one.pc:
                ok = False                         # an inner loop made of a branch: the iteration is not one pass
                break
            for register in insn.roles(name, one.ops)[1]:
                writers.setdefault(register, []).append(one)
        if not ok or count in writers:
            continue
        outside = (one for one in body if not start <= one.pc < end and one.name is not None)
        if any(start <= nxt < end and not (one is head and nxt == start)
               for one in outside for nxt in successors(one, loop_back, indirect)):
            continue
        steps = {}
        for register, ones in writers.items():
            if register == 1 or len(ones) != 1:
                continue
            one = ones[0]
            if one.name in ("addi", "addi.n") and one.ops[0] == one.ops[1] == register:
                steps[register] = (one.ops[2], one.pc)
        out[head.pc] = (count, head.name, start, end, steps)
    return out


def loop_bound(fact, count_range, init, target):
    """The interval rule R4's loop clause gives an induction register on an edge into `target`, from the count
    register's interval and the register's interval `init` just before the loop instruction; None where there
    is no fact; "never" where no run takes the edge (no iteration is left)."""
    _, kind, start, end, _ = fact
    step, at = init[1]
    lo, hi = init[0]
    c_lo, c_hi = count_range
    if kind == "loop" and c_lo < 1:
        return None                                # a count of 0 runs the body 2^32 times
    if kind == "loopgtz" and (c_lo < 1 or c_hi >= 0x80000000):
        return None
    most = c_hi - 1 if start <= target <= at else c_hi       # increments done before `target` in this pass
    if most < 0:
        return "never"
    low, high = lo + min(0, step * most), hi + max(0, step * most)
    if low < 0 or high > M32:
        return None                                # it could wrap
    return (low, high)


def _loop_clamp(facts, where, before_loop, source, target, values, change, kind=tuple):
    """`values` (a list) narrowed on the edge source -> target by every loop fact whose loop instruction or body
    holds `source` (and, for a target in the body, every fact of that loop, `where` gives the loops of a pc).
    `before_loop(pc)`: the state just before a loop instruction (None: not reached yet); `change(old, bound)`:
    the narrowed value.  False where no run takes the edge."""
    for head in where.get(source, ()):
        count, _, start, end, steps = facts[head]
        prior = before_loop(head)
        if prior is None:
            continue
        for register, step in steps.items():
            if not isinstance(prior[1][register], kind):
                continue                               # not an interval just before the loop: no fact
            bound = loop_bound(facts[head], prior[0][count], (prior[1][register], step), target)
            if bound == "never":
                return False
            if bound is not None:
                values[register] = change(values[register], bound)
    return True


def _loop_places(facts):
    """({pc: [loop instructions whose instruction or body holds it]}, {loop instruction: [pcs of its body]})."""
    where, inside = {}, {}
    for head, (_, _, start, end, _) in facts.items():
        where.setdefault(head, []).append(head)
        inside[head] = list(range(start, end))
        for at in range(start, end):
            where.setdefault(at, []).append(head)
    return where, inside


def _ranges(body, entry, literal, indirect=(), entry_ones=None, call_ones=None):
    """{pc: [(lo, hi) for a0..a15]} before each instruction: an interval of unsigned 32-bit values that holds
    every value the register can have there in a retail run (see the statement of rule R4)."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    facts = loop_facts(body, entry, indirect)
    where, inside = _loop_places(facts)
    first = [TOP] * 16
    for register, mask in (entry_ones or {}).items():
        first[register] = (0, mask & M32)
    state, changes, work = {entry: first}, {}, [entry]
    before_loop = lambda head: (state[head], state[head]) if head in state else None

    def narrow(old, bound):
        lo, hi = max(old[0], bound[0]), min(old[1], bound[1])
        return (lo, hi) if lo <= hi else None

    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        after = _range_after(one, state[pc], literal, call_ones)
        fall = pc + one.size
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            edge = after
            if one.name in insn.BRANCHES and one.ops[-1] != fall and nxt in (fall, one.ops[-1]):
                edge = _refine(one, after, nxt == one.ops[-1])
                if edge is None:
                    continue                       # this outcome cannot happen
            if pc in where:
                edge = list(edge)
                if not _loop_clamp(facts, where, before_loop, pc, nxt, edge, narrow) or None in edge:
                    continue                       # no run takes this edge (no iteration left, or outside the loop bound)
            if nxt not in state:
                state[nxt] = list(edge)
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)
                continue
            merged = [(min(a[0], b[0]), max(a[1], b[1])) for a, b in zip(state[nxt], edge)]
            if merged != state[nxt]:
                changes[nxt] = changes.get(nxt, 0) + 1
                if changes[nxt] > RANGE_CHANGES:   # still growing: give up on the registers that grew
                    merged = [new if new == old else TOP for old, new in zip(state[nxt], merged)]
                    if nxt in where and nxt not in facts:            # in a loop body: every edge in obeys the loop bound
                        _loop_clamp(facts, where, before_loop, nxt, nxt, merged, lambda old, bound: narrow(old, bound) or bound)
                state[nxt] = merged
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)   # a loop's bound changed: its body again
    return state


def prove_range(body, entry, pc, mutant, literal, indirect=(), entry_ones=None, call_ones=None):
    """Rule R4: the argument text, or None.  Retail and mutant are run on every combination of the values
    their input registers can hold just before the instruction."""
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name is None or mutant.name is None or unmodelled_call(body):
        return None
    if {retail.name, mutant.name} == {"loop", "loopnez"} and retail.ops == mutant.ops:
        # the two differ only for a count of 0: loopnez then skips the body, loop runs it 2^32 times
        known = ranges(body, entry, literal, indirect, entry_ones, call_ones).get(pc)
        count = retail.ops[0]
        if known is None or known[count][0] < 1:
            return None
        return (f"Rule R4 (same-over-range). Facts: before the instruction a{count} in [{known[count][0]:#x}, {known[count][1]:#x}] "
                f"(interval dataflow), so the count is never 0, and `{retail.text.split(', 0x4038')[0]}` and "
                f"`{mutant.text.split(', 0x4038')[0]}` {LOOP_CLAUSE}.")
    reads = sorted(insn.roles(retail.name, retail.ops)[0] | insn.roles(mutant.name, mutant.ops)[0])
    probe = {register: 0 for register in range(16)}
    if evaluate(retail, probe) is None or evaluate(mutant, probe) is None:
        return None
    if evaluate(retail, probe)[0] == "branch" and (evaluate(mutant, probe)[0] != "branch" or retail.ops[-1] != mutant.ops[-1]):
        return None
    known = ranges(body, entry, literal, indirect, entry_ones, call_ones).get(pc)
    if known is None:
        return None
    count = 1
    for register in reads:
        count *= known[register][1] - known[register][0] + 1
        if count > RANGE_COMBINATIONS:
            return None

    def combinations(position, values):
        if position == len(reads):
            yield values
            return
        register = reads[position]
        for value in range(known[register][0], known[register][1] + 1):
            values[register] = value
            yield from combinations(position + 1, values)

    for values in combinations(0, dict(probe)):
        if evaluate(retail, values) != evaluate(mutant, values):
            return None
    held = ", ".join(f"a{register} in [{known[register][0]:#x}, {known[register][1]:#x}]" for register in reads) or "no register is read"
    what = "go the same way" if evaluate(retail, probe)[0] == "branch" else "write the same value to the same register"
    return (f"Rule R4 (same-over-range). Facts: before the instruction {held} (interval dataflow); for each of the {count} "
            f"combination(s) of those values `{retail.text.split(', 0x4038')[0]}` and `{mutant.text.split(', 0x4038')[0]}` {what}.")


# ---- R5: a store to a dead slot of the body's own frame --------------------------------------------------------
WIDTHS = {"l8ui": 1, "l16ui": 2, "l16si": 2, "l32i": 4, "l32i.n": 4, "s8i": 1, "s16i": 2, "s32i": 4, "s32i.n": 4}
ANY = "any"                     # a frame address whose offset is not one of a few constants
FRAME_OFFSETS = 16              # more distinct offsets than this in one register: any offset
SAVE_AREAS = 32                 # the top of a windowed-ABI frame: extra save area (a4..a7 at call8), then base save area
ADDS = ("addi", "addi.n", "addmi")
QUIET = frozenset("nop nop.n memw extw isync rsync esync dsync entry j".split())


def frame(body, entry, indirect=()):
    return _cached("frame", lambda: _frame(body, entry, indirect), body, entry, None, indirect, None, None)


def _frame(body, entry, indirect=()):
    """What the body does with its own stack frame, by a forward dataflow of the registers that may hold a
    frame address a1 + k (a1 itself is k = 0):
      size      N of `entry a1, N` (None: the body does not start with entry)
      fixed     no instruction after entry writes a1
      escapes   [(pc, how)]: a frame address is stored, passed in a10..a15 at a call, returned in a2, the target
                of a call, or read by an instruction that is not followed
      loads, stores   {pc: (offsets or ANY, width)}: the frame bytes a load or store may access, through a1 or
                through a copy of it; offsets is a frozenset of the constants k may be
      unknown   pcs that are not decoded, and calls other than call8/callx8
    Followed: addi/addi.n/addmi (k moves), mov.n and `or r, s, s` (copies), conditional moves (either value);
    any other instruction that reads a frame address and writes a register leaves ANY in it."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    first = by_pc.get(entry)
    facts = dict(size=first.ops[1] if first is not None and first.name == "entry" else None, fixed=True,
                 escapes=[], escaped=None, loads={}, stores={}, unknown=[])
    escapes, unknown, escaped = set(), set(), [None]          # escaped[0]: the offsets an escaped address may have (or ANY)

    def join(a, b):
        if a is None or b is None:
            return a if b is None else b
        if a == ANY or b == ANY or len(a | b) > FRAME_OFFSETS:
            return ANY
        return a | b

    def note(table, pc, offsets, width):
        have = table.get(pc)
        table[pc] = (join(have[0], offsets) if have else offsets, width)

    state, work = {entry: (None,) * 16}, [entry]
    while work:
        pc = work.pop()
        one, current = by_pc.get(pc), state[pc]
        if one is None or one.name is None:
            unknown.add(pc)
            continue
        name, ops = one.name, one.ops
        get = lambda register: frozenset((0,)) if register == 1 else current[register]
        moved = lambda held, by: held if held in (None, ANY) else frozenset(k + by for k in held)
        after = list(current)
        reads, writes = insn.roles(name, ops)
        if 1 in writes and not (pc == entry and name == "entry"):
            facts["fixed"] = False
        if name in LOADS:
            if get(ops[1]) is not None:
                note(facts["loads"], pc, moved(get(ops[1]), ops[2]), WIDTHS[name])
            after[ops[0]] = None
        elif name in STORES:
            if get(ops[1]) is not None:
                note(facts["stores"], pc, moved(get(ops[1]), ops[2]), WIDTHS[name])
            if get(ops[0]) is not None:
                escapes.add((pc, "stored"))
                escaped[0] = join(escaped[0], get(ops[0]))
        elif name in insn.CALLS:
            if name not in CALL8:
                unknown.add(pc)
            for register in range(10, 16):
                if get(register) is not None:
                    escapes.add((pc, f"passed in a{register}"))
                    escaped[0] = join(escaped[0], get(register))
            if any(get(register) is not None for register in _regs(one)):
                escapes.add((pc, "a call target"))
                escaped[0] = ANY
            for register in range(8 if name in CALL8 else 0, 16):
                after[register] = None
        elif name in insn.RETURNS:
            if get(2) is not None:
                escapes.add((pc, "returned in a2"))
                escaped[0] = join(escaped[0], get(2))
        elif name in ADDS:
            after[ops[0]] = moved(get(ops[1]), ops[2])
        elif name == "mov.n" or (name == "or" and len(ops) == 3 and ops[1] == ops[2]):
            after[ops[0]] = get(ops[1])
        elif name in CMOVES:
            after[ops[0]] = join(get(ops[0]), get(ops[1]))
        elif name in insn.BRANCHES or name in insn.LOOPS or name in QUIET:
            pass                                      # comparing an address gives none away
        else:
            touched = any(get(register) is not None for register in reads)
            if touched and not writes:
                escapes.add((pc, "read by an instruction that is not followed"))
                escaped[0] = ANY
            for register in writes:
                after[register] = ANY if touched else None
        after[1] = None                               # a1 is not tracked: it is the frame itself (k = 0)
        after = tuple(after)
        for nxt in successors(one, loop_back, indirect):
            merged = after if nxt not in state else tuple(join(a, b) for a, b in zip(state[nxt], after))
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    facts["escapes"], facts["unknown"], facts["escaped"] = sorted(escapes), sorted(unknown), escaped[0]
    return facts


FRAME_BOUND_CHANGES = RANGE_CHANGES   # an offset interval still growing at a join after this many changes: any offset


def frame_bounds(body, entry, literal, indirect=()):
    """{pc: (lo, hi) or ANY}: for every load or store whose address may be a frame address a1 + k, an interval of
    the signed offsets k it may have (round 9, indexed frame accesses).  A forward dataflow like `frame`, in which
    a register holds None (no frame address), an interval of offsets, or ANY.  a1 is [0, 0]; addi/addi.n/addmi
    move both ends; mov.n, `or r, s, s` copy; a conditional move joins both candidates; add/add.n of a frame
    address and a register that holds none adds that register's interval from the R4 interval dataflow
    (`ranges`) just before the instruction; addx2/addx4/addx8 with the frame address as the added operand adds
    the other operand's interval shifted left; sub of such a register from a frame address subtracts it.  Two
    frame addresses combined, any other instruction that reads a frame address and writes a register, and an
    interval still growing at a join after FRAME_BOUND_CHANGES changes give ANY.  At a join the smallest
    interval that holds both is taken.  An access whose address register is ANY is ANY: it has no bound."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    known = ranges(body, entry, literal, indirect)
    facts = loop_facts(body, entry, indirect)
    where, inside = _loop_places(facts)
    out = {}

    def before_loop(head):                            # the count from the interval dataflow, the offset from this one
        if head not in state or head not in known:
            return None
        return known[head], [held if isinstance(held, tuple) else None for held in state[head]]

    def narrow(old, bound):                           # a frame address moved by the loop's addi: within the bound
        if old is None:
            return None
        if old == ANY:
            return bound
        lo, hi = max(old[0], bound[0]), min(old[1], bound[1])
        return (lo, hi) if lo <= hi else False

    def join(a, b):
        if a is None or b is None:
            return a if b is None else b
        if a == ANY or b == ANY:
            return ANY
        return (min(a[0], b[0]), max(a[1], b[1]))

    state, changes, work = {entry: (None,) * 16}, {}, [entry]
    while work:
        pc = work.pop()
        one, current = by_pc.get(pc), state[pc]
        if one is None or one.name is None:
            continue                                  # frame() reports it as unknown: incoming_stack_words gives None
        name, ops = one.name, one.ops
        get = lambda register: (0, 0) if register == 1 else current[register]
        value = lambda register: (known.get(pc) or [TOP] * 16)[register]     # an unsigned interval of a non-frame register
        moved = lambda held, lo, hi: held if held in (None, ANY) else (held[0] + lo, held[1] + hi)
        after = list(current)
        reads, writes = insn.roles(name, ops)
        if name in LOADS or name in STORES:
            if get(ops[1]) is not None:
                at = moved(get(ops[1]), ops[2], ops[2])
                out[pc] = join(out.get(pc), at)
            if name in LOADS:
                after[ops[0]] = None
        elif name in insn.CALLS:
            for register in range(8 if name in CALL8 else 0, 16):
                after[register] = None
        elif name in ADDS:
            after[ops[0]] = moved(get(ops[1]), ops[2], ops[2])
        elif name == "mov.n" or (name == "or" and len(ops) == 3 and ops[1] == ops[2]):
            after[ops[0]] = get(ops[1])
        elif name in CMOVES:
            after[ops[0]] = join(get(ops[0]), get(ops[1]))
        elif name in ("add", "add.n", "sub", "addx2", "addx4", "addx8"):
            base, index, shift = ops[2], ops[1], {"addx2": 1, "addx4": 2, "addx8": 3}.get(name, 0)
            if name in ("add", "add.n") and get(ops[2]) is None:
                base, index = ops[1], ops[2]
            if name == "sub":
                base, index = ops[1], ops[2]
            if get(base) is None and get(index) is None:
                after[ops[0]] = None
            elif get(base) in (None, ANY) or get(index) is not None:
                after[ops[0]] = ANY                       # a scaled or a subtracted frame address, two frame addresses
            else:
                lo, hi = value(index)
                after[ops[0]] = (moved(get(base), -hi, -lo) if name == "sub" else moved(get(base), lo << shift, hi << shift))
        elif name in insn.BRANCHES or name in insn.LOOPS or name in QUIET or name in insn.RETURNS:
            pass
        else:
            touched = any(get(register) is not None for register in reads)
            for register in writes:
                after[register] = ANY if touched else None
        after[1] = None                               # a1 itself is [0, 0] through get()
        for nxt in successors(one, loop_back, indirect):
            edge = after
            if pc in where:
                edge = list(after)
                if not _loop_clamp(facts, where, before_loop, pc, nxt, edge, narrow, tuple) or False in edge:
                    continue                          # no run takes this edge
            if nxt not in state:
                state[nxt] = tuple(edge)
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)
                continue
            merged = tuple(join(a, b) for a, b in zip(state[nxt], edge))
            if merged != state[nxt]:
                changes[nxt] = changes.get(nxt, 0) + 1
                if changes[nxt] > FRAME_BOUND_CHANGES:
                    merged = tuple(new if new == old else (None if new is None else ANY) for old, new in zip(state[nxt], merged))
                    if nxt in where and nxt not in facts:
                        merged = list(merged)
                        _loop_clamp(facts, where, before_loop, nxt, nxt, merged, lambda old, bound: narrow(old, bound) or old, tuple)
                        merged = tuple(merged)
                state[nxt] = merged
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)
    return out


def incoming_stack_words(body, entry, indirect=(), own_locals=False, literal=None):
    """How many argument words above its own frame (its caller's outgoing-argument area) this callee's code can
    access: 0 for a function that takes its arguments in registers only.  None where the code does not show it:
    it does not start with entry, changes or gives away its stack pointer (a variadic function does), or has an
    instruction or call this file does not model.  `own_locals` (the fixtures' stack-argument comparison, round
    8; rule R5 keeps the strict form): an address that is given away is no obstacle while every offset it may
    have is a constant below the top of the callee's own frame, that is, the address of one of its own locals
    and not of its incoming arguments.  With `own_locals` and `literal` (the body's literal words, None for one
    the code does not fix; round 9), a frame access whose offset is not one of a few constants (an index added
    to a1) is no obstacle where frame_bounds proves every byte it can touch lies in [a1, a1 + N) for `entry a1, N`:
    it then reads none of the incoming arguments, and the count is what the constant-offset accesses show."""
    facts = frame(body, entry, indirect)
    if facts["size"] is None or not facts["fixed"] or facts["unknown"]:
        return None
    if facts["escapes"]:
        gone = facts["escaped"]
        if not own_locals or gone is None or gone == ANY or any(offset >= facts["size"] or offset < 0 for offset in gone):
            return None
    accesses = list(facts["loads"].items()) + list(facts["stores"].items())
    if any(offsets == ANY for _, (offsets, _) in accesses):
        if not own_locals or literal is None:
            return None
        bounds = frame_bounds(body, entry, literal, indirect)
        for pc, (offsets, width) in accesses:
            if offsets != ANY:
                continue
            bound = bounds.get(pc)
            if bound is None or bound == ANY or bound[0] < 0 or bound[1] + width > facts["size"]:
                return None                           # not confined to the callee's own frame
    words = 0
    for _, (offsets, width) in accesses:
        if offsets == ANY:
            continue                                  # confined to [a1, a1 + N) above
        for offset in offsets:
            if offset + width > facts["size"]:
                words = max(words, (offset + width - facts["size"] + 3) // 4)
    return words


def prove_frame(body, entry, pc, mutant, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None, outgoing=None):
    """Rule R5: the argument text, or None.  `outgoing`: the bytes of the outgoing-argument area, None if not
    known (then only a body without calls can be proven)."""
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name not in WIDTHS or mutant.name not in WIDTHS or unmodelled_call(body):
        return None
    if retail.ops[1] != 1 or mutant.ops[1] != 1 or not (retail.name in STORES or mutant.name in STORES):
        return None
    if retail.ops[0] == 1 or mutant.ops[0] == 1 or retail.size != mutant.size:
        return None                                   # it would store the stack pointer, or load into it; or it is not a replacement in place
    facts = frame(body, entry, indirect)
    size = facts["size"]
    if size is None or not facts["fixed"] or facts["escapes"] or facts["unknown"]:
        return None
    calls = any(one.name in insn.CALLS for one in body)
    if calls and outgoing is None:
        return None
    floor = outgoing if calls else 0
    written = sorted({(one.ops[2], WIDTHS[one.name]) for one in (retail, mutant) if one.name in STORES})
    low, high = min(offset for offset, _ in written), max(offset + width for offset, width in written)
    if low < floor or high > size - SAVE_AREAS:
        return None
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    seen, work, checked = set(), list(successors(retail, loop_back, indirect)), 0
    while work:
        at = work.pop()
        if at in seen:
            continue
        seen.add(at)
        one = by_pc.get(at)
        if one is None or one.name is None:
            return None
        if at in facts["loads"]:
            offsets, width = facts["loads"][at]
            if offsets == ANY or any(offset < start + length and start < offset + width for offset in offsets for start, length in written):
                return None                           # a later load reads a byte in which the two runs differ
            checked += 1
        work.extend(successors(one, loop_back, indirect))
    taint = [0] * 16
    for one in (retail, mutant):
        if one.name in LOADS:
            taint[one.ops[0]] = M32
    trace = []
    if any(taint):
        ones = possible_ones(body, entry, literal, indirect, entry_ones, call_ones)
        state, work = {}, []
        for nxt in successors(retail, loop_back, indirect):
            state[nxt] = list(taint)
            work.append(nxt)

        def special(at, current):
            if at != pc:
                return None
            if any(current[register] for one in (retail, mutant) for register in _regs(one)):
                raise ValueError("the mutated instruction runs again on a differing register")
            return [a | b for a, b in zip(current, taint)]
        try:
            trace = _follow(by_pc, entry, ones, state, work, special, loop_back, indirect, result_observed,
                            certain_ones(body, entry, literal, indirect))
        except ValueError:
            return None
    show = lambda one: one.text.split(", 0x4038")[0]
    spans = ", ".join(f"[{offset:#x}, {offset + width:#x})" for offset, width in written)
    area = (f"the body makes no call, so it has no outgoing-argument area" if not calls else
            f"the outgoing-argument area is [0x0, {floor:#x}) (the stack-argument words its callees can access)")
    text = (f"Rule R5 (dead-frame-store). Facts: `entry a1, {size}`; a1 is not written again and no frame address is stored, "
            f"passed, returned or computed with (whole body); `{show(retail)}` and `{show(mutant)}` differ in the frame bytes "
            f"{spans} they store; {area}, and the save areas are [{size - SAVE_AREAS:#x}, {size:#x}), so those bytes are the "
            f"function's own locals; none of the {checked} frame load(s) that can run after the instruction overlaps them.")
    if any(taint):
        register = next(r for r in range(16) if taint[r])
        tail = "" if result_observed else " (The function is void: a2 at its return is not a result.)"
        text += (f" a{register}, which only the load form writes, differs in every bit; followed along every path it reaches no "
                 f"branch condition, address, stored value, call or result before it is overwritten: "
                 + ("; ".join(trace) or "no instruction reads it") + "." + tail)
    return text


# ==== Round 11: rules R6 to R9 ===================================================================================
# Every one of them is tried only where rules R1 to R5 give no argument (prove, prove_literal and prove_mutation
# call them last), so no argument those rules give changes.  R6 and R7 read a second forward dataflow (`facts`)
# that keeps, per register, an interval that may wrap (signed or unsigned) and the possible and certain ones;
# R1 to R5 never read it.
SAR = 16                                   # index of the shift-amount register in the facts and in R6's state
TWO32, B31 = 1 << 32, 1 << 31
WORD = (0, M32, M32, 0)                    # any value: [0, 2^32 - 1], possible ones all, certain ones none
SAR_ANY = (0, 63, 63, 0)                   # SAR is 6 bits wide (wsr.sar keeps bits 0..5)


def _arc(lo, hi):
    """The canonical interval of the 32-bit words {x mod 2^32 : lo <= x <= hi}: unsigned (0 <= lo <= hi < 2^32)
    where the words do not wrap from 2^32 - 1 to 0, else signed (-2^31 <= lo < 0 <= hi < 2^31), else any value."""
    if hi - lo >= M32:
        return 0, M32
    low = lo % TWO32
    high = low + (hi - lo)
    if high <= M32:
        return low, high
    if low - TWO32 >= -B31 and high - TWO32 < B31:
        return low - TWO32, high - TWO32
    return 0, M32


def unsigned_view(fact):
    """(lo, hi) as unsigned values, or None where the interval wraps through 0."""
    return (fact[0], fact[1]) if fact[0] >= 0 else None


def signed_view(fact):
    """(lo, hi) as signed values, or None where the interval wraps through 2^31."""
    lo, hi = fact[0], fact[1]
    if lo < 0 or hi < B31:
        return lo, hi
    if lo >= B31:
        return lo - TWO32, hi - TWO32
    return None


def fact(lo, hi, may=M32, must=0):
    """One register fact (lo, hi, possible ones, certain ones), each part narrowed by the others; None where no
    value has all of them (the code there cannot run)."""
    may, must = may & M32, must & M32
    if must & ~may:
        return None
    lo, hi = _arc(lo, hi)
    if lo >= 0:                                           # an unsigned value has its certain ones and no other ones
        lo, hi = max(lo, must), min(hi, may)
        if lo > hi:
            return None
        spread = (lo ^ hi).bit_length()                   # bits above the highest bit in which lo and hi differ: fixed
        fixed = lo >> spread << spread
        must |= fixed
        may &= fixed | ((1 << spread) - 1)
    return lo, hi, may, must


def exact(value):
    value &= M32
    return (value, value, value, value)


def known_bits(one_fact):
    """(mask of the bits that are the same in every value, their values)."""
    known = (one_fact[3] | ~one_fact[2]) & M32
    return known, one_fact[3] & known


def join_facts(a, b):
    if a is None or b is None:
        return a if b is None else b
    candidates = []
    ua, ub = unsigned_view(a), unsigned_view(b)
    if ua and ub:
        candidates.append((min(ua[0], ub[0]), max(ua[1], ub[1])))
    sa, sb = signed_view(a), signed_view(b)
    if sa and sb:
        candidates.append((min(sa[0], sb[0]), max(sa[1], sb[1])))
    lo, hi = min(candidates, key=lambda c: c[1] - c[0]) if candidates else (0, M32)
    return fact(lo, hi, a[2] | b[2], a[3] & b[3])


def _meet(one_fact, lo, hi, signed):
    """The fact narrowed to the values in [lo, hi] (signed or unsigned numbers); None if none is left."""
    view = signed_view(one_fact) if signed else unsigned_view(one_fact)
    if view is not None:
        low, high = max(view[0], lo), min(view[1], hi)
        return fact(low, high, one_fact[2], one_fact[3]) if low <= high else None
    # the interval wraps in this view: it is two pieces
    a, b = one_fact[0], one_fact[1]
    pieces = ([(0, b), (a + TWO32, M32)] if not signed else [(a, B31 - 1), (-B31, b - TWO32)])
    kept = [(max(x, lo), min(y, hi)) for x, y in pieces if max(x, lo) <= min(y, hi)]
    if not kept:
        return None
    if len(kept) == 1:
        return fact(kept[0][0], kept[0][1], one_fact[2], one_fact[3])
    return one_fact


def _low_known(a):
    """How many of the lowest bits are known in every value of the fact."""
    known = known_bits(a)[0]
    count = 0
    while count < 32 and known >> count & 1:
        count += 1
    return count


def _trailing_zeros(a):
    count = 0
    while count < 32 and not a[2] >> count & 1:
        count += 1
    return count


def _shift_left(a, amount):
    if amount >= 32:
        return exact(0)
    u, s = unsigned_view(a), signed_view(a)
    if u and u[1] << amount <= M32:
        lo, hi = u[0] << amount, u[1] << amount
    elif s and -B31 <= s[0] << amount and s[1] << amount < B31:
        lo, hi = s[0] << amount, s[1] << amount
    else:
        lo, hi = 0, M32
    return fact(lo, hi, a[2] << amount, a[3] << amount)


def _shift_right(a, amount, arithmetic):
    if amount >= 32:
        amount = 31 if arithmetic else 32
        if not arithmetic:
            return exact(0)
    fill = M32 & ~(M32 >> amount)
    may = (a[2] >> amount) | (fill if arithmetic and a[2] >> 31 else 0)
    must = (a[3] >> amount) | (fill if arithmetic and a[3] >> 31 else 0)
    if arithmetic:
        s = signed_view(a)
        lo, hi = (s[0] >> amount, s[1] >> amount) if s else (-(B31 >> amount), (B31 >> amount) - 1)
    else:
        u = unsigned_view(a)
        lo, hi = (u[0] >> amount, u[1] >> amount) if u else (0, M32 >> amount)
    return fact(lo, hi, may, must)


def _sum(a, b, negate=False):
    """a + b (a - b with negate) of two facts."""
    lo, hi = (a[0] - b[1], a[1] - b[0]) if negate else (a[0] + b[0], a[1] + b[1])
    low = min(_low_known(a), _low_known(b))
    mask = (1 << low) - 1
    value = ((a[3] - b[3]) if negate else (a[3] + b[3])) & mask
    return fact(lo, hi, value | (M32 & ~mask), value)


def _product(a, b):
    corners = [x * y for x in (a[0], a[1]) for y in (b[0], b[1])]
    zeros = min(32, _trailing_zeros(a) + _trailing_zeros(b))
    return fact(min(corners), max(corners), M32 & ~((1 << zeros) - 1), 0)


def _sar_values(sar):
    u = unsigned_view(sar)
    if u is None or u[1] > 63 or u[1] - u[0] > 63:
        return range(0, 64)
    return [value for value in range(u[0], u[1] + 1) if value & sar[3] == sar[3] and not value & ~sar[2]]


def _by_sar(name, a, sar):
    """sll, srl or sra of the fact `a` by every value SAR may hold (xtemu: sll shifts left by 32 - SAR, srl and sra
    right by SAR, with 0 <= SAR <= 63)."""
    out = None
    for amount in _sar_values(sar):
        if name == "sll":
            if amount > 32:
                return WORD                       # a negative shift: not modelled
            got = _shift_left(a, 32 - amount)
        else:
            got = _shift_right(a, amount, name == "sra")
        out = join_facts(out, got)
    return out or WORD


def _rodata_value(base, offset, width, rodata):
    """The value a load of `width` bytes reads at base + offset, where base is one known value and every byte is
    pinned read-only data (`rodata` {address: byte}); else None."""
    if not rodata or base[0] != base[1]:
        return None
    address = (base[0] + offset) & M32
    found = [rodata.get(address + i) for i in range(width)]
    if None in found:
        return None
    return int.from_bytes(bytes(found), "little")


ROD_INDEX = 256                         # at most this many base values for a load from read-only data by an index


def _rodata_values(base, offset, width, rodata):
    """Every value a load of `width` bytes can read at base + offset where base has an unsigned interval of at most
    ROD_INDEX values and every address it can name is pinned read-only data; else None.  (Every address counts,
    aligned or not: the S3 loads from an unaligned data address without an exception, XCHAL_UNALIGNED_LOAD_EXCEPTION
    is 0.)"""
    view = unsigned_view(base)
    if not rodata or view is None or view[1] - view[0] >= ROD_INDEX:
        return None
    values = set()
    for value in range(view[0], view[1] + 1):
        if value & base[3] != base[3] or value & ~base[2]:
            continue
        got = _rodata_value((value, value), offset, width, rodata)
        if got is None:
            return None
        values.add(got)
    return values or None


def fact_of(one, st, literal, rodata=None, opaque=None, bases=None):
    """{register: fact} for what one instruction writes (SAR is register 16), given the facts before it.  `opaque`:
    the addresses of literal words that hold addresses (relocated): what such an l32r loads is any value, since the
    fixture's layout is not the firmware's.  `bases` {register: address}: registers that hold a known address of
    pinned read-only data here (rodata_bases), the only bases a read-only load is read through when `opaque` is given."""
    name, ops = one.name, one.ops
    _, writes = insn.roles(name, ops)
    g = lambda register: st[register]
    out = None
    if name in ("movi", "movi.n"):
        out = exact(ops[1])
    elif name == "l32r":
        word = literal(ops[1])
        out = WORD if word is None or (opaque is not None and ops[1] in opaque) else exact(word)
    elif name in LOADS:
        base = exact(bases[ops[1]]) if bases and ops[1] in bases else None if opaque is not None else g(ops[1])
        found = _rodata_values(base, ops[2], WIDTHS[name], rodata) if base is not None else None
        if found:
            for value in found:
                out = join_facts(out, exact(value | (0xFFFF0000 if name == "l16si" and value & 0x8000 else 0)))
        else:
            out = {"l8ui": fact(0, 0xFF, 0xFF), "l16ui": fact(0, 0xFFFF, 0xFFFF), "l16si": fact(-0x8000, 0x7FFF)}.get(name, WORD)
    elif name == "mov.n" or (name == "or" and ops[1] == ops[2]):
        out = g(ops[1])
    elif name == "extui":
        source, shift, mask = g(ops[1]), ops[2], (1 << ops[3]) - 1
        u = unsigned_view(source)
        if u and shift == 0 and u[1] <= mask:
            lo, hi = u
        else:
            lo, hi = 0, min(mask, u[1] >> shift) if u else mask
        out = fact(lo, hi, (source[2] >> shift) & mask, (source[3] >> shift) & mask)
    elif name == "sext":
        source, bit = g(ops[1]), ops[2]
        low, top = (2 << bit) - 1, M32 & ~((2 << bit) - 1)
        s = signed_view(source)
        lo, hi = s if s and -(1 << bit) <= s[0] and s[1] < (1 << bit) else (-(1 << bit), (1 << bit) - 1)
        out = fact(lo, hi, (source[2] & low) | (top if source[2] >> bit & 1 else 0), (source[3] & low) | (top if source[3] >> bit & 1 else 0))
    elif name == "clamps":
        source, bit = g(ops[1]), ops[2]
        floor, ceiling = -(1 << bit), (1 << bit) - 1
        s = signed_view(source)
        if s and floor <= s[0] and s[1] <= ceiling:
            out = source
        elif s:
            out = fact(min(max(s[0], floor), ceiling), max(min(s[1], ceiling), floor))
        else:
            out = fact(floor, ceiling)
    elif name == "slli":
        out = _shift_left(g(ops[1]), ops[2])
    elif name == "srli":
        out = _shift_right(g(ops[1]), ops[2], False)
    elif name == "srai":
        out = _shift_right(g(ops[1]), ops[2], True)
    elif name in ("sll", "srl", "sra"):
        out = _by_sar(name, g(ops[1]), g(SAR))
    elif name == "and":
        a, b = g(ops[1]), g(ops[2])
        highs = [view[1] for view in (unsigned_view(a), unsigned_view(b)) if view]
        out = fact(0, min(highs) if highs else M32, a[2] & b[2], a[3] & b[3])
    elif name in ("or", "xor"):
        a, b = g(ops[1]), g(ops[2])
        ua, ub = unsigned_view(a), unsigned_view(b)
        top = (1 << max(ua[1].bit_length(), ub[1].bit_length())) - 1 if ua and ub else M32
        if name == "or":
            out = fact(max(ua[0], ub[0]) if ua and ub else 0, top, a[2] | b[2], a[3] | b[3])
        else:
            (ka, va), (kb, vb) = known_bits(a), known_bits(b)
            known = ka & kb
            out = fact(0, top, (~known | (va ^ vb)) & M32, known & (va ^ vb))
    elif name in ("add", "add.n", "sub"):
        out = _sum(g(ops[1]), g(ops[2]), name == "sub")
    elif name in ("addi", "addi.n", "addmi"):
        out = _sum(g(ops[1]), exact(ops[2]))
    elif name in ("addx2", "addx4", "addx8", "subx2", "subx4", "subx8"):
        out = _sum(_shift_left(g(ops[1]), {"2": 1, "4": 2, "8": 3}[name[-1]]), g(ops[2]), name.startswith("sub"))
    elif name == "neg":
        a = g(ops[1])
        out = fact(-a[1], -a[0])
    elif name == "abs":
        s = signed_view(g(ops[1]))
        if s is None:
            out = fact(0, B31)
        elif s[0] >= 0:
            out = fact(s[0], s[1])
        elif s[1] < 0:
            out = fact(-s[1], -s[0])
        else:
            out = fact(0, max(-s[0], s[1]))
    elif name in ("min", "max", "minu", "maxu"):
        a, b = g(ops[1]), g(ops[2])
        view = signed_view if name in ("min", "max") else unsigned_view
        va, vb = view(a), view(b)
        floor, ceiling = (-B31, B31 - 1) if name in ("min", "max") else (0, M32)
        pick = min if name in ("min", "minu") else max
        if va and vb:
            out = fact(pick(va[0], vb[0]), pick(va[1], vb[1]))
        elif va or vb:                                   # min is at most, max at least, the known operand
            known = va or vb
            out = fact(floor, known[1]) if pick is min else fact(known[0], ceiling)
        else:
            out = WORD
    elif name == "mull":
        out = _product(g(ops[1]), g(ops[2]))
    elif name in ("mulsh", "muluh"):
        view = signed_view if name == "mulsh" else unsigned_view
        va, vb = view(g(ops[1])), view(g(ops[2]))
        if va and vb:
            corners = [x * y for x in va for y in vb]
            out = fact(min(corners) >> 32, max(corners) >> 32)
        else:
            out = WORD
    elif name in ("nsa", "nsau"):
        out = fact(0, 32)
    elif name in ("salt", "saltu"):
        out = fact(0, 1)
    elif name in CMOVES:
        out = join_facts(g(ops[0]), g(ops[1]))
    result = {register: out or WORD for register in writes}
    if name in ("ssr", "ssl", "ssa8l", "ssa8b"):
        source = g(ops[0])
        u = unsigned_view(source)
        field = 31 if name in ("ssr", "ssl") else 3
        lo, hi = u if u and u[1] <= field else (0, field)
        if name == "ssr":
            result[SAR] = fact(lo, hi, source[2] & 31, source[3] & 31)
        elif name == "ssl":
            result[SAR] = fact(32 - hi, 32 - lo)
        elif name == "ssa8l":
            result[SAR] = fact(8 * lo, 8 * hi)
        else:
            result[SAR] = fact(32 - 8 * hi, 32 - 8 * lo)
    elif name == "ssai":
        result[SAR] = exact(ops[0])
    elif name.split(".", 1)[0] in ("wsr", "xsr") and name.endswith(".sar"):
        result[SAR] = SAR_ANY
    return result


def refine_facts(one, st, taken):
    """The facts on one outcome of the branch `one` (a list of 17); None where no value allows that outcome."""
    name, ops = one.name, one.ops
    out = list(st)

    def put(register, new):
        if new is None:
            return False
        out[register] = new
        return True

    def not_value(register, value):                       # drop an end point that is `value`
        a = out[register]
        if a[0] == a[1] and a[0] & M32 == value:
            return False
        lo, hi = a[0], a[1]
        lo += (lo & M32) == value
        hi -= (hi & M32) == value
        return put(register, fact(lo, hi, a[2], a[3]))

    first = ops[0]
    ok = True
    if name in ("beqz", "beqz.n", "bnez", "bnez.n", "beqi", "bnei"):
        value = 0 if name.startswith(("beqz", "bnez")) else ops[1] & M32
        equal = taken == name.startswith(("beqz", "beqi"))
        ok = put(first, _meet(out[first], value, value, False)) if equal else not_value(first, value)
    elif name in ("bltz", "bgez"):
        below = taken == (name == "bltz")
        ok = put(first, _meet(out[first], -B31, -1, True) if below else _meet(out[first], 0, B31 - 1, True))
    elif name in ("bltui", "bgeui"):
        below, bound = taken == (name == "bltui"), ops[1] & M32
        ok = (bound > 0 and put(first, _meet(out[first], 0, bound - 1, False))) if below else put(first, _meet(out[first], bound, M32, False))
    elif name in ("blti", "bgei"):
        below, bound = taken == (name == "blti"), ops[1]
        ok = (bound > -B31 and put(first, _meet(out[first], -B31, bound - 1, True))) if below else put(first, _meet(out[first], bound, B31 - 1, True))
    elif name in ("bbci", "bbsi"):
        bit = 1 << ops[1]
        clear = taken == (name == "bbci")
        a = out[first]
        ok = put(first, fact(a[0], a[1], a[2] & ~bit, a[3]) if clear else fact(a[0], a[1], a[2], a[3] | bit))
    elif name in ("bnone", "bany"):
        second = ops[1]
        if taken == (name == "bnone"):                    # first & second == 0
            for this, other in ((first, second), (second, first)):
                if out[other][0] == out[other][1]:
                    a = out[this]
                    ok = ok and put(this, fact(a[0], a[1], a[2] & ~out[other][0], a[3]))
    elif name in ("beq", "bne"):
        second = ops[1]
        if taken == (name == "beq"):
            a, b = out[first], out[second]
            for signed in (False, True):
                view = (signed_view if signed else unsigned_view)(b)
                if view and ok:
                    ok = put(first, _meet(out[first], view[0], view[1], signed))
                view = (signed_view if signed else unsigned_view)(out[first])
                if view and ok:
                    ok = put(second, _meet(out[second], view[0], view[1], signed))
            if ok:
                may, must = out[first][2] & out[second][2], out[first][3] | out[second][3]
                ok = put(first, fact(out[first][0], out[first][1], may, must)) and put(second, fact(out[second][0], out[second][1], may, must))
        else:
            if out[second][0] == out[second][1]:
                ok = not_value(first, out[second][0] & M32)
            elif out[first][0] == out[first][1]:
                ok = not_value(second, out[first][0] & M32)
    elif name in ("bltu", "bgeu", "blt", "bge"):
        second, signed = ops[1], name in ("blt", "bge")
        view = signed_view if signed else unsigned_view
        floor, ceiling = (-B31, B31 - 1) if signed else (0, M32)
        below = taken == (name in ("bltu", "blt"))
        a, b = view(out[first]), view(out[second])
        if below:                                         # first < second
            if b:
                ok = b[1] > floor and put(first, _meet(out[first], floor, b[1] - 1, signed))
            if a and ok:
                ok = a[0] < ceiling and put(second, _meet(out[second], a[0] + 1, ceiling, signed))
        else:                                             # first >= second
            if b:
                ok = put(first, _meet(out[first], b[0], ceiling, signed))
            if a and ok:
                ok = put(second, _meet(out[second], floor, a[1], signed))
    return out if ok else None


def _after_facts(one, st, literal, rodata, call_ones, opaque=None, bases=None):
    after = list(st)
    if one.name in insn.CALLS:
        for register in range(8 if one.name in CALL8 else 0, 16):
            after[register] = WORD
        if one.name in CALL8 and call_ones and one.pc in call_ones:
            after[10] = fact(0, call_ones[one.pc], call_ones[one.pc], 0)
        after[SAR] = SAR_ANY                              # a callee may change SAR
        return after
    for register, value in fact_of(one, st, literal, rodata, opaque, bases).items():
        after[register] = value
    return after


def rodata_bases(body, entry, literal, indirect=(), rodata=None):
    """{pc: {register: address}} before each instruction: the register holds that address of pinned read-only data
    on every path (rules R6, R7).  Made by an l32r whose word is such an address; addi, addi.n and addmi add their
    constant; mov.n and `or r, s, s` copy; any other write and a call (for what it can change) end it; a join keeps
    what both sides agree on.  The address is the fixture's, but it is used only to find the pinned bytes."""
    return _cached(("bases", tuple(sorted((rodata or {}).items()))), lambda: _rodata_bases(body, entry, literal, indirect, rodata),
                   body, entry, literal, indirect, None, None)


def _rodata_bases(body, entry, literal, indirect, rodata):
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    state, work = {entry: {}}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        held, name, ops = state[pc], one.name, one.ops
        _, writes = insn.roles(name, ops)
        if name in insn.CALLS:
            writes = set(range(8 if name in CALL8 else 0, 16))
        new = None
        if name == "l32r":
            word = literal(ops[1])
            new = word if word is not None and word in (rodata or {}) else None
        elif name in ADDS and ops[1] in held:
            new = (held[ops[1]] + ops[2]) & M32
        elif (name == "mov.n" or (name == "or" and ops[1] == ops[2])) and ops[1] in held:
            new = held[ops[1]]
        after = {r: v for r, v in held.items() if r not in writes}
        if new is not None and writes:
            after[next(iter(writes))] = new
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            merged = after if nxt not in state else {r: v for r, v in state[nxt].items() if after.get(r) == v}
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return state


def facts(body, entry, literal, indirect=(), entry_ones=None, call_ones=None, rodata=None, opaque=None):
    key = (tuple(sorted((rodata or {}).items())), None if opaque is None else tuple(sorted(opaque)))
    return _cached(("facts",) + key, lambda: _facts(body, entry, literal, indirect, entry_ones, call_ones, rodata, opaque),
                   body, entry, literal, indirect, entry_ones, call_ones)


def _facts(body, entry, literal, indirect=(), entry_ones=None, call_ones=None, rodata=None, opaque=None):
    """{pc: [fact for a0..a15, SAR]} before each instruction (rules R6 and R7): a forward dataflow over the retail
    body, joined by the smallest interval that holds both and OR / AND of the possible / certain ones."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    loops = loop_facts(body, entry, indirect)
    where, inside = _loop_places(loops)
    first = [WORD] * 16 + [SAR_ANY]
    for register, mask in (entry_ones or {}).items():
        first[register] = fact(0, mask & M32, mask & M32, 0)
    state, changes, work = {entry: first}, {}, [entry]
    bases = rodata_bases(body, entry, literal, indirect, rodata) if rodata else {}

    def unsigned_list(st):
        return [unsigned_view(one_fact) or (0, M32) for one_fact in st[:16]]
    before_loop = lambda head: (unsigned_list(state[head]), unsigned_list(state[head])) if head in state else None

    def narrow(old, bound):
        return _meet(old, bound[0], bound[1], False)

    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        after = _after_facts(one, state[pc], literal, rodata, call_ones, opaque, bases.get(pc))
        fall = pc + one.size
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            edge = after
            if one.name in insn.BRANCHES and one.ops[-1] != fall and nxt in (fall, one.ops[-1]):
                edge = refine_facts(one, after, nxt == one.ops[-1])
                if edge is None:
                    continue
            if pc in where:
                edge = list(edge)
                if not _loop_clamp(loops, where, before_loop, pc, nxt, edge, narrow) or None in edge:
                    continue
            if nxt not in state:
                state[nxt] = list(edge)
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)
                continue
            merged = [join_facts(a, b) for a, b in zip(state[nxt], edge)]
            if merged != state[nxt]:
                changes[nxt] = changes.get(nxt, 0) + 1
                if changes[nxt] > RANGE_CHANGES:          # still growing: the intervals that grew become any value
                    merged = [new if new == old else fact(0, M32, new[2], new[3]) for old, new in zip(state[nxt], merged)]
                    if nxt in where and nxt not in loops:
                        _loop_clamp(loops, where, before_loop, nxt, nxt, merged,
                                    lambda old, bound: narrow(old, bound) or fact(bound[0], bound[1]))
                state[nxt] = merged
                work.append(nxt)
                work.extend(at for at in inside.get(nxt, ()) if at in state)
    return state


# ---- R7: the same result for every value the facts allow ----------------------------------------------------------
def evaluate2(one, values):
    """`evaluate` (rule R4) and, for rule R7, also clamps, neg, abs, mull, mulsh, muluh, the SAR instructions and the
    shifts by SAR, with xtemu's semantics; values[16] is SAR.  ("write", register, value) with register 16 for SAR,
    ("branch", taken), or None."""
    found = evaluate(one, values)
    if found is not None:
        return found
    name, ops = one.name, one.ops
    get = lambda register: values[register]
    if name == "clamps":
        return ("write", ops[0], max(-(1 << ops[2]), min((1 << ops[2]) - 1, _signed(get(ops[1])))) & M32)
    if name == "neg":
        return ("write", ops[0], -get(ops[1]) & M32)
    if name == "abs":
        return ("write", ops[0], abs(_signed(get(ops[1]))) & M32)
    if name == "mull":
        return ("write", ops[0], get(ops[1]) * get(ops[2]) & M32)
    if name == "mulsh":
        return ("write", ops[0], (_signed(get(ops[1])) * _signed(get(ops[2]))) >> 32 & M32)
    if name == "muluh":
        return ("write", ops[0], (get(ops[1]) * get(ops[2])) >> 32 & M32)
    if name == "ssr":
        return ("write", SAR, get(ops[0]) & 31)
    if name == "ssl":
        return ("write", SAR, 32 - (get(ops[0]) & 31))
    if name == "ssai":
        return ("write", SAR, ops[0])
    if name == "ssa8l":
        return ("write", SAR, (get(ops[0]) & 3) * 8)
    if name == "ssa8b":
        return ("write", SAR, 32 - (get(ops[0]) & 3) * 8)
    if name in ("sll", "srl", "sra"):
        sar = get(SAR)
        if name == "sll":
            return None if sar > 32 else ("write", ops[0], (get(ops[1]) << (32 - sar)) & M32)
        if name == "srl":
            return ("write", ops[0], get(ops[1]) >> sar & M32)
        return ("write", ops[0], (_signed(get(ops[1])) >> sar) & M32)
    if name in ("bltz.n", "bgez.n"):
        return None
    return None


def _reads2(one):
    reads = set(insn.roles(one.name, one.ops)[0])
    if one.name in ("sll", "srl", "sra", "src"):
        reads.add(SAR)
    return reads


def _values_of(one_fact):
    """Every 32-bit value the fact allows, or None where there are more than RANGE_COMBINATIONS."""
    lo, hi, may, must = one_fact
    free = may & ~must
    if hi - lo + 1 <= RANGE_COMBINATIONS:
        return [x & M32 for x in range(lo, hi + 1) if (x & M32) & must == must and not (x & M32) & ~may]
    if bin(free).count("1") <= 16:
        positions = [bit for bit in range(32) if free >> bit & 1]
        out = []
        for chosen in range(1 << len(positions)):
            value = must
            for index, bit in enumerate(positions):
                if chosen >> index & 1:
                    value |= 1 << bit
            if _meet(one_fact, value, value, False) is not None:
                out.append(value)
        return out
    return None


def _show_fact(register, one_fact):
    name = "SAR" if register == SAR else f"a{register}"
    s = signed_view(one_fact)
    if s and s[0] < 0:
        interval = f"[{s[0]}, {s[1]}] (signed)"
    else:
        interval = f"[{one_fact[0]:#x}, {one_fact[1]:#x}]"
    return f"{name} in {interval}, possible ones {one_fact[2]:#x}, certain ones {one_fact[3]:#x}"


def prove_range2(body, entry, pc, mutant, literal, indirect=(), entry_ones=None, call_ones=None, rodata=None, opaque=()):
    """Rule R7: the argument text, or None."""
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name is None or mutant.name is None or unmodelled_call(body):
        return None
    probe = {register: 0 for register in range(17)}
    first, second = evaluate2(retail, probe), evaluate2(mutant, probe)
    if first is None or second is None or first[0] != second[0]:
        return None
    if first[0] == "branch" and retail.ops[-1] != mutant.ops[-1]:
        return None
    known = facts(body, entry, literal, indirect, entry_ones, call_ones, rodata, frozenset(opaque)).get(pc)
    if known is None:
        return None
    reads = sorted(_reads2(retail) | _reads2(mutant))
    choices, count = [], 1
    for register in reads:
        values = _values_of(known[register])
        if values is None:
            return None
        count *= len(values)
        if count > RANGE_COMBINATIONS:
            return None
        choices.append(values)

    def combinations(position, values):
        if position == len(reads):
            yield values
            return
        for value in choices[position]:
            values[reads[position]] = value
            yield from combinations(position + 1, values)

    for values in combinations(0, dict(probe)):
        a, b = evaluate2(retail, values), evaluate2(mutant, values)
        if a is None or a != b:
            return None
    held = "; ".join(_show_fact(register, known[register]) for register in reads) or "no register is read"
    what = "go the same way" if first[0] == "branch" else "write the same value to the same register"
    return (f"Rule R7 (same-over-range-2). Facts: before the instruction {held} (wrapping-interval and bit dataflow); for each of "
            f"the {count} value combination(s) they allow `{retail.text.split(', 0x4038')[0]}` and "
            f"`{mutant.text.split(', 0x4038')[0]}` {what}.")


# ---- R6: differing bits die, with the facts dataflow and more clauses -------------------------------------------
ZERO_TESTS = frozenset(("beqz", "bnez", "beqz.n", "bnez.n"))
PURE2 = PURE | frozenset("clamps mulsh muluh".split())


def _lowest(mask):
    return (mask & -mask).bit_length() - 1 if mask else 32


def _step2(one, taint, witness, before, reads_at, result_observed, used):
    """Rule R6's step: (differing bits, witnesses) after one instruction; ValueError where a differing bit matters.
    `taint[r]`: the bits of register r (16: SAR) that may differ between the runs.  `witness[r]`: bits that are 1
    in both runs whenever r differs (all ones where r does not differ).  `before`: the retail facts before the
    instruction.  `reads_at`: {pc of a call8/callx8: number of argument registers its callee can read}."""
    name, ops = one.name, one.ops
    out, wit = list(taint), list(witness)

    def fail(why):
        raise ValueError(f"{one.pc:#x} `{one.text}`: {why}")

    def set_(register, mask, w=0):
        out[register] = mask & M32
        wit[register] = M32 if not out[register] else w & M32

    if name is None:
        fail("an instruction xtemu does not model")
    regs = _regs(one)
    if name in insn.CALLS:
        if name not in CALL8:
            fail("a call whose window is not modelled")
        if any(taint[r] for r in regs) or taint[SAR]:
            fail("a call target or SAR differs")
        count = reads_at.get(one.pc)
        live = range(10, 16) if count is None else range(10, 10 + min(count, 6))
        if any(taint[r] for r in live):
            fail("an argument register the callee can read differs")
        if any(taint[10:16]):
            used.add("dead-argument")
            used.add(("call", one.pc, count, tuple(r for r in range(10, 16) if taint[r])))
        for register in (8, 9):                           # the callee's a0 and a1: the same in both runs
            set_(register, 0)
        return out, wit                                   # a10..a15: kept, or written by the callee alike in both runs
    if name in insn.BRANCHES and name in ZERO_TESTS and taint[ops[0]]:
        if not witness[ops[0]]:
            fail("a zero test of a register that may be zero in one run only")
        used.add("zero-test")
        return out, wit
    if name in CMOVES and taint[ops[2]]:
        condition = ops[2]
        if name in ("moveqz", "movnez") and witness[condition]:
            used.add("zero-test")
        elif name in ("movltz", "movgez") and not taint[condition] >> 31:
            pass
        else:
            fail("a conditional move decided by a differing bit")
        set_(ops[0], taint[ops[0]] | taint[ops[1]], witness[ops[0]] & witness[ops[1]])
        return out, wit
    if name in CMOVES:
        set_(ops[0], taint[ops[0]] | taint[ops[1]], witness[ops[0]] & witness[ops[1]])
        return out, wit
    if name in ("ssr", "ssl", "ssa8l", "ssa8b"):
        field = 31 if name in ("ssr", "ssl") else 3
        set_(SAR, M32 if taint[ops[0]] & field else 0)
        return out, wit
    if name == "ssai":
        set_(SAR, 0)
        return out, wit
    if name.split(".", 1)[0] in ("wsr", "xsr", "rsr") and name.endswith(".sar"):
        if name.startswith("rsr"):
            set_(ops[0], taint[SAR])
            return out, wit
        if taint[ops[0]] & 63 or (name.startswith("xsr") and taint[SAR]):
            fail("SAR is written from a differing register")
        return out, wit
    if name in ("sll", "srl", "sra", "src"):
        if taint[SAR]:
            fail("a shift by a differing SAR")
        if not any(taint[r] for r in regs[1:]):
            set_(ops[0], 0)
            return out, wit
        if name == "src":
            set_(ops[0], M32)
            return out, wit
        t, mask = taint[ops[1]], 0
        amounts = _sar_values(before[SAR])
        for amount in amounts:
            if name == "sll":
                if amount > 32:
                    fail("sll by more than 32 is not modelled")
                mask |= (t << (32 - amount)) & M32
            elif amount >= 32 and name == "srl":
                continue
            else:
                amount = min(amount, 31) if name == "sra" else amount
                mask |= (t >> amount) | ((M32 & ~(M32 >> amount)) if name == "sra" and t >> 31 else 0)
        used.add("shift-by-sar")
        set_(ops[0], mask)
        return out, wit
    if name == "sext" and taint[ops[1]]:
        t, bit = taint[ops[1]], ops[2]
        low, top = (2 << bit) - 1, M32 & ~((2 << bit) - 1)
        w = witness[ops[1]]
        set_(ops[0], (t & low) | (top if t >> bit & 1 else 0), (w & low) | (top if w >> bit & 1 else 0))
        return out, wit
    if name == "mull" and any(taint[r] for r in regs[1:]):
        lows = []
        for this, other in ((ops[1], ops[2]), (ops[2], ops[1])):
            if taint[this]:
                zeros = 0 if taint[other] else _trailing_zeros(before[other])
                lows.append(_lowest(taint[this]) + zeros)
        low = min(lows)
        if low >= 32:
            used.add("product-zeros")
        set_(ops[0], M32 & ~((1 << min(low, 32)) - 1))
        return out, wit
    if name in ("mov.n",) or (name == "or" and ops[1] == ops[2]):
        set_(ops[0], taint[ops[1]], witness[ops[1]])
        return out, wit
    if name == "extui" and taint[ops[1]]:
        mask = (1 << ops[3]) - 1
        set_(ops[0], (taint[ops[1]] >> ops[2]) & mask, (witness[ops[1]] >> ops[2]) & mask)
        return out, wit
    if name in ("slli", "srli") and taint[ops[1]]:
        shift = (lambda x: (x << ops[2]) & M32) if name == "slli" else (lambda x: x >> ops[2])
        set_(ops[0], shift(taint[ops[1]]), shift(witness[ops[1]]))
        return out, wit
    if name in ("and", "or") and any(taint[r] for r in regs[1:]):
        a, b = ops[1], ops[2]
        may = lambda r: before[r][2] | taint[r]
        if name == "and":
            mask = (taint[a] & may(b)) | (taint[b] & may(a))
            w = (witness[a] & before[b][3]) if not taint[b] else (witness[b] & before[a][3]) if not taint[a] else 0
        else:
            fixed = (before[a][3] & ~taint[a]) | (before[b][3] & ~taint[b])
            mask = (taint[a] | taint[b]) & ~fixed
            w = (witness[a] | before[b][3]) if not taint[b] else (witness[b] | before[a][3]) if not taint[a] else 0
        set_(ops[0], mask, w)
        return out, wit
    after = _step(one, taint[:16], [f[2] for f in before[:16]], result_observed, [f[3] for f in before[:16]])
    written = insn.roles(name, ops)[1]
    for register in range(16):
        if after[register] != taint[register] or register in written:
            wit[register] = M32 if not after[register] else 0
        out[register] = after[register]
    return out, wit


def _follow2(by_pc, entry, known, starts, special, loop_back, indirect, result_observed, reads_at, used):
    """_follow for rule R6: states are (differing bits, witnesses) of 17 registers; join by OR and AND."""
    state, work, trace = {}, [], []

    def push(nxt, taint, wit):
        if nxt in state:
            old_t, old_w = state[nxt]
            taint = [a | b for a, b in zip(old_t, taint)]
            wit = [a & b for a, b in zip(old_w, wit)]
            if (taint, wit) == state[nxt]:
                return
        state[nxt] = (list(taint), list(wit))
        work.append(nxt)
    for nxt, taint, wit in starts:
        push(nxt, taint, wit)
    while work:
        at = work.pop()
        one = by_pc.get(at)
        taint, wit = state[at]
        if not any(taint):
            continue
        if one is None:
            raise ValueError(f"{at:#x}: control leaves the decoded body with a differing register")
        before = known.get(at)
        if before is None:
            continue                                      # no retail run reaches it
        if taint[0] or taint[1]:
            raise ValueError(f"{at:#x}: a0 or a1 differs")
        after = special(at, taint, wit)
        if after is None:
            after = _step2(one, taint, wit, before, reads_at, result_observed, used)
        if after[0][0] or after[0][1]:
            raise ValueError(f"{at:#x}: a0 or a1 differs")
        if after[0] != taint and len(trace) < 12:
            names = lambda r: "SAR" if r == SAR else f"a{r}"
            changed = ", ".join(f"{names(r)} {taint[r]:#x}->{after[0][r]:#x}" for r in range(17) if taint[r] != after[0][r])
            trace.append(f"{at - entry:#x} `{one.text.split(', 0x4038')[0]}`: {changed}")
        for nxt in successors(one, loop_back, indirect):
            push(nxt, after[0], after[1])
    return trace


def _frame_slot_ok(body, entry, indirect, base, offset, width):
    """A load of `width` bytes at a1 + offset touches only the body's own frame, which is ordinary RAM: a1 is the
    entry stack pointer throughout, the body starts with `entry a1, N`, and [offset, offset + width) lies in
    [0, N) at an offset that is a multiple of the width (a1 is 16-byte aligned by the windowed ABI)."""
    if base != 1:
        return False
    frame_facts = frame(body, entry, indirect)
    size = frame_facts["size"]
    return (size is not None and frame_facts["fixed"] and offset % width == 0 and 0 <= offset and offset + width <= size)


def _start_bits(body, entry, retail, mutant, before, literal, indirect, rodata, opaque=None, bases=None):
    """(differing bits per register, witnesses, [clause names], the first fact's text) right after the mutated
    instruction, or None where R6 has no start for this pair."""
    taint, wit = [0] * 17, [M32] * 17
    _, wrote = insn.roles(retail.name, retail.ops)
    _, writes = insn.roles(mutant.name, mutant.ops)
    if retail.name in STORES and mutant.name in STORES:
        # (store-same-value) the same bytes at the same address: the value registers agree in the stored bits
        if retail.ops[1:] != mutant.ops[1:] or WIDTHS[retail.name] != WIDTHS[mutant.name]:
            return None
        width = STORES[retail.name]
        a, b = before[retail.ops[0]], before[mutant.ops[0]]
        (ka, va), (kb, vb) = known_bits(a), known_bits(b)
        if (ka & kb & width) != width or (va ^ vb) & width:
            return None
        return taint, wit, ["store-same-value"], (
            f"`{retail.text}` and `{mutant.text}` store to the same address, and the stored bits {width:#x} of a{retail.ops[0]} "
            f"and a{mutant.ops[0]} are known and equal ({va & width:#x}): both write the same bytes")
    loads = retail.name in LOADS and mutant.name in LOADS
    if loads:
        if retail.ops[1:] != mutant.ops[1:]:
            return None
        narrow, wide = sorted((WIDTHS[retail.name], WIDTHS[mutant.name]))
        base = exact(bases[retail.ops[1]]) if bases and retail.ops[1] in bases else before[retail.ops[1]] if opaque is None else WORD
        pinned = (base[0] == base[1] and retail.ops[2] % wide == 0 and (base[0] + retail.ops[2]) % wide == 0 and
                  _rodata_value(base, retail.ops[2], wide, rodata) is not None)
        if narrow != wide and not pinned and not _frame_slot_ok(body, entry, indirect, retail.ops[1], retail.ops[2], wide):
            return None
        if wrote != writes:
            for register in wrote | writes:
                taint[register], wit[register] = M32, 0
            return taint, wit, ["load-width"], (f"the two loads read the same bytes into different registers (" +
                                                ", ".join(f"a{r}" for r in sorted(wrote | writes)) + "), each may differ in every bit")
        register = retail.ops[0]
        differ = M32 & ~((1 << (8 * narrow)) - 1) if narrow != wide else M32 & ~0xFFFF
        if narrow == wide and {retail.name, mutant.name} != {"l16ui", "l16si"}:
            return None
        if pinned:                                    # both loads read pinned read-only bytes: their values are known
            (ka, va), (kb, vb) = (known_bits(fact_of(one, before, literal, rodata, opaque, bases)[register]) for one in (retail, mutant))
            differ &= M32 & ~(ka & kb & ~(va ^ vb))
        taint[register] = differ
        where = ("" if narrow == wide else
                 f"a{retail.ops[1]} holds the address {base[0]:#x} and the wider load reads only pinned read-only bytes there, aligned; " if pinned else
                 f"a1 + {retail.ops[2]} lies in the body's own frame (`entry a1, {frame(body, entry, indirect)['size']}`, "
                 f"a1 never written again), so the wider load reads only frame bytes, aligned; ")
        return taint, [M32 if not t else 0 for t in taint], ["load-width"], (
            f"{where}`{retail.text}` and `{mutant.text}` agree in the low {8 * narrow} bits: a{register} may differ in {differ:#x}")
    if retail.name not in PURE2 or mutant.name not in PURE2 or len(wrote) != 1 or len(writes) != 1:
        return None
    if wrote != writes:
        for register in wrote | writes:
            taint[register], wit[register] = M32, 0
        return taint, wit, [], ("the two instructions write different registers (" + ", ".join(f"a{r}" for r in sorted(wrote | writes))
                                + "), so each may differ in every bit")
    register = next(iter(wrote))
    a = fact_of(retail, before, literal, rodata, opaque, bases)[register]
    b = fact_of(mutant, before, literal, rodata, opaque, bases)[register]
    (ka, va), (kb, vb) = known_bits(a), known_bits(b)
    differ = M32 & ~(ka & kb & ~(va ^ vb))
    clauses = ["known-bits"]
    text = (f"from the facts before it, `{retail.text}` gives a{register} with possible ones {a[2]:#x} and certain ones {a[3]:#x}, "
            f"`{mutant.text}` possible ones {b[2]:#x} and certain ones {b[3]:#x}; they can differ only in {differ:#x}")
    same_source = retail.ops[1:2] == mutant.ops[1:2]
    if retail.name in ADDS and mutant.name in ADDS and same_source:
        delta = mutant.ops[2] - retail.ops[2]
        low = _low_known(a)
        value = known_bits(a)[1] & ((1 << low) - 1)
        while low > 0 and not 0 <= value + delta < (1 << low):
            low -= 1
            value &= (1 << low) - 1
        if low and 0 <= value + delta < (1 << low):
            differ &= (1 << low) - 1
            clauses.append("add-delta")
            text += (f"; the low {low} bits of the retail result are known ({value:#x}) and adding the difference {delta} of the "
                     f"two constants to them does not carry out of bit {low - 1}, so the results agree above it: {differ:#x}")
    if retail.name == "sext" and mutant.name == "sext" and same_source:
        differ &= M32 & ~((2 << min(retail.ops[2], mutant.ops[2])) - 1)
        clauses.append("sext-pair")
        text += f"; both copy bits 0..{min(retail.ops[2], mutant.ops[2])} of the same register: {differ:#x}"
    if {retail.name, mutant.name} == {"srai", "srli"} and same_source and retail.ops[2] == mutant.ops[2]:
        differ &= M32 & ~(M32 >> retail.ops[2])
        clauses.append("shift-pair")
        text += f"; both shift the same register right by {retail.ops[2]} and differ only in the bits shifted in: {differ:#x}"
    taint[register] = differ
    wit[register] = (a[3] & b[3]) if differ else M32
    if differ and wit[register]:
        text += f"; both results have the bits {wit[register]:#x} set"
    return taint, wit, clauses, text


def _r6_text(entry, first, clauses, trace, result_observed):
    named = sorted(x for x in clauses if isinstance(x, str))
    tail = "" if result_observed else " (The function is void: a2 at its return is not a result.)"
    calls = "".join(f" At the call at {pc - entry:#x} the callee's own code reads {count} argument register(s), a10.."
                    f"a{9 + count}, and the differing " + ", ".join(f"a{r}" for r in registers) + " are not among them."
                    if count else f" At the call at {pc - entry:#x} the callee's own code reads no argument register, and "
                    f"the differing " + ", ".join(f"a{r}" for r in registers) + " are passed to it unread."
                    for _, pc, count, registers in sorted(x for x in clauses if not isinstance(x, str)))
    return (f"Rule R6 (differing-bits-die-2). Clauses: {', '.join(named) or 'none'}. Facts: {first}. Followed along every path, "
            f"the differing bits reach no branch condition, address, stored value, call argument the callee reads or result "
            f"before they are shifted out, masked or overwritten: " + ("; ".join(trace) or "no instruction reads them") + "."
            + calls + tail)


def prove_bits2(body, entry, pc, mutant, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None, context=None):
    """Rule R6 for an instruction mutant: the argument text, or None."""
    context = context or {}
    rodata, reads_at = context.get("rodata"), dict(context.get("reads") or {})
    opaque = frozenset(context.get("opaque", ()))
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name is None or mutant.name is None or unmodelled_call(body):
        return None
    known = facts(body, entry, literal, indirect, entry_ones, call_ones, rodata, opaque)
    if pc not in known:
        return None
    start = _start_bits(body, entry, retail, mutant, known[pc], literal, indirect, rodata, opaque,
                        rodata_bases(body, entry, literal, indirect, rodata).get(pc) if rodata else None)
    if start is None:
        return None
    taint, wit, clauses, first = start
    used = set(clauses)
    if not any(taint):
        return (f"Rule R6 (differing-bits-die-2). Clauses: {', '.join(sorted(x for x in used if isinstance(x, str)))}. Facts: {first}. So no register "
                f"and no memory differs after the instruction.")
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    _, wrote = insn.roles(retail.name, retail.ops)
    _, writes = insn.roles(mutant.name, mutant.ops)
    reads = insn.roles(retail.name, retail.ops)[0] | insn.roles(mutant.name, mutant.ops)[0]

    def special(at, current, current_wit):
        if at != pc:
            return None
        if any(current[r] for r in reads):
            raise ValueError("the mutated instruction runs again on a differing input")
        after_t, after_w = [a | b for a, b in zip(current, taint)], [a & b for a, b in zip(current_wit, wit)]
        for register in wrote | writes:
            after_t[register], after_w[register] = taint[register], wit[register]
        return after_t, after_w
    starts = [(nxt, taint, wit) for nxt in successors(retail, loop_back, indirect)]
    try:
        trace = _follow2(by_pc, entry, known, starts, special, loop_back, indirect, result_observed, reads_at, used)
    except ValueError:
        return None
    return _r6_text(entry, first, used, trace, result_observed)


def prove_literal2(body, entry, uses, old, new, literal, indirect=(), result_observed=True, entry_ones=None, call_ones=None,
                   context=None):
    """Rule R6 for a literal mutant: the argument text, or None."""
    context = context or {}
    rodata, reads_at = context.get("rodata"), dict(context.get("reads") or {})
    opaque = frozenset(context.get("opaque", ()))
    if unmodelled_call(body):
        return None
    by_pc = {one.pc: one for one in body}
    differ = (old ^ new) & M32
    loads = {pc: by_pc[pc].ops[0] for pc in uses if pc in by_pc and by_pc[pc].name == "l32r"}
    if not differ or len(loads) != len(uses):
        return None
    known = facts(body, entry, literal, indirect, entry_ones, call_ones, rodata, opaque)
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    starts = []
    for pc, register in sorted(loads.items()):
        if pc not in known:
            continue
        taint, wit = [0] * 17, [M32] * 17
        taint[register] = differ
        wit[register] = old & new & M32
        starts += [(nxt, taint, wit) for nxt in successors(by_pc[pc], loop_back, indirect)]

    def special(at, current, current_wit):
        if at not in loads:
            return None
        after_t, after_w = list(current), list(current_wit)
        after_t[loads[at]], after_w[loads[at]] = differ, old & new & M32
        return after_t, after_w
    used = set()
    try:
        trace = _follow2(by_pc, entry, known, starts, special, loop_back, indirect, result_observed, reads_at, used)
    except ValueError:
        return None
    where = ", ".join(f"a{register} after the l32r at {pc - entry:#x}" for pc, register in sorted(loads.items()))
    return _r6_text(entry, f"the literal words {old:#010x} and {new:#010x} differ in bits {differ:#x} of {where}", used, trace,
                    result_observed)


# ---- R8: a spill slot that already holds the register ---------------------------------------------------------------
SPILL = {"s32i": "l32i", "s32i.n": "l32i.n", "l32i": "s32i", "l32i.n": "s32i.n"}


def slot_copies(body, entry, indirect=(), strict=False):
    """{pc: frozenset((register, offset))} before each instruction: the word at a1 + offset certainly equals the
    register on every path (rule R8).  Made by `l32i r, a1, k` and `s32i r, a1, k` (and their .n forms); ended by a
    write of the register, a store that may overlap the word (through a1 or through a register that may hold a frame
    address: `frame`), and a call for every register it can change.  `strict` (frame addresses are given to
    callees): every call ends every fact, and so does a store through a register that `frame` does not follow.
    Joined by intersection."""
    return _cached(("copies", strict), lambda: _slot_copies(body, entry, indirect, strict), body, entry, None, indirect, None, None)


def _slot_copies(body, entry, indirect=(), strict=False):
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    frame_facts = frame(body, entry, indirect)
    state, work = {entry: frozenset()}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        held, name, ops = state[pc], one.name, one.ops
        _, writes = insn.roles(name, ops)
        if name in insn.CALLS:
            writes = set(range(8 if name in CALL8 else 0, 16))
        after = {(r, k) for r, k in held if r not in writes}
        if name in insn.CALLS and strict:
            after = set()
        if name in STORES:
            width = WIDTHS[name]
            if ops[1] == 1:
                spans = [ops[2]]
            else:
                found = frame_facts["stores"].get(pc)
                spans = (None if strict else []) if found is None else None if found[0] == ANY else sorted(found[0])
            if spans is None:
                after = set()
            else:
                after = {(r, k) for r, k in after if not any(k < start + width and start < k + 4 for start in spans)}
            if name in ("s32i", "s32i.n") and ops[1] == 1 and ops[0] != 1:
                after.add((ops[0], ops[2]))
        elif name in ("l32i", "l32i.n") and ops[1] == 1 and ops[0] != 1:
            after.add((ops[0], ops[2]))
        after = frozenset(after)
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            merged = after if nxt not in state else state[nxt] & after
            if nxt not in state or merged != state[nxt]:
                state[nxt] = merged
                work.append(nxt)
    return state


def prove_spill(body, entry, pc, mutant, indirect=(), outgoing=None):
    """Rule R8: the argument text, or None."""
    by_pc = {one.pc: one for one in body}
    retail = by_pc.get(pc)
    if retail is None or retail.name not in SPILL or mutant.name != SPILL[retail.name] or retail.ops != mutant.ops:
        return None
    if unmodelled_call(body) or retail.size != mutant.size:
        return None
    register, base, offset = retail.ops
    if base != 1 or register == 1:
        return None
    facts_ = frame(body, entry, indirect)
    size = facts_["size"]
    if size is None or not facts_["fixed"] or facts_["unknown"]:
        return None
    if any(not how.startswith("passed in a") for _, how in facts_["escapes"]):
        return None                                   # a frame address stored, returned or computed with
    calls = any(one.name in insn.CALLS for one in body)
    floor = outgoing if calls else 0
    strict = calls and (bool(facts_["escapes"]) or floor is None or offset < floor or offset + 4 > size - SAVE_AREAS)
    held = slot_copies(body, entry, indirect, strict).get(pc)
    if held is None or (register, offset) not in held:
        return None
    head = (f"Rule R8 (redundant-spill). Facts: `entry a1, {size}`; a1 is not written again and no frame address is stored, "
            f"returned or computed with (whole body); on every path to the instruction the word at a1 + {offset} was last "
            f"loaded into or stored from a{register}, and since then neither a{register} nor any byte of that word has been "
            f"written")
    if strict:
        why = ("frame addresses are passed to callees" if facts_["escapes"] else
               "the callees' stack arguments or the save areas may cover it" if floor is not None else
               "the stack arguments of some callee are not known")
        head += (f", with no call in between ({why}, so a call ends the fact) and no store through a register that may "
                 f"hold such an address")
    else:
        area = (f"the body makes no call" if not calls else
                f"the outgoing-argument area is [0x0, {floor:#x}) (the stack-argument words its callees can access)")
        head += (f"; no frame address is passed to a callee, {area} and the save areas are [{size - SAVE_AREAS:#x}, {size:#x}), "
                 f"so no callee and no window spill writes it")
    return head + f". So `{retail.text}` and `{mutant.text}` both leave a{register} and the word as they are."


# ---- R9: a read-only byte the body never reads ---------------------------------------------------------------------
BUILTIN_COPIES = ("memcpy", "memmove")
UNMODELLED_READS = frozenset("l32ai l32e lsi lsip lsx lsxp s32c1i lddec ldinc ld.qr ld.uaq".split())


def frame_pointers(body, entry, literal, indirect=(), opaque=None):
    """{pc: [offsets or None for a0..a15]} before each instruction (rule R9): (lo, hi) where the register holds
    a1 + k with lo <= k <= hi on every path, None where it may hold anything else.  A must-dataflow: a1 itself is
    (0, 0) while the body never writes a1 after its entry; addi, addi.n and addmi move both ends; mov.n and
    `or r, s, s` copy; add/add.n of such a register and one whose interval (facts) is unsigned adds that interval;
    every other write, and a call for the registers it can change, gives None; a join keeps a register only where
    both sides have it (the smallest interval that holds both)."""
    frame_facts = frame(body, entry, indirect)
    fixed = frame_facts["size"] is not None and frame_facts["fixed"]
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    known = facts(body, entry, literal, indirect, opaque=opaque)
    state, changes, work = {entry: (None,) * 16}, {}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        current, name, ops = state[pc], one.name, one.ops
        get = lambda register: (0, 0) if register == 1 and fixed else current[register]
        _, writes = insn.roles(name, ops)
        after = list(current)
        if name in insn.CALLS:
            writes = set(range(8 if name in CALL8 else 0, 16))
        for register in writes:
            after[register] = None
        if name in ADDS and get(ops[1]) is not None:
            after[ops[0]] = (get(ops[1])[0] + ops[2], get(ops[1])[1] + ops[2])
        elif (name == "mov.n" or (name == "or" and ops[1] == ops[2])) and get(ops[1]) is not None:
            after[ops[0]] = get(ops[1])
        elif name in ("add", "add.n"):
            for base, index in ((ops[1], ops[2]), (ops[2], ops[1])):
                view = unsigned_view(known.get(pc, [WORD] * 17)[index])
                if get(base) is not None and get(index) is None and view is not None and view[1] - view[0] <= 0xFFFF:
                    after[ops[0]] = (get(base)[0] + view[0], get(base)[1] + view[1])
                    break
        after[1] = None
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            if nxt not in state:
                state[nxt] = tuple(after)
                work.append(nxt)
                continue
            merged = tuple(None if a is None or b is None else (min(a[0], b[0]), max(a[1], b[1])) for a, b in zip(state[nxt], after))
            if merged != state[nxt]:
                changes[nxt] = changes.get(nxt, 0) + 1
                if changes[nxt] > RANGE_CHANGES:
                    merged = tuple(new if new == old else None for old, new in zip(state[nxt], merged))
                state[nxt] = merged
                work.append(nxt)
    return state, fixed


def taken_addresses(body, entry, indirect=(), callees=None):
    """Where a value made from a word an l32r loads (any address the body takes) can leave the body: stored to
    memory, in a2 at a return, or in a10..a15 at a call other than as the source a11 of memcpy/memmove (rule R9);
    None where it never does.  A may-dataflow over a0..a15 and SAR: an instruction that reads a marked register
    marks every register it writes (SAR included), with one exception, the value a load writes, which is what the
    memory holds and not made from its address; a call8/callx8 leaves the marks of a10..a15 as they are (the
    callee may not touch them) and clears a8 and a9 (return address and stack pointer); any other call ends the
    check (not None)."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    callees = callees or {}
    state, work = {entry: frozenset()}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            return f"{pc - entry:#x}: not decoded"
        held, name, ops = state[pc], one.name, one.ops
        reads, writes = insn.roles(name, ops)
        reads, writes = set(reads), set(writes)
        if name in ("sll", "srl", "sra", "src") or name in ("rsr.sar", "xsr.sar"):
            reads.add(SAR)
        if name in ("ssl", "ssr", "ssa8l", "ssa8b", "ssai", "wsr.sar", "xsr.sar"):
            writes.add(SAR)
        if name in STORES and name not in ("ssi", "ssx") and ops[0] in held:
            return f"{pc - entry:#x}: stored"
        if name in insn.RETURNS and 2 in held:
            return f"{pc - entry:#x}: returned"
        if held & reads and (name in ("wfr", "float.s", "ufloat.s") or name.split(".", 1)[0] in ("wsr", "xsr", "wur")):
            return f"{pc - entry:#x}: moved to a register this check does not follow"
        if name in insn.CALLS:
            if name not in CALL8:
                return f"{pc - entry:#x}: a call that is not modelled"
            passed = sorted(register for register in held if 10 <= register <= 15)
            if passed and not (callees.get(pc) in BUILTIN_COPIES and passed == [11]):
                return f"{pc - entry:#x}: passed to {callees.get(pc) or 'a callee not resolved'}"
            after = frozenset(register for register in held if register not in (8, 9) and register != SAR)
        elif name == "l32r":
            after = held | {ops[0]}
        elif name in LOADS:
            after = held - writes                     # the loaded value: memory contents, not the address
        else:
            after = (held - writes) | (writes if held & reads else set())
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            merged = after if nxt not in state else state[nxt] | after
            if nxt not in state or merged != state[nxt]:
                state[nxt] = frozenset(merged)
                work.append(nxt)
    return None


def object_pointers(body, entry, literal, indirect=(), objects=None, opaque=None):
    """{pc: [tag or None for a0..a15]} before each instruction (rule R9): (start, size, lo, hi) where the register
    holds start + k with lo <= k <= hi on every path, start the address of the object [start, start + size) a
    literal word of the body names (sweep.prover_context "objects").  Made by an l32r of such a word; addi, addi.n,
    addmi add their constant; mov.n and `or r, s, s` copy; add/add.n and addx2/4/8 add, and sub subtracts, the
    unsigned interval (facts) of a register without a tag, of at most 65,536 values (scaled for addx); every other
    write and a call (for what it can change) end the tag; a join keeps a tag only where both sides have one for the
    same object (the smallest interval that holds both); one still growing after 600 changes is ended."""
    by_pc = {one.pc: one for one in body}
    loop_back = {one.ops[-1]: one.pc + one.size for one in body if one.name in insn.LOOPS}
    known = facts(body, entry, literal, indirect, opaque=opaque)
    objects = objects or {}
    state, changes, work = {entry: (None,) * 16}, {}, [entry]
    while work:
        pc = work.pop()
        one = by_pc.get(pc)
        if one is None or one.name is None:
            continue
        current, name, ops = state[pc], one.name, one.ops
        _, writes = insn.roles(name, ops)
        if name in insn.CALLS:
            writes = set(range(8 if name in CALL8 else 0, 16))
        after = list(current)
        new = None
        here = known.get(pc, [WORD] * 17)

        def index(register, shift=0):
            view = unsigned_view(here[register])
            return None if view is None or view[1] - view[0] > 0xFFFF else (view[0] << shift, view[1] << shift)
        if name == "l32r" and ops[1] in objects:
            start, size = objects[ops[1]]
            k = (literal(ops[1]) - start) & M32
            new = (start, size, k, k)
        elif name in ADDS and current[ops[1]] is not None:
            tag = current[ops[1]]
            new = (tag[0], tag[1], tag[2] + ops[2], tag[3] + ops[2])
        elif (name == "mov.n" or (name == "or" and ops[1] == ops[2])) and current[ops[1]] is not None:
            new = current[ops[1]]
        elif name in ("add", "add.n", "sub", "addx2", "addx4", "addx8"):
            shift = {"addx2": 1, "addx4": 2, "addx8": 3}.get(name, 0)
            pairs = ([(ops[1], ops[2], 0)] if name == "sub" else
                     [(ops[2], ops[1], shift)] if shift else [(ops[1], ops[2], 0), (ops[2], ops[1], 0)])
            for base, other, scale in pairs:
                tag, step = current[base], index(other, scale)
                if tag is not None and current[other] is None and step is not None:
                    new = ((tag[0], tag[1], tag[2] - step[1], tag[3] - step[0]) if name == "sub" else
                           (tag[0], tag[1], tag[2] + step[0], tag[3] + step[1]))
                    break
        for register in writes:
            after[register] = None
        if new is not None and writes:
            after[next(iter(writes))] = new
        for nxt in successors(one, loop_back, indirect):
            if nxt not in by_pc:
                continue
            if nxt not in state:
                state[nxt] = tuple(after)
                work.append(nxt)
                continue
            merged = tuple(None if a is None or b is None or a[:2] != b[:2] else (a[0], a[1], min(a[2], b[2]), max(a[3], b[3]))
                           for a, b in zip(state[nxt], after))
            if merged != state[nxt]:
                changes[nxt] = changes.get(nxt, 0) + 1
                if changes[nxt] > RANGE_CHANGES:
                    merged = tuple(new_ if new_ == old else None for old, new_ in zip(state[nxt], merged))
                state[nxt] = merged
                work.append(nxt)
    return state


def prove_unread(body, entry, mutation, literal, indirect=(), context=None):
    """Rule R9 for a data mutant: the argument text, or None (always None without a context)."""
    if context is None or unmodelled_call(body) or any(one.name in insn.WINDOW_MOVES for one in body):
        return None
    callees = context.get("callees") or {}
    objects = {address: tuple(extent) for address, extent in (context.get("objects") or {}).items()}
    byte = mutation["pc"]
    opaque = frozenset(context.get("opaque", ()))
    if not any(start <= byte < start + size for start, size in objects.values()):
        return None                                   # the byte's own object is not one the body names
    known = facts(body, entry, literal, indirect, opaque=opaque)
    pointers, fixed = frame_pointers(body, entry, literal, indirect, opaque)
    tags = object_pointers(body, entry, literal, indirect, objects, opaque)
    size = frame(body, entry, indirect)["size"]
    if taken_addresses(body, entry, indirect, callees) is not None:
        return None                                   # an address the body takes leaves it: its reader is not this body
    shown, stack = [], 0

    def read(tag, lo, hi):
        """The read [start + lo, start + hi) through a tag is within its object and misses the byte; its text."""
        start, extent = tag[0], tag[1]
        if lo < 0 or hi > extent:
            return None                               # it may leave the object: where it lands is not shown
        if start + lo <= byte < start + hi:
            return None
        return f"[{start + lo:#x}, {start + hi:#x}) in the object at {start:#x} of {extent:#x} bytes"
    for one in body:
        if one.pc not in known:
            continue                                      # no retail run reaches it
        if one.name is None or one.name in UNMODELLED_READS:
            return None
        here, tag_here = known[one.pc], tags.get(one.pc) or (None,) * 16
        if one.name in LOADS:
            base, offset, width = one.ops[1], one.ops[2], WIDTHS[one.name]
            frame_k = (pointers.get(one.pc) or (None,) * 16)[base]
            if base == 1 and fixed:
                stack += 1
                continue
            if fixed and size is not None and frame_k is not None and frame_k[0] + offset >= 0 and frame_k[1] + offset + width <= size:
                stack += 1
                continue
            tag = tag_here[base]
            text = tag and read(tag, tag[2] + offset, tag[3] + offset + width)
            if not text:
                return None
            shown.append(f"{one.pc - entry:#x} {text}")
        elif one.name in insn.CALLS:
            callee = callees.get(one.pc)
            if callee == "memset":
                continue                                  # it reads no memory
            if callee not in BUILTIN_COPIES:
                return None
            tag, length = tag_here[11], unsigned_view(here[12])
            if length is None:
                return None
            if length[1] == 0:
                continue
            text = tag and read(tag, tag[2], tag[3] + length[1])
            if not text:
                return None
            shown.append(f"{one.pc - entry:#x} {callee} {text}")
    label = mutation["was"].split(":")[0]
    return (f"Rule R9 (unread-read-only-data). Facts: the byte {label} is at {byte:#x} in the fixture. No address the body takes "
            f"(a word an l32r loads, or anything computed from one) is stored, returned or passed to a callee other than as "
            f"the source of a copy, so only the body's own reads can reach the byte. Of the loads a retail run "
            f"can reach, {stack} read the body's own stack frame (base a1, never written after entry, or a register that holds "
            f"a1 plus an offset that keeps the access inside [a1, a1 + {size})); every other memory read, by a load or by a "
            f"copy (the only calls are memcpy, memmove or memset: no other callee runs), goes through a register that holds "
            f"the address of an object the body names plus a bounded offset, and stays inside that object: "
            + ("; ".join(shown) or "none") + f". None of them holds the byte, so changing it changes nothing the body does.")
