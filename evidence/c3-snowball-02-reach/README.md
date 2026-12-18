<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 02, reach: the last two libespnow bodies

This finishes archive 2. After this round all 51 libespnow bodies are `whole` (49 `strong`,
2 `partial`; grades in `evidence/c3-snowball-02/`).

| Body | Caller (trace) | How |
|---|---|---|
| `mt_set_lmk` | `mt_add_peer` | `jal`, encrypted `esp_now_add_peer` |
| `wifi_sta_restore_default_mac_wrapper` | `wifi_ipc_process` | indirect `jalr`, the Wi-Fi task's IPC call that `esp_now_init` posts |

## Census (before the board)

`tools/caller_census.py --archive libespnow.a`:
- `mt_set_lmk` is called only by `mt_add_peer` and `mt_mod_peer`, for an encrypted peer.
- `esp_now_init` takes `wifi_sta_restore_default_mac_wrapper`'s address and posts it to the Wi-Fi
  task (`esp_wifi_ipc_internal`).
  - The first board round showed that this happens only when `g_wifi_menuconfig.privacy_enhancements`
    (byte 97) is set. That byte comes from `wifi_init_config_t.privacy_enhancements` (Kconfig
    `ESP_WIFI_PRIVACY_ENHANCEMENTS_ENABLED`, default off).
  - So the workload sets the public field for a second Wi-Fi session.

Neither body needs a second board.

## Workload (`C3_ESPNOW_LOCAL=ON`, opt-in)

`targets/esp32c3/baseline/main/ble_espnow_local.c` replaces the BLE workload in the BLE diagnostic
image; Bluetooth is never started. Wi-Fi starts in STA mode and never connects or scans. The workload
sets channel 1 and a 40 quarter-dBm (10 dBm) cap, reads both back, and fails before ESP-NOW starts if
either differs.

Then, with a throwaway PMK and LMKs on a locally administered peer address:
- `esp_now_init`;
- add the peer encrypted, then get it;
- modify it with a new LMK, read the peer count, modify it to unencrypted;
- delete it, then `esp_now_deinit`.

A second session re-initialises Wi-Fi with `privacy_enhancements` set, under the same channel and TX
gate, and runs only `esp_now_init` and `esp_now_deinit`.

`esp_now_send` is never called, so no ESP-NOW frame is transmitted.

`tools/ble-board-pair.py --adv-only --pass-marker espnow_local` passes an image on its markers. It
requires every image to print the same `BLE PASS` steps and the same `BLE VALUE` lines: TX cap,
channel, ESP-NOW version, peer flags and counts.

Shared-script changes, all opt-in:
- `check-ble-workload.sh` `C3_ESPNOW_LOCAL`, which also compiles `free_bss_info.c` and
  `clear_bss_queue.c` into the reconstructed images: their ledger sources, which starting Wi-Fi links;
- the `C3_ESPNOW_LOCAL` CMake option;
- `ble-board-pair.py` `--pass-marker` and the `BLE VALUE` comparison.

## Round

One paired round on one C3 SuperMini (`ble-espnow-local-trace-20261217T190717`, 347 s for three
images):
- retail, removed-plain (uninstrumented) and removed-traced all passed;
- identical step lists and values (`wifi_max_tx_qdbm=40 wifi_channel=1` in both sessions);
- the traced image wraps the two candidates with first-caller slots (`tools/wrap_trace.py --first-caller`);
- both were entered, both attributable; no traced body reads t0-t6 on entry.

Images and audits (the removed images):
- 1,462 linked ledger bodies, 0 retail-owned;
- 0 bytes of retail Wi-Fi/PHY/coex code;
- libespnow.a out of the link;
- data-verify, bt-regions and graded-built pass.

An earlier round without the privacy session passed the same way and reached only `mt_set_lmk`. That
showed the privacy gate.

## Also in this handover

`tools/strength_audit_baseline.json` `never_executed_sites` 1318 → 1312, the count after snowball
02's exemption narrowing (coordinator's request).
