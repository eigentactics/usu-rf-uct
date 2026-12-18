<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review: libpp `pm_coex_recalculate_wifi_time_slice` 0xae

Reviewer: independent subagent (Claude), 2026-12-18. I worked blind first, in
`reviewer/verdicts-before-proofs.txt`, and read `proofs/evidence/c3-snowball-07/strength/forceflag/PROOF-0xae.md`
afterwards. The task named `proofs/PROOF-0xae.md`, but that path does not exist. The only proof file
present is the one above.

Inputs: libpp.a `cc2a0cf5…6333`, libcoexist.a `f0d97c7c…1ed5`, ROM ELFs `esp-rom-elfs/20260528`
rev0/rev3/rev101, ESP-IDF v6.1.1 sources. I disassembled with `riscv32-esp-elf-objdump -dr
--no-show-raw-insn --disassemble=NAME`. I also ran whole-object/ROM dumps for the writer sweeps.

## Verdict: REJECTED (reachable). See `rejected-sites.txt`.

The claim fails in exactly one step: "a portMAX_DELAY take can't fail". ESP-IDF ships
`INCLUDE_xTaskAbortDelay 1`. If an application calls `xTaskAbortDelay()` on the Wi-Fi-side task
while it is blocked in `coex_schm_lock` inside `coex_schm_get_phase_by_idx(0)`,
`xSemaphoreTake(…, portMAX_DELAY)` returns 0. That NULL return takes the 0xae assert arm. The
domain admits concurrency, public-API use and BLE+Wi-Fi coex configurations. Contention on the
scheme semaphore is ordinary with BT active.

## What I verified independently (agree with the author)

- Slot +472 = `_coex_schm_get_phase_by_idx`. I computed the offset with `offsetof` on
  `wifi_os_adapter.h` (+400 status_get, +440 interval_get, +444 curr_period_get). It is called with idx 0.
  It returns NULL iff (a) the lock fails, (b) env+0 is NULL, or (c) 0 >= table[0].
- The guard is at 0x28: `coex_status_get(1)` needs counter +8/+10/+56/+60 to be non-zero (the WIFI bit, +6, is
  masked out) and ROM `coex_core_status_get` to be non-zero. `bitmap_get` reads without the lock.
- **(b) holds.**
  - env+0 starts NULL. Its writers are `coex_schm_init` 0x64 and 103 stores in
    `coex_schm_status_change`. The first store is at 0x18, unconditional and before any branch. Every store
    has table provenance (`tools/check.py stores`).
  - Only bit_set and bit_clear write the counters. bit_set runs `status_change` before
    unlock whenever it stores.
  - Nothing outside `coexist_scheme.o`/`coexist_param.o` in the 17 pinned archives references
    `coex_schm_env`/`_ptr`.
  - The ROM, in all three revisions (semantically identical), only reads +16 and writes +12.
  - `coex_schm_deinit` is unreferenced, and `coex_core_deinit` is `li a0,0; ret`.
- **(c) holds.** There are 106 `.rodata.coex_schm_*` tables. 103 are stored, and the three `*_wifi_default`
  are never stored. Their counts are {1:12, 2:58, 3:28, 5:8}, with size = 2+4·count. The tables are WEAK.
  Overriding them is link-time, not public API, so it is out of domain, as the proof also states.
- **Lock with NULL semaphore** returns 259 (ROM and lib). So counters cannot be set without a
  semaphore, and that sub-case of (a) is also excluded.

## Disagreements with the proof

1. **Step 2 (rules out (a)) is wrong.** `xTaskCheckForTimeOut` tests `ucDelayAborted` before the
   `portMAX_DELAY` case (tasks.c `xTaskCheckForTimeOut`). `xTaskAbortDelay` accepts
   indefinitely blocked tasks (`eTaskGetState` → `eBlocked` when the event item is listed). Its
   "Scope and assumptions" section lists `INCLUDE_vTaskSuspend` but not `INCLUDE_xTaskAbortDelay`. The claim
   "No task-priority assumption … each fact used is monotone" covers the pointer half. It does not
   cover the semaphore-take outcome, which is not monotone.
2. Minor: the proof counts 19 esp32c3 archives. The pinned list (`analysis/c3-radio-archives.sha256`)
   has 17. My reference sweep over the 17 agrees with its result.
3. Minor: the proof says "103 tables". 106 are defined and 103 are storable. Its conclusion is
   unaffected.
4. Also noted by the proof and confirmed by me: env byte 58 is initialised to 1 (flexible period).
   That is irrelevant to the claim.

## Controls (all fire; `control/`)

- `control/status_change_null.dis` replaces the table load before the +0 store at 0x40 with
  `li a5,0`. `check.py stores` reports `('40','a5','other')` and exits 1.
- `control/bad.o`, compiled from `bad.c`, defines a strong `coex_schm_bt_idle_wifi_scan` with phase count 0.
  `check.py tables` flags it.
- `control/libbad.a` has a foreign writer `coex_schm_env.cur = 0`. `check.py refs` flags it.
- On the real inputs all three checks pass (106 tables ok, 103/103 stores, 0 foreign refs). So the
  method separates a breaking writer from the retail code. The rejection itself comes from the
  lock-failure path, which none of the writer sweeps can catch. That is the author's blind spot.

## Reproduce

    source ~/esp/esp-idf/export.sh
    cd ~/scratch/infeasible-review-21/reviewer
    python3 -I tools/check.py tables x/coexist_scheme.o
    python3 -I tools/check.py stores status_change.dis
    python3 -I tools/check.py refs $(sed "s#^#$HOME/esp/esp-idf/#" archives.txt)
    python3 -I tools/check.py stores control/status_change_null.dis   # must fail
    python3 -I tools/check.py tables control/bad.o                     # must fail
    python3 -I tools/check.py refs control/libbad.a                    # must fail
    grep -n INCLUDE_xTaskAbortDelay ~/esp/esp-idf/components/freertos/config/include/freertos/FreeRTOSConfig.h
