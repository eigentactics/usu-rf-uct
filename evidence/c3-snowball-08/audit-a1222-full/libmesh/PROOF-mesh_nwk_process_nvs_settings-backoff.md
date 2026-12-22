<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF (for review): s_history_root_backoff is 0..10 when mesh_nwk_process_nvs_settings is entered

Author: a1222-scmesh fork M-C, 2026-12-22. Audit A-1222-full, finding "0x7e counter 0xe8 DOUBT" for
`mesh_nwk_process_nvs_settings` (libmesh.a `mesh_parent.o`). This is a screen fact (the value set of a
global field), not an infeasible-site proof: no site becomes one-way through it. It is what lets the screen
label the fixture's 0xe8 and what makes the twin's value 10 an in-domain witness of +0x7e→+0x25c.

## Claim

At every entry to `mesh_nwk_process_nvs_settings` and `esp_mesh_parent_select`, the byte
`s_history_root_backoff` holds a value in 0..10.

## Writer census (anchor- and addend-aware)

- The object is the 1-byte section `.bss.s_history_root_backoff` of `mesh_parent.o` (NOBITS, size 1). Its
  only symbols are the section symbol and the local anchor `.LANCHOR55` (value 0, same section). No
  archive member defines or references a global named `s_history_root_backoff` (`nm` over the 17 pinned
  archives). Being local, it can be addressed only from `mesh_parent.o`.
- `mesh_parent.o` has 10 relocations against `.LANCHOR55` or the section symbol, all with addend 0
  (five HI20/LO12 pairs). The stores among them:
  1. `mesh_nwk_process_nvs_settings` +0x78: `sb` of `zext.b(old + 1)` where `old` is the `lbu` at +0x6e
     through the same address;
  2. `mesh_nwk_process_nvs_settings` +0x26c: an instruction of kind sb;
  3. `esp_mesh_parent_select` +0x744: an instruction of kind sb.
  The other pairs are loads (`nvs_settings` +0x6e, `esp_mesh_parent_select` +0x1bc and +0x1fa).
- No pointer to the object escapes: every use is a direct HI20/LO12 access (no `addi` of the address into a
  register passed on).

## Invariant

- Initial value 0 (.bss).
- Store 1 writes `old + 1`. If that exceeds 10, +0x7e (a branch when 10 < (unsigned) a4) branches to +0x25c, which reaches
  store 2 (+0x26c) with no call, `ecall` or loop in between, so the value 11..(old+1) is replaced by 0 before
  the function can return or yield. With `old` in 0..10 the stored value is 1..11, and 11 is reset at once.
- Store 3 writes 0.
- Callers: `mesh_nwk_process_nvs_settings` has one CALL relocation (`esp_mesh_parent_select` +0x150), and
  `esp_mesh_parent_select` one (`mesh_nwk_task_main` +0xd10); neither address is taken. So every load and
  store above runs on the mesh nwk task, and no other task can observe the transient 11.
- By induction over the stores, the value seen at entry is 0..10.

## Reachability of the bound

Any value 0..10 can be stored: each call that passes +0x4a..+0x66 (a0+2 == 0, g_mesh_nvs_settings's
halfword == 1, a0+3 == 0, `.LANCHOR35`+4 non-zero, `.LANCHOR31` bit 0 clear) adds one, and only +0x25c and
`esp_mesh_parent_select` +0x744 clear it. The twin uses 10 (the set's largest member, as the A-1222 screens
do); it is not shown on a board that ten such parent selections happen in a row.

## Assumptions outside the claim

- One mesh nwk task at a time (`esp_mesh_nwk_task_init` / `_deinit` pairing).
- No out-of-bounds write from another object.

## Where it is used

- `oracle/rv32/w5x_global_overrides.json` `s_history_root_backoff` 0:1 = 0..10 (screen (iii) rule; also
  read by `esp_mesh_parent_select`).
- `domain_overrides.json`: the twin of `mesh_nwk_process_nvs_settings` case 18 with the counter at 10.
- Control: `tools/test_w5x_a1222full_mc.py`.
