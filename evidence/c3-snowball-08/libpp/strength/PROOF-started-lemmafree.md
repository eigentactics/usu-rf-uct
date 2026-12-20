<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_coex_tbtt_process` 0x7c and 0x11e without lemma M

**Review 46 (2026-12-20):**
- **0x7c: approved** on the coex argument below.
- **0x11e: approved** as written.
- **0xf8: held (private); see coordinator.**

The body stays partial while 0xf8 is held.

C3 snowball 08, libpp strength (group D), 2026-12-20. Desk only.

This extract re-argues the three sites of
`evidence/c3-snowball-07/strength/started/PROOF-started.md` (review 11) after lemma M's withdrawal
(2026-12-19: `g_mesh_is_started` is written). It reuses PROOF-started's parts A-C and D, which
review 11 approved. Only the step that cited lemma M is replaced: the `pm_tx_null_data_done_process`
call to mesh slot 132.

## Sites

- **0x7c taken** (`started` (`g_pm`+14) == 0): infeasible under the default sdkconfig (see "0x7c").
- **0xf8 taken:** held (private); see coordinator.
- **0x11e taken** (`on_channel` (`g_pm`+15) re-read as 0): infeasible.

## The replaced step: mesh slot 132 reaches `pm_stop` only from `ppTask`

**What changes without lemma M.** With mesh started, `pm_tx_null_data_done_process` can call
`esp_mesh_quick_funcs`+132 (`esp_mesh_pm_tx_null_process`). It does so only when the mesh is
started, the node is not root, and `g_mesh_init_ps_type` is non-zero. Its arguments are
`(kind, status, wake_null_retries)`.

**When slot 132 stores.** `esp_mesh_pm_tx_null_process` calls `pm_stop` only when `status` != 1 and
`wake_null_retries` > 15, and then only once its counter passes 23. The counter is incremented by each such call and reset by any `status` 1 call.

**`status` by caller.** With `status` 0, `pm_tx_null_data_done_process` skips the slot call
entirely (review 46). Its callers pass:
- **`pm_go_to_wake`: `(0, 1, 0)`.** This covers every chain through it: the data TX path
  `ppTxPkt` → `ppMapTxQueue` → `pm_on_data_tx` → `pm_tx_data_process`, `pm_on_channel`, and
  `pm_offchan_ready_or_defer`.
- **The libmesh quick functions** `esp_mesh_pm_go_to_wake` and `esp_mesh_pm_go_to_sleep`:
  `(0, 0, 0)` and `(1, 0, 0)`. With `status` 0 the slot is not called.
- **`pm_send_sleep_null_cb` and `pm_send_wake_null_cb`: the TX status.** These are the only callers
  that can pass a status other than 0 or 1. `pm_attach` registers them with `ppRegisterTxCallback`
  (ids 5 and 6), so they run only from `ppProcTxCallback`, in `ppTask`.

**So slot 132 stores 0 into `started` only in `ppTask`.**

**The other mesh writer.** The other mesh-side caller of `pm_stop` is
`esp_mesh_ps_duty_cycle_set_process`. Every root of its callers runs in `ppTask`:
- the RX dispatch (`sta_rx_cb`, `hostap_input`, `ppRxPkt`);
- `ieee80211_public_action_recv_mesh_awake`;
- the duty-cycle ioctl handlers `wifi_mesh_ps_duty_cycle_{get,set}_process`;
- the `ieee80211_ampdu_age_handle` timer entry, dispatched in `ppTask`;
- `pm_on_beacon_rx`, through `esp_mesh_root_process_duty_duration_expire`.

**Out of domain.** One path reaches slot 132 outside `ppTask`: the HT20/40 OBSS scan timer
`cnx_obss_scan_timeout`, in the `esp_timer` task. Its route is `cnx_obss_scan` → `scan_start` →
`scan_done` → `pm_on_channel` → `pm_go_to_wake` → `pm_tx_null_data_done_process`.
- It is out of domain: it is driven through esp_private configuration, not public API (review 36's
  boundary sentence).
- In any case it passes `status` 1, so it would not reach `pm_stop`.

**Result.** The writer set and contexts of PROOF-started's parts B and C stand: `started` is
cleared only in `ppTask`. The clears are `pm_stop` and, as review 46 notes, `pm_attach`'s memset.
The memset is a second clear, and it too runs in `ppTask` (the ioctl handler `wifi_init_process`).

## 0x7c

0x7c lies in the block `pm_coex_tbtt_process`+0x42..0xe8. That block is entered only when the
OS-adapter call `_coex_status_get` (`g_osi_funcs`+400) at +0x40 returns non-zero; otherwise +0x40
branches to 0xea.

On the C3 that slot is `coex_status_get_wrapper` (`components/esp_wifi/esp32c3/esp_adapter.c`).
It returns `coex_status_get(...)` only under `CONFIG_SW_COEXIST_ENABLE` or
`CONFIG_EXTERNAL_COEX_ENABLE`, and 0 otherwise. Neither is set in the default sdkconfig:
- the software-coexistence option depends on Bluetooth or 802.15.4 being enabled alongside Wi-Fi;
- the external-coexistence option defaults to n.

So the block, and with it 0x7c, never runs. This argument needs no `started` or window reasoning.

## 0xf8

Held (private); see coordinator.

## 0x11e

**The calls in between.** The calls between 0xfe and 0x11e are `hal_pm_unblock_txq` and
`ppCheckTxConnTrafficIdle`. Their closure is `lmacGetTxFrame`, `ppCheckIsConnTraffic` and
`__ctzsi2`:
- no blocking call, no OS adapter call and no indirect call;
- no logging call.

**Who could write +15 in that window.**
- The writers of +15 run in `ppTask` or in the `esp_timer` task (priority 22).
- On the single-core C3, `esp_timer` cannot run while `ppTask` (23) is ready.
- The BT controller task (23) reaches no writer.
- Interrupts only post.

So `on_channel` keeps the value 0xfe tested. This is PROOF-started part D's last bullet, which never
used lemma M.

## Assumptions

These are as in PROOF-started:
- default task priorities;
- `configUSE_TIME_SLICING` 1;
- a single core;
- `CONFIG_ESP_COEX_GPIO_DEBUG` n;
- races in domain (ruling 1).

## Reproduce

Call edges and argument values come from `riscv32-esp-elf-objdump -dr` of the pinned `libpp.a`,
`libnet80211.a` and `libmesh.a`; slot edges come from review 43's addend-aware slot reads. The
`ppRegisterTxCallback` ids are in `pm_attach`. No listing is stored here.
