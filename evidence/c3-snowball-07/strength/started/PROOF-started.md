<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Package 3: `started` (`g_pm+14`) is non-zero whenever `pm_coex_tbtt_process` tests it (libpp `pm_coex.o`)

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Domain: the class A
sentence (default OS adapter). Concurrency races are in domain (ruling 1). This package therefore
argues about every task and interrupt context, not only about one call path.

## Sites

`pm_coex_tbtt_process`:
- **0x7c taken** (`started == 0` → 0x8a). Infeasible.
- **0xf8 taken** (`started == 0` → 0x106). Infeasible.
- **0x11e taken** (`on_channel == 0` → 0x13a). Infeasible.
  - With `started` ≠ 0, the path to 0x11e passes 0xfe with `on_channel` ≠ 0 (0xfe sends 0 to 0x13a).
  - It then re-reads +15 at 0x11e after two calls. The taken arm needs +15 to drop to 0 in between
    (part D).

Not settled here:
- 0x88 and 0x104 (`+542`) are in domain by a race (`../DOMAINS.md`, `pm_coex_tbtt_process`).
- 0x76 and 0xf2 (`pm_is_sleeping`) are unchanged.

## A. The only caller tests `started` first, and runs only in `ppTask`

- **Callers:** `pm_coex_tbtt_process` has one direct caller, `pm_tbtt_process` (+0x136).
  - Its `pp_wdev_funcs` slot (+628) is read in ROM only by ROM `pm_tbtt_process`, which is dead. Its
    vector `0x400016a0` is commented out in `rom.ld`, and nothing in ROM calls it.
  - `pm_tbtt_process` loads +14 at 0x32 (`lbu a5,14(s5)`, `s5` = `&g_pm`). It continues to 0x6c only
    if the byte is non-zero (`bnez` at 0x36); otherwise it disarms a timer and returns.
  - Every call to `pm_coex_tbtt_process` is on the 0x6c path. The window below takes all calls from
    0x36 to 0x136, a superset.
- **`pm_tbtt_process` runs only in `ppTask`:**
  - Its direct callers are `pm_on_tbtt`, `pm_on_tsf_timer` and `pp_timer_tbtt`.
    - `pm_on_tbtt` and `pm_on_tsf_timer` are called by `ppTask` (flash `pp.o` 0x1ea/0x1f6, and ROM
      `ppTask`).
    - `pp_timer_tbtt` is an entry of `g_pp_timer_info`, dispatched by `pp_timer_do_process`. That is
      called by `ppTask` (flash 0xba; ROM `ppTask` through `pp_wdev_funcs`+356).
  - In all three ROM revisions:
    - ROM `ppTask` reads slots 560 (`pm_on_tbtt`), 356 (`pp_timer_do_process`) and, in rev101 only,
      740 (`pm_on_tsf_timer`).
    - The only reader of slot 632 (`pm_tbtt_process`) is ROM `pm_on_tbtt`, which is reached only
      through its vector `__call_pm_on_tbtt` 0x40001684.
    - Retail binds `pm_on_tbtt` and `ppTask` to ROM: link-map lines 44777 and 44802 (map cited in
      `../lemma-Q/LEMMA-Q.md`).
  - Timer events reach `ppTask` through `pp_timer_process` → the registered post callback, a
    `ppTask` message.

## B. Who writes `started`

`fieldflow.py` over libpp, libnet80211 and libcore (output `started-writers.json`, with the lemma Q
entry list) finds three writers:
- `pm_start` 0x216 stores 1 (`li a5,1` at 0x214);
- `pm_stop` 0x11a stores 0;
- `pm_attach`'s `memset` stores 0.

The ROM never writes +14: in review 09's `romflow` over `g_pm_ptr`, the ROM stores land at offsets
{1, 11, 17, …, 156}, and none is at 14 (`../lemma-Q/romflow-rev*-g_pm_ptr.json`). So once `started`
is 1, only `pm_stop` or `pm_attach` can clear it.
- **`pm_attach`** is called only by `ic_init` ← `wifi_lmac_init` ← `wifi_init_process`. That is an
  IPC handler that `esp_wifi_init_internal` posts, so it runs in `ppTask`, inside `esp_wifi_init`.
- **`pm_stop`** is covered in part C.

## C. `pm_stop` runs only in `ppTask`

`started_scan.py` (output `started-scan.json`) builds the direct-call graph of all 14 extracted C3
archives from `R_RISCV_CALL`/`CALL_PLT`/`JAL` relocations. That includes tail calls through
`auipc t1` + `jr t1`.
- `pm_stop` has 94 direct-call ancestors.
- 51 of them are roots: something takes their address in code or data, or nothing calls them.
- `roots_by_writer.pm_stop` lists every root and how it is invoked.

