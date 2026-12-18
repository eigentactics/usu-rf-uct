<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 19: `pm_tbtt_process` 0xcc (`started` == 0) is never taken

Reviewer: an independent subagent (Claude). My working directory was `reviewer/`. I wrote
`reviewer/verdicts-before-proofs.txt` before I opened `proofs/`.

**Target**

| Field | Value |
|---|---|
| Archive | `libpp.a`, sha256 `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333` (re-hashed) |
| Member | `pm.o`, re-extracted. It and all 30 members are byte-identical to review 10's extraction. |
| Function | `pm_tbtt_process`, `.text.pm_tbtt_process`, offset 0 |
| Site | 0xc8 `lbu a5,14(s0)`; 0xcc `beqz a5,0x9a` |
| Global | `g_pm` = `.LANCHOR0` = section 327 `.bss.g_pm`, offset 0, size 0x248. `started` is at +14. |

## Verdict

| Site | Verdict |
|---|---|
| `pm_tbtt_process` 0xcc taken | **Approved: infeasible** |

I reached this verdict on my own, before reading the proof. The proof (`PROOF-0xcc.md`) reaches the same
conclusion, and its argument is sound. Its window is a superset of the real one, so it is conservative.

## Method (independent)

The disassembly came only from `riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=<fn>`. The files are
`reviewer/*.dis`.

**1. CFG from the entry to 0xcc.**
- The only path:
  1. The entry, then `pm_check_state` at 0x2a.
  2. 0x32 `lbu 14(s5)`; 0x36 `bnez` is taken, so `started` != 0.
  3. 0x6c..0x7e: `pm_save_tbtt_info`.
  4. 0x8a: `pm_enable_beacon_monitor_timer`. At 0x92 it has returned 0.
  5. 0x94 `lbu 360`; 0x98 `bnez` is taken.
  6. 0xc2 `lbu 468`; 0xc6 is not taken.
  7. 0xc8, then 0xcc.
- The arm where 0x36 is not taken (0x38..0x68) ends in the tail call `jr t1` and does not fall through.
- `.L1416` has one referrer, 0x36. `.L1419` has one referrer, 0x98.
- Nothing on the path jumps back into 0x6c..0xcc. 0x9a..0xc0 goes only to 0xdc.
- Neither indirect call in `pm_tbtt_process` lies on this path. 0x1c (osi+264) comes before 0x32. 0x9e (osi+400) is
  off the path.

**2. Base register.**
- At 0x1e, `s1` = `%hi(.LANCHOR0)`.
- `s5` (0x26) and `s0` (0x6c) are both `addi s1,%lo(.LANCHOR0)`.
- Both window callees save and restore `s0`:
  - `pm_save_tbtt_info` at +0x2/+0x22;
  - `pm_enable_beacon_monitor_timer` at +0xc/+0x4c.
- Nothing on the path writes `s0`, so `s0` == `&g_pm` at 0xc8. It is the same byte that was tested at 0x32.

**3. Calls between 0x36 and 0xcc.**
- The direct calls are `pm_save_tbtt_info` and `pm_enable_beacon_monitor_timer`.
- Their forward direct-call closure has 14 functions (`reviewer/window-fwd.txt`):
  - `pm_get_tbtt_count`, `hal_tsf_get_tbttstart`, `tsf_hal_get_tbtt_interval`, `hal_get_sta_tsf`, `tsf_hal_get_time`
    and `tsf_hal_get_counter_value`;
  - `pm_beacon_miss_exceeded_wakeup_disabled`, `pm_beacon_add_total_counter`, `pm_beacon_monitor_tbtt_allowed` and
    `pm_beacon_monitor_tbtt_start`;
  - ROM libgcc `__umoddi3`/`__udivdi3`. These contain no store or call in rev0, rev3 or rev101.
- None of these is in a ROM `.ld` (I checked with a filter that matches `__umoddi3`).
- I read every body. The only `g_pm` stores are at +388, +470, +471 and +532. The rest are MMIO and stack stores.
- The other calls are indirect (`reviewer/window-indirect.txt`, 7 sites):
  - **`ptr_beacon_offset_funcs` +12/+16/+36.** Under the default `ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`=n, ESP-IDF's
    strong `pm_beacon_offset_funcs_init` (`wifi_init.c:792`) calls `pm_beacon_offset_funcs_empty_init`. That sets
    +12 and +16 to `empty_func_p_void_r_bool` (`li a0,0; ret`) and +36 to `empty_func_p_void_r_void` (`ret`).
    - Only `pm_funcs_init` writes the table pointer.
    - If its allocation fails, it returns 257, and `esp_wifi_init_internal` checks that return at 0xbc, so that case
      is outside the domain.
    - Even under the non-default sample feature, the real functions reach no writer (fwd check).
  - **osi+240 `_timer_arm_us`.** It reaches `esp_coex_common_timer_arm_us_wrapper`, then `ets_timer_arm_us`, then
    `esp_timer_stop`/`start_once`.
    - It takes only `portENTER_CRITICAL_SAFE` spinlocks. `ESP_ERROR_CHECK` aborts on failure, so it cannot block.
    - Its objects are `g_pm`+364 (ETSTimer) and `*(g_pm+392)`. Neither overlaps +14.
