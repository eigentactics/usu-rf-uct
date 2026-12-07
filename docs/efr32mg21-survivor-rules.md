<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# EFR32MG21 mutation survivor review

Two independent reviewers checked the surviving single-bit substitutions
against the pinned EFR32MG21 RAIL archive and the STYRBAR Thread images on
2026-12-06. They agreed on 20 bodies, including one with zero survivors.
Nineteen further reviews followed the same day. Three of the reviewed bodies
needed the mutated section re-decoded with its original IT conditions.
The receipts keep the measured mutation counts and record how many of
the survivors were cleared by review. [SDK pin](../sdk/simplicity-sdk.lock)
and [archive pins](../sdk/efr32mg21-archives.sha256).

State of the review on 2026-12-06, from the
[verdict registry](../ledger/efr32mg21-survivor-verdicts.json) and the receipts:
20 reviews, 1,969 upheld positions in 151 bodies. That completes the survivor
set of 150 `strong` bodies (1,946 survivors); 36 more `strong` bodies have no
survivor. 891 survivors in 9 `fixture-held` bodies are still open.

What this repository does not hold: the reviewers' reports. The registry
carries each review's ID and the SHA-256 digests of its reports and input
snapshot (two to four digests per review), so a reader can check that a
verdict exists at every survivor position of a `strong` body, but not read the
argument behind it. Nor does the repository record who the reviewers were, in
what sense they were independent of the author of the fixtures and sources
(every EFR32 source is `oracle-author-pilot`), or how many reviewers each later
review had.

## Scope

