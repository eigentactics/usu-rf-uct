<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# lmacSetTxFrame: 8 one-way sites infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `lmac.o` `.wifiextrairam.4` `lmacSetTxFrame(void *ac, uint8_t a1)`.
Ledger before this batch: 18/27, partial. The new in-domain case (trc NULL with lmacConfMib+46 clear)
closes 0x148, giving 19/27. This proof covers the other 8 sites.

| Site | Arm the fixture cannot take | Depends on |
|---|---|---|
| 0xc | fall-through to 0xe (a1 != 0) | **P1** |
| 0x76 | fall-through to 0x78 (lmacConfMib+46 != 0) | **P3** |
| 0x80, 0x8c, 0x1b6 | never executed: reached only through 0x78 | **P3** |
| 0xa2 | fall-through to 0xa6 (g_mesh_is_started != 0) | **P2** |
| 0xb2 | never executed: reached only through 0xa6 | **P2** |
| 0x130 | taken arm to 0x19a | **L** (local) |

The domain rules applied below:
- Arguments are judged from their real callers, including ROM callers that reach the body through a
  function-pointer slot.
- Globals are judged by the values their writers store.
- An exported function that no ESP-IDF header declares is not public API. This is the coordinator's
  ruling of 2026-12-17 (`evidence/c3-snowball-03/README.md`, GPIO-debug dispositions), applied in
  review 10 (`evidence/c3-snowball-07/strength/infeasible-review-10/REVIEW.md`, item 5).

## Local control flow

- 0xc tests a1. Its fall-through 0xe..0x14 loads `our_wait_eb` and joins 0x16. The taken arm (0x46)
  loads `*ac` and also joins 0x16.
- 0x62..0x76 load `.LANCHOR0+46`. In `lmac.o`, `.LANCHOR0` and `lmacConfMib` are both at offset 0 of
  the same section, and `lmacConfMib` has size 48. So 0x76 tests lmacConfMib+46.
- From 0x78 the body tests +45 (0x80). It then reaches 0x8c (from 0x84) or 0x1ac..0x1b6, then
  rejoins at 0x90/0x94. No other branch targets 0x78..0x8e or 0x1ac..0x1bc, so 0x80, 0x8c and 0x1b6
  run only after 0x76 falls through.
- 0x9a..0xa2 load `g_mesh_is_started` (byte) and test it. 0xa6..0xb2 are reached only by that
  fall-through. 0xb2's comparison (`a1 < s0` after the lifetime subtraction) lies on that path alone;
  0xb8 is also reached from 0x1f4, which is why 0xb8 is not listed.

## P1: a1 == 0 at every real call

- **Flash callers.** Across the 17 retail archives the only call relocation to `lmacSetTxFrame` is in
  `lmacTxFrame` (+0x268). It sets a1 to 0 immediately before the call (+0x264).
- **Address taken.** The only other relocation is in `wdev_funcs_init`, which stores
  `&lmacSetTxFrame` into `pp_wdev_funcs`.
  - **Slot (authority: the review-23-approved slot lemma,
    `evidence/c3-snowball-07/strength/wdevslots/`):** `out/slotmap.txt` gives **+232** =
    `lmacSetTxFrame`. `wdev_funcs_init` advances its base register (+128, +256, …), so the slot is
    not read off the store's own offset.
- **ROM readers of +232.** `out/scan3x-rev0.tsv`, `-rev3.tsv` and `-rev101.tsv` list exactly one
  reader in each revision: ROM `lmacTxFrame` (rev3 0x4003cb58).
  - It sets a1 to 0 right before the call, as the flash copy does.
  - Its binding is also commented out in `esp32c3.rom.ld`.
  - `out/escapes-*.tsv` has no entry for slot 232.
  - An independent rerun of review 25's `slotscan2.py` at offset 232 agrees. Its coarse list adds
    only `sta_input` loads of its own structures.
- **Flash table calls.** No flash function that references `pp_wdev_funcs` loads `…,232(reg)` (or
  +172) from a non-stack base.
- **Conclusion.** Every real call passes a1 = 0, so 0xc always takes 0x46.