- **Conclusions:**
  - (a) Nothing in the window clears +14.
  - (b) Nothing in the window can block `ppTask`. This window is narrower than review 11's 0x36→0x136 window, which
    contained `pm_dream`'s `esp_phy_enable` block point.

**4. Interleaving.** `ppTask` cannot block in the window, so only these can run inside it:
- interrupts;
- the BT controller task (priority 23, time-sliced);
- application tasks at priority 23 or 24.

My re-check of who writes +14:
- I scanned `pm.o` stores at offsets 12–15 of any width, plus the `memset` callers.
- I scanned the five other libpp members that reference `g_pm`.
- I scanned the ROM `g_pm_ptr` users in all three revisions. Their offset-12 `sw`s hit MMIO 0x60035000 or
  `g_pm_cnt_ptr`.
- Result: the only writers are `pm_start`+0x216 (stores 1), `pm_stop`+0x11a (stores 0) and the `pm_attach` `memset`.
  This matches review 11.

Other contexts:
- The direct closure from `wDev_ProcessFiq` plus every BT-controller task/isr/handler symbol reaches `pp_post`. It
  never reaches `pm_stop` or `pm_attach`.
- **Deinit race:**
  - `esp_wifi_deinit_internal` first runs `ieee80211_ioctl`, which runs in `ppTask`.
  - It then runs `wifi_deinit_in_caller_task`, which calls `ic_delete_wifi_task` and then `pp_delete_task`.
  - Only then does it run `pm_funcs_deinit`.
  - Its closure (70 functions) has no clearer. A deleted `ppTask` never reaches 0xcc.

For the full classification of the `pm_stop`/`pm_attach` ancestors, I rely on review 11 (approved). My checks here are
a re-sample, not a full repeat.

**5. Lemmas.**
- Lemma Q is not needed. If +468 != 0, 0xc6 branches away and 0xcc is not reached at all.
- Lemma M is not needed for this window: no mesh slot is in the 14-function closure.

## Controls

| Control | Expected | Result |
|---|---|---|
| DB plant: edge `pm_get_tbtt_count` → `pm_stop` (`reviewer/controls/rcg-planted.json`) | `fwd` flags `pm_stop` | `FOUND pm_stop <- pm_get_tbtt_count <- pm_save_tbtt_info`. The clean DB gives `absent`. |
| Asm plant (`reviewer/controls/plant.S`): `sb zero,14(s0)`, `call pm_stop`, `sw zero,12(g_pm)`, `jalr a5` | all four flagged | The store scan caught both stores. The call scan caught `pm_stop` (`R_RISCV_CALL_PLT`). The indirect scan caught `jalr a5`. |
| Store-scan known positives | `pm_start`+0x216 and `pm_stop`+0x11a | both found |
| Tool reuse check | My `rcg.json`, rebuilt with review 11's `rcg.py`, should equal review 11's | identical as sorted JSON |
| Filter check | The ROM-`.ld` grep should match a known ROM symbol | `__umoddi3 = 0x400008bc` matched |

## Comparison with the proof (read after my verdict)

On the merits we agree on the CFG, the referrers, the `s0` base, the two window calls and the conclusion.

## Disagreements and requested amendments (none changes the verdict)

1. **The window is overstated.** `PROOF-0xcc.md` cites the 45-function `window` from `started-scan.json`, which
   runs from 0x36 to 0x136. It also allows that `ppTask` may block. The real 0x36→0xc8 window is 14 functions
   (`pm_save_tbtt_info`, `pm_enable_beacon_monitor_timer` and their callees). It has no blocking point, and the only
   non-direct calls are the beacon-offset slots and `_timer_arm_us`. The superset is sound but weaker. The proof
   should state the exact window, because it removes the dependence on "no other task runs a clearer while `ppTask`
   is blocked".
2. **Unneeded inherited assumptions.** The proof inherits lemma M for this site. The 0xcc window does not need it.
   Lemma Q is not needed either: +468 != 0 makes 0xcc unreachable.
3. **Deinit races are not addressed.** Neither proof file discusses them for this window, although the ruling puts
   them in domain. Item 4 above closes the point: the ioctl runs in `ppTask`, then `ppTask` is deleted, then the
   tables are freed. The proof should say so.
4. **`PROOF-started.md` part A lists three direct callers of `pm_tbtt_process`.** There is a fourth:
   `pm_beacon_monitor_tbtt_timeout_process`, reached from `pp_timer_beacon_monitor_tbtt` (a `g_pp_timer_info`
   entry). It is dispatched by `pp_timer_do_process` in `ppTask`. Its esp_timer stub,
   `pm_beacon_monitor_tbtt_timeout`, only tail-calls `pp_timer_process` (a post). The context is the same, so
   nothing changes, but part A should name it. Review 11 named it.

## Residual assumptions

- Default sdkconfig: the priorities, `ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`=n and `ESP_COEX_GPIO_DEBUG`=n.
- Review 11's classification of every `pm_stop`/`pm_attach` ancestor as `ppTask`-only.
- Only retail code runs; there is no memory corruption.
