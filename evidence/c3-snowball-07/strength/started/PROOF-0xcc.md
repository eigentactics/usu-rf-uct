<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_tbtt_process` 0xcc taken (`started` = 0): infeasible

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. **Approved by review 19**
(`../infeasible-review-19/REVIEW.md`); amended with the reviewer's requested changes (exact window,
no lemma inheritance, deinit race). It uses review 11's (`PROOF-started.md`) list of `started`
(`g_pm+14`) writers and their contexts.

## Site

`pm_tbtt_process` (libpp `pm.o`, sha256 `cc2a0cf5…6333`):

    c8: lbu  a5,14(s0)          # started
    cc: beqz a5,.L1422          # 0x9a

The taken arm needs `started` = 0. `s0` = `&g_pm` (0x6c `mv s0,s1`, `LO12_I .LANCHOR0`; `s0` is
callee-saved and not written again on the path below).

## Every path to 0xc8 passed `started` ≠ 0 at 0x36

- 0x32 `lbu a5,14(s5)` and 0x36 `bnez a5,.L1416`: the code continues at `.L1416` (0x6c) only when
  `started` ≠ 0. The zero path disarms a timer and leaves through the tail call at 0x64/0x68
  (`jr t1` to `hal_clear_sta_tsf_active_state`), so nothing falls through into 0x6c.
- `.L1416`'s only referrer is that branch at 0x36.
- 0xc8 lies in `.L1419` (0xc2). `.L1419`'s only referrer is 0x98 (`bnez`), inside `.L1416`, with no
  label between 0x6c and 0x98 entered from elsewhere. 0xc2/0xc6 fall through into 0xc8.
  - Referrers of `.L1416`, `.L1418`, `.L1419` and `.L1422` in `pm_tbtt_process`: 0x36 → `.L1416`;
    0x92, 0xa4, 0xb0, 0xc0 → `.L1418`; 0x98 → `.L1419`; 0xc6, 0xcc, 0xda → `.L1422`.
  - `.L1422` (0x9a) is the target of 0xcc, not a way into 0xc8.
- The calls on 0x36 → 0x98 → 0xc8 are `pm_save_tbtt_info` (0x7e) and
  `pm_enable_beacon_monitor_timer` (0x8a). Neither indirect call in `pm_tbtt_process` itself
  (0x1c, 0x9e) is on this path.

## The window: 14 functions, no clearer, no block point

The forward direct-call closure of those two calls is 14 functions (review 19,
`reviewer/window-fwd.txt`):
- the two callees themselves;
- `pm_get_tbtt_count`, `hal_tsf_get_tbttstart`, `tsf_hal_get_tbtt_interval`, `hal_get_sta_tsf`,
  `tsf_hal_get_time`, `tsf_hal_get_counter_value`;
- `pm_beacon_miss_exceeded_wakeup_disabled`, `pm_beacon_add_total_counter`,
  `pm_beacon_monitor_tbtt_allowed`, `pm_beacon_monitor_tbtt_start`;
- ROM libgcc `__umoddi3`/`__udivdi3` (no stores, no calls).

Their `g_pm` stores are at +388, +470, +471 and +532 only; none is +14. `pm_stop`, `pm_attach`,
`memset`, `pm_dream` and `esp_phy_enable` are absent from the closure.

The indirect calls in the closure (review 19, `reviewer/window-indirect.txt`, 7 sites):
- `ptr_beacon_offset_funcs` +12/+16/+36. Under the default
  `CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE` = n, `pm_beacon_offset_funcs_empty_init` fills them with
  `empty_func_p_void_r_bool` / `empty_func_p_void_r_void`.
- osi+240 `_timer_arm_us` → `esp_coex_common_timer_arm_us_wrapper` → `ets_timer_arm_us` →
  `esp_timer_stop`/`esp_timer_start_once`: critical-section spinlocks only, no blocking wait. Its
  objects are `g_pm`+364 and `*(g_pm+392)`, not +14.

So nothing in the window writes +14, and `ppTask` cannot block in it.

## `started` cannot change between 0x36 and 0xc8

- The only stores that clear `started` are `pm_stop` 0x11a and `pm_attach`'s `memset`
  (`PROOF-started.md`, re-checked by review 19). Review 11 classified every ancestor of both as
  running only in `ppTask`.
- `pm_tbtt_process` itself runs only in `ppTask` (its four direct callers, `PROOF-started.md` part A).
- The window above reaches no clearer, and `ppTask` does not block inside it. So only interrupts, the
  BT controller task (priority 23, time-sliced) and application tasks at priority 23 or 24 can run in
  the window. None of them reaches `pm_stop` or `pm_attach`: the `wDev_ProcessFiq` and BT-controller
  closures reach only `pp_post`, and application code reaches them only through public APIs that post
  to `ppTask`.
- **Deinit race (in domain):** `esp_wifi_deinit_internal` runs its `ieee80211_ioctl` (which executes
  in `ppTask`), then `wifi_deinit_in_caller_task` → `ic_delete_wifi_task` → `pp_delete_task`, and only
  then `pm_funcs_deinit`. Its closure has no clearer of +14, and once `ppTask` is deleted it never
  reaches 0xcc.

So `started` at 0xc8 equals the non-zero value tested at 0x36, and 0xcc never branches.

## Scope

Retail code only; no memory corruption. Residual assumptions (default sdkconfig): task priorities
(`configMAX_PRIORITIES` 25; `ppTask` 23; `esp_timer` 22; BT controller 23),
`CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE` = n, and `CONFIG_ESP_COEX_GPIO_DEBUG` = n. It rests on
review 11's classification of the `pm_stop`/`pm_attach` ancestors as `ppTask`-only. It needs neither
lemma M (no mesh slot in the window) nor lemma Q (if +468 ≠ 0, 0xc6 branches away and 0xcc is not
reached).
