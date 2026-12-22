<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mesh_send_process_flag: ctx and ctx->data are non-NULL, and flag & 0xe ≠ 0, in domain (for review)

Author: a1222-scmesh-ma (claude/a1222-scmesh-ma), 2026-12-22. Status: **for independent review**. Not in
`tools/infeasible_sites.json`; the cases are labelled (`w5x_msg_fields.json`: "nonnull" a0, "nonzero"
a0+0, "mask" 0xe on a1).

Archive: pinned C3 `libmesh.a` (sha256 `5158635a…2c70`), member `mesh.o` (callers), `mesh_utilities.o`
(`esp_mesh_create_context`).

## Claim

At entry of `mesh_send_process_flag(ctx, flag)`: ctx ≠ 0, the word at ctx+0 ≠ 0, and flag & 0xe ≠ 0. Hence:

| Site | Instruction | Arm(s) without in-domain execution |
|---|---|---|
| 0x8 | `bnez a0,.L178` | fall-through 0xa (ctx NULL) |
| 0x14 | `bgeu a5,a4,.L191` | both: only behind 0xa |
| 0x6a | `bnez a5,.L180` (a5 = `lw 0(a0)`) | fall-through 0x6c (data NULL) |
| 0x76 | `bgeu a5,a4,.L191` | both: only behind 0x6c |

0x26/0x2c and 0x88/0x8e lie only behind 0x14 and 0x76 (approved class A/B entries). The flag rule
removes no site: every flag-bit arm keeps an in-domain witness (flags 2, 4, 8, 0xff, 0x101a…).

## 1. References

All 17 pinned archives: two references, `R_RISCV_CALL` at `esp_mesh_send` +0x1dc and
`esp_mesh_send_mgmt` +0x1a0. Not address-taken; no ESP-IDF source names it.

## 2. ctx and ctx->data

`esp_mesh_create_context` returns 0 (+0xc) or s0 = a `mesh_malloc(48)` result tested non-NULL (+0x38).
On the second path it stores a second `mesh_malloc` result at s0+0 (+0x5a `sw a0,0(s0)`), returns s0
only if that is non-NULL (+0x5c `bnez a0`), and otherwise frees s0 and returns 0 (+0x68/+0x70).

- `esp_mesh_send`: +0x196 calls it, +0x19e `mv s0,a0`, +0x1a0 `beqz a0,.L328`; between there and the
  call (+0x1dc, a0 still the result) the only stores through a0 are `sw 40(a0)` (+0x1c6, +0x1d4) and
  `sb 18(a0)` (+0x1d8); word 0 is only read (+0x1a4).
- `esp_mesh_send_mgmt`: +0x15c, +0x164 `mv s1,a0`, +0x166 `beqz a0,.L246`; stores before +0x1a0 are
  `sw 40(a0)` (+0x18a, +0x198) and `sb 18(a0)` (+0x19c).

So ctx ≠ 0 and ctx+0 ≠ 0 at both calls. (Concurrency: the context is a fresh heap object not yet
published to any queue or global, so no other task can write it.)

## 3. flag

- `esp_mesh_send`: a1 = s7. s7 is written at +0x96 (`mv s7,a2`, the app's flag), +0xe8 (`ori 18`) and
  +0x3d4 (`ori 10`), all before +0x118; every path to +0x1dc passes +0x118/+0x11c `andi a5,s7,14;
  beqz a5,.L278` (`.L278` returns an error), and s7 is not written after it before the call.
- `esp_mesh_send_mgmt`: a1 = s4 = a1 | 0x101a (+0xce) or a1 | 0x1012 (+0xf8); every path to +0x1a0
  passes one of them (`.L231`/`.L233`, also reached from +0x2a2/+0x2a6). Both constants have bit 1 set.

So flag & 0xe ≠ 0. Flags 0, 1 and 0x10 (searched cases 13, 14, 15 and their log twins) are labelled;
in-domain twins with flags 2, 4 and 8 replace them (`domain_overrides.json`).
