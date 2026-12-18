<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma Q: `g_pm+468` (TBTT quick wake) is 0 for the whole run, ESP-IDF v6.1.1, ESP32-C3

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Same evidence form as lemma M
(`../LEMMA-g_mesh_is_started.md`, `../infeasible-review-09/`). Approved by independent review 10
(`../infeasible-review-10/REVIEW.md`). This version fixes the evidence defects that review raised:
indirect tail calls and jump tables in `fieldflow.py`, the second `&g_pm` timer callback,
`ptr_beacon_offset_funcs`, the ROM `pm_rx_data_process` tail call, and the link-map citation.

## Claim

The byte at `g_pm+468` holds 0 from reset onwards. Reset clears it because `g_pm` is in `.bss`
(`pm.o` `.bss.g_pm`, 584 bytes), and `pm_attach` clears it again (`memset(g_pm, 0, 584)` at 0x1e and
`sb zero,468(s0)` at 0x94). The only code that stores another value is
`pm_tbtt_quick_wake_configure`, and no retail code path reaches it.

## Facts

1. **The writer is unreachable.** `pm_tbtt_quick_wake_configure` (`sb a0,468(a5)` at 0x4) has one
   referrer, libnet80211 `wifi_tbtt_quick_wake_configure_process`. That function has one referrer,
   `esp_wifi_tbtt_quick_wake_configure`, which has no referrer in any of the 17 pinned C3 archives
   (`../../reloc_graph.py`).
   - No ESP-IDF source, header, example or linker file names any of the three; the grep covers
     `components/` and `examples/`.
   - By the coordinator's ruling of 2026-12-18, an exported function no ESP-IDF header declares is not
     public API, so an application call is out of domain.
   - None of the three is in the C3 ROM linker scripts.
   - **Not even linked.** A retail link map of the C3 diagnostic (default config, sha256
     `7b1bc2cc…637d4e`) lists `.text.wifi_tbtt_quick_wake_configure_process`,
     `.text.esp_wifi_tbtt_quick_wake_configure` and `.text.pm_tbtt_quick_wake_configure` under
     "Discarded input sections" (lines 9730, 10236 and 10619, inside the list at 1876–43692). So the
     only non-zero writer is not in the image.
2. **No other archive store** (`fieldflow.py`, output `fieldflow-final.json`).
   - **Scope:** every object of libpp, libnet80211 and libcore. The struct symbol is `g_pm`; in
     `pm.o` it is also the local anchor `.LANCHOR0` (section 327 `.bss.g_pm`, offset 0). Only
     libpp's `pm.o`, `pm_coex.o`, `pm_beacon_offset.o`, `hal_tsf.o`, `if_hwctrl.o` and `wdev.o`
     have relocations naming `g_pm`. No other archive does.
   - **Method:** a forward may-dataflow over each function's control-flow graph, modelled on
     review 09's `romflow.py`: both branch arms, joins, stack spills, and relocation-resolved
     `HI20`/`LO12` addresses tagged with their struct offset.
     - It follows direct callees given a tagged argument, re-analysing them with those registers
       tagged (43 callee/tag pairs).
     - It also runs, as entries:
       - both timer callbacks registered with `&g_pm` as their argument, and their chains:
         `pm_beacon_monitor_timeout` (`pm_attach` 0x178) and `pm_beacon_monitor_tbtt_timeout`
         (`pm_beacon_monitor_init` 0x66);
       - `pp_timer_do_process` and every handler in `g_pp_timer_info`, each with `a0`–`a2` tagged;
       - the flash callees ROM reaches with a tagged register (fact 4).

       The entry list is in `fieldflow-final.json` (`entries`). 89 callee/tag pairs were followed.
     - **Indirect jumps:** every `jr` that is not a call relocation or a return is reported as
       `INDIRECT_JUMP`, and also as `ESCAPE_ARG` when an argument register is tagged. Its
       successors are every local label of the function. That over-approximates any jump table, so
       case bodies are analysed. (Review 10 found the first version ended such paths silently. None
       of the six `g_pm` objects has a jump table, so the result is unchanged.)
     - It runs a second pass that keeps `a0` tagged across calls to functions that return their
       incoming tagged `a0`.
     - **Widening:** a pointer stepped in a loop gets an unknown offset, and `add`/`sub`/`shNadd` on a
       tagged pointer keeps it tagged with an unknown offset. Stores through those are reported as
       `STORE_ANY_OFFSET`; there are none in this scope, and no `DERIVED` arithmetic either.
     - A listing made with raw instruction bytes is rejected (`--no-show-raw-insn` is required).
   - **Result:** two stores overlap byte 468, `pm_tbtt_quick_wake_configure` 0x4 (fact 1) and
     `pm_attach` 0x94 (zero). Two bulk writes cover the struct:
     - `pm_attach`'s `memset` to 0;
     - `pm_start` 0x7a, `memcpy(g_pm+3, bssid, 6)`, bytes 3–8 (`li a2,6` at 0x5c).
