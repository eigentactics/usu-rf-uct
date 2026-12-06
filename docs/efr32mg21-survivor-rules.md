<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# EFR32MG21 mutation survivor review

Two independent reviewers checked the surviving single-bit substitutions
against the pinned EFR32MG21 RAIL archive and the STYRBAR Thread images on
2026-12-06. They agreed on 20 bodies, including one with zero survivors.
The receipts keep the measured mutation counts and record how many of
the survivors were cleared by review. [SDK pin](../sdk/simplicity-sdk.lock)
and [archive pins](../sdk/efr32mg21-archives.sha256).

## Scope

The approvals apply to the Secure-only, non-TrustZone STYRBAR build with
`SCB->CCR.DIV_0_TRP = 0`. At the sites reviewed under R-BLXLR, the link
register holds an ordinary Thumb return address. An entry carrying an
exception or Security function return value requires a fresh review.
Review the affected cases again for a Non-secure image or with the
divide-by-zero trap enabled. [Armv8-M Architecture Reference Manual](https://developer.arm.com/documentation/ddi0553/latest).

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
| R-FLAGS | Every changed flag is overwritten before its next read or is dead at return. Include IT blocks, conditional branches and carry consumers, and follow any calls that preserve a live flag. |
| R-DEADREG | The extra destination is dead on every path, with any callee-saved value restored. Follow its value through callees that pass it through until a write replaces it or the chain returns. |
| R-SAMEVAL | The old and new operands or stored values agree on every incoming path. Prove any required register equalities and check side effects. |
| R-RANGE | The differing operation agrees for all reachable operands. Establish the range from load width, structural bounds, or every relevant direct and indirect caller. |
| R-MOD | The changed intermediate value gives the same result at each use after the actual arithmetic modulus or truncation. |
| R-TBB | The redirected table branch reaches the same observable path. Any extra instructions may change only dead state, and their execution must be architecturally valid. |
| R-DIV0 | The extra unsigned divide has a zero numerator. The result is zero for a nonzero divisor, and a possible zero divisor requires `DIV_0_TRP = 0`. |
| R-SCRATCH | A different stack output is correctly sized and aligned, remains disjoint from outgoing arguments and saved state, and is never read back by the caller. Check the linked callee's access contract. |
| Callee contract | A property of the callee's output must hold for every allowed input and every linked definition. A relation between separate calls requires independent caller-side evidence. |

The register and flag rules use Arm's procedure call standard together
with liveness in the actual archive and linked image. In particular, an
ABI scratch register may still hold a live input across an internal call.
[Procedure Call Standard for the Arm Architecture](https://github.com/ARM-software/abi-aa/blob/2025Q1/aapcs32/aapcs32.rst).

The grading replay rejects the reviewed unpredictable Thumb encodings,
uses two different code and call-stub placements, and includes the added
input and channel-table witnesses. Every surviving substitution needs a
review that covers the current body, configuration and caller domain.
