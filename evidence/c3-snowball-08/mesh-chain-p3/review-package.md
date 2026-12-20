<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libmesh chain harness P3: models for independent review

Same rules as `mesh-chain-p2/review-package.md`: the models are in `oracle/rv32/mesh_chain.py` with their
citations, and for each one the reviewer checks whether it admits states the real code cannot reach or excludes
states it can (exclusions are allowed when stated as under-approximations).

## 1. Event loop, Wi-Fi interface state, AP station events, guards
- `EVENT_LOOP_MODEL`:
  - The default loop is a bounded queue of `CONFIG_ESP_SYSTEM_EVENT_QUEUE_SIZE` (32, esp_system Kconfig;
    `default_event_loop.c`), each post holding a copy of its data.
  - With room, a post returns ESP_OK and wakes the loop task (priority 20).
  - With the queue full, a zero timeout returns ESP_ERR_TIMEOUT; any other timeout blocks the poster until the
    loop takes an event (`esp_adapter` `esp_event_post_wrapper`).
  - The loop runs every handler for (base, id) or (base, ANY_ID), in registration order.
  - libnet80211 `wifi_mesh_event_post` is modelled as its body: OSI `_event_post(WIFI_MESH_EVENT, …,
    portMAX_DELAY)`.
  - `scan_done()` posts from outside emulation and is allowed only on an empty queue; otherwise the chain is
    unmodelled.
- `WIFI_STATE_MODEL`:
  - `esp_wifi_set_mode` → `wifi_set_mode_process`: an invalid mode returns 258, and the same mode changes nothing.
  - When started, `wifi_stop_old_mode` cancels any scan, then stops the dropped interfaces (STA, then AP); the
    added ones start (STA, then AP; `_do_wifi_start` gates by mode bit). Not started, only the mode is recorded.
  - `esp_wifi_start`/`stop` app steps follow `_do_wifi_start`/`_do_wifi_stop` order.
  - The initial state is a step choice among the legal public-API states (not inited; inited, not started, any
    mode; started in STA/AP/APSTA). The seed is the mesh examples' order.
  - `g_wifi_global_lock` exists only once inited.
  - `VND_MESH` returns libnet80211's pre-ioctl results: 0x3001 not inited, 0x3002 not started, 258 NULL argument.
  - Unmodelled, ending the chain: a mode change or `esp_wifi_stop` during an active scan (`scan_cancel` →
    `chm_cancel_op` may end the scan through `scan_op_end` → `scan_done`, which posts SCAN_DONE; not yet
    followed); `esp_wifi_stop` with a connected station.
- `AP_STA_MODEL`:
  - A peer station joining or leaving is in domain while the AP is up.
  - The payloads are `wifi_event_ap_staconnected_t` (8 bytes) and `wifi_event_ap_stadisconnected_t`
    (10 bytes).
  - aid, is_mesh_child and the reason come from net80211 node state. Until that is modelled they are step inputs
    flagged as unmodelled-state choices, and no chain resting on them is stored.
- Guards: outside data whose initializer is a relocated pointer and that has no model (`g_wifi_nvs`) points into
  an unmapped guard window; a dereference ends the chain as unmodelled.

## 2. Review 41 corrections (re-review requested)

The P2 models were reviewed in review 41 (`infeasible-review-41/REVIEW.md`). Below is each corrected model,
with the tier-1 fact test that now covers it (`tools/test_mesh_chain_models.py`). Each fact has a negative
control: a mutation of `mesh_chain.py` that the fact test must reject. The tier-2 tests re-derive the
classifier order and the vendor OUIs from the pinned libnet80211 with objdump.

### 2.1 VND_MESH (was: approve with changes)
- `wifi_state` is honoured before the nested handler runs: 0x3001 when not inited, 0x3002 when not started,
  258 for a NULL a0/a1 (`esp_wifi_vnd_mesh_init` +0x10..0x2a). Fact: `vnd_argmap`.
- **Equivalence argument.** In retail, the handler runs on ppTask (priority 23) while the caller waits;
  the harness runs it on the caller. That is equivalent while the handler does none of these:
  - block;
  - wake another task;
  - take a mutex the caller holds.

  Review 41 showed that `ieee80211_mesh_quick_init` and `_deinit` only lock and unlock
  `g_wifi_global_lock`, and their libmesh callbacks (`mesh_init_cb`, `mesh_deinit_cb`) only memset,
  store and free. A guard now ends the chain as unmodelled if any of the three occurs. Fact:
  `vnd_guard`.
- **Under-reach, not modelled:**
  - 257 from the 24-byte message allocation or from the ioctl semaphore creation;
  - 0x3001 when `wifi_get_init_state() != 3`;
  - 0x3014 while a stop is in progress;
  - 0x3012 when `pp_post` fails;
  - errors from `wifi_api_lock`.
- Comment corrected: after a 0 result, retail tail-calls `esf_buf_setup_for_mesh`, which writes three
  libpp halfwords and returns 0. It is not modelled, because libmesh reads nothing it writes.

