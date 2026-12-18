<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Time invariants for `pm_coex_separate_connectionless_window` (libpp `pm.o`)

Reviewed by independent review 13 (`../infeasible-review-13/REVIEW.md`). It approved 0x18c, 0x262,
0x282, 0x286 and 0x2bc, and **rejected 0x190** with a retail witness, so 0x190 is now an in-domain
case. This version corrects (S) and adds the `ppTask`-only `slice_end` fact.

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Domain: the class A
sentence (default OS adapter). Concurrency races are in domain, so each ordering step below gives
its task argument.

Files:
- `listing.txt`: the writers, the body and `scan_op_end`'s call site.
- `timing-writers.json`: `../lemma-Q/fieldflow.py` over libpp, libnet80211 and libcore, with the
  lemma Q entry list, one 8-byte field per run.

## "now"

Every "now" here is OS-adapter slot 264, `_esp_timer_get_time`. The default adapter sets it to
`esp_timer_get_time` (`components/esp_wifi/esp32c3/esp_adapter.c:648`). That is an alias of
`esp_timer_impl_get_time`, so the values are microseconds since boot: signed 64-bit, starting at 0
and never decreasing. All "now ≥ an earlier now" steps below use this.

Field names, all offsets from `g_pm`:

| Field | Offset |
|---|---|
| `slice_end` | +112/+116 |
| `interval_start` | +408/+412 |
| `window_start` | +416/+420 |
| `window_time` | +424/+428 |
| `rest` | +432/+436 |
| wake interval | +398, `u16`, in ms |

## Writers (`timing-writers.json`)

The mask ROM never stores at these offsets. Review 09's `romflow` over `g_pm_ptr` stores only at
offsets 1–156, and 112/116 are not among them (`../lemma-Q/romflow-rev*-g_pm_ptr.json`). Besides
`pm_attach`'s `memset` (0) and `pm_start`'s `memcpy` (bytes 3–8), the stores are:

| Field | Writer | Value |
|---|---|---|
| `window_time` | `pm_attach` 0x1ac/0x1be | 0 |
| | `pm_update_by_connectionless_status` 0xf0/0xf8 (`.L403`) | `(int32)(u16 × 1000)` sign-extended, from `.L419` (+398 or `arg & 0xffff`). Or 0xffff with hi 0 (`.L408`). At most 65,535,000 < 2³¹, so the hi word is 0. |
| | `pm_coex_separate_connectionless_window` 0x9a/0x9e | max(0, `window_start` + `window_time` − now) (0x6e–0x98) |
| `window_start` | `pm_coex_separate_connectionless_window` 0x1ea/0x1ee | now (0x1e0) |
| `interval_start` | `pm_update_by_connectionless_status` 0xba/0xbe | now (0xb0) |
| `slice_end` | `pm_coex_schm_process` 0xb2/0xb6, entered from 0xac and 0x1e4 (`.L564`); `s3`/`s0` are not reassigned on either path | now (0x2a) + `lbu` × interval × period. The δ is a 32-bit product, so 0 ≤ δ < 2³². |
| | `pm_coex_customized_wifi_time_slice` 0x2a/0x2c | a0:a1 + a2:a3. Its only caller, `scan_op_end` 0x292, passes now (0x274) and 50000. |
| | `pm_coex_recalculate_wifi_time_slice` 0x118/0x11a | a0:a1 − r + d. Its only caller chain is `scan_op_end` 0x310 → `pm_coex_update_wifi_time_slice_state`, which passes a0:a1 unchanged = now (0x274/0x27a/0x286) and a2 = 1. r = `__umoddi3`(…, M), where M = period × interval × 100 is a 32-bit product with hi 0, so 0 ≤ r < 2³². d is a 32-bit product. |
| `rest` | `pm_coex_recalculate_wifi_time_slice` 0x166/0x16c and `pm_coex_schm_process` 0xea/0xee | M − s as 32-bit values; the hi word is −borrow. So `rest` is either in [0, 2³²) or "negative". |

## Invariants

- **(W) `window_time` < 2³²**, by induction over its writers.
  - The first two writers store hi 0.
  - The third stores 0, or `window_start` + `window_time` − now with `window_start` ≤ now. That
    holds because `window_start` is only ever an earlier now (or 0), and both fields are written only
    by `ppTask` code (below). The result is at most the old `window_time`.