The approvals apply to the Secure-only, non-TrustZone STYRBAR build with
`SCB->CCR.DIV_0_TRP = 0`. At the sites reviewed under R-BLXLR, the link
register holds an ordinary Thumb return address. An entry carrying an
exception or Security function return value requires a fresh review.
The linked firmware is the sole writer of the reviewed callback slots,
with no debugger or DMA writes.
Review the affected cases again for a Non-secure image or with the
divide-by-zero trap enabled. [Armv8-M Architecture Reference Manual](https://developer.arm.com/documentation/ddi0553/latest).

RX proofs that use the FIFO-size domain are scoped to the linked built-in
512-byte FIFO (`sl_rail_builtin_rx_fifo_bytes = 0x200`). A build with a
different configured FIFO size, or one that calls the runtime RX-FIFO setter,
requires a fresh review of those bodies.

The reviewers checked the startup code, interrupt vectors, writes to the
System Control Space and security state transfers in the linked images.
The SDK's `SystemInit` writes `SAU_CTRL.ALLNS` with the SAU disabled. This
makes peripheral `_NS` data aliases usable under the device's attribution
rules while instruction execution stays Secure. The image enters from
reset, and the checked startup and firmware paths leave `CCR.DIV_0_TRP`
at its reset value. [Pinned EFR32MG21 startup source](https://github.com/SiliconLabs/simplicity_sdk/blob/4c4c7151c8a5953a6afc1e926c0bbb9e4e1893de/platform/Device/SiliconLabs/EFR32MG21/Source/system_efr32mg21.c).

## Review rules

| Rule | Conditions required for approval |
| --- | --- |
| R-PAD | The changed bytes lie in alignment padding after an unconditional transfer outside an IT block. Check fall-through, all branch and table targets, and literal reads. |
| R-BXNS | The caller runs Secure and the target is an ordinary Thumb address with bit 0 set. Follow indirect targets through their actual initializers and writers. |
| R-BLXLR | The function returns through an ordinary Thumb address in LR and the caller has no live dependency on the old LR. Check for handler entry through tail calls and for address-taken bodies before excluding exception or function return values. |
| R-FLAGS | Every changed flag is overwritten before its next read or is dead at return. Include IT blocks, conditional branches and carry consumers. Follow the linked callee's flag reads, definite overwrites and pass-through at each call. |
| R-DEADREG | The extra destination is dead on every path, with any callee-saved value restored. Follow it through pass-through callees and inspect same-object callers after each `bl`. Interprocedural register allocation can leave `r2`, `r3` or `r12` live across the return. |
| R-SAMEVAL | The old and new operands or stored values agree on every incoming path. Prove any required register equalities and check side effects. |
| R-RANGE | The differing operation agrees for all reachable operands. Establish the range from load width, structural bounds, or every relevant direct and indirect caller. |
| R-MOD | The changed intermediate value gives the same result at each use after the actual arithmetic modulus or truncation. A sign/zero-extension substitution qualifies only when every consumer truncates to the same or narrower width and the differing wider value is dead before return. |
| R-TBB | The redirected table branch reaches the same observable path. Any extra instructions may change only dead state, and their execution must be architecturally valid. |
| R-DIV0 | The extra unsigned divide has a zero numerator. The result is zero for a nonzero divisor, and a possible zero divisor requires `DIV_0_TRP = 0`. |
| R-SCRATCH | A different stack output is correctly sized and aligned, remains disjoint from outgoing arguments and saved state, and is never read back by the caller. Check the linked callee's access contract. |
| Callee contract | A property of the callee's output must hold for every allowed input and every linked definition. A relation between separate calls requires independent caller-side evidence. |

The register and flag rules use Arm's procedure call standard together
with liveness in the actual archive and linked image. In particular, an
ABI scratch register may still hold a live input across an internal call.
[Procedure Call Standard for the Arm Architecture](https://github.com/ARM-software/abi-aa/blob/2025Q1/aapcs32/aapcs32.rst).

The grading replay rejects the reviewed unpredictable Thumb encodings,
including nested IT blocks, BX or BLX before the final IT slot, and
reserved register-list bits in Thumb-2 multiple-transfer instructions.
It also applies the Armv8-M T1 register and bit-range constraints for BFI
and BFC. [Armv8-M Architecture Reference Manual, sections C2.4.21 and C2.4.22](https://community.arm.com/cfs-file/__key/communityserver-discussions-components-files/471/DDI0553B_5F00_y_5F00_armv8m_5F00_arm.pdf#page=573).
The immediate AND and TST encoding checks preserve the legal flag-setting
alias and reject invalid SP and PC operand encodings. [Armv8-M Architecture Reference Manual, sections C2.4.9 and C2.4.252](https://community.arm.com/cfs-file/__key/communityserver-discussions-components-files/471/DDI0553B_5F00_y_5F00_armv8m_5F00_arm.pdf#page=547).

The replay varies entry NZCV,
exercising both carry values at each input, and uses two code and call-stub
placements by default. The RX classifier adds a placement with LR bit 12
set, as seen at its linked radio caller. Every surviving substitution needs
a review that covers the current body, configuration and caller domain.
[Armv8-M Architecture Reference Manual, C1.2.3, IT and STM](https://community.arm.com/cfs-file/__key/communityserver-discussions-components-files/471/DDI0553B_5F00_y_5F00_armv8m_5F00_arm.pdf#page=455).

## Mechanical review

Run the checker with the pinned SDK, the linked retail and replacement
ELFs, and private survivor lists from the grading run. Each input file is
named for its exact ELF symbol and contains the byte offsets and bit indices
reported by `grade-accessors`. Put the output under `local/` because it
contains instruction details from the archive. Supply `--secure-only` for
the reviewed STYRBAR configuration described above.

```sh
python3 -B -m oracle.armv8m.survivor_check \
  --sdk "$SIMPLICITY_SDK_PATH" \
  --retail "$RELINK_DIR/control.out" \
  --replacement "$RELINK_DIR/reconstructed.out" \
  --survivors-dir "$SURVIVORS_DIR" \
  --secure-only > local/efr32mg21/survivor-review.json
```

The checker binds the retail code to the archive and reports proposed
R-PAD, R-FLAGS, R-DEADREG, R-BXNS, R-BLXLR and exact R-SAMEVAL instances.
It also checks R-MOD instances where an immediate consumer discards the
differing bits and the wider value is dead. It checks R-RANGE when the
linked definitions bound both inputs of a comparison. The walk starts
from the archive-backed retail instructions. It follows direct branches,
bounded inline table branches and the predicates on individual IT slots,
including when the walk starts inside an IT block. For PC-relative `TBB`
and `TBH`, the table starts four bytes after the instruction at either
Thumb halfword alignment. [Arm Instruction Set Reference Guide, TBB and TBH](https://documentation-service.arm.com/static/6245c734b059dc5ff9a8bdab#page=386).

For a call, the checker uses
the state that either linked definition reads and the state that both
definitions definitely overwrite. A BL installs a new LR before the callee
runs. An indirect BLX can read the old LR as its target. The checker follows
return observations through known direct callers and every edge in a tail
chain. Supply the exact GNU linker maps with `--retail-map` and
`--replacement-map` to apply the same-object restriction for `r2`, `r3` and
`r12` at each positively identified object boundary. Ownership comes from
the ELF's allocated executable sections and their GNU map entries. Unknown
ownership keeps those registers live wherever they may be read. The JSON binds the map
hashes to the ELF hashes. The accessor's declared result words are live at
its return. A balanced leaf frame can save and restore callee-saved words
without observing them when no instruction can inspect the frame. A scratch
register pushed to the stack remains a read. The checker resolves an indirect
target when a single-entry instruction chain computes the tagged address from immediate
values and immutable linked data. An opaque operation keeps
potentially observable state live. [Arm Thumb-2 branch and call sequences](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/branch-and-call-sequences-explained).

The JSON names the linked image hashes, checks incoming targets and
literal reads, and identifies the live registers and flags at each proof
site. It records indirect transfers traced to a literal, a forwarded
argument, or the initial contents of a writable callback slot. Writable
slots require separate evidence for runtime writers. A trace that depends
on a register surviving an unresolved call identifies that call for review.
Positions with unresolved targets, incomplete caller evidence or unmodeled
instruction forms include the limit of the analysis. A survivor stays open
until there is a proposal. It stays proposed until an independent review
upholds it. Reviewers use the checker results alongside fixture evidence
and the scope of the linked firmware. Every survivor of a strong body has
an upheld verdict at the exact position, with a rule and a review ID.
The [verdict registry](../ledger/efr32mg21-survivor-verdicts.json) binds
those decisions to each receipt's survivor digest.

## Linked proposal checker

A proposal for a surviving substitution comes from a measurement in the
linked control image. The checker runs the retail body where the linker put
it, and the single-bit mutant of those bytes, on the same cases under
Unicorn's Arm M33 model. The body's callees are the real linked
functions. One case in four replaces them by arbitrary AAPCS callees, so a
label does not rest on what the linked callees happen to return.

```sh
python3 -B -m oracle.armv8m.linked_check \
  --sdk "$SIMPLICITY_SDK_PATH" \
  --retail "$RELINK_DIR/control.out" --retail-map "$RELINK_DIR/control.map" \
  --replacement "$RELINK_DIR/reconstructed.out" \
  --replacement-map "$RELINK_DIR/reconstructed.map" \
  --survivors-dir "$SURVIVORS_DIR" --jobs 16 \
  "$SYMBOL" > local/efr32mg21/linked-check.json
```

At exit the checker compares everything a caller, the memory or a device can
see: the result words, `r4`–`r11` and `SP`, the interrupt masks, all RAM
outside the dead stack, the ordered peripheral reads and writes, the ordered
stores to device RAM, every entry to a callee with the argument registers
the linked callee reads or the grading fixture declares, and the order in
which those stores, device accesses and calls happened. A difference in any
of these is reported as killed, with the case as a witness for a new fixture
case. The scratch registers, `LR`, the flags and the dead stack are compared
as well, and reported separately.

A retail run that does not return, such as a failed assertion that loops in
the linked image, is cut at the instruction budget. It has no exit state,
and the mutant's run stops at an unrelated point, so the two are compared as
sequences of effects. The mutant runs for twice the budget and must repeat
every store, device access and call of the retail run in order. After half
the budget it must have done nothing the retail run does not do. A mutant
that returns or faults where retail keeps running differs in completion.
The traces are put in step where the mutant repeats the rest of retail's
trace, and a position where it never does gets no label. A mutant that
changes the time before those effects by more than a factor of two counts
as different, and an effect it adds later than half the budget into its
run, after everything retail did, is not seen. The analyses below that vary
a running case use only the cases that return. A case that is merely slow,
returning within twice the budget, is left out.

A survivor is then traced in lockstep: the register and flag state before
every executed instruction of the body in both runs, and the path taken
through code outside the body. The liveness walk described above says, at
each instruction, whether a differing register or flag can still be read.
When the two runs take different paths they are compared again from their
join, the start of the longest common tail in which every difference is dead
in the walk. The part of the common tail before the join is checked against
the walk like the lockstep part: a difference read there is read, and one
that the walk keeps live but no case reads counts as unexercised. Between
the divergence and the common tail the runs are not in lockstep, so each
run's stretch is examined on its own:

- every decision: a conditional branch, an IT block, a compare-and-branch,
  a table branch, and a call or jump through a register. Each is traced to
  the inputs behind it (the entry state, what the code outside the body
  left, a word loaded from writable memory), and those inputs are varied in
  both runs, also where the domain keeps a callee linked, on up to twelve
  cases spread evenly over those that take the decision. If the runs then
  differ observably, the agreement rests on the domain. A decision whose
  inputs cannot be traced or varied counts the same way;
- every transfer out of the body, with where it comes back. A callee that
  returns into the body where retail's does not has read a different return
  address;
- every divide by zero that only that run executes. Its result is 0 only
  while the division trap (`CCR.DIV_0_TRP`) is off, which is a stated bound;
- every call, store and load, which the report lists.

Where either form of the changed instruction is itself a decision, its
inputs are varied in the same way, on cases whose runs parted and on cases
whose runs did not. The two forms may decide on different registers or
conditions, and the cases may only show the combinations on which they
happen to agree. For that reason one input of each form is also varied
together with one of the other, over a small set of values.

The rule is a function of these measurements.

The register walk gives up on a return whose caller is reached through a
pointer, and then counts every flag as read. For the flags the checker uses
a separate walk, `oracle.armv8m.thumb_flags`. It follows the flags a return
leaves through every direct continuation of the body and of the functions
that tail-jump to it. It steps over calls and treats a pointer return as
closed, which is sound given two image-wide facts that it checks on both
images: no function reads a flag before writing it, and after an indirect
call no flag is read before it is written. A function here is any sized
function, any function symbol without a size and any direct call target.
When both facts hold and the walk finds no reader, the flags are unobserved
after the body returns, and no callee of the body counts as a reader of the
flags it is called with.

| Measured | Rule |
| --- | --- |
| No register or flag differs in lockstep or at exit, and the two forms agree for every operand that can reach the site | R-SAMEVAL |
| No register or flag differs, but only over a range of an operand | R-RANGE, with the stated bound |
| Every difference is dead in the walk at every instruction where it exists, a register differs, and nothing more differs for any operand that can reach the site | R-DEADREG |
| The same, with only flags differing | R-FLAGS |
| Only dead differences on the cases, but more differs over a range of an operand | R-RANGE, with the stated bound |
| A differing register is read, and every reader discards the differing bits whatever its other operands hold | R-MOD |
| A difference is read by a decision, call, load or other reader, or is live in the walk on a path no case takes, or a callee takes a different path or returns to a different address, or a decision that only one run takes or that the substitution changes rests on the domain, or only one run divides by zero | R-RANGE, with the stated bound |

Whatever differs on the cases, the checker also varies state while a case
runs, to find whether the two forms agree for every operand or only over a
range. Two varied runs agree when nothing observable differs and every
register or flag that differs is one that differs on the cases too, or one
that the two forms of the changed instruction write, and is dead in the
walk where it differs or read exactly where the cases showed it read. Dead
differences that only other operands bring out, such as further flags of a
flag-setting form, are added to the ones the label names. A state forced
at the changed instruction itself may be one that no input reaches, so
there only what differs on the cases is tolerated: it shows which operands
matter, and the verdict comes from varying what produced them. So a
substitution that writes a dead register where retail truncates a live one
agrees only while the truncation changes nothing, and that is a range. It
first varies each register, the flags and any word loaded from
writable memory at the site; forms that still agree are the same operation.
Otherwise it finds the instruction that produced each operand that matters
and varies what that instruction consumed. A zero implied by a dominating
branch, or bits cleared by a shift, survive every such variation that still
reaches the site. A carry that is clear only for some shift counts, or a
loop counter that stays below its bound, does not. An operand left by the
caller or by a callee counts as varying.

A substitution with no stated bound gets no R-RANGE label, and a domain
restriction is itself a bound: the [domain file](../oracle/armv8m/linked_domains.py)
lists, for each body, the entry states the linked firmware can produce and
the conditions they encode. The cases are a differential test over that
domain. They decide the label and find witnesses; the walk and the stated
bound carry the argument, and an independent reviewer checks both. The
checker gives no label for R-PAD, R-BXNS, R-BLXLR and R-SCRATCH positions,
for a site no case reaches, or for a mutant that runs bytes which are not
retail instructions.

As a negative control the checker first runs every single-bit mutant of the
body. Its report counts the positions the grading fixtures catch that it
kills as well, and lists every one it does not kill with the label that
position would get. A listed position is one the linked image cannot tell
apart from retail. A control that is labelled equivalent for any other
reason is a defect in the cases.

Unicorn restores an instruction's IT state into xPSR before a memory hook
and does not clear it afterwards. Both the grading engine and the linked
engine clear it inside each memory hook; otherwise the first instruction
after a hooked access inside an IT block can be skipped or run without
setting flags. The linked engine also rebuilds the emulator after any fault
and discards translated RAM code between runs.
