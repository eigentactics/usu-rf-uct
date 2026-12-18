<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 13: time invariants for `pm_coex_separate_connectionless_window`

Reviewer: independent Claude subagent, 2026-12-18. Target: `libpp.a` sha256
`cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`, `pm.o`, section
`.text.pm_coex_separate_connectionless_window`. The proof under review is
`proofs/evidence/c3-snowball-07/strength/timeinv/PROOF-timeinv.md`.

I did my own analysis first and wrote `reviewer/verdicts-before-proofs.txt` before I opened
`proofs/`. I read the direction named for each site as the one claimed infeasible. The proof
confirms that reading.

## Verdicts

| Site | Verdict | Depends on |
|---|---|---|
| 0x18c taken | **approve** | (W) only |
| 0x190 taken | **reject** | (S), which fails as an unsigned 64-bit fact |
| 0x262 taken | **approve** | (I), rest bound |
| 0x282 taken | **approve** | (W) |
| 0x286 taken | **approve** | (W), (I) |
| 0x2bc not-taken | **approve** | (I), rest bound |

Five sites are approved and one is rejected. My verdicts did not change after I read the proof.

## Why 0x190 is rejected

At 0x190 the body compares `window_time_hi` (0) with `(slice_end − now)_hi`. To exclude the
branch, the stored **unsigned** `slice_end` must be below `now + 2^32`.

The proof's justification is: "every store is now_w + δ with δ < 2^32 … (`recalculate`) δ = d − r".
That bounds δ from above, but δ = d − r can be negative. When `now_w < r − d`, the 64-bit store at
`pm_coex_recalculate_wifi_time_slice` 0x118/0x11a wraps to about 2^64.

How the wrap arises:

- `r = (TSF32 − g_pm[96]) mod P` (0x74–0x98, `__umoddi3`), where `P = overall × interval × 100`.
- The coex interval comes from `pm_parse_beacon` 0x28/0xfc: `(beacon_interval << 10) / 100`. Its
  setter in `libcoexist` (`coex_schm_interval_set`) has no clamp. The interval reaches 671,078
  for BI = 65535, which makes P ≥ 67 s.
- `now_w` is µs since boot at `scan_op_end`, and the proof itself notes that time starts at 0.
- TSF is peer-synchronised, so r can take any value in [0, P).

I emulated the retail listing (`reviewer/lstemu.py`, `reviewer/scenarios.py`) with recalc
`T = 8 s`, `TSF = 60 s`, `BI = 65535` and `phase0 = 50`. It stores
`slice_end = 0xfffffffffee688ec`. The retail body then runs as it would through the tail call
from `pm_update_by_connectionless_status`, with a wake window and wake interval set. It takes
0x190.

The preconditions for this witness are, on my reading, all in domain:

- a coex build with BLE up;
- a peer-controlled beacon interval and timestamp;
- a connected scan that ends within about P − d µs of boot;
- the public wake-interval/window API, or the wake-window timer, reaching the body before
  `pm_coex_schm_process` rewrites `slice_end`.

This has not been shown on hardware. Even so, the proof does not cover the wrap, so the site
cannot be approved.

There is a second gap. The proof says `scan_op_end` can also run in the `esp_timer` task (priority
22). If so, ppTask (priority 23) can preempt it between `sw 112` and `sw 116`, in either
`customized` (0x2a/0x2c) or `recalculate` (0x118/0x11a). The body would then read a torn value made
of the new lo word and the old hi word. That value is `new + 2^32` whenever the old `slice_end` was
past the next 2^32 boundary, which happens when `pm_coex_schm_process` used a large δ. The proof's
ordering argument assumes 64-bit stores are atomic. I did not check this context claim myself; it
is the author's premise.

## What I checked independently

- **Stores.** I ran `gpmflow.py` (copied from review 10) over every libpp member that relocates
  `g_pm`/`.LANCHOR0`: pm, pm_coex, pm_beacon_offset, hal_tsf, if_hwctrl and wdev.
  - It is a known positive: it finds the body's own stores at 0x9a and 0x1ea.
  - It found no stores of unknown offset.
  - It found these writers, which match the author's table:
    - `pm_attach` (memset to 0; `window_time` = 0);
    - `pm_update_by_connectionless_status` (`interval_start` = now; `window_time` ≤ 65,535,000,
      hi 0);
    - the body (`window_time`, `window_start`);
    - `pm_coex_schm_process`, `pm_coex_customized_wifi_time_slice` and
      `pm_coex_recalculate_wifi_time_slice` (`slice_end`, `rest`).
  - `pm_start`'s `memcpy` writes `g_pm+3` with length 6.
  - With `ipa.py` I followed every place `&g_pm` escapes: the beacon-monitor timer argument
    through `pp_timer_process` to the `*_timeout_process` handlers, the `ptr_beacon_offset_funcs`
    slots and `pm_save_tbtt_info`. None of them store into these ranges.
  - Among all 19 C3 archives, only libpp relocates `g_pm`/`g_pm_ptr`. A grep of immediate stores
    at offsets 112–119 and 408–439 finds nothing else that could have `&g_pm` as its base.
