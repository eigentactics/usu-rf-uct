<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Re-entrant application log hook: sc_recv_callback_broadcast (C3 snowball 07)

Coordinator approvals 2026-12-19: the design (recorded transition, fail-closed freed memory), for
`sc_recv_callback_broadcast` only; and the 0x69a entry under review 33's condition.

## What is modelled

When `SnifGlob+24` (enable_log) is 1, the body's logging calls go to osi `_log_write`. That reaches
the application's vprintf hook (`esp_log_set_vprintf`) on the Wi-Fi task. A hook that calls
`esp_smartconfig_stop()` or `esp_smartconfig_start()` runs the transition inline:
`esp_smartconfig_internal_stop/start` → `esp_wifi_ipc_internal` (sync) → `ieee80211_ioctl`, then
`current_task_is_wifi_task()` → `esp_smartconfig_stop_local` / `_start_local` (reviews 28 and 33).
Such a hook is in domain.

## How (recorded, not linked)

1. **Pipeline** (`oracle/rv32/sc_pipeline.py`). Every libsmartconfig body is real here, and the
   frame step carries the app's hook: `log_hook` = target, ordinal, `stop` or `stop+start`, and the
   start config. `check_results` admits only hooks an app can install. At the target's n-th
   `_log_write`, the real `esp_smartconfig_stop_local` runs, then `start_local(config)`, returning to
   the log call.
   - The effect is recorded with the capture: the arena writes, plus the heap blocks the transition
     freed and did not hand out again.
   - Those blocks are fail-closed for the rest of the step: any access drops the chain as a use
     after free.
2. **Strict replay re-derives the record.** `Pipeline.verify` replays the stored chain from the
   root with the real retail stop/start. It fails closed if the recorded effect, or the capture,
   differs in any byte. Tier 2 (`tools/check-case-pools.sh`) replays every stored chain, including
   all 12 hook chains of `sc_chains/sc_recv_callback_broadcast.json`.
3. **Grading** (`wave49_callbacks.LOG_HOOK_TARGETS`). At the n-th `_log_write`, the recorded writes
   are applied in both the retail and the candidate image.
   - Any later access by the body to a recorded freed block stops the run, and `verify.Machine.run`
     raises "use after free". No case can silently pass through freed memory.
   - The stop-only path leaves `g_config_data` NULL. The body then faults; it is in
     `verify.FAULT_TARGETS`, so that is a fault outcome, and retail and the candidate must fault with
     the same kind at the same data address.
4. The body's argument is `sc_recv_callback`'s stack local (sp+8). Its 40 bytes are relocated
   into the arena at 0x3f00 (`STACK_ARG_TARGETS`). The body only loads through it (review 33 §C1).

## Stored cases (12)

- Stop-only: fault at +0x1a2 (before the region), and at +0x508 and +0x478 (inside
  0x3ca..0x6a4).
- Stop+start: either returns normally on the fresh zeroed table, or faults at +0x478 when the
  restart leaves the table NULL (review 33's non-reallocating restart).

No case reaches 0x69a's taken arm. Under review 33's condition the NULL-table paths are fault
outcomes outside the proof basis, so 0x69a is counted (`tools/infeasible_sites.json`).

## A hidden check this caught

The first grading run failed as a behaviour failure on a stop-only case. Retail faulted loading
`+4` of the NULL slot (0x508, `lbu a1,4(a5)`, before `lbu a2,3(a5)`). The candidate C, compiled
from `entry[4]` then `entry[3]`, had its loads reordered and faulted at `+3` first. The two runs made
the same calls and returned the same value; only the fault's data address differed. The fault
outcome compares that address, so the hook path exposed a divergence that no ordinary case could
reach. A compiler barrier in `targets/esp32c3/baseline/main/rate_helpers/sc_recv_callback_broadcast.c`
now keeps retail's load order. That is a source change; no other behaviour changes.

## Controls (`tools/test_wave49_log_hook.py`)

- A case without a hook runs with no hook state and no freed ranges.
- Every stored hook reaches its `_log_write` and ends as stored: a fault exactly where `fault_at`
  says, otherwise a return.
- A planted read after free (the `g_config_data` word marked freed; the body reloads it after the
  hook) faults with "use after free".
- A planted freed range that nothing reads leaves the run unchanged.

## Not covered here

`KISS_Find_channel_direct` 0x4a4 stays held (private; see coordinator).
