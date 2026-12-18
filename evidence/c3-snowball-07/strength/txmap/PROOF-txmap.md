<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Package 4: `ppMapTxQueue` returns only 0 or 1 to `ppTxPkt` (libpp `pp.o`)

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. It depends on lemma M
(`g_mesh_is_started` is always 0; `../LEMMA-g_mesh_is_started.md`, review 09). The listing of the three
functions is in `listing.txt`.

## Sites (`ppTxPkt`)

`map` is `ppMapTxQueue`'s return. The call is at 0xea, and its result goes to `a0`.
- 0xf2 `bnez a0` sends `map ≠ 0` to 0x16c.
- 0x16c `bne a0,s2,.L809`, with `s2` = 1, set by `li s2,1` at 0xcc on the straight-line path to
  0xea. `s2` is callee-saved and has no other write before 0x16c.
  - **0x16c taken** (→ 0x1ae) needs `map` ∉ {0, 1}. Infeasible.
- 0x1b0 `bne a0,2` (block `.L809` at 0x1ae). `.L809`'s only referrer is the branch at 0x16c. No
  `.rodata` relocation names it.
  - **0x1b0 taken and not-taken** both need `map` ≥ 2. Infeasible.

## The call chain is direct

- `ppMapTxQueue`'s only direct caller is `ppTxPkt` 0xea.
- `ppMapTxQueue` calls `pm_on_data_tx` directly (0xa2, 0xcc, 0x148). `pm_on_data_tx` is a tail call
  to `pm_tx_data_process` (`auipc t1` + `jr t1`).
- Both have `pp_wdev_funcs` slots (`wdev_funcs_init`), but those serve ROM callers. ROM code does not
  feed `ppTxPkt`'s `map`.
- None of the three is bound to ROM: `ppMapTxQueue` is commented out in `rom.eco3.ld` and
  `rom.eco7.ld`, and the other two are absent.

## `ppMapTxQueue` returns 0, 1, or `pm_on_data_tx(…, 1)`

The return register is `s1`, moved to `a0` at 0x66. `s1` is first loaded with a pointer at 0x22, but
every path to the epilogue `.L738` (0x58) sets it first:

| Exit | `s1` |
|---|---|
| 0x56 (`.L758`; from 0x54 and `.L742` 0xaa) | 0 |
| 0xd6 (`pm_on_data_tx` 0xcc returned 0) | 0 (0xd4) |
| 0xf6, 0x104 | 0 (0xd4 / 0xfc) |
| 0x108 (`.L745`; from 0xe0 mesh, 0x104, 0x12e, 0x196) | 1 |
| 0x152 (`.L744` path) | `pm_on_data_tx(…, 1)` return (0x148–0x150) |
| 0x178 (`.L759`; from `.L747` and `.L748`, entered with `s1` = 0 by `beqz s1` at 0x110) | 0 |

So `map` ≥ 2 only if `pm_tx_data_process` returns ≥ 2.

## `pm_tx_data_process` returns only 0 or 1 off the mesh path

Exits:
- `.L985` 0x48 with `a0` = 0 (from 0x6a/0x6c);
- `.L1000` 0x44, which returns the stack byte `sp+15`.

The byte at `sp+15`:
- It is set to 0 at 0x18.
- Its address is taken only at 0x3e (`addi a0,sp,15`), as the out-parameter of the mesh call
  `esp_mesh_quick_funcs`+0x80 (0x42).
- That call is reached only when `g_mesh_is_started` ≠ 0 (0x20 `beqz` → 0x5a). By lemma M it is
  never reached.
- Otherwise the byte is written only at:
  - 0x192, 0x21a: `a5` = 1 (`li a5,1` at 0x18c / 0x214);
  - 0x1a8: `s2`, which is `lbu 1(s0)`. 0x12e branches away unless it equals `s4` = 1 (0x12c).
  - 0x238: `s4` = 1. It is set at 0x12c, and on the `.L995` path through 0x232 only `s2`/`s3` are
    reassigned.
- No other instruction uses `sp+15`, and no other `sp`-derived address is passed to a callee. The
  callee-saved slots at 20–44(sp) are separate.

So off the mesh path `pm_tx_data_process` returns 0 or 1, `ppMapTxQueue` returns 0 or 1, and the
three `ppTxPkt` arms above cannot be reached.

## Scope

Retail code only; there is no memory corruption of the stack. Lemma M (approved, review 09) settles
the mesh condition. The two remaining `ppTxPkt` proof candidates from the audit are separate:
0x6c → 0x88 (TID ≥ 8) and 0x130 → 0x132 (kick 0).
