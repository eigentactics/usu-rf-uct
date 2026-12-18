<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_coex_separate_connectionless_window` 0x13a: the fall-through is infeasible

Approved by independent review 15 (`../infeasible-review-15/REVIEW.md`). The review fuzzed 40k
states with an emulator over the retail body and found 0 fall-throughs, and a mutation control is
caught. This version folds in its notes. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Companion to
`PROOF-timeinv.md` (same listing, same field names). No task-priority assumption.

## Site

- 0x136 computes `a5 = s6 | s5`. 0x13a `bnez a5,.L358` is taken when `s6:s5` ≠ 0.
- Only the taken arm is observed. The fall-through (→ `.L349`, 0x13c) needs `s6:s5` = 0.

`.L396` (0x134, the `jalr` just before) is entered in two ways:
1. by falling through from 0x132, on the path 0x10c–0x132;
2. by the `j .L396` at 0x2ba, its only relocation referrer.

The `jalr a5` at 0x134 is adapter slot 408, `coex_wifi_request` (`a5` is loaded at 0x12e or 0x2b0).
`s5` and `s6` are callee-saved across it.

## Path 1: `s6:s5` = `slice_end` − now > 0

- 0x100–0x108 continue to `.L369` (0x10c) only when now (`s0`:`s7`) < `slice_end` (`s1`:`s3`, loaded
  at 0xae/0xb2).
- 0x10c–0x122 re-load `slice_end` and compute `s6:s5` = `slice_end` − now (0x116–0x12a). This equals the
  value tested if `slice_end` was not rewritten between 0xae and 0x10c.
- **`slice_end` is written only in `ppTask`.** Its writers (`PROOF-timeinv.md`, `timing-writers.json`)
  are:
  - `pm_attach`'s `memset(g_pm, 0, 584)`, which writes 0. It runs in `ppTask`, because
    `wifi_init_process` is posted through `ieee80211_ioctl`, and is harmless here;
  - `pm_coex_schm_process`, reached only from the IPC handler `wifi_on_coex_schm_phase_process`;
  - `pm_coex_customized_wifi_time_slice` and `pm_coex_recalculate_wifi_time_slice`, reached only from
    `scan_op_end` (0x294; 0x310 through `pm_coex_update_wifi_time_slice_state`).
- **`scan_op_end` writes only on status 0.**
  - 0x13c `beqz s5,.L977` sends status 0 to the code that holds both writes. Status ≠ 0 does a timer
    disarm (adapter slot 228) and `wifi_log`, then tail-calls `scan_done(0, 1)`.
  - `scan_done`'s direct closure (170 functions) contains no `slice_end` writer. Neither does that of
    any done or chm callback it can invoke: `cnx_start_handoff_cb`, `cnx_obss_scan_done_cb`,
    `scan_done_restore_mac_wrapper`, the roc, offchan and scan op callbacks, and `cnx_probe_rc`.
- **`scan_op_end` is called with status 0 only from `ppTask`.**
  - Its address is taken only in `scan_next_channel`, as the chm op-end callback at `g_chm`+24.
  - That slot is read only by `chm_end_op` 0x1c (`fieldflow.py --loads --pointer`). ROM reads of
    `g_chm` are only +80/+82.
  - `chm_end_op`'s callers are `chm_cancel_op` (`li a0,4`) and `chm_end_op_timeout_process`
    (`li a0,0`).
  - The latter is called only by `ieee80211_chm_dwell`. That is dispatched from the ieee80211 timer
    table; its timer stub `chm_end_op_timeout` calls `ieee80211_timer_process`, which posts to
    `ppTask`.
- **`pm_coex_separate_connectionless_window` itself runs only in `ppTask`.** Its callers are
  `pm_coex_schm_process`, `pm_connectionless_wake_window_timeout_process` and
  `pm_update_by_connectionless_status`, whose roots are all `ppTask` entries. Its own direct callees
  reach no `slice_end` writer (`PROOF-timeinv.md`, "No re-entry").
- **Blocking between 0xae and 0x10c is possible but harmless.** The coex getters behind slots 440 and
  444 take `coex_schm_lock`, a semaphore taken with `portMAX_DELAY`, when software coex is enabled.
  While `ppTask` waits there, no other context writes `slice_end`.
  If the wait is aborted (`xTaskAbortDelay`), the getters return 0/1. Those values reach only the
  timer duration at 0xfe; `s5`/`s6` are rewritten at 0x122/0x12a (amended after review 21).

So the re-loaded `slice_end` equals the one compared, and `s6:s5` = `slice_end` − now ≥ 1.

## Path 2: `s6:s5` = `window` + `period` − `next` ≥ 1

- `.L372` (0x28e) is reached only from 0x282 (`(2·gap)_hi < window_hi`) or by falling through 0x28a
  (`(2·gap)_lo < window_lo` with equal hi words). In both cases 2·gap < `window_time`, where
  gap = next − period ≥ 0 (0x266 exits when next < period).
- `window_time` ≠ 0 on this path: 0xb6/0xba send `s6|s5` = 0 to `.L349`. `s5` and `s6` are not
  written between 0xaa and 0x28e on the `.L354` path.
- 0x28e–0x2a4 compute `s6:s5` = period + `window_time` − next = `window_time` − gap. Since
  2·gap < `window_time`, this is greater than `window_time`/2, so at least 1.

Neither path reaches 0x13a with `s6:s5` = 0.

## Scope

Retail code only; no memory corruption.

Stated limits (review 15, residual, not closed):
- Not every indirect call inside the `esp_timer`-task closures was enumerated.
- Not every trigger of `wpa_sm_pmksa_free_cb` was enumerated.

Either would matter only if it reached a `slice_end` writer, or ran this body, outside `ppTask`. As in `PROOF-timeinv.md`, the ROM never stores at these
offsets.

This proof does not use the withdrawn invariant (S) of `PROOF-timeinv.md` (review 13 found the
`recalculate` wrap). Path 1 needs only now < `slice_end`, so a wrapped `slice_end` (about 2⁶⁴) gives
a non-zero `s6:s5` too. The `ppTask`-only fact above also settles review 13's torn-store gap, and is
recorded in `PROOF-timeinv.md`.