## P2: g_mesh_is_started is always 0

- **Flash.** Across the 17 archives every relocation against `g_mesh_is_started` is a load, a
  `LO12_I` with `lbu`. That includes `mesh_wifi_event_cb` in libmesh and the pm functions in libpp.
  There is no `LO12_S` store.
- **The ROM pointer.** `net80211_data_ptr_init` publishes `&g_mesh_is_started` to the ROM through
  `g_mesh_is_started_ptr` (0x3fcdf8d8). No flash code other than that store references the pointer.
- **ROM.** In rev0, rev3 and rev101, each of the 15/15/17 loads of `g_mesh_is_started_ptr`
  (`-1832(…)`) is followed only by loads through the loaded register. None stores through it.
- **Conclusion.** The byte keeps its zero `.bss` value, so 0xa2 always takes 0x1be.

## P3: lmacConfMib+46 is always 0

- **Initialisation.** `lmacInit` fills +0..+16. The audit cited in the case family (snowball 07,
  `strength/AUDIT.md`) records the values. +46 starts at 0 (`.bss`).
- **Writers.**
  - The only store covering byte 46 that is based on `lmacConfMib` or on `lmac.o`'s `.LANCHOR0`
    comes from `esp_wifi_set_11b_tx_plcp` (+0xc stores a0 at +46; +0x8 stores a1 at +45).
  - Stores at +44..+46 in functions that also reference `lmacConfMib` are into other objects: for
    example, `ppRxFragmentProc` +0x31a stores through s5, which it loads from `16(s4)`, a buffer.
  - In the ROM, `lmacConfMib_ptr` (0x3fcdf964, `-1692(…)`) is loaded only by functions whose stores
    at +44..+46 go through other registers (`ppRxFragmentProc` in all three revisions, a buffer as
    in flash). The ROM `ppRxFragmentProc` binding is also commented out in rom.ld.
- **The writer is out of domain.** `esp_wifi_set_11b_tx_plcp` has no relocation against it in any
  of the 17 archives, no ROM reference, and no declaration in any ESP-IDF header or source. Under
  the 2026-12-17 ruling it is not public API.
- **Conclusion.** +46 stays 0, so 0x76 always takes 0x94.

## L: 0x130 never takes 0x19a

- Facts:
  - a5 is the flags word loaded at 0x1e.
  - a7 = 0x400000 from 0x2e.
  - 0x3e branches on `a5 & 0x400000` (in a1): set goes to 0x40, then 0x62. Clear goes to 0x4c.
  - 0x50 branches to 0xf0 (`.L26`) when bit 7 is clear.
  - 0x50 is the only branch to 0xf0. No branch targets 0xf2..0x130.
  - Between 0x1e and 0x130 on this path, a5 and a7 are not written: 0x56 writes a5, but only on the
    bit-7-set path, and a7 has no later writer.
- So at 0x12a..0x130, `a4 = a5 & 0x480000` with bit 22 clear, which gives 0 or 0x80000. It can never
  equal a7 = 0x400000.
- The `beq` at 0x130 is never taken, so 0x130 always falls through to 0x134. (The ledger's one-way
  list shows 0x134 taken.)

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`). No retail listings are shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    for a in $L/*.a; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $a; done > all.s
    grep -E "R_RISCV.*\s(lmacSetTxFrame|g_mesh_is_started|g_mesh_is_started_ptr|esp_wifi_set_11b_tx_plcp|lmacConfMib(_ptr)?)(\+|$)" all.s
    riscv32-esp-elf-ar x $L/libpp.a lmac.o && riscv32-esp-elf-readelf -s lmac.o | grep -E "LANCHOR0|lmacConfMib$"
    for r in rev0 rev3 rev101; do E=~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf
      python3 -I evidence/c3-snowball-07/strength/infeasible-review-25/reviewer/tools/slotscan2.py $E 232
      riscv32-esp-elf-objdump -d --no-show-raw-insn $E | grep -n -A6 -E -- "-(1832|1692)\("; done
    grep -rn esp_wifi_set_11b_tx_plcp $IDF_PATH/components --include=*.h --include=*.c   # no output
