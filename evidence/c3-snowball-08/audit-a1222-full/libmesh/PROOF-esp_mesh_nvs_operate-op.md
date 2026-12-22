<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_mesh_nvs_operate: the op word is 0..3 in domain (for review)

Author: a1222-scmesh-ma (claude/a1222-scmesh-ma), 2026-12-22. Status: **for independent review**. Not in
`tools/infeasible_sites.json`. The cases it concerns are labelled beyond domain by the libmesh screen
(`oracle/rv32/w5x_msg_fields.json`, `esp_mesh_nvs_operate` arg 0 +0), which only removes credit.

Archive: the pinned C3 `libmesh.a` (sha256 `5158635a…2c70`), member `mesh_config.o`. Offsets are from
the named function.

## Claim

At entry of `esp_mesh_nvs_operate`, the word at a0+0 (the operation) is 0, 1, 2 or 3. Hence:

| Site | Instruction | Arm without in-domain execution |
|---|---|---|
| 0x9a | `bltu a4,a5,.L4` (a4 = 5, a5 = `lw 0(s1)`) | taken, 0x82 (op > 5) |

The jump-table entries for ops 4 and 5 (`.L10` at 0x348, `.L8` at 0x378) are likewise never executed.

## 1. References to the body

A relocation scan of all 17 pinned archives (every relocation type, against `esp_mesh_nvs_operate` or
`.text.esp_mesh_nvs_operate`, with any addend) finds exactly four, all `R_RISCV_CALL` in `mesh_config.o`.
No ESP-IDF source or header names the symbol, and the C3 ROM linker scripts do not. The body is not
address-taken.

## 2. The four call sites

Each builds a stack record and passes its address in a0; the word at +0 is a constant stored just before the call:

| Caller | Call | Store of +0 | Value |
|---|---|---|---|
| `esp_mesh_nvs_init` | +0x1e | `li a5,1; sw a5,8(sp)` at +0x18/+0x1c, a0 = sp+8 (+0x1a) | 1 |
| `esp_mesh_nvs_init` | +0x2c | `li a5,3; sw a5,8(sp)` at +0x26/+0x2a, a0 = sp+8 (+0x28) | 3 |
| `esp_mesh_nvs_set_assoc` | +0x34 | `li a4,2; sw a4,8(sp)` at +0x28/+0x2e, a0 = sp+8 (+0x2a) | 2 |
| `esp_mesh_nvs_set_layer` | +0x32 | `sw zero,8(sp)` at +0x2c, a0 = sp+8 (+0x28) | 0 |

Between each store and its call there is no other store to sp+8 and no call (straight-line code; the
only other store is the `sh` of the halfword at sp+12). At the first `esp_mesh_nvs_init` site the
record is rewritten (+0x2a) after the first call returns, so the callee's view at the second call is 3.

## 3. Inside the body

s1 = a0 (+0xe). The body reads `lw 0(s1)` at +0x50 (log argument, after the handle check) and +0x94
(the switch); nothing in the body stores through s1 before +0x94. Hence op ∈ {0, 1, 2, 3} at 0x9a,
and the taken arm (op > 5) has no in-domain execution.

## Cases

Searched case 13 of the A-1222-full regrade (op = 0x40000) was the only witness of 0x9a→0x82; it is
now labelled. The site becomes one-way and needs this proof to count.