- **(S) is withdrawn: `slice_end` < now + 2³² does NOT hold.**
  - `recalculate` stores now_w − r + d, where r = (TSF − `g_pm`[96]) mod P and
    P = overall × interval × 100.
  - The interval follows the peer's beacon interval: `pm_parse_beacon`, (BI << 10) / 100, with no
    clamp in `coex_schm_interval_set`. So P can be over 67 s for BI = 65535, and r can be any value
    in [0, P) under a peer-controlled TSF.
  - Early in uptime, now_w < r − d, so the 64-bit result wraps to about 2⁶⁴. Review 13 reproduced
    this on the retail listing: T = 8 s, TSF = 60 s, BI 65535, phase0 50 → `slice_end`
    0xfffffffffee688ec.
  - My bound covered only δ < 2³² from above. 0x190 is therefore reachable, and in domain by the
    received-frame ruling; it is a case in `wave42.py`. The ordering facts below still hold and are
    used by `PROOF-0x13a.md`.
  - **Ordering inside the body:** it reads now at 0x46–0x4e and `slice_end` at 0xae. A store between
    the two would need `ppTask` to block or be preempted there.
    - The only call in between is slot 228 `_timer_disarm` (0x6c): `esp_coex_common_timer_disarm_wrapper`
      → `ets_timer_disarm` → `esp_timer_stop`. That takes only `portENTER_CRITICAL_SAFE`, a spinlock,
      so it cannot block.
    - **Every `slice_end` write runs in `ppTask`** (`PROOF-0x13a.md`).
      - `scan_op_end`, the only route to the `customized` and `recalculate` writes, writes only on
        status 0 (0x13c `beqz s5`, the only entry into its writer region).
      - Status 0 comes only from `chm_end_op_timeout_process`, which is dispatched from the
        ieee80211 timer table in `ppTask`.
      - The `esp_timer`-task route (`chm_cancel_op` → `chm_end_op(4)`) writes nothing.
      - This answers review 13's second gap, a torn 64-bit store if `scan_op_end` were preempted
        between `sw 112` and `sw 116` in the `esp_timer` task. No writer runs outside `ppTask`, so no
        store can be torn and the order needs no priority comparison.
- **(I) `interval_start` ≤ now.** Its only writer stores now, and it runs only in `ppTask` contexts
  (the callers' roots in `../started/started-scan.json` method: IPC handlers, `ppTask` timers and rx).
  So it is never written between the body's now and its read at 0x212.
- **No re-entry.** The body's direct callees (`pm_coex_schm_overall_period_get`, `pm_wake_up`,
  `pm_wake_done`, `wifi_gpio_debug`) reach 57 functions, none of them a timing writer. Its indirect
  calls are OS-adapter slots 228, 240, 264 and 408: timer disarm and arm, `esp_timer_get_time`, and
  `coex_wifi_request` in ESP-IDF/libcoexist. Those don't call into pm. So within one call, `ppTask`
  rewrites only the fields the body stores itself (0x9a, 0x1ea).

## Sites (`pm_coex_separate_connectionless_window`)

Registers: `s1`:`s3` = `slice_end` (0xae/0xb2), `s0`:`s7` = now, `s6`:`s5` = `window_time`
(0xa6/0xaa).

- **0x18c taken.** At `.L370` (0x17c, `slice_end` > now) it tests `(slice_end − now)_hi <
  window_time_hi`. That needs `window_time_hi` > 0, which (W) excludes.
- **0x190 taken: REACHABLE** (review 13). It needs `slice_end − now` ≥ 2³², which the wrapped
  `recalculate` value gives (see (S)). It is now an in-domain case.
- `.L354` (0x20a) is entered only when `slice_end` ≤ now (0x174/0x178). There:
  - `a4` is the nonzero `u16` +398 (`lhu` at 0xbc, unchanged on 0xc0 → 0x170 → 0x20a).
  - **next − now** = max(0, `interval_start` + `a4`·1000 − now) (0x20a–0x238), which is at most
    65,535,000 by (I). So its hi word `a5` is 0.
  - **period − now** = max(0, `slice_end` + `rest` − now) (0x23a–0x260), which is at most `rest`
    because `slice_end` ≤ now.
    - If `rest` is "negative" (hi 0xffffffff), the sum is below 0 and the clamp gives 0.
    - Otherwise `rest` < 2³².
    - Either way its hi word `s1` is 0, with no assumption about the coex scheme values.
- **0x2bc not-taken** (→ 0x2c0). It tests `bgeu a5, s1`, that is 0 ≥ 0, which is always true. The
  not-taken arm needs `next_hi < period_hi`, which cannot happen.
- **0x262 taken.** It tests `s1 ≠ a5`, that is 0 ≠ 0, which is never true.
- 0x266 exits to 0x2c0 when next < period. So at 0x26a, gap = next − period is in [0, 65,535,000],
  and 2·gap < 2³¹. Its hi word `a3` is 0.
- **0x282 taken.** It tests `a3 < window_time_hi`, that is 0 < 0, which never holds.
- **0x286 taken.** It tests `window_time_hi ≠ a3`, that is 0 ≠ 0, which never holds.

## Scope

Retail code only; no memory corruption; `esp_timer_get_time` behaves as above.
- The cases labelled in `wave42.py` for this body (window hi set, starts later than now, `rest` hi 1)
  are states that (W) and (I) exclude.
- **`slice_end` 2³² or more ahead of now is NOT excluded.** That label is removed, and a case built
  from review 13's witness reaches 0x190.
- `rest` hi 0xffffffff is not excluded either; it does not matter on the approved paths.
