<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mesh_parse_conflict_roots_ie: a0 and a2 are never NULL in domain (for review)

Author: a1222-scmesh-ma (claude/a1222-scmesh-ma), 2026-12-22. Status: **for independent review**. Not in
`tools/infeasible_sites.json`; the cases are labelled beyond domain (`w5x_msg_fields.json`, "nonnull").

Archive: pinned C3 `libmesh.a` (sha256 `5158635a…2c70`), member `mesh_quick.o`.

## Claim

At entry of `mesh_parse_conflict_roots_ie`, a0 ≠ 0 and a2 ≠ 0. Hence:

| Site | Instruction | Arm without in-domain execution |
|---|---|---|
| 0x1e | a branch to .L1610 when a0 is zero | taken, 0x6e |
| 0x28 | a branch to .L1610 when a2 is zero | taken, 0x6e |

(a1, the IE pointer, may be NULL: 0x24 keeps both arms.)

## 1. References

A relocation scan of the 17 pinned archives (every type, symbol or section, any addend) finds four
references, all `R_RISCV_CALL` in `esp_mesh_parse_conflict_roots_ie` (same member) at +0x1c, +0x2a,
+0x38 and +0x46. No ESP-IDF source, header or ROM linker script names the symbol.

## 2. The caller

`esp_mesh_parse_conflict_roots_ie`:
- +0x0 a branch to .L1665 when a0 is zero returns -1 when its a0 is NULL; +0x1a s2 copied from a0.
- +0xc s1 copied from a1; +0x10 a branch to .L1663 when a1 is zero returns when its a1 is NULL.
- +0x12 s0 copied from a2; +0x14 a branch to .L1663 when a2 is zero returns when its a2 is NULL.
- Each call passes a0 = s2 (+0x1a before the first call; a0 copied from s2 at +0x28, +0x36, +0x44) and
  a2 = s1 (a2 copied from a1 at +0x16 with a1 = s1, then a2 copied from s1 at +0x26, +0x34, +0x42); a1 = the words
  at s0+0, +4, +8, +12.
- s0, s1 and s2 are not written between the checks and the calls, and the callee preserves them (psABI
  callee-saved registers; the same assumption as review 40 item 4 for this archive).

So the body's a0 and a2 are non-NULL at every call.

## Cases

Searched cases 25 (a0 = 0) and 28 (a2 = 0) were the only witnesses of the taken arms; they are
labelled now. Both sites become one-way and need this proof to count.
