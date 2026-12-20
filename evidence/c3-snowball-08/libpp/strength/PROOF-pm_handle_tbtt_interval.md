<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_handle_tbtt_interval` 0x24 and 0x28: the DTIM assert guard is unreachable

C3 snowball 08, libpp strength (group E), 2026-12-19. For review. Desk only, from the pinned flash
archives (`libpp.a`, `libnet80211.a`, `libmesh.a`), the ESP-IDF adapter sources, and the review-23
`pp_wdev_funcs` slot scans for ROM rev0/rev3/rev101.

## The sites

`pm_handle_tbtt_interval(interval, tim)` compares the DTIM period carried in the received TIM element
(`tim` + 3) with the stored DTIM period, `g_pm` + 11 (the byte at offset 11 of `pm.o`'s `.LANCHOR0`
block).
- With `tim` NULL it skips the comparison.
- With a TIM period of 0 it accepts a stored period of 1 (0x24).
- Otherwise it accepts equal periods (0x28).
- On any other combination it logs and enters an infinite loop (an assert hang).

The one-way arms are the ones that lead into that hang: 0x24's fall-through when the stored period is
not 1, and 0x28's not-equal arm.

## Claim

Whenever `pm_handle_tbtt_interval` compares, the stored period equals the TIM period after the clamp
0 -> 1. So the hang arms are unreachable.

## Proof

1. **Only one caller passes a TIM.** `pm_handle_tbtt_interval`'s only caller is
   `pm_update_next_tbtt`, which passes its third argument as `tim`.
   - `pm_update_next_tbtt` has three callers.
   - `pm_on_probe_resp_rx` and `pm_start` both pass 0 as that argument, so no comparison happens.
   - `pm_on_beacon_rx` calls `pm_update_next_tbtt` only when `pm_parse_beacon` returned nonzero, and
     passes the TIM that `pm_parse_beacon` reported.
   - `pm_handle_tbtt_interval` has no `pp_wdev_funcs` slot. `pm_parse_beacon` (+660) and
     `pm_update_next_tbtt` (+664) do, and in ROM only ROM `pm_on_beacon_rx` reads those two slots.
     ROM `pm_on_beacon_rx` is reached only from ROM `ppRxProtoProc`/`ppTask` (slot +428). All are task
     context, and `rom.ld` leaves `pm_on_beacon_rx` and `pm_parse_beacon` unbound.
2. **`pm_parse_beacon` stores the period it reports.** On every path that returns nonzero with a TIM,
   `pm_parse_beacon` reads the TIM period, replaces 0 by 1, and stores the result into `g_pm` + 11 if
   it differs. Its final store also clamps a stored 0 to 1. So right after it returns, the stored period
   is the clamped TIM period, and the TIM it reports is that same element.
3. **`pm_on_beacon_rx` runs parse -> update -> compare in sequence, in one task.** Nothing between the
   store and the comparison writes `g_pm` + 11 (step 4). Between them, `pm_on_beacon_rx` and
   `pm_update_next_tbtt` call:
   - `pm_set_beacon_filter`;
   - `pm_coex_schm_overall_period_get`;
   - two OS-adapter hooks, `g_osi_funcs` +400 and +436.

   On the C3 those are `_coex_status_get` and `_coex_schm_interval_set`. These offsets are from
   `esp_private/wifi_os_adapter.h` with the C3's conditionals applied (the ESP32/ESP32-S2 block
   excluded), and the C3 adapter fills them with `coex_status_get_wrapper` and
   `coex_schm_interval_set_wrapper`. The latter takes `coex_schm_lock` and may block. Step 4 makes this
   irrelevant: even if `ppTask` yields there, no other task writes the field.
4. **Every writer of `g_pm` + 11 executes in `ppTask`.** The writer scan covers all of `libpp.a`,
   anchor- and addend-aware: stores through `.LANCHOR0` or `g_pm` with any addend or tracked base
   offset. It finds six stores, all in `pm.o`:
   - `pm_parse_beacon` (three);
   - `pm_attach`;
   - `pm_start`;
   - `pm_stop`.

   Five other objects reference `g_pm` (`pm_beacon_offset.o`, `pm_coex.o`, `hal_tsf.o`,
   `if_hwctrl.o`, `wdev.o`); none stores to offset 11. `pm_attach`, `pm_start` and `pm_stop` have no
   `pp_wdev_funcs` slot. Their execution context:
   - **`pm_parse_beacon`:** called only from `pm_on_beacon_rx` (above).
   - **`pm_attach`:** `ic_init` <- `wifi_lmac_init` <- `wifi_init_process`. `esp_wifi_init_internal`
     passes `wifi_init_process` by address to `ieee80211_ioctl`.
   - **`pm_start`:** `cnx_sta_pm.part.0` <- `cnx_auth_done`, `cnx_update_bss_more`, `cnx_sta_pm`
     (station state machine).
   - **`pm_stop`:**
     - `cnx_sta_leave` <- `ieee80211_sta_new_state`.
     - `cnx_beacon_timeout_process` <- `sta_recv_mgmt`, `ieee80211_beacon`.
     - `cnx_sta_pm`.
     - `esp_mesh_pm_tx_null_process`: only through `esp_mesh_quick_funcs` +132, which only
       `pm_tx_null_data_done_process` reads (the libpp TX-done and sleep/wake-null path).
     - `esp_mesh_ps_duty_cycle_set_process`: through `esp_mesh_quick_funcs` +156, read by
       `hostap_recv_mgmt`, `sta_recv_assoc` and `wifi_mesh_ps_duty_cycle_set_process`. It is also
       called directly from `esp_mesh_parse_ps_ie` (through +24, read by `hostap_recv_mgmt` and
       `sta_recv_assoc`, or from `ieee80211_recv_mesh_duty_signaling`) and from
       `mesh_nwk_duty_process_remaining`, which is called by the duty-cycle get/set handlers and by
       `esp_mesh_root_process_duty_duration_expire`.
   - **`ieee80211_sta_new_state`'s callers:** RX management handling (`sta_recv_mgmt` <- `sta_input`),
     in-task timeout handlers (`*_process`), `_do_wifi_disconnect`, and
     `esp_wifi_deauthenticate_internal` <- `esp_wifi_send_deauth_local`/`wapi_sm_rx_pkt`.
   - **Entry points from other tasks go through the Wi-Fi task:**
     - The ESP-IDF entry `esp_wifi_internal_issue_disconnect`, used by the supplicant, BTM and the
       roaming app, hands `esp_wifi_send_deauth_local` to `esp_wifi_ipc_internal`.
     - The public mesh duty-cycle APIs pass the `wifi_mesh_ps_duty_cycle_*_process` handlers by address
       to `ieee80211_ioctl`.
     - `ieee80211_ioctl` runs the handler directly when `current_task_is_wifi_task`, and otherwise
       posts it to the Wi-Fi task (`pp_post`) and waits.
   - **The Wi-Fi task is `ppTask`.** `pp_create_task` creates exactly one task, with entry `ppTask` and
     queue `s_wifi_queue`, at priority `_task_get_max_priority()` - 2 = 23 (`configMAX_PRIORITIES` is
     25). This agrees with review 39 (`s_wifi_task_hdl` -> `ppTask`) and with the coex lane's mesh
     chain harness.
5. **No writer runs in interrupt context.** The reverse closure of the six writers over every
   relocation reference in the seven flash Wi-Fi archives (222 functions) contains no interrupt entry.
   The only names matching interrupt patterns are GCC `.isra` clones in task code. In ROM, the
   writers' only slot reader is task-context code (step 1).

From 2-5: in `ppTask`, the value `pm_parse_beacon` stored is still in place at the comparison, since
no other task and no interrupt writes it. It equals the clamped TIM period, so 0x24 always takes the
stored-is-1 branch when the TIM period is 0, and 0x28 always takes the equal branch otherwise.

## Regeneration

Everything above comes from `riscv32-esp-elf-objdump -dr` of the pinned `libpp.a`, `libnet80211.a`
and `libmesh.a`. The ROM facts come from `evidence/c3-snowball-07/strength/wdevslots/out/`. The OSI
slot names come from `components/esp_wifi/include/esp_private/wifi_os_adapter.h` and
`components/esp_wifi/esp32c3/esp_adapter.c` in the pinned ESP-IDF. No listing is stored here.