| Root class | Members | Context |
|---|---|---|
| IPC handler | `wifi_*_process`, `wifi_mesh_*_progress`, `wifi_send_mgmt_frame`, `wifi_set_country`, `esp_wifi_send_deauth_local`, … | The address is taken in an `esp_wifi_*` function that calls `ieee80211_ioctl`/`esp_wifi_ipc_internal`. `ieee80211_ioctl` runs the handler directly only when `current_task_is_wifi_task()` (`s_wifi_task_hdl` = `ic_get_pp_hdl()`, set by `ieee80211_ioctl_init` 0x32). Otherwise it calls `pp_post(6, …)`. Either way the handler runs in `ppTask`. |
| ieee80211 timer | the `.data.g_timer_info` entries (`ieee80211_assoc`, `_auth`, `_handshake`, `_csa`, `_beacon`, sa-query, retry, `ieee80211_ampdu_age_handle`) and `ieee80211_hostap_handle` (`ieee80211_register_hostap_timer`, `.LANCHOR36`) | The timer stubs call `ieee80211_timer_process`, which calls `pp_post`. `ieee80211_timer_do_process` dispatches them in `ppTask`. |
| rx dispatch, `net80211_funcs` slots 88/92/120/124/128/136/144/148 (`sta_input`, `ieee80211_ampdu_reorder`, `sta_recv_mgmt`/`_ctl`, `ampdu_dispatch*`) | flash readers: none (`slot-readers.json`, `fieldflow.py --loads --pointer`). ROM readers in every revision: ROM `ampdu_dispatch*`, `ieee80211_ampdu_reorder`, `sta_input` (`romflow-slot-readers.json`) | the rx path below |
| rx callbacks `sta_rx_cb`, `ap_rx_cb` | stored by `ppRegisterRxCallback` at `pTxRx`+936/+940. Readers: flash `ppRxPkt` 0xb2/0x114 only; ROM `ppRxPkt` reads them too but is not linked (`ppRxPkt` is commented out in `rom.ld`) | `ppRxPkt` is a `ppTask` event handler (flash `ppTask` 0x160) |
| | The 85 indexed loads through `pTxRx` in 34 functions: only `ppProcTxCallback` calls through one. It calls `pTxRx`+860+4·id with id = ctz(registered tx mask). Registered tx-callback ids are {0, 2–8, 10–16}. `esp_wifi_register_tx_cb_internal` has no caller in the archives or ESP-IDF, and ROM has no `ppRegisterTxCallback`. So the tx path never calls +936/+940 (id 19/20). | |
| softap `net80211_funcs` slots 132 (`hostap_input`) and 204 (`wifi_softap_stop`) | readers: `ampdu_dispatch` and `ap_rx_cb` (rx); `wifi_nvs_cfg_init` (a null test only, `beqz` at 0xb2); `_do_wifi_stop`, whose callers are all IPC handlers plus `wifi_check_home_channel` and `wifi_stop_old_mode` under them; `wifi_disable_pmf_config_process`; `wifi_restart_process`; `wifi_softap_set_config` | `ppTask` |
| `esp_mesh_quick_funcs` slots 0/24/132/148/152/156/172 | readers: `sta_recv_mgmt`, `sta_recv_assoc` and `hostap_recv_mgmt` (rx); `pm_on_beacon_rx` (`ppTask` 0x1c0; ROM `pm_on_beacon_rx`); `pm_tx_null_data_done_process` (tx done); `wifi_mesh_ps_duty_cycle_{get,set}_process` (IPC). Slot 172 has no reader in flash or ROM. | `ppTask` (see below for `pm_tx_null_data_done_process`) |
| `wapi_sm_rx_pkt` | stored in the WAPI callback table by `wapi_sm_init`; rx | `ppTask` |
| `cnx_connect_op` | passed by `cnx_connect_to_bss` to `chm_acquire_lock`, which stores it at `g_chm`+28. That slot is called only by `chm_cancel_op` 0x5e, with status 4 (`li a1,4`). `g_chm`+28 readers: `slot-readers.json`; ROM reads only +80/+82. On status ≠ 0, `cnx_connect_op` calls `chm_release_lock`, `ieee80211_cipher_name` and `wifi_log`, then returns at `.L54`. None of those reaches a pm writer. | its `pm_stop` path runs only from its direct caller, in `ppTask` |
| dead | `cnx_sta_pm` and `wifi_set_phy_2nd_chan_process` have no referrer | — |

