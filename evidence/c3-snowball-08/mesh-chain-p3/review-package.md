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

## 3. Review 42 corrections (for review 44)

Review 42 (`../infeasible-review-42/REVIEW.md`) rejected EVENT_LOOP_MODEL, WIFI_STATE_MODEL and AP_STA_MODEL,
asked for changes elsewhere, and found that the tests caught 4 of its 17 wrong mutants. The method changed with
these corrections:
- **Test first.** Each fact test below was written from retail before the model changed, and was seen to fail
  on the uncorrected model (17 failed).
- **Negative controls.** Every fact test (`tools/test_mesh_chain_models.py`, 39 facts) has a negative-control
  mutation that it must reject.
- **Tracked mutation suite.** The reviewers' mutants are now tracked, in `tools/mesh_chain_mutants.py`:
  - review 41's six and review 42's eighteen, re-anchored to the corrected code. R11 was review 41's dispatch
    prescription and turned out to be retail-correct, so it is replaced by that wrong order as a mutant.
  - `tools/test_mesh_chain_mutants.py` (tier 2) runs the harness tests against each mutant and requires every
    one to be killed. All 24 are killed, and the unmutated copy passes.
  - Tier 1 checks that every anchor still occurs exactly once, so a model edit cannot silently drop a mutant.
    Later reviews add their mutants to this suite.

| Review 42 | Correction | Tier-1 fact (mutant) |
|---|---|---|
| 6.2 dispatch order | `dispatch_order` follows registration order (esp_event.c 878-907, 289-292, 695-757); review 41's prescription and its citation are withdrawn | `dispatch_order` (R11) |
| E1 self-post | a post from the loop task uses timeout 0 (1071-1075) | `self_post` |
| E2 poster wake | `_take_event` gives a blocked poster its slot; `run()` lets a poster that outranks the loop run first | `poster_wake` (R13) |
| E3 model posts | `_model_posted`: after a synchronous ioctl model posts, the caller yields when the event task outranks it. The reviewer's `set_mode` trace now gives retail's MNWK order [AP_STOP, app] | `model_post_preempts` |
| E4 loop mutex | register or unregister mid-dispatch or inside a handler ends the chain as unmodelled | `loop_guards`, `register_dedup` (R10) |
| E5 MESH_EVENT | `esp_mesh_send_event_internal` is a timeout-0 post of (MESH_EVENT, id, data); the smoke chain calls it | `mesh_send_event` |
| E6 | ESP_ERR_NO_MEM and pre-loop ESP_ERR_INVALID_STATE stated as under-approximations | |
| bound | | `event_bound` (R12) |
| W1 AP stop | no station can join (AP_STA, below), so there is none to disconnect first; stated | |
| W2 get_mode | modelled: 0x3001, NULL → 258, else the stored mode as a word; `esp_mesh_init` now reads the real mode | `get_mode` |
| W3 scan_stop | 0x3001 and 0x3002 modelled; otherwise ends the chain (`wifi_scan_stop_process` depends on connection state) | `scan_stop` |
| W4 event 43 | the argument is stated in WIFI_STATE_MODEL | |
| R14/R15 | | `set_mode_mixed` (R14, R15) |
| 2.3 AP_STA | until P4 models association, a station event ends the chain as unmodelled and posts nothing | `ap_sta_unmodelled` |
| G1 page 0 | page 0 is unmapped (`MEMORY_MAPS`); the sentinel and trampoline move to 0xF00000; g_ic+16 and g_ic+20 are guarded like `g_wifi_nvs` | `memory_guards` |
| G2 / 1.2 | the VND guard also covers posting an event and creating a task | `vnd_wake_guard` (R16), `vnd_guard` |
| B1 params+36 | `ssid_writer`: walk order, first SSID IE, last writer wins; only an override's ie[8] is length-checked | `ssid_source` (R1) |
| B2 DS outside a scan | outside a scan no channel or DS IE is generated; during a scan, bitmap bit n is channel n | `ds_outside_scan` (R2) |
| S1 max_scan_ap_num | non-zero (+41) ends the chain | `scan_start_guards` |
| S2 start while active | ends the chain | `scan_start_guards` |
| S3 WAPI | IE 68 is not generated | `beacon_shape` |
| G-order | get_ap_num checks 0x3001 and 0x3002 before NULL | `get_ap_num_null` (R8) |
| 5.1 text | the GETTER_MODELS string says "returns 0" | `getter_text` |
| R3, R5, R6, R7, R9, R17, R18 | | `prefilter`, `scan_order`, `sort_ap_records`, `get_ap_num_u16`, `scan_start`, `scan_filters`, `scan_done_data` |

Smoke chain after the corrections: init, set_config and start return 0, the beacon, scan and scan-done steps run
as before, and the queue probe still blocks and releases its poster. `guards` now lists the two vif pointers.
Review 42's memory-safety lead is held (private).

## 4. Review 44 corrections (for review 48)