3. **Escapes of a `g_pm` pointer, each resolved by hand** (`fieldflow-final.json`, `ESCAPE_*` and
   tagged `INDIRECT_JUMP`):
   - **OS-adapter timer calls** (`_timer_disarm`/`_done`/`_setfn`/`_arm_us`, slots 0xe4–0xf0), with
     `a0` = `g_pm` + 180, 200, 240, 260, 296, 316, 336, 364, 492 or 512. An ESP-IDF `ETSTimer` is
     20 bytes, so none overlaps byte 468: 364 + 20 ≤ 468 < 492. These include the indirect tail
     calls in the timer helpers: `pm_{enable,disable}_{active,dream,keep_alive}_timer`,
     `pm_disable_{,disconnected_}sleep_delay_timer`, `pm_update_by_connectionless_status` 0x172 and
     `pm_coex_recalculate_wifi_time_slice` 0x1b2.
   - **`_timer_setfn(g_pm+364, pm_beacon_monitor_timeout, g_pm)`** at `pm_attach` 0x178 passes
     `&g_pm` to the callback.
     - The callback tail-calls `pp_timer_process` with it.
     - `pp_timer_do_process`, `pp_timer_beacon_monitor` and `pm_beacon_monitor_timeout_process` were
       analysed with `a0`–`a2` tagged as `g_pm`, a conservative choice.
     - No store to 468.
   - **`pm_beacon_monitor_init` 0x66** tail-calls `_timer_setfn(timer, pm_beacon_monitor_tbtt_timeout,
     &g_pm)` (`a2`; `a4` is a leftover). The chain `pm_beacon_monitor_tbtt_timeout` →
     `pp_timer_process` → (`g_pp_timer_info` id 10) `pp_timer_beacon_monitor_tbtt` →
     `pm_beacon_monitor_tbtt_timeout_process` runs as entries. No store to 468.
   - **`pp_timer_process` 0x10** tail-calls the registered post callback with `a2` = the timer
     argument. The callback copies it into a `ppTask` message, which `pp_timer_do_process` hands to
     the `g_pp_timer_info` handler. All handlers run as entries with `a0`–`a2` tagged.
   - **`ptr_beacon_offset_funcs`+16 and +40:** `pm_enable_beacon_monitor_timer` 0x64 and
     `pm_beacon_monitor_tbtt_start` 0xc8 call +16, and `pm_beacon_add_loss_counter` 0x1e tail-calls
     +40, with `g_pm` in `a0`–`a2`. The slots hold `pm_beacon_offset_is_enabled` (`bool(void)`) and
     `pm_beacon_offset_add_loss_counter`, or their `empty_func` substitutes. None reads its argument
     registers (review 10, step 3).
   - **`wifi_gpio_debug` 0xa** tail-calls the callback stored by `wifi_set_gpio_debug_cb`, with a
     tagged `a2`–`a4`. Its only caller is ESP-IDF's `coexist_debug.c`, which registers
     `wifi_set_gpio_debug(int evt, coex_gpio_debug_sig_t sig)`: two arguments, and it writes only
     GPIO.
   - **Adapter or table calls where the tagged register is beyond the callee's arguments:**
     `_queue_msg_waiting` (`a5`), `_free` (`a3`), `_coex_status_get` (`a3`/`a4`) and
     `_coex_pti_get` (`a5`).
   - **`pm_go_to_wake` 0x9c and `pm_go_to_sleep` 0x6a** call `esp_mesh_quick_funcs`+0x8c and
     tail-call +0x88 (`esp_mesh_pm_go_to_{wake,sleep}`). Both pass `a1`/`a2` = `g_pm`+22/+21, 1-byte
     out-parameters far from 468, behind a mesh PS check. Those callees store only at +21 and +22
     (review 10, step 3). **`pm_mesh_set_next_tbtt` 0x40**
     is behind `g_mesh_is_started` (lemma M).
   - **libgcc/libc callees:** `__umoddi3`, `__floatunsisf`, `memcmp` (reads) and `memset` (tagged
     `a3`, not one of its arguments).
   - **`wdev_data_init` 0x11c** publishes `&g_pm` in the ROM pointer `g_pm_ptr` (0x3fcdf8f8). See
     fact 4.