**Other contexts.** The only non-`ppTask` contexts that run this code are callbacks registered through
OS-adapter slot 236 (`_timer_setfn` = `ets_timer_setfn`, `ESP_TIMER_TASK` dispatch, priority 22).
`started-scan.json` (`setfn_callbacks`) lists 87 functions whose address is taken next to a slot-236
call. That list is a superset: it also catches tx and action callbacks registered beside a timer.
- Following direct calls only, one of them reaches a pm writer: `cnx_obss_scan_timeout` →
  `pm_off_channel`. Its paths into table-dispatched code are:
  - `chm_cancel_op`/`chm_end_op`, whose callbacks it invokes with status 4. Among chm callbacks only
    `cnx_connect_op` reaches `pm_stop`, and not on status 4.
  - `pm_tx_null_data_done_process` 0x44. Its call to mesh slot 132 is behind `g_mesh_is_started`
    (0x26), which is always 0 (lemma M, review 09).
- No ESP-IDF-declared `esp_wifi`/`esp_mesh`/`esp_now`/`esp_smartconfig`/`esp_coex` function is a
  direct-call ancestor of any `started` or `on_channel` writer.
- No function in that ancestor set is an interrupt handler.
- No ancestor is in `pp_wdev_funcs`. Of the ancestors, only the four `ampdu_dispatch*` functions are
  bound to ROM, and they are rx code.

So `pm_stop` runs only in `ppTask`.

## D. Why the tests cannot see 0

- **0x7c and 0xf8.** `started` was non-zero at `pm_tbtt_process` 0x36. Both run in `ppTask`, and so
  does every clearer (B, C), so it can change before 0x7c/0xf8 only through a call made in between.
  - The direct callees between 0x36 and the tests (`started-scan.json`, `window`) are
    `pm_tbtt_process`'s calls between 0x36 and 0x136, plus `pm_coex_tbtt_process`'s calls before
    0x11e.
  - Everything they reach (45 functions) includes neither `pm_stop` nor `pm_attach`.
  - `ppTask` may block in that window: `pm_dream` reaches `wifi_rf_phy_enable` → `esp_phy_enable`,
    which takes `s_phy_access_lock`. That doesn't matter, because no other task runs a clearer.
  - `wifi_api_lock` skips its mutex in the Wi-Fi task (0x22 `bnez` on `current_task_is_wifi_task`).
- **0x11e.** The calls between 0xfe and 0x11e are `hal_pm_unblock_txq` and
  `ppCheckTxConnTrafficIdle`.
  - They reach only `lmacGetTxFrame`, `ppCheckIsConnTraffic` and `__ctzsi2`. None of the five has an
    indirect call or touches the OS adapter, so `ppTask` cannot block there.
  - Writers of +15 (`fieldflow.py`): `pm_off_channel`, `pm_on_channel`, `pm_disconnected_start`,
    `pm_start` and `pm_attach`. They run in `ppTask`, or in the `esp_timer` task (priority 22,
    through `cnx_obss_scan_timeout` and the chm callbacks it cancels).
  - `ppTask` runs at priority 23 (`pp_create_task` 0x148), and the ESP32-C3 has one core. Neither the
    timer task nor any context that runs a writer can preempt it in a window where it does not block.
    So +15 is the value 0xfe tested.

## Files

- `started_scan.py` and `started-scan.json`: call graph, roots per writer, setfn callbacks, window.
- `started-writers.json`: the `fieldflow.py` +14 writers.
- `slot-readers.json`: `fieldflow.py --loads [--pointer]` readers of each table slot named above,
  including `g_chm`+28/+32.
- `romflow-slot-readers.json`: review 09's `romflow.py` over `net80211_funcs` (0x3fcdf86c),
  `g_esp_mesh_quick_funcs_ptr` (0x3fcdf8f0), `pTxRx` (0x3fcdf968) and `g_chm` (0x3fcdf864), all
  three revisions.

## Scope and limits

Retail code only. The domain sentence applies; there is no memory corruption and no debugger. Points
where the evidence is a hand step rather than a tool result:
- the IPC classification (calls to `ieee80211_ioctl`/`esp_wifi_ipc_internal` in the function that
  takes the address);
- the WAPI rx callback context;
- `wifi_nvs_cfg_init`'s slot-132 load being a test only;
- the tx-callback id list (a backward scan for `li a1`);
- the declared-API check (a regex over ESP-IDF `include/` directories).
