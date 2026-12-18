<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_tbtt_process` 0xcc taken (`started` = 0): infeasible

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. It applies the
`started` (`g_pm+14`) result of `PROOF-started.md` (approved by review 11) to a new site in the same
window. **Assumes default task priorities**, as that proof does.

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
  `pm_enable_beacon_monitor_timer` (0x8a). Both are in the window callee set of
  `started-scan.json` (`window`), whose 45-function closure contains neither `pm_stop` nor
  `pm_attach`.

## `started` cannot change between 0x36 and 0xc8

From `PROOF-started.md` (review 11):
- The only stores that clear `started` are `pm_stop` 0x11a and `pm_attach`'s `memset`. Both run
  only in `ppTask`.
- `pm_tbtt_process` itself runs only in `ppTask`.
- Nothing called between 0x36 and 0xc8 reaches a clearer.
- If `ppTask` blocks in that window, no other context runs a clearer.

So `started` at 0xc8 equals the non-zero value tested at 0x36, and 0xcc never branches.

## Scope

Retail code only; no memory corruption. Default task priorities as in `PROOF-started.md`
(`configMAX_PRIORITIES` 25; `ppTask` 23; `esp_timer` 22; BT controller 23). It also inherits review
11's residual assumptions: lemma M, and that application callbacks use only public APIs, which post to
`ppTask`.
