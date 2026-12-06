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