4. **Mask ROM, rev0/rev3/rev101.** Review 09's `romflow.py` over `g_pm_ptr`
   (`romflow-rev*-g_pm_ptr.json`) finds 45/45/43 stores through the pointer, at offsets 1–156 only;
   none is at 468.
   - ROM escapes of the pointer go to indirect calls. I resolved each through `pp_wdev_funcs`
     (`../infeasible-review-09/reviewer/wdev_table.txt`), the OS adapter (`osi_funcs.h`) and
     `net80211_funcs` (`net80211_funcs_init`).
   - Some go to calls that don't take the tagged register: `_timer_disarm` on the timers at 200,
     240 and 260; coex calls; `wifi_log` (`net80211_funcs`+180, variadic); `memcmp`.
   - The others go to flash libpp or net80211 functions. Each was analysed by `fieldflow.py` with
     the registers ROM leaves tagged: `pm_check_state` (`a4`), `pm_dream` (`a0`), `lmacIsLongFrame`
     (`a0`), `pm_enable_beacon_monitor_timer` and `pm_disable_beacon_monitor_timer` (`a0`),
     `sta_reset_beacon_timeout` (`a4`), `pm_enable_sleep_delay_timer` (`a4`) and
     `pm_rx_beacon_process` (`a2`). No store to 468.
   - ROM's `INDIRECT_JUMP` sites are the timer helpers' tail calls, with the timer at 180, 200 or
     260 in `a0`, plus one more in each revision. `pm_rx_data_process` tail-calls
     `pp_wdev_funcs`+564 (rev0/rev3) or +580 (rev101), which is `pm_enable_active_timer` or
     `pm_enable_dream_timer`, with `g_pm` in `a5`. Both callees were analysed with `a5` tagged and
     do not use it.
   - **Which body runs.** This fact assumes that a `rom.ld` assignment overrides the libpp
     definition. For the default `esp32c3.rom.ld` the retail link map above confirms it:
     `pm_on_tbtt = 0x40001684` (line 44777) and `ppTask = 0x40001720` (line 44802) resolve to ROM,
     and `pm_tbtt_process` resolves to flash (0x403907ae, line 49890). The `esp32c3.rom.eco7.ld`
     case has not been tested with a link.
5. **Controls:**
   - Positive: the scan finds both known writers.
   - Independent: review 10's `gpmflow.py` and `ipa.py` (`../infeasible-review-10/reviewer/`) find
     the same two stores. Their controls include a callee store through an argument and an aligned
     `sw` at 468.
   - Mutation (`fieldflow-mutation.json`): in a copy of `pm_coex.o`'s listing, a store planted
     through a derived base (`sb zero,84(a2)` after `addi a2,s0,384`, so 384 + 84 = 468), and
     one at a block entered only by branches (0x1b8, targets of 0x28/0x4c/0x54), are both reported.

## Sites it settles (retail libpp offsets)

`pm_tbtt_process`:
- **0xc6:** `bnez` on `lbu a5,468(s0)` at 0xc2. The taken arm is dead.
- **0x15c:** `beqz` on `lbu a5,468(s0)` at 0x158. Always taken.
- **0x162, 0x168:** they lie on 0x15e–0x174, entered only by the fall-through of 0x15c (no labels in
  that range). Never executed.

## Scope

The lemma covers retail code only. It assumes:
- no memory corruption;
- no DMA or debugger writes;
- no application code outside the pinned archives that writes `g_pm` (an application calling the
  undeclared `esp_wifi_tbtt_quick_wake_configure` is out of domain by ruling).