- **ROM.** I ran `romflow.py` with slot `g_pm_ptr` (0x3fcdf8f8) on rev0, rev3 and rev101. It found
  no STORE_THROUGH at these offsets.
  - My first run used a listing with raw instruction bytes and returned 0 findings. Testing the
    tool on known positives caught this; I reran with `--no-show-raw-insn`.
  - On `pp_wdev_funcs` (0x3fcdf958), only rev101's ROM `pm_tbtt_process` calls slot +764, which
    is `pm_update_by_connectionless_status`. That is a pp timer handler.
- **Arithmetic.** I hand-checked every 64-bit add and subtract (carry with `sltu`, borrow) and both
  clamps (`bgez` on the hi word).
  - On `.L354`: `t1 = max(0, is + u16·1000 − now)` < 2^26 under (I).
  - `t2 = max(0, rest + slice_end − now)` < 2^32, because `slice_end ≤ now` on that path and
    `rest ∈ [−2^32, 2^32)`. This also holds for a torn `rest`: its hi word is 0 or 0xffffffff.
  - `(t1 − t2) << 1` < 2^28.
- **Ordering.** Between 0x4e and 0xae the only call is slot 228. In the default adapter that is
  `esp_coex_common_timer_disarm_wrapper` → `ets_timer_disarm` → non-blocking `esp_timer_stop`, a
  critical section. The body and the (I)/(W) writers run in the wifi task, reached through
  `ieee80211_ioctl`/`esp_wifi_ipc_internal` or `pp_timer`. I did not prove this exhaustively for
  every caller chain.
- **"now".** `esp_timer_get_time` aliases `esp_timer_impl_get_time`, which returns systimer
  ticks / 16 and does not decrease. The 52-bit counter wraps after about 8.9 years of uptime. That
  is outside the reviewed lemma; I note it only.

## Control

`reviewer/scenarios.py` executes the **retail listing** of the body:

- Under 20,000 random states that satisfy the invariants, no claimed direction was hit.
- Mutated writers are each caught:

| Mutation | Site that fires |
|---|---|
| `slice_end = now + 2^32 + 50000` | 0x190 taken |
| `window_time = 2^32 + 5` | 0x18c taken, and 0x282 taken on `.L354` |
| `interval_start = now + 2^32` | 0x262 taken, 0x286 taken |
| `rest = 2^33` | 0x2bc not-taken |

With the same shapes left unmutated, nothing fires. The retail recalc writer, run with a large
beacon interval early in uptime, reproduces the C1 effect at 0x190 without any mutation.

## Agreement and disagreement with the proof

- I agree on:
  - the set of writers, including the ROM result;
  - (W) and (I);
  - the `rest` handling, including "negative" `rest`;
  - the `.L354` arithmetic;
  - the `_timer_disarm` argument.
- I disagree on (S): a δ bounded only from above does not stop the unsigned store from wrapping
  below zero. The proof also needs atomic 64-bit stores if `scan_op_end` runs outside ppTask.
- One correction: the proof's scope paragraph says the excluded states include "`slice_end` 2^32
  ahead". The retail recalc writer produces exactly such a state, an unsigned value far ahead of
  now.

To repair 0x190, the proof would need to show `now_w + d ≥ r` at every recalc store. For example,
it could bound P below the uptime at the earliest connected scan end, which seems unlikely given a
peer-controlled beacon interval. Alternatively, the domain could exclude the wrap explicitly.

## Files

- `reviewer/verdicts-before-proofs.txt`
- `reviewer/scenarios.py`, `reviewer/lstemu.py`, `reviewer/scenarios.out`
- `reviewer/flow-*.json|txt`, `reviewer/ipa-out*.json|txt`, `reviewer/romflow-gpm-*.json|txt`,
  `reviewer/romflow-wdevf-*.txt`, `reviewer/imm-stores.txt`
- `approved-sites.txt`, `rejected-sites.txt`
