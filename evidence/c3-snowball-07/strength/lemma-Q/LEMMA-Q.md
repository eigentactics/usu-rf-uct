<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma Q: `g_pm+468` (TBTT quick wake) is 0 for the whole run, ESP-IDF v6.1.1, ESP32-C3

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Same evidence form
as lemma M (`../LEMMA-g_mesh_is_started.md`, `../infeasible-review-09/`).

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
     - It also runs as entries the timer callback registered with `&g_pm` as its argument and that
       event's handlers.
     - It runs a second pass that keeps `a0` tagged across calls to functions that return their
       incoming tagged `a0`.
     - **Widening:** a pointer stepped in a loop gets an unknown offset, and `add`/`sub`/`shNadd` on a
       tagged pointer keeps it tagged with an unknown offset. Stores through those are reported as
       `STORE_ANY_OFFSET`; there are none in this scope, and no `DERIVED` arithmetic either.
   - **Result:** two stores overlap byte 468, `pm_tbtt_quick_wake_configure` 0x4 (fact 1) and
     `pm_attach` 0x94 (zero). Two bulk writes cover the struct:
     - `pm_attach`'s `memset` to 0;
     - `pm_start` 0x7a, `memcpy(g_pm+3, bssid, 6)`, bytes 3–8 (`li a2,6` at 0x5c).
3. **Escapes of a `g_pm` pointer, each resolved by hand** (`fieldflow-final.json`, `ESCAPE_*`):
   - **OS-adapter timer calls** (`_timer_disarm`/`_done`/`_setfn`/`_arm_us`, slots 0xe4–0xf0), with
     `a0` = `g_pm` + 180, 200, 240, 260, 296, 316, 336, 364, 492 or 512. An ESP-IDF `ETSTimer` is
     20 bytes, so none overlaps byte 468: 364 + 20 ≤ 468 < 492.
   - **`_timer_setfn(g_pm+364, pm_beacon_monitor_timeout, g_pm)`** at `pm_attach` 0x178 passes
     `&g_pm` to the callback.
     - The callback tail-calls `pp_timer_process` with it.
     - `pp_timer_do_process`, `pp_timer_beacon_monitor` and `pm_beacon_monitor_timeout_process` were
       analysed with `a0`–`a2` tagged as `g_pm`, a conservative choice.
     - No store to 468.
   - **Adapter or table calls where the tagged register is beyond the callee's arguments:**
     `_queue_msg_waiting` (`a5`), `_free` (`a3`), `_coex_status_get` (`a3`/`a4`) and
     `_coex_pti_get` (`a5`).
   - **`pm_go_to_wake` 0x9c** calls `esp_mesh_quick_funcs`+0x8c with `a1`/`a2` = `g_pm`+22/+21,
     1-byte out-parameters far from 468, behind a mesh PS check. **`pm_mesh_set_next_tbtt` 0x40**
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
     260 in `a0`.
5. **Controls:**
   - Positive: the scan finds both known writers.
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
