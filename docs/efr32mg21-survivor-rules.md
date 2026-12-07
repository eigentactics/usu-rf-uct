<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# EFR32MG21 mutation survivor review

Two independent reviewers checked the surviving single-bit substitutions
against the pinned EFR32MG21 RAIL archive and the STYRBAR Thread images on
2026-12-06. They agreed on 20 bodies, including one with zero survivors.
Subsequent applicability reviews cleared 42 more bodies. Three of those
needed the mutated section re-decoded with its original IT conditions.
The receipts keep the measured mutation counts and record how many of
the survivors were cleared by review. [SDK pin](../sdk/simplicity-sdk.lock)
and [archive pins](../sdk/efr32mg21-archives.sha256).

Later reviews took their proposals from the
[linked proposal checker](#linked-proposal-checker) and closed more bodies.
The counts at the close of the review, and every surviving substitution
that is still open, are under
[Where the review stands](#where-the-review-stands).

What this repository does not hold: the reviewers' reports. The
[registry](../ledger/efr32mg21-survivor-verdicts.json) carries each review's
ID and the SHA-256 digests of its reports and input snapshot (two to four
digests per review), so a reader can check that a verdict exists at every
survivor position of a `strong` body, but cannot read the argument behind it.
The reports are not published (the maintainer's decision, 2026-12-07).

The reviewers were separate AI model sessions (Claude subagents started by
the project's coordinating session), none of which wrote the fixtures or the
sources; every EFR32 source is `oracle-author-pilot`, a different session.
They are independent of the author's session and its reasoning, not of the
model family, and no human reviewed the survivors. The repository does not
record how many reviewers each later review had.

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

### Two gaps that review found

Independent reviewers audited the checker with each snapshot of its
proposals. Twice a label it derived was wrong, and each time the cause was
something it did not look at. Both are fixed, and each fix has tests that
fail without it.

1. **Divergent paths.** Between a divergence and the join the checker
   looked only at the aligned common tail. It did not examine what one run
   executes alone, and could not see a callee return to another place in
   the body. It called a `blx r3` to `bx r3` substitution R-DEADREG: the
   mutant's stale LR sends the linked callback back to an earlier compare,
   which then decides on the callback's result. The label is R-RANGE with
   the bound that the callback returns 0. The checker now examines each
   run's own stretch as described above. The firmware tests `relink`,
   `gate`, `early` and `spill` in `tools/test_linked_check.py` are shapes
   the earlier checker labelled wrongly or could not have labelled rightly.
2. **A range hidden behind a dead register.** The operand analysis ran only
   when no register or flag differed on the cases. Three substitutions that
   write a dead `r2` where retail's `uxtb r3, r3` truncates `r3` were called
   R-DEADREG, although the lost truncation agrees only while `r3` is below
   256. The analysis now runs whatever differs, and a range finding
   withholds the label. The firmware test `clip` is that shape.

Three more checks came from re-deriving held bodies with the fixed checker,
before any review saw the labels they changed: runs that do not return, a
changed instruction that is itself a decision, and a divide by zero that
only one run executes. They are described above.

### What the checker does not settle

- Its cases are a differential test over the stated domain. The walk, the
  varied operands and the stated bound carry the argument, and an
  independent reviewer checks them.
- It gives no label for R-PAD, R-BXNS, R-BLXLR and R-SCRATCH positions, for
  a site that no returning case reaches, or for a mutant that runs bytes
  which are not retail instructions.
- Where a loop runs another trip in one run, the loop's own instructions
  read the counters that differ, and the checker asks for a stated bound.
  Reviews have upheld such positions as R-DEADREG, on the ground that the
  counters are restored and nothing else reads them. The checker is the
  stricter of the two there.
- For a run that does not return, a mutant that changes the time before its
  effects by more than a factor of two counts as different, and an effect it
  adds later than half the budget into its run, after everything retail did,
  is not seen.

## Where the review stands

The survivor review closed on 2026-12-06. Of the 195 bodies, 188 are
`strong`: every surviving substitution of their sweeps has an upheld verdict
in the [registry](../ledger/efr32mg21-survivor-verdicts.json), 2,023
verdicts in all. 7 stay `fixture-held`, with 837 surviving substitutions
that no review has upheld. Separately from these grades, 194 bodies are
`whole` and 1 is a `candidate` without a hardware reach receipt.

### Held bodies

| Body | Archive member | What it does | Survivors | Upheld | Open |
| --- | --- | --- | --- | --- | --- |
| `sli_rail_052f8b2565813079f19c931bac48db51` | `rfhal_bufc.o` | Resolve the requested receive packet and report its status, filter mask and accessible FIFO regions. | 187 | 0 | 187 |
| `sli_rail_2af208258cadf4bd85c12ebb02c90137` | `tmrdrv.o` | Update expired timers, deliver pending callbacks in priority order, and arm the next deadline while handling reentry. | 94 | 0 | 94 |
| `sli_rail_30b95b9e98ec0997b2a8f05421916f4a` | `rfhal_protimer.o` | Program the selected comparator, account for counter rollover, and process an already-pending hardware event. | 111 | 0 | 111 |
| `sli_rail_970d9248a37232567f89ad6c94dd6fe8` | `rfhal_timings.o` | Convert configured delays to hardware timing values and invoke the linked timing callback when enabled. | 92 | 0 | 92 |
| `sli_rail_a414401b72e85e008bc59287e035ef41` | `rail_rf.o` | Search the channel configuration for an inclusive range containing the requested channel. Convert its maximum transmit power and update the handle, invoking the registered channel callback when present. | 86 | 0 | 86 |
| `sli_rail_c1ee6010aaf86bbd071153c63f21d1bb` | `rail_rf_hal.o` | Apply masked option changes to the radio state, FIFO and companion configuration. | 104 | 0 | 104 |
| `sli_rail_f921a6fdde390c986016ab0c8bf49fae` | `rfhal_bufc.o` | Mark the selected receive packet released and update queue and buffer positions as consecutive slots are freed. | 163 | 0 | 163 |
| Total | | | 837 | 0 | 837 |

None of these open positions has been proposed for review. A proposal comes
from the linked checker, and the checker needs the body's domain: the entry
states that the linked firmware can produce, established from its callers.
No domain has been written for these bodies, and the review closed before
one was. Closing a body takes that domain, a run of the checker, a stated
bound for each range position, and an independent review of the result.

What is recorded for each open position is the finding of the static
checker, `oracle.armv8m.survivor_check --secure-only`, on the linked control
and replacement images that the reviews used. It either derives a rule
mechanically, which no reviewer has seen, or gives the reason it derives
none:

| Finding of the static checker | `052f` | `2af2` | `30b9` | `970d` | `a414` | `c1ee` | `f921` | All |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| the substitution is outside the modeled register and flag forms | 75 | 49 | 30 | 17 | 51 | 42 | 63 | 327 |
| a changed register is live | 49 | 24 | 61 | 10 | 18 | 11 | 56 | 229 |
| the changed operands can change live flags | 22 | 4 | 0 | 23 | 0 | 27 | 8 | 84 |
| R-FLAGS by the static checker, not reviewed | 13 | 1 | 7 | 10 | 5 | 7 | 8 | 51 |
| R-PAD by the static checker, not reviewed | 16 | 0 | 0 | 0 | 0 | 0 | 16 | 32 |
| R-SAMEVAL by the static checker, not reviewed | 2 | 11 | 1 | 7 | 5 | 0 | 0 | 26 |
| R-DEADREG by the static checker, not reviewed | 0 | 1 | 5 | 2 | 0 | 12 | 2 | 22 |
| unsupported encoding, IT slot, or an unproved entry path | 0 | 1 | 3 | 17 | 0 | 0 | 1 | 22 |
| the branch predicate changes | 4 | 2 | 2 | 0 | 5 | 0 | 5 | 18 |
| a changed flag is live | 0 | 0 | 2 | 5 | 1 | 2 | 2 | 12 |
| the changed destination can change a live data operand or flags | 4 | 0 | 0 | 0 | 0 | 0 | 2 | 6 |
| the Secure state or normal Thumb transfer target is unproved | 0 | 1 | 0 | 1 | 1 | 1 | 0 | 4 |
| R-RANGE by the static checker, not reviewed | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| R-MOD by the static checker, not reviewed | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 2 |

The reasons are the static checker's own. It models a changed flag-setting
bit and a changed destination register of a few operations. "Outside the
modeled register and flag forms" covers every other substitution, such as a
changed immediate, shift, width or memory operand. Those are for the linked
checker to measure.

### Open positions

Each position is `byte offset.bit` in the body, as in the registry. The
digest of each body's whole survivor list is in its receipt.

`sli_rail_052f8b2565813079f19c931bac48db51`:

- the substitution is outside the modeled register and flag forms: 19.0,
  41.0, 50.5, 50.6, 50.7, 96.0, 96.2, 96.4, 100.1, 104.3, 110.1, 110.2,
  110.3, 110.4, 129.0, 136.6, 136.7, 137.3, 138.0, 138.1, 138.2, 138.4,
  139.1, 149.0, 149.4, 149.5, 150.3, 154.6, 154.7, 155.0, 155.3, 156.0,
  156.1, 156.2, 156.4, 157.2, 180.7, 181.0, 181.4, 181.7, 216.6, 216.7,
  218.4, 218.5, 218.6, 220.2, 224.7, 234.7, 254.6, 263.0, 266.6, 266.7,
  267.0, 267.3, 268.0, 268.1, 268.2, 268.4, 269.3, 277.3, 277.4, 278.2,
  296.7, 297.0, 297.1, 299.6, 302.6, 302.7, 304.0, 304.1, 310.7, 312.0,
  312.1, 312.2, 335.4.
- a changed register is live: 22.1, 24.0, 24.1, 24.2, 24.7, 25.5, 28.6,
  28.7, 30.0, 31.2, 32.0, 32.1, 32.2, 32.4, 32.5, 32.6, 32.7, 33.4, 33.5,
  33.6, 56.0, 58.6, 58.7, 59.1, 60.0, 62.2, 62.4, 62.5, 62.6, 62.7, 63.4,
  94.1, 94.2, 94.3, 94.4, 94.5, 94.6, 94.7, 95.4, 160.3, 160.4, 160.5,
  160.6, 160.7, 161.0, 161.1, 161.4, 180.2, 302.3.
- the changed operands can change live flags: 54.0, 54.1, 54.2, 54.7, 64.6,
  68.7, 106.0, 106.1, 106.2, 106.4, 106.5, 106.6, 106.7, 182.3, 182.4,
  182.5, 290.3, 290.4, 296.3, 296.4, 296.5, 316.4.
- R-FLAGS by the static checker, not reviewed: 22.4, 26.4, 30.4, 56.4, 60.4,
  92.4, 158.4, 164.4, 208.4, 248.4, 258.4, 282.4, 292.4.
- R-PAD by the static checker, not reviewed: 338.0, 338.1, 338.2, 338.3,
  338.4, 338.5, 338.6, 338.7, 339.0, 339.1, 339.2, 339.3, 339.4, 339.5,
  339.6, 339.7.
- R-SAMEVAL by the static checker, not reviewed: 113.4, 305.4.
- the branch predicate changes: 77.3, 143.3, 161.7, 309.2.
- the changed destination can change a live data operand or flags: 107.0,
  296.0, 296.1, 296.2.
- R-RANGE by the static checker, not reviewed: 151.3, 179.2.

`sli_rail_2af208258cadf4bd85c12ebb02c90137`:

- the substitution is outside the modeled register and flag forms: 17.0,
  29.0, 35.7, 89.0, 89.1, 92.0, 92.1, 92.5, 121.3, 121.4, 121.7, 127.3,
  127.4, 148.6, 162.0, 162.1, 164.5, 164.7, 182.0, 187.3, 187.4, 187.7,
  188.0, 188.3, 196.0, 196.1, 196.3, 196.4, 196.6, 196.7, 198.5, 201.1,
  202.6, 211.1, 220.3, 228.3, 256.7, 257.1, 257.2, 257.3, 257.6, 259.0,
  271.6, 271.7, 278.2, 287.6, 292.7, 293.2, 293.6.
- a changed register is live: 89.2, 90.0, 90.1, 90.2, 90.3, 90.4, 90.5,
  90.6, 90.7, 91.0, 91.2, 91.4, 91.5, 91.6, 187.0, 200.2, 256.1, 256.2,
  256.3, 256.4, 256.5, 256.6, 292.2, 292.5.
- the changed operands can change live flags: 201.2, 276.0, 276.1, 276.2.
- R-FLAGS by the static checker, not reviewed: 88.4.
- R-SAMEVAL by the static checker, not reviewed: 29.2, 88.0, 88.2, 88.3,
  157.4, 161.4, 193.1, 208.5, 217.4, 263.4, 295.4.
- R-DEADREG by the static checker, not reviewed: 29.3.
- unsupported encoding, IT slot, or an unproved entry path: 199.5.
- the branch predicate changes: 87.2, 199.2.
- the Secure state or normal Thumb transfer target is unproved: 178.2.

`sli_rail_30b95b9e98ec0997b2a8f05421916f4a`:

- the substitution is outside the modeled register and flag forms: 40.6,
  40.7, 63.6, 76.5, 86.2, 86.5, 95.0, 108.3, 108.5, 108.6, 116.2, 116.5,
  116.6, 126.2, 126.5, 126.6, 128.0, 128.2, 130.4, 174.4, 180.2, 196.6,
  222.6, 222.7, 223.0, 243.0, 302.2, 327.5, 331.0, 383.1.
- a changed register is live: 50.2, 50.3, 50.4, 50.5, 50.6, 50.7, 53.2,
  54.0, 54.1, 54.3, 54.4, 54.5, 54.6, 54.7, 55.4, 55.5, 55.6, 106.4, 106.5,
  106.6, 106.7, 107.1, 107.4, 107.5, 107.6, 118.0, 120.2, 120.3, 120.4,
  120.5, 120.6, 120.7, 121.5, 124.1, 124.2, 124.3, 124.4, 124.5, 124.6,
  124.7, 125.4, 140.1, 152.0, 152.2, 162.0, 162.1, 172.1, 210.1, 220.0,
  220.4, 220.5, 276.0, 276.1, 276.2, 294.0, 294.1, 294.2, 304.1, 308.4,
  374.4, 382.4.
- R-FLAGS by the static checker, not reviewed: 52.4, 184.4, 190.4, 196.4,
  210.4, 218.4, 340.4.
- R-SAMEVAL by the static checker, not reviewed: 247.4.
- R-DEADREG by the static checker, not reviewed: 95.2, 254.0, 254.2, 304.0,
  304.2.
- unsupported encoding, IT slot, or an unproved entry path: 177.0, 177.2,
  177.4.
- the branch predicate changes: 18.7, 125.7.
- a changed flag is live: 232.4, 368.4.

`sli_rail_970d9248a37232567f89ad6c94dd6fe8`:

- the substitution is outside the modeled register and flag forms: 28.3,
  28.4, 39.7, 66.4, 66.5, 66.6, 196.6, 200.6, 201.0, 224.3, 232.3, 249.3,
  249.4, 249.5, 249.7, 260.0, 284.3.
- a changed register is live: 20.0, 20.3, 20.4, 20.5, 20.6, 20.7, 21.4,
  199.0, 203.0, 203.6.
- the changed operands can change live flags: 24.0, 24.3, 24.4, 24.5, 24.6,
  24.7, 25.4, 197.2, 198.0, 198.1, 198.2, 198.3, 198.4, 198.5, 198.6, 248.0,
  248.1, 248.2, 248.3, 248.4, 248.5, 248.6, 248.7.
- R-FLAGS by the static checker, not reviewed: 30.4, 62.4, 70.4, 200.4,
  206.4, 276.4, 290.4, 328.4, 344.4, 350.4.
- R-SAMEVAL by the static checker, not reviewed: 39.4, 53.4, 83.4, 93.4,
  121.4, 155.4, 259.4.
- R-DEADREG by the static checker, not reviewed: 249.0, 249.1.
- unsupported encoding, IT slot, or an unproved entry path: 201.6, 358.0,
  358.1, 358.2, 358.3, 358.4, 358.5, 358.6, 358.7, 359.0, 359.1, 359.2,
  359.3, 359.4, 359.5, 359.6, 359.7.
- a changed flag is live: 18.4, 96.4, 124.4, 158.4, 196.4.
- the Secure state or normal Thumb transfer target is unproved: 246.2.

`sli_rail_a414401b72e85e008bc59287e035ef41`:

- the substitution is outside the modeled register and flag forms: 46.1,
  50.1, 50.4, 60.7, 61.0, 61.4, 61.7, 64.0, 68.6, 86.4, 100.0, 108.0, 108.1,
  108.2, 108.3, 108.7, 109.2, 110.0, 110.1, 110.2, 110.3, 110.4, 110.5,
  110.6, 110.7, 111.4, 111.5, 111.6, 112.6, 112.7, 113.0, 113.7, 114.0,
  114.1, 114.2, 114.6, 115.6, 116.0, 116.1, 116.2, 116.3, 116.4, 116.5,
  116.6, 116.7, 118.7, 119.4, 119.7, 120.6, 124.6, 151.0.
- a changed register is live: 60.1, 70.1, 70.4, 70.6, 70.7, 71.0, 71.2,
  71.4, 71.5, 112.0, 112.1, 112.4, 118.0, 118.1, 118.2, 118.4, 120.1, 122.1.
- R-FLAGS by the static checker, not reviewed: 68.4, 74.4, 78.4, 120.4,
  124.4.
- R-SAMEVAL by the static checker, not reviewed: 25.4, 31.4, 37.4, 45.4,
  100.3.
- the branch predicate changes: 59.3, 65.3, 93.2, 117.1, 117.3.
- a changed flag is live: 161.6.
- the Secure state or normal Thumb transfer target is unproved: 162.2.

`sli_rail_c1ee6010aaf86bbd071153c63f21d1bb`:

- the substitution is outside the modeled register and flag forms: 43.4,
  46.0, 54.4, 65.2, 66.0, 66.3, 66.4, 66.5, 66.6, 67.0, 67.3, 67.4, 83.4,
  84.0, 84.5, 87.2, 88.3, 88.5, 88.6, 89.0, 89.3, 89.4, 101.4, 165.4, 177.4,
  190.0, 190.1, 190.2, 190.3, 190.4, 190.5, 190.6, 191.0, 191.3, 211.0,
  215.0, 219.0, 263.6, 276.0, 284.0, 289.6, 293.4.
- a changed register is live: 14.5, 14.6, 42.0, 82.0, 100.2, 164.0, 164.1,
  176.1, 176.2, 180.2, 282.2.
- the changed operands can change live flags: 42.6, 42.7, 43.2, 83.0, 83.1,
  83.2, 101.0, 101.1, 101.2, 164.6, 165.0, 165.1, 165.2, 168.7, 176.6,
  176.7, 177.0, 177.1, 177.2, 180.7, 196.0, 196.1, 196.2, 196.3, 196.4,
  196.5, 196.6.
- R-FLAGS by the static checker, not reviewed: 8.4, 12.4, 24.4, 28.4, 60.4,
  108.4, 118.4.
- R-DEADREG by the static checker, not reviewed: 82.1, 82.2, 104.0, 104.1,
  168.0, 168.1, 176.0, 204.1, 204.2, 274.0, 274.1, 282.1.
- a changed flag is live: 36.4, 156.4.
- the Secure state or normal Thumb transfer target is unproved: 300.2.
- R-MOD by the static checker, not reviewed: 201.0, 279.0.

`sli_rail_f921a6fdde390c986016ab0c8bf49fae`:

- the substitution is outside the modeled register and flag forms: 21.0,
  44.1, 79.3, 79.4, 79.5, 88.0, 88.1, 88.3, 102.6, 104.3, 110.6, 110.7,
  111.0, 111.1, 116.0, 116.2, 116.4, 116.5, 116.7, 118.2, 118.5, 118.6,
  118.7, 121.1, 121.2, 121.6, 122.0, 122.1, 122.2, 127.0, 133.0, 133.3,
  133.4, 133.5, 143.1, 144.6, 144.7, 145.0, 156.7, 158.0, 158.2, 208.1,
  208.2, 233.3, 233.4, 234.1, 234.2, 234.3, 234.4, 234.5, 234.6, 234.7,
  236.6, 240.1, 248.2, 248.5, 251.1, 251.3, 251.5, 254.6, 255.0, 255.1,
  259.1.
- a changed register is live: 31.2, 32.0, 32.1, 32.2, 32.7, 33.4, 33.5,
  33.6, 64.1, 64.2, 64.4, 64.5, 64.6, 64.7, 65.4, 72.1, 72.2, 72.4, 72.5,
  72.6, 72.7, 73.4, 102.0, 102.1, 104.0, 104.1, 104.2, 104.6, 104.7, 105.0,
  105.4, 105.5, 105.6, 110.2, 120.3, 120.4, 120.5, 120.6, 144.1, 144.2,
  176.0, 176.1, 176.3, 176.4, 176.5, 176.6, 176.7, 177.2, 177.3, 177.4,
  250.0, 250.1, 250.2, 250.6, 251.0, 251.2.
- the changed operands can change live flags: 24.4, 24.7, 25.0, 142.5,
  246.6, 252.0, 252.1, 252.2.
- R-FLAGS by the static checker, not reviewed: 26.4, 30.4, 62.4, 70.4,
  102.4, 112.4, 168.4, 174.4.
- R-PAD by the static checker, not reviewed: 266.0, 266.1, 266.2, 266.3,
  266.4, 266.5, 266.6, 266.7, 267.0, 267.1, 267.2, 267.3, 267.4, 267.5,
  267.6, 267.7.
- R-DEADREG by the static checker, not reviewed: 195.4, 235.4.
- unsupported encoding, IT slot, or an unproved entry path: 175.5.
- the branch predicate changes: 125.2, 135.3, 177.7, 197.1, 257.2.
- a changed flag is live: 198.4, 204.4.
- the changed destination can change a live data operand or flags: 142.1,
  142.2.

### Scope of the bodies closed with the linked checker

The conditions under [Scope](#scope) apply to every approval. A verdict that
also rests on a fact of the linked firmware says so in the body's ledger
note, and a build that changes the fact needs a new review of that body:

| Body | Its verdicts rest on |
| --- | --- |
| `sli_rail_7ccc3c14971040883cbefc15a5cc66b4` | Any handle, a NULL or 36-byte address configuration, and any AAPCS result of the address setters. |
| `sli_rail_d098fb7ee08dc8d454a1df118de69bc4` | A shift count of 6..13 and a length of at most 4 on the short-copy path, both set by linked code. The ring is BUFC buffer 0 or 3 and the length is at most 0xffff at every linked caller. |
| `sli_rail_99f0e717b1ae5f07aeace88464176fa9` | The callback table keeps its linked initial values, with the firmware as its only writer. |
| `sli_rail_8fe50548d7c92364e9952b2618407b80` | Nothing beyond the general scope. A fixture case with a linked callee's residue kills the one substitution a review found observable. |
| `sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f` | The callback table keeps its linked initial values, with the firmware as its only writer. The action callback slot holds the linked function, which returns 0. |
| `sli_rail_d02596bebc40577addedcb0f3fcccabb` | The offset argument is a sign-extended byte at both linked entries: the caller that sign-extends it from a byte, and the one call of `RAIL_SetRssiOffset`, with the constant -11. |
| `sli_rail_c56d74b2e97779a8ba6abf73cb41be06` | `CCR.DIV_0_TRP = 0` for the five substitutions of `cbz r0` at 116.0, 116.1, 116.2, 117.4 and 117.7: each divides by zero where retail skips the division, and for 117.4 and 117.7 that is the only condition. For the other range verdicts, the one linked caller's stack arguments (a constant 1, a UXTB result and a constant 0, each a byte in a full word) and the linked clock-rate query and assertion function. |
| `sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9` | Any 32-bit clock value, with the linked 64-bit division helper. |

`CCR.DIV_0_TRP = 0` is part of the general scope, which the reviewers
established from the startup code and from the linked images' writes to the
System Control Space. For the last review the proposer also searched both
images for anything that addresses `CCR`. That search has limits: it
followed a register loaded with the base `0xE000ED00` or `0xE000E000`
through fall-through code only, not across branches, and it did not follow a
register based on `0xE000E100`, from which `CCR` is at offset `0xc14`. The
reviewer's own search is a dataflow over the control-flow graph from every
System Control Space literal and immediate, following aliases and offsets.
It resolved 96 accesses and found none to `CCR` or its Non-secure alias, in
either image. The condition rests on that search and on the scope statement,
not on the proposer's.