### 2.2 BEACON_MODEL (was: reject)
- **RSSI.** a3 is the received RSSI, sign-extended from int8. The receive path:
  - libpp `ppRxPkt` +0xfc..0x106 calls the station RX callback (`ic_register_rx_cb` → `pTxRx`+936)
    with (esf, `lb rx_ctrl[0]`, 0);
  - `sta_rx_cb` → `sta_input` (its a2), which calls `sta_recv_mgmt` with a3 = that value
    (+0x56e..0x57c);
  - the harness constrains it to −128..127.
- **Drop gates** (`sta_recv_mgmt` +0x284 parse_beacon == 0, +0x2b2 scan_parse_beacon ≠ −1). The
  builder makes only frames that pass by construction (an under-approximation):
  - exactly one non-hidden SSID IE of 1..32 bytes;
  - one rates IE of 1..15 bytes, with rates plus extended rates ≤ 15;
  - a channel in 1..13 that the scan config allows;
  - a DS IE, if any, equal to the RX channel;
  - no CSA, RSN, HT or WPA vendor IE, and no privacy bit;
  - no vendor IE whose handling depends on unmodelled NVS (50:6f:9a:29, `is_rsne_override_oui`;
    50:6f:9a:2b).

  The mesh-SSID override gate depends on libmesh's own classifier (params+36 = ie+7, so the checked
  length is ie[8]). It is computed after the walk, and a failing frame is dropped there: the classifier
  calls are made, but there is no scan entry and no `esp_mesh_parse_beacon` call. Fact: `beacon_shape`.
- **Vendor-IE pre-filters**, in retail order (+0x252..0x33e, +0x33e/+0x368):
  1. WPA;
  2. RSNE-override (NVS-gated);
  3. 50:6f:9a:2b (NVS-gated);
  4. WMM (len > 5, ie[6] ∈ {0,1});
  5. WPS;
  6. 50:6f:9a:1c;
  7. type 7, only when `g_ic`+680 ≠ 0 (LR mode).

  Facts: `prefilter` (tier 1) and `test_vendor_ouis_from_retail` (tier 2).
- **Classifiers.** The order and fields are unchanged. Facts: `classifiers` (tier 1) and
  `test_classifier_order_from_retail` (tier 2).

### 2.3 SCAN_MODEL (was: reject)
- **Entries.** Inserted by signed RSSI, strongest first, keeping arrival order among equal RSSIs
  (`scan_add_ssid` +0x16c..0x20e). Fact: `scan_order`.
- **Scan config.** Read from libmesh's `esp_wifi_scan_start` argument: `wifi_scan_config_t` with ssid* @0,
  bssid* @4, channel @8, show_hidden @9, and the 2.4 GHz channel bitmap @32.
  - Beacons are delivered only on the config's channel, or, with channel 0, on bitmap channels.
  - With an SSID or BSSID filter, only exact matches are generated (an under-approximation).
- **Entry SSID.** Taken from params+36, so the mesh-SSID override is honoured.
- **Allocation failure** adds no entry. Fact: `scan_alloc_fail`.
- **scannum.**
  - It increments on each added entry, and a new scan resets it, together with the list
    (`clear_bss_queue`).
  - libmesh's pop does not decrement it.
  - A new scan keeps the sorted array, its count and cursor, and takes the next scan id (0, +1 per
    start, wrapping at 128).

  Facts: `scannum` and `scan_start`.
- **IE copies.** The +52 and +56 copies may not read past the frame. Fact: `scan_window`.
- Stated under-approximations: one entry per BSSID per scan; no hidden SSIDs; authmode open; second 0.

### 2.4 GETTER_MODELS (was: reject)
- `esp_wifi_scan_get_ap_num(NULL)` → 258 (+0x20..0x24). Otherwise *n = scannum. Facts:
  `get_ap_num_null` and `scannum`.
- `esp_wifi_scan_sort_get_cur_ap_record` → 0 on success (+0x15a..0x166). Fact:
  `sort_record_returns_0`.
- `esp_wifi_scan_sort_get_cur_ap_info` zeroes *out before both −1 paths (+0x44). Fact:
  `sort_info_zero_out`.
- `esp_wifi_scan_sort_ap_records` reads scannum. 0 → 0. When scannum differs from the list length, the
  chain ends as unmodelled (an exclusion; the path is held (private); see coordinator). Allocation
  failure → 257, keeping the old array. Fact: `sort_ap_records`.
- Sizes for `get_cur_ap_info` (fact `cur_ap_info_sizes`), the record fill, and the sort key are
  unchanged from P2, where the review verified them.

### 2.5 Events (was: approve with changes)
- The scan-done payload is {status, number = scannum, scan_id = this scan's id} (`scan_done`
  +0x24a..0x266). Fact: `scan_done_data`.
- **Dispatch order** follows `esp_event.c` (463/484/505): ANY_BASE handlers, then the base's ANY_ID
  handlers, then the id's own. Registration order holds within each group. Fact: `dispatch_order`.
- Review 41's under-approximation text (synchronous dispatch, no queue) is superseded by section 1's
  `EVENT_LOOP_MODEL`: a bounded queue and blocking posts. Facts: `constants`, and the queue probe in
  `tools/test_mesh_chain.py`.
- Still not modelled: `ESP_ERR_NO_MEM` from register; app and ANY_BASE handlers (libmesh registers
  neither).