Review 44 (`../infeasible-review-44/REVIEW.md`) found 18 of review 42's 20 findings fixed. Its remaining
items are corrected test-first: each fact below failed on the uncorrected model.

| Review 44 | Correction | Tier-1 fact (mutant) |
|---|---|---|
| E2' poster wake | A woken poster gets a `retry`, not a slot. `_retry_post` queues its item only when the poster runs; with the queue full again it blocks again. The loop's own handler can therefore take the freed slot first with a timeout-0 post. `_loop_yields` holds the run loop's decision. With no handler for the taken event, the loop still yields to a poster it readied that outranks it, before taking another; the smoke probe's poster now returns with 32 queued, and the loop drains them afterwards | `poster_wake` (N3, N4, N5, N6, R13), `loop_yields_without_handlers`, `post_preempts_poster` (N10) |
| B1' SSID | parse_beacon drops only a length above 32 (`ssid_dropped`, .L206 +0x50a..0x512). A hidden winning SSID (`ssid_hidden`: length 0 or all zero bytes) is not generated. `override_ssid` reads ie+8/ie+9 and refuses bytes outside the IE | `ssid_source` (R1, N17), `override_ssid` (N16) |
| S4 scan channel | `g_scan_start` takes the scan id, then returns 258 for a non-zero channel outside 1..13 | `scan_start_channel` |
| P4a | re-swept: see `../mesh-chain-p4/review-package.md` (corrected) | `disconnect_outcome` (N18, N19, N20; N21, N22 controls) |
| smoke probe | the queue probe's result has its own variables | tier-2 Smoke |
| latent: INVALID_ARG | an ANY_BASE registration with a specific id (862-866) and a post with ANY_BASE or ANY_ID (1004-1006) return ESP_ERR_INVALID_ARG | `event_invalid_arg` |
| latent: de-duplication scope | re-registering a handler that is not the newest registration ends the chain as unmodelled (retail de-duplicates per list, 186-195) | `event_invalid_arg`, `register_dedup` (N8) |
| N9, N11, N12, N13 | | `loop_guards`, `model_post_preempts`, `get_mode`, `scan_stop` |

Review 44's N1–N20 are now in `tools/mesh_chain_mutants.py`, re-anchored where its corrections changed the
code. With review 41's and 42's, that makes 44 tracked mutants, all required to be killed, plus 2 retail-correct
controls (N21, N22) that must survive. Review 44's memory-safety lead is held (private); the model refuses
the frames concerned without describing them.

## 5. Review 48 corrections

Review 48 (`../infeasible-review-48/REVIEW.md`) checked section 4. Its required changes are below. The new facts
failed on the uncorrected model. Its mutants M1-M22 are in the suite, and every one is killed. C1 and C2 are
retail-correct controls, re-targeted to the corrected model. Review 44's N8 is retired, because it became
equivalent. A kill counts only when a test outside `NegativeControls` fails.

| Review 48 | Correction | Test |
|---|---|---|
| C1 channel range | `chm_check_channel_is_valid` and the scan-start check accept 1..14: the 2.4 GHz band bit, and regdomain 1..14 under policy AUTO (the first-boot default). `esp_wifi_set_country` ends the chain as unmodelled. Generated beacons stay on 1..13, an under-approximation | `chm_channels`, `scan_start_channel` (15 rejected, 14 accepted) |
| Send axis | The prose in `DISCONNECT_REASON_MODEL`, the table's `encoding`, P4 section 2 and N22 now say: the event is deferred when `ieee80211_send_mgmt` returns 0 (queued), and posted at once when it fails (1) | unchanged rows; N22 control |
| Reason domain | `disconnect_outcome` refuses mesh off and a missing BSS node (`mesh_on`, `bss_node`). A deferred event's fields are snapshots taken at new_state time | `disconnect_outcome` |
| S5 alloc_fail | Scan start returns 257 after taking the id. A post with data returns ESP_ERR_NO_MEM. The harness's own copies (event data, frames, bases) never fail | `alloc_fail_scope` |
| E2' (M2-M4, M6) | Fake-level retry checks; a run() probe on a real chain with a poster below the loop task: the app blocks on the full queue, then its retry readies the loop, which takes the item before the post returns | `poster_wake`, Smoke `queue_probe_low` |
| B1' (M7, M8, M10, M11) | A beacon()-level probe during MNWK's scan: the override wins; a hidden override, and one that reaches past its IE, are refused; above 32 bytes it is dropped. crc32_le is a stub (0), so a generated mesh IE carries a zero trailer | Smoke `override_probe` |
| INVALID_ARG (M18, M20, M21) | ANY_BASE with id 0 is rejected; on a full queue an invalid post still returns INVALID_ARG; (ANY, ANY) is accepted. Unregister returns NOT_FOUND and INVALID_ARG as retail does | `event_invalid_arg` |
| beacon() raising | A chain is discarded after beacon() raises, never continued | `BEACON_MODEL` prose |
