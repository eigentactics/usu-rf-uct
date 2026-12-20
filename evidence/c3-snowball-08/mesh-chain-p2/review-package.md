<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh chain harness P2: models for one independent review

> Superseded in part: review 41 (`../infeasible-review-41/REVIEW.md`) rejected sections 3–5 and asked for
> changes in 1 and 6. The corrected models are in `../mesh-chain-p3/review-package.md` section 2.

Every model below is in `oracle/rv32/mesh_chain.py`, with its citation in the code. Chains stored later
record the models they used (`mesh-chain-p1/model-dependent-chains.json`). For each model, the reviewer
checks the cited code or document against the model and answers: does the model admit a state the real
code cannot reach, and does it exclude one the real code can? Exclusions are allowed when they are stated
as under-approximations.

## 1. `VND_MESH` (esp_wifi_vnd_mesh_init / _deinit)
- Claim: libnet80211 `esp_wifi_vnd_mesh_init(a0, a1, a2)` builds an ioctl message (+12 = a0, +20 = a1,
  +8 = a2) whose handler `wifi_mesh_ie_init_progress` calls `ieee80211_mesh_quick_init(msg+12, msg+20,
  msg+8 != 0)` and then `esf_buf_setup_for_mesh`. Deinit calls `ieee80211_mesh_quick_deinit(msg+12)`. The
  ioctl is synchronous (reviews 28/33/36/38). The model runs the real `ieee80211_mesh_quick_init` on the
  caller's stack.
- Only libmesh's path is modelled (Wi-Fi initialised and started, non-NULL arguments). Any other path ends
  the chain as unmodelled.
- Check: `esp_wifi_vnd_mesh_init` +0x0..0x6e; `wifi_mesh_ie_init_progress` +0x0..0x24.

## 2. `g_log_level` = 3, `g_wifi_global_lock` = a valid mutex, event bases
- `g_log_level`: `esp_wifi_init` → `esp_wifi_set_log_level` (`wifi_init.c` 125–142), at the
  `CONFIG_LOG_MAXIMUM_LEVEL` default = `LOG_DEFAULT_LEVEL` = INFO (`log/Kconfig.level`).
  `esp_wifi_internal_set_log_level` stores it unchanged (it rejects values above 7). `WIFI_LOG_INFO` = 3
  (`esp_private/wifi.h`).
- `g_wifi_global_lock`: ROM data (`esp32c3.rom.ld`). After `esp_wifi_init` it holds a valid recursive mutex.
- Event bases: `ESP_EVENT_DEFINE_BASE` gives each base a distinct non-NULL pointer. NULL is
  `ESP_EVENT_ANY_BASE`, so `WIFI_EVENT` (ESP-IDF `wifi_init.c`) and `WIFI_MESH_EVENT` (libnet80211, a
  relocated initializer) point to distinct strings.

## 3. `BEACON_MODEL` (frames into libmesh, not connected; option b)
- The IE walk in `ieee80211_parse_beacon`: an IE is used only while more than one byte remains and
  len + 1 < remaining (+0x10a, +0x14e).
- Vendor-IE (221) dispatch (+0x344..0x412):
  - 18:fe:34 type 7 is recorded and skipped;
  - with `g_ic`+116 set, `check_vnd_ie(ie, frame+10)` runs, and a non-zero result skips the IE;
  - otherwise the classifiers run in order, the first match storing its field: +76→+84, +84→+36 (ie+7),
    +88/+92/+96/+100→same offsets, +80→+104, +104→+108.
- The call into libmesh (`sta_recv_mgmt` +0x41e..0x48a, `g_ic`+116 set,
  `ieee80211_sta_is_connected()` 0): `esp_mesh_parse_beacon(0, frame+10, 0, rssi, {+84, +104},
  {+88, +92, +96, +100})`. The rssi is `sta_recv_mgmt`'s a3, from the receive path.
- It runs on the Wi-Fi task at priority 23: libpp `pp_create_task` uses `_task_get_max_priority() - 2`,
  and the adapter returns `configMAX_PRIORITIES` = 25.
- Under-approximation: only well-formed frames are built (every IE lies inside the frame), so the walk
  never stops early. IE bytes are free: a peer's IE is received bytes. libmesh's own IE builders give
  seeds only.
- Deferred, needing net80211 node and connection state: the connected case;
  `sta_recv_assoc`'s +4/+20/+24 calls; the AP side's +24 call (it passes node fields).

## 4. `SCAN_MODEL` (the AP list a scan builds)
- `scan_add_ssid` (called by `scan_parse_beacon`) records bssid, ssid, primary, second, rssi and authmode
  (entry +4, +10/+42, +43, +44, +45, +46).
- +52 is a 62-byte copy of params+84, made only when mesh is on, params+84 is set and (params+108 set) ==
  (`g_mesh_init_ps_type` != 0) (+0x40..0x120).
- +56 is a 13-byte copy of params+104, made only with the +52 copy.
- Under-approximations:
  - one entry per BSSID per scan;
  - primary = the step's channel, second 0, authmode open (no RSN/WPA/HT IEs are built);
  - the copied bytes lie inside the frame.
- Check: that no beacon with a non-mesh shape produces a +52/+56 copy in the model when the real code would
  not, and the reverse.

## 5. `GETTER_MODELS` (ieee80211_api.o scan getters)
- Common: `wifi_init_completed()` false → 0x3001; `g_ic`+489 ≤ 1 → 0x3002. These follow the Wi-Fi state
  (a step choice: an app can stop Wi-Fi through public API), never free results.
- `get_cur_ap_info(sel, out)`: *out = 0 first; an empty list → −1. Otherwise *out = the mesh-IE size for
  the selector (1:58, 16:62, 8:13, 9:58+13, 24:62+13, each term only if its buffer exists); returns 0.
- `get_cur_ap_record(sel, rec, ie)`: an empty list → −1.
  - Otherwise it pops the head and, with `rec`, zeroes 92 bytes and fills the `wifi_ap_record_t` prefix
    (bssid 0, ssid 6, primary 39, second 40, rssi 44, authmode 48).
  - With `ie`, it copies the IE bytes per the same selector rule.
  - It frees the entry and returns 0.
- `sort_ap_records()`: no APs → 0; allocation failure → 257. Otherwise it drains the list into an array
  sorted descending by key, stably. Key: 0 without a +52 buffer; else +52[15], or LE16 +52[60..61] when
  `g_mesh_topology` != 0.
- `sort_get_cur_ap_record(sel, rec, ie)`:
  - NULL `rec` → 258; no array → −1.
  - Otherwise it fills as above, advances, and at the end frees the array and resets the cursor.
  - It returns the OSI mutex-unlock result, pdTRUE = 1 (`esp_adapter.c` `mutex_unlock_wrapper`).
- `sort_get_cur_ap_info(sel, out)`: NULL `out` → 258; no array → −1. Otherwise it peeks without
  advancing, writes the sizes, and returns 0.
- `get_ap_num(&n)` (public): n = list length.

## 6. Events and scheduling
- `esp_event_handler_register` / `_unregister`: `esp_event.h`. The same handler for the same event again
  overwrites its argument and keeps its position.
- The scan-done event (`WIFI_EVENT_SCAN_DONE` = 1) runs the matching handlers (the base, with id 1 or
  ESP_EVENT_ANY_ID) on the event task at priority 20 (`esp_task.h` `ESP_TASKD_EVENT_PRIO` =
  `configMAX_PRIORITIES` − 5). Its data is `wifi_event_sta_scan_done_t` {status, number, scan_id}.
