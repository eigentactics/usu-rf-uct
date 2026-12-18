<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_coex_recalculate_wifi_time_slice` 0xae not-taken (NULL phase): REJECTED (reachable)

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. **Rejected by review 21**
(`../infeasible-review-21/REVIEW.md`, `rejected-sites.txt`). 0xae's fall-through is reachable in
domain:
- in a coex build, the task running `scan_op_end` blocks in `coex_schm_lock`'s `portMAX_DELAY` take;
- the application calls the public `xTaskAbortDelay()` on it (`INCLUDE_xTaskAbortDelay` = 1);
- the take returns 0, the lock fails, and slot 472 returns NULL.

The failing step is argument step 2, "a `portMAX_DELAY` take does not fail". A coordinator ruling now
forbids that assumption. Two facts below still hold, and the review confirmed them: `coex_schm_env`+0
is never NULL after the first counter change, and every scheme table has phase count 1–5. The
document is kept as the record of the rejected claim.

## Site

`pm_coex_recalculate_wifi_time_slice` (libpp `pm_coex.o`, sha256 `cc2a0cf5…6333`):

    28: beqz a0,.L36            # osi+400 (_coex_status_get) returned 0: leave
    ...
    a2: li   a0,0
    a4: lw   a5,472(a5)         # osi+472: _coex_schm_get_phase_by_idx
    aa: jalr a5                 # phase 0
    ac: mv   s5,a0
    ae: bnez a0,.L40            # fall-through 0xb0: assert exit (line 89)

The fall-through needs `_coex_schm_get_phase_by_idx(0)` to return NULL on a path where
`_coex_status_get()` returned non-zero at 0x26/0x28. Every path to 0xa4 passes 0x28's non-zero arm.

## Slots (default OS adapter, class A)

`components/esp_wifi/esp32c3/esp_adapter.c`:
- +400 `_coex_status_get` = `coex_status_get_wrapper` → `coex_status_get(COEX_STATUS_GET_WIFI_BITMAP)`.
- +472 `_coex_schm_get_phase_by_idx` = `coex_schm_get_phase_by_idx_wrapper` →
  `coex_schm_get_phase_by_idx(idx)`.
- Both return 0 / NULL when neither `CONFIG_SW_COEXIST_ENABLE` nor `CONFIG_EXTERNAL_COEX_ENABLE`
  is set. In such a build 0x28 always leaves, and 0xa4 is unreachable. The rest covers a coex build.

## libcoexist (`libcoexist.a`, sha256 `f0d97c7c…b1ed5`, members `coexist_api.o`, `coexist_scheme.o`)

**What NULL needs.** `coex_schm_get_phase_by_idx` (`coexist_scheme.o`) returns NULL only if:
- (a) `coex_schm_lock` returns non-zero (0x14); or
- (b) the scheme pointer `coex_schm_env`+0 is NULL (0x1e); or
- (c) `idx` ≥ the scheme's byte 0, its phase count (0x24).

Otherwise it returns scheme + 2 + 4·idx, which is non-NULL.

**What non-zero `coex_status_get` needs.** `coex_status_get(m)` returns 0 unless
`~m & coex_schm_status_bitmap_get()` ≠ 0. `coex_schm_status_bitmap_get` builds its bitmap only from
the `coex_schm_env` counters at +6, +8, +10, +56 and +60 (one bit each, set iff the counter is
non-zero). So at 0x26 at least one counter is non-zero.

**`coex_schm_env`** is a 64-byte `.data` object in `coexist_scheme.o` (its `.LANCHOR0`).
- **Initial value:** zero, except byte 58 = 1. So the counters, +0 and +16 start at zero.
- **Writers:** every store in every `coexist_scheme.o` function that references `.LANCHOR0`:
  - +0: `coex_schm_status_change` (≈100 stores) and `coex_schm_init` 0x64. Each stores the address of
    a static scheme table (`coex_schm_all_default` and the other `coex_schm_*` `.rodata` objects),
    never NULL.
  - +6/+8/+10/+56/+60: `coex_schm_status_bit_set` and `coex_schm_status_bit_clear` only.
  - +16 (the scheme semaphore): `coex_schm_init` 0x2c only, the result of `_semphr_create`, written
    once while +16 is 0.
  - Others: +4 (phase index), +12, +20, +24/+25, +28, +52, +58. None is +0, +16 or a counter.
- **No other object writes it.** Across all 19 esp32c3 archives, the only relocation naming
  `coex_schm_env` outside `coexist_scheme.o` is `coexist_param.o` `coex_rom_data_init` +0x1e/+0x26.
  That code stores its address into the ROM pointer `coex_schm_env_ptr`.
  - The ROM (rev0, rev3, rev101) uses `coex_schm_env_ptr` only in `coex_schm_lock` and
    `coex_schm_unlock` (loads of +16) and `coex_schm_interval_set` (store to +12).
  - No ROM code stores to `coex_schm_env_ptr`.
- **No deinit clears it.** `coex_schm_deinit` has no reference in any of the 19 archives or in the
  ROM. `coex_deinit` tail-calls `coex_core_deinit`, which is `li a0,0; ret`.

**The counters change only under the lock, and `coex_schm_status_change` runs first.**
`coex_schm_status_bit_set` calls `coex_schm_lock` at 0x10 and leaves at 0x18 if it fails. Once a
counter changes it sets `s0` = 1, and calls `coex_schm_status_change` at 0x68 before
`coex_schm_unlock` at 0x70. `coex_schm_status_bit_clear` only clears bits.

## Argument

1. At 0x26 some counter is non-zero. All counters start at 0, and only `bit_set` can make one
   non-zero. So an earlier `coex_schm_status_bit_set` passed `coex_schm_lock` and then ran
   `coex_schm_status_change`. From then on `coex_schm_env`+0 is non-NULL, because every later write
   to +0 is a static table. That rules out (b).
2. That `bit_set` passed `coex_schm_lock`. `coex_schm_lock` is ROM-bound (`rom.ld`, 0x400018e8):
   - it loads `coex_schm_env_ptr`→+16;
   - it returns 259 if that is NULL;
   - otherwise it returns 0 iff `_semphr_take(sem, 0xffffffff)` returns 1.
   
   Neither `coex_schm_env_ptr` nor the semaphore it reaches changes after `coex_pre_init` (writers
   above; `coex_pre_init` runs once, from the `init_coexist` system-init step).
   `_semphr_take` = `esp_coex_common_semphr_take_wrapper` maps 0xffffffff to
   `xSemaphoreTake(sem, portMAX_DELAY)`, which returns `pdTRUE` (`INCLUDE_vTaskSuspend` = 1). So the
   lock in `coex_schm_get_phase_by_idx` also returns 0. That rules out (a).
3. `idx` = 0 (0xa2). Every table `coex_schm_status_change` or `coex_schm_init` can store has phase
   count ≥ 1: 103 tables, counts 1–5, read from retail `.rodata`. The tables are `WEAK`, and no
   other object in the 19 archives defines any of them. `libbtdm_app*.a` `coex_schm.o` defines only
   `coex_schm_btdm_env`. That rules out (c).

So `_coex_schm_get_phase_by_idx(0)` is non-NULL whenever 0xa4 runs, and 0xae always branches.

## Scope and assumptions

- Retail code only; no memory corruption.
- Default OS adapter (class A).
- (Rejected) FreeRTOS `INCLUDE_vTaskSuspend` = 1 was taken to mean a `portMAX_DELAY` take cannot
  fail; `xTaskAbortDelay` breaks that (review 21).
- The application does not define its own strong `coex_schm_*` tables. They are undeclared library
  internals, not public API.
- No task-priority assumption: the argument holds for any interleaving, because each fact used is
  monotone (the scheme pointer, the semaphore and the pointer to it never return to NULL).

## Regenerate

No listings are tracked. Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf`.

    C=$IDF_PATH/components/esp_coex/lib/esp32c3/libcoexist.a
    mkdir -p cx && (cd cx && riscv32-esp-elf-ar x $C)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn cx/coexist_scheme.o > coexist_scheme.dis
    riscv32-esp-elf-objdump -s -j .data.coex_schm_env cx/coexist_scheme.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=coex_status_get cx/coexist_api.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=coex_rom_data_init cx/coexist_param.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=pm_coex_recalculate_wifi_time_slice <libpp.a pm_coex.o>

ROM: `riscv32-esp-elf-objdump -d` of `esp32c3_rev{0,3,101}_rom.elf` (ESP-IDF `esp-rom-elfs`). Grep
for `<coex_schm_env_ptr>` and `<coex_schm_deinit>`. Reference scans over the 19 esp32c3 archives:
`readelf -rW` per member for `coex_schm_env`, `coex_schm_deinit` and the `coex_schm_*` table names;
`readelf -sW` for `OBJECT` definitions of `coex_schm_*`.
