<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 board queue 2 (n80-queue2, 2026-12-22)

This is the next board queue after the n80-triage queue (Q1–Q5, `triage-20261221.json`). It covers every
libnet80211 ledger candidate (archive ce1d11b7) that `dispositions.json` does not dispose of, as of the base
commit plus the board lane's pending rounds on `claude/c3-reach` (read by SHA, `b0ca6b13`). Machine-readable
form: [`queue2.json`](queue2.json), built by [`queue2/build_queue2.py`](queue2/build_queue2.py) from the desk
decisions in [`queue2/queue2_data.py`](queue2/queue2_data.py).

Since the triage the board agent ran apiz5, apiz6, apiz7, apiz7r, apiz8, the mesh rounds m1–m4 (apim4) and the
P1 reruns apiy2 and apip2. This queue includes, with a diagnosis, every body those rounds targeted and did not
enter.

How the callers were checked: `tools/caller_census.py --archive libnet80211.a` (every relocation that names
the body or its section, in any section of any pinned C3 archive), then the call site and its gate read in the
retail disassembly (`objdump -dr`, relocation-, anchor- and addend-aware). The disassembly itself is not
committed. Offsets below are into the named retail function.

## Counts

On the base commit libnet80211 has 270 ledger candidates; 48 have no
disposition (one of them gets one here). Of those:

| Class | Bodies | Meaning |
|---|---:|---|
| reached-pending-merge | 3 | promoted on `claude/c3-reach` (apim4), not merged yet |
| a-reached-pending | 3 | entered from a real caller in apiy2/apip2 (committed on `claude/c3-reach`); only `promote` is left |
| a-attribution | 1 | entered in apiz8; the receipt needs a tool or ruling change (P5), no new run |
| a | 17 | a board scenario below (S1–S5) |
| b | 1 | rig-gap, added to `dispositions.json` |
| blocked | 10 | needs desk, points-to, ROM-equivalence or a coordinator decision first (P3, P4, P6, P7) |
| ruling | 1 | see coordinator (R1) |
| held | 12 | held (private); see coordinator. Counted only |

No body in this set needs a crafted or injected frame (class d), and none is newly no-c3-caller or
disabled-by-esp-idf (class c).

## Scenarios, by bodies per round

### S1: z8 rework: the board's SAE SoftAP with one power-save C3 station (5 bodies)

- **Boards:** measured board (SoftAP), one peer C3 (station, retail image).
- **Image:** coverage image (the apiz8 coverage settings).
- **Reuses:** probe.c scenario z8 (softap_two_stations_z8) with one peer; wifi-peer C3_PEER_STA_RELAY + C3_PEER_Q2_LEAD (power save, reset without deauthentication), without the ESP-NOW and broadcast parts.
- **Setup:** SoftAP on channel 1, WPA3-SAE (PMF required), max_connection 2, default AP netif, per-round random SSID and passphrase. The peer joins with SAE and, 10 s later, sets WIFI_PS_MAX_MODEM with listen interval 10. The peer sends no broadcast and no ESP-NOW.
- **Steps:**
  1. The peer joins (SAE) and enters power save.
  2. Unicast burst: the board sends frames to the peer (esp_wifi_internal_tx on WIFI_IF_AP, as z8) until the first refusal (0x101). Log accepted/refused.
  3. Group frame at the cap: right after the refusal, one frame to the broadcast address. Expected: ieee80211_psq_find_max_bss, then ieee80211_psq_drop_one_pkt (the peer's queue is longer than the group node's, which is empty) and ieee80211_psq_take_head.
  4. Wait 3 s with no unicast so the peer's queue drains. Broadcast burst: frames to the broadcast address until the first refusal, then one unicast frame to the peer (its queue is empty). Expected: ieee80211_psq_find_max_bss (returns NULL), ieee80211_psq_send_one_pkt, ieee80211_psq_take_head. Send each burst in one tight loop, well inside a DTIM interval.
  5. 20 s later the peer resets without deauthentication (as z8) and rejoins with SAE while the SoftAP still holds its authorised PMF node. Expected: ieee80211_is_robust_mgmt_frm from wifi_send_mgmt_frame (the SoftAP's SAE authentication reply). Log the peer's rejoin.
- **Expected bodies and callers:**
  - `ieee80211_psq_find_max_bss` (confidence high): ieee80211_output_do (esp_wifi_internal_tx) -> ieee80211_output_process -> ieee80211_pwrsave +0x1e -> ieee80211_psq_is_buff_pkt +0x20. Census callers: `ieee80211_psq_is_buff_pkt`.
  - `ieee80211_psq_drop_one_pkt` (confidence high): ieee80211_psq_is_buff_pkt +0x36 (S1 step 3). Census callers: `ieee80211_psq_is_buff_pkt`.
  - `ieee80211_psq_send_one_pkt` (confidence high): ieee80211_psq_is_buff_pkt +0x4a (S1 step 4). Census callers: `ieee80211_psq_is_buff_pkt`.
  - `ieee80211_psq_take_head` (confidence high): ieee80211_psq_drop_one_pkt / ieee80211_psq_send_one_pkt (unconditional). Census callers: `ieee80211_psq_drop_one_pkt`, `ieee80211_psq_send_one_pkt`.
  - `ieee80211_is_robust_mgmt_frm` (confidence medium): esp_send_sae_auth_reply (ESP-IDF esp_wpa3.c) -> esp_wifi_send_mgmt_frm_internal -> wifi_send_mgmt_frame +0x1c8. Census callers: `wifi_send_mgmt_frame`.
- **Notes:** Traffic source: z8's esp_wifi_internal_tx is the precedent; UDP sockets on the default AP netif (unicast after ARP, and broadcast) reach the same ieee80211_output_do path through public APIs if the coordinator prefers. Broadcast frames go out on channel 1 only, at the 10 dBm cap. If step 2 refuses at once (peer awake), repeat it after 1 s. If step 5 does not enter the body, report whether the rejoin took the SA Query path.

### S4: two-board mesh: root with a 1000 TU beacon and a child, then two roots (5 bodies)

- **Boards:** measured board, one peer C3 (both instrumented if the peer image allows; otherwise the measured board takes the receiving role named below).
- **Image:** coverage image (as apif-b).
- **Reuses:** probe.c mesh scenarios b (fixed root + child via the peer) and x (self-organised with our hostapd router); wifi-peer C3_PEER_MESH_ROOT / C3_PEER_MESH_SELF.
- **Setup:** our hostapd AP as the router on channel 1; per-round random mesh ID, mesh-AP password and router credentials; TX 10 dBm read back on both boards.
- **Steps:**
  - A1. The peer is the root, connected to the router, with esp_mesh_set_beacon_interval(1000) before esp_mesh_start. The measured board joins as its child with the default beacon interval. Expected: esp_wifi_get_beacon_interval from esp_mesh_map_change_beacon_interval, once, on the first parent beacon in RUN. If not entered in 60 s, the child runs one passive scan of channel 1 while connected.
  - A2. With the measured child in RUN, the peer root calls esp_mesh_ps_duty_signaling(1) once a second for 30 s. Expected: ieee80211_public_action_recv_mesh_awake on the child.
  - A3. The measured child queues 30 non-blocking esp_mesh_send packets to the root from a normal-priority task and, in the same loop, the root deauthenticates it (esp_wifi_deauth_sta with the child's AID) on a cue from the child. Repeat 5 times, letting the child rejoin. Expected: get_wifi_internal_state from esp_wifi_mesh_tx (0x3006). Exploratory.
  - B. Both boards self-organised, same mesh ID and router. Start the peer and wait until it is root and connected. Then start the measured board as a designated root (esp_mesh_fix_root(true) and esp_mesh_set_type(MESH_ROOT)). Wait 90 s. Expected on whichever root yields: esp_wifi_vnd_roots_set (from mesh_nwk_add_conflict_roots or the roots senders) and wifi_mesh_roots_ie_set_progress. Log MESH_EVENT_ROOT_ASKED_YIELD / ROOT_CONFLICT on both.
  - Mirror (if only the measured board is instrumented): repeat A2 with the measured board as the router-connected root and the peer as the sending child.
- **Expected bodies and callers:**
  - `esp_wifi_get_beacon_interval` (confidence medium): parent beacon -> sta_recv_mgmt +0x2a8 -> scan_parse_beacon -> cnx_update_bss_more +0x2c..+0x8a (libmesh function pointer) -> esp_mesh_map_change_beacon_interval +0xc (libmesh). Census callers: `libmesh.a:mesh_quick.o:esp_mesh_map_change_beacon_interval`.
  - `ieee80211_public_action_recv_mesh_awake` (confidence medium): hostap_recv_mgmt (+0x26e, .L590/.L595, +0x31a) or sta_recv_mgmt (+0xa66, STA vap in RUN) -> ieee80211_recv_action -> the handler ieee80211_mesh_quick_init registers for Public/Vendor (4, 9) at +0x13a..+0x156. Census callers: `ieee80211_mesh_quick_init`.
  - `get_wifi_internal_state` (confidence low (race)): libmesh mesh_tx_task_main / mesh_xon_task_main -> esp_wifi_mesh_tx (jump-table index 4, +0x66). Census callers: `esp_wifi_mesh_tx`.
  - `esp_wifi_vnd_roots_set` (confidence medium): wifi event 56/57 (esp_mesh_parse_conflict_assoc_ie / mesh_root_process_roots_ie) -> mesh_wifi_event_cb -> nwk events 27/28 -> mesh_nwk_check_conflict_roots -> mesh_nwk_add_conflict_roots +0x16c or mesh_send_roots_fixed/_stop (libmesh). Census callers: `libmesh.a:mesh_parent.o:mesh_nwk_add_conflict_roots`, `libmesh.a:mesh_parent.o:mesh_send_roots_fixed`, `libmesh.a:mesh_parent.o:mesh_send_roots_gone`, `libmesh.a:mesh_parent.o:mesh_send_roots_stop`.
  - `wifi_mesh_roots_ie_set_progress` (confidence medium): esp_wifi_vnd_roots_set (non-NULL argument after Wi-Fi start) -> ioctl. Census callers: `esp_wifi_vnd_roots_set`.
- **Notes:** A3 uses a normal-priority sender only (no configMAX_PRIORITIES-1 task, after the z7 safety stop). The hostapd router carries no traffic beyond the roots' association.

### S5: three-board mesh: weak-parent switch (Q3 M5 redesigned) (3 bodies)

- **Boards:** measured board, two peer C3s.
- **Image:** coverage image.
- **Reuses:** probe.c mesh scenario x plus wifi-peer C3_PEER_MESH_ROOT; three boards as Q3 M5.
- **Setup:** our hostapd router on channel 1. Peer R: root; peer P: R's child; the measured board M self-organised. TX power only lowered, never above 10 dBm.
- **Steps:**
  1. Get M attached to P: R calls esp_mesh_set_ap_connections(1) so P fills R's only slot (or R lowers its TX power with esp_wifi_set_max_tx_power).
  2. M logs esp_wifi_get_config(WIFI_IF_STA) (bssid_set, BSSID, channel) once joined.
  3. Make P weak for M: M calls esp_mesh_set_switch_parent_paras with a high switch RSSI, R restores a free slot (esp_mesh_set_ap_connections(2)). Expected: WEAK_PARENT, esp_mesh_parent_select picks R, esp_mesh_set_parent_candidate and wifi_mesh_parent_candidate_set_progress; on the following connect, _cnx_start_connect_without_scan if step 2 showed bssid_set=1.
- **Expected bodies and callers:**
  - `esp_mesh_set_parent_candidate` (confidence medium): WEAK_PARENT (nwk event 23, mesh_candidate_monitor_timeout_process) -> esp_mesh_parent_select +0x196..+0x1ae -> esp_mesh_set_parent_candidate_config (libmesh). Census callers: `libmesh.a:mesh_parent.o:esp_mesh_set_parent_candidate_config`.
  - `wifi_mesh_parent_candidate_set_progress` (confidence medium): esp_mesh_set_parent_candidate +0x2e..+0x68 -> ioctl. Census callers: `esp_mesh_set_parent_candidate`.
  - `_cnx_start_connect_without_scan` (confidence low): cnx_sta_connect_cmd (+0x42..+0xa4). Census callers: `cnx_sta_connect_cmd`.
- **Notes:** If step 2 shows bssid_set=0 in mesh mode, _cnx_start_connect_without_scan needs a fresh desk look (possibly disabled on this path).

### S2: OWE transition with a configured BSSID, plus scan restarts (3 bodies)

- **Boards:** measured board only.
- **Image:** coverage image.
- **Reuses:** tools/owe_pair.py (open BSS + hidden OWE BSS on one card, channel 1); probe.c scenario z9's join loop (local draft) or scenario i's join helpers.
- **Setup:** owe_pair.py on channel 1 with per-round random SSIDs. Board TX capped at 10 dBm and read back.
- **Steps:**
  1. Station config: the open SSID, owe_enabled, channel 1, bssid_set=1 with the open BSS's BSSID. esp_wifi_connect; wait 40 s; log the join and the authmode; disconnect. Expected: cnx_owe_resync_data from cnx_choose_rc (open candidate carrying transition data).
  2. The same with bssid_set=1 and the hidden OWE BSS's BSSID (and its SSID). Expected: cnx_owe_resync_data from cnx_choose_rc (OWE candidate, authmode 9).
  3. Exploratory, disconnected, STA mode: 20 times, esp_wifi_scan_start(passive, channels 1 and 6 only, block=false) and, 5-40 ms later (vary it), esp_wifi_scan_start again with the same config; wait for WIFI_EVENT_SCAN_DONE between pairs. Expected if a previous scan's channel operation lands between the new scan_start and its handler: scan_inter_channel_timeout and ieee80211_scan_inter_chan.
- **Expected bodies and callers:**
  - `cnx_owe_resync_data` (confidence high): esp_wifi_connect -> cnx_sta_connect_cmd -> ... -> cnx_choose_rc +0x130. Census callers: `cnx_choose_rc`.
  - `ieee80211_scan_inter_chan` (confidence low (exploratory)): scan_start_handler +0x84 -> scan_inter_channel_timeout_process (arms the g_scan+4 timer) -> scan_inter_channel_timeout (timer callback, registered by ieee80211_scan_attach) -> ieee80211_scan_inter_chan (g_timer_info). Census callers: `g_timer_info`.
  - `scan_inter_channel_timeout` (confidence low (exploratory)): timer callback (ieee80211_scan_attach registers it for the g_scan+4 timer). Census callers: `ieee80211_scan_attach`.
- **Notes:** Steps 1 and 2 do not depend on the OWE join completing: the call is in candidate selection. Log the join outcome anyway (the z9 join failure is still undiagnosed). Step 3 uses passive scans only.

### S3: remain-on-channel while streaming, on the ROM-override image (1 body)

- **Boards:** measured board only.
- **Image:** C3_ROM_OVERRIDE, C3_ROM_OVERRIDE_TABLES=c, C3_ROM_OVERRIDE_ONLY=ieee80211_output_pending_eb (the apiz7r precheck applies).
- **Reuses:** apiz7r (scenario z7 phase S on the override image) with the scans replaced by esp_wifi_remain_on_channel.
- **Setup:** our hostapd AP, wpa2-plain, channel 1. The board joins; a normal-priority task streams uplink frames.
- **Steps:**
  1. Five times: esp_wifi_remain_on_channel(WIFI_IF_STA, WIFI_ROC_REQ, channel 6, 200 ms, done callback), wait for the done callback, keep streaming 2 s. Expected: ieee80211_output_pending_eb from ieee80211_output_process after each remain-on-channel ends.
- **Expected bodies and callers:**
  - `ieee80211_output_pending_eb` (confidence medium): ieee80211_output_process +0x3c (g_ic+420 non-empty and the call at +0x22 reports the home channel). Census callers: `ieee80211_output_process`, `net80211_funcs_init`.
- **Notes:** Remain-on-channel only listens on channel 6; nothing is sent there.

## Bodies the recent rounds did not enter, and why

- `_cnx_start_connect_without_scan` (a, S5): apif-x and m4 rejoined after a disconnect, which clears the cache (hypothesis). A parent switch issued while still associated keeps it. Gate: mesh on, not root, self-organised (+0x42..+0x5c); no scan running (+0x5e); a cached candidate from cnx_choose_rc (+0x72) whose BSSID and channel equal the station config's bssid_set BSSID and channel (+0x82..+0xa4). The cache is filled only from mesh beacons (scan_parse_beacon +0xbdc) and cleared by a disconnect, by the station state machine and by wifi_set_config_process +0x80..+0xaa while not in RUN.
- `cnx_owe_resync_data` (a, S2): the z9 design (Q4) joined the open SSID without bssid_set, so neither compare matched and the call block was never reached, whatever happened to the join. Gate: both routes into cnx_choose_rc's call block (.L529, +0x120) compare the station config's BSSID: g_wifi_nvs+146 (bssid_set) and a memcmp of g_wifi_nvs+147 with the candidate's BSSID, at +0x106..+0x11e and at +0x1e2..+0x1fa (the second is also the route for an OWE candidate, authmode 9 or 13, at +0xf2..+0xf8). The call then needs the candidate's OWE transition data (node+812 or node+816), which the scan stores from a transition element.
- `cnx_sta_connect_led_timer_cb` (blocked, P4): never run; the g_ic+536 writer census decides between a disposition and a route.
- `esp_mesh_set_parent_candidate` (a, S5): never run (Q3 M5, three boards); apif-x had no second candidate parent. Gate: parent_select calls it only when the selection was triggered by WEAK_PARENT and the chosen candidate is a different parent (esp_mesh_is_switch_parent). No public API calls it directly.
- `esp_wifi_get_beacon_interval` (a, S4): m2 used the PS-mismatch caller; the PS root never accepted the non-PS child. Gate: cnx_update_bss_more calls the hook when mesh is on (g_ic+116), the STA is in RUN, and the parent's beacon interval differs from ours (g_wifi_nvs+1016) and is at least 1000 TU (300 with mesh PS). esp_mesh_monitor_parent_ie +0xb6..+0xe6 is the other caller (parent PS bit set, ours clear).
- `esp_wifi_vnd_roots_set` (a, S4): m3 and apif-x tried waive and fix/release, which go through the vote/switch events, not the roots events; m3's board never became root. Gate: the libmesh senders call it unconditionally; they run on a root that hears another root's roots or announce element on the same mesh ID. esp_mesh_fix_root only posts nwk event 38, whose handler sends nothing.
- `get_wifi_internal_state` (a, S4): apim4's sends after the parent loss were refused at enqueue, so nothing was queued when the STA left RUN; after a root reset the child stays in RUN until beacon loss. Gate: esp_wifi_mesh_tx tail-calls it only when ieee80211_output_do returns 0x3006, i.e. ieee80211_search_node +0x50..+0x5c finds the interface's vap not in RUN. libmesh sends only packets already queued, with no parent check between dequeue and send.
- `ieee80211_add_htcap_vendor` (blocked, P7): analysis debt (coordinator 2026-12-21: a heap-field gate needs a points-to lemma); pointsto/DEBT-pointsto.md still lists vap+324 with no lemma.
- `ieee80211_add_htinfo_vendor` (blocked, P7): as ieee80211_add_htcap_vendor
- `ieee80211_add_ie_vendor_esp_manufacturer` (blocked, P4): apiy's vendor-IE steps did not enter it, as the triage predicted.
- `ieee80211_add_supportedchannels` (b): apiz7 phase H ran hostapd with ieee80211h=1 and spectrum_mgmt_required=1, but hostapd sets the capability bit only for an IEEE 802.11a (5 GHz) mode (hostapd_own_capab_info). Gate: ieee80211_assoc_req_construct calls it only when s9 = ieee80211_getcapinfo(bss node) & 0x100 (+0x172, +0x2c6), and getcapinfo copies bit 8 (Spectrum Management) from the BSS node's capability (node+42, written only from received beacons and association responses).
- `ieee80211_amsdu_adjust_head` (blocked, P6): as ieee80211_amsdu_length_check
- `ieee80211_amsdu_encap_check` (blocked, P6): as ieee80211_amsdu_length_check
- `ieee80211_amsdu_length_check` (blocked, P6): apiz1: encap_amsdu only walks the TX cache queue behind the frame it encapsulates; the queue never held a second frame. The high-priority sender that Q1 phase A and Q2 proposed was left out by coordinator decision after the z7 safety stop.
- `ieee80211_decap1` (blocked, P6): as ieee80211_decap_amsdu
- `ieee80211_decap_amsdu` (blocked, P6): apiz8 ran without Q2's A-MSDU sender (coordinator decision after the z7 safety stop).
- `ieee80211_is_action_category_robust` (a-attribution, P5): apiz8 entered it: its coverage.json 'ambiguous' row for this key has caller recv_action, the static helper into which targets/esp32c3/baseline/main/rate_helpers/hostap_recv_mgmt.c splits retail hostap_recv_mgmt's action branch (the only symbol of that name in any pinned archive or our sources). STATIC_COPY_CALLERS in tools/reach_receipts.py lists (key, 'hostap_recv_mgmt') and requires the caller to be a ledger entry, so the row was credited to neither copy.
- `ieee80211_is_robust_mgmt_frm` (a, S1): apiz8 used a WPA2-PSK SoftAP: the only SoftAP frames ESP-IDF sends through wifi_send_mgmt_frame there are association responses, which skip the check. Q2's expected 'temporary rejection' route does not pass +0x1c8. Gate: wifi_send_mgmt_frame +0x1a4..+0x1b2: the destination node has PMF (node+763) and is authorised (node+12 bit 0). On the SoftAP interface an association response never gets there (+0xf4..+0xfe sends subtype 0x10/0x30 through ieee80211_send_mgmt); an authentication frame (0xb0) to a node not in hostap MAC list 2 does. ESP-IDF sends SoftAP authentication frames through this path only as SAE replies.
- `ieee80211_output_pending_eb` (a, S3): apiz7r produced the off-channel time with scans, which flush the list on return. Gate: g_ic+420 is the list of frames output while off the home channel (ieee80211_output_process +0x278..+0x288 appends; tail at g_ic+424). scan_op_end and scan_done flush it through scan_flush_all_tx_buf before the next frame, so a scan never leaves it non-empty. roc_op_end (the end of esp_wifi_remain_on_channel) returns to the home channel without touching the list, and offchan_txop_end (+0x11e..+0x160) unlinks and frees only the entries flagged 0x10000 (its own) and leaves the rest without a flush, so the next frame at the home channel finds the list non-empty.
- `ieee80211_psq_drop_one_pkt` (a, S1): as ieee80211_psq_find_max_bss (apiz8). Gate: the node find_max_bss returns holds more frames (node+264) than the SoftAP's group node (softap+236, the BSS node wifi_create_softap allocates; ieee80211_node_pwrsave flags it power-save while any station sleeps, so group-addressed frames queue on it).
- `ieee80211_psq_find_max_bss` (a, S1): apiz8 sent its 300-frame burst to one sleeping station only. ieee80211_output_do +0xe4..+0x126 refuses a frame (0x101) when the destination node is in power save, the total has reached the cap and that node's own queue is non-empty. So once the cap was reached every further frame to the same station was refused before ieee80211_pwrsave (15 accepted, 285 refused). A frame reaches the eviction arm only if its destination queue is empty while the total is at the cap. Gate: ieee80211_psq_is_buff_pkt calls it only when the SoftAP's buffered-frame total (softap+292) has reached the cap (softap+288; ieee80211_gpsq_init sets it to half the TX buffer count from g_wifi_menuconfig, 16 by default). softap is the object wifi_create_softap stores at g_ic+20.
- `ieee80211_psq_send_one_pkt` (a, S1): as ieee80211_psq_find_max_bss (apiz8). Gate: find_max_bss returns NULL (no station queue holds a frame) or a node with no more frames than the group node; the group node's queue then holds the frames at the cap.
- `ieee80211_psq_take_head` (a, S1): as ieee80211_psq_find_max_bss (apiz8). Gate: entered from either eviction arm
- `ieee80211_public_action_recv_mesh_awake` (a, S4): m1's receiver was a fixed root; hypothesis: its STA was not in RUN and the broadcast was delivered to the STA interface, so it died at sta_recv_mgmt +0xb60 (err=0 on the sender does not show a frame was sent). apif-v measured the sender. Gate: the sender's wifi_mesh_act_duty_signaling_process sends a broadcast Public action through ieee80211_public_action_send_mesh_awake only at its home channel (+0x12e) and returns 0 either way. On the receiver, the STA path drops action frames unless the STA vap is in RUN (sta_recv_mgmt +0xb56..+0xb60); the AP path has no state gate.
- `ieee80211_scan_inter_chan` (a, S2): apiz7 phase S ran ordinary connected scans: at scan_start_handler time byte 70 is exactly 1, so the timer is never armed. The only window is a channel operation of a previous scan that lands between a new scan_start and its scan_start_handler. Gate: scan_inter_channel_timeout_process arms the timer only if (a) *g_scan word 0 bit 9 is set (+0x70..+0x8a) or (b) g_scan byte 70 has bit 0 and bit 1 or 3 (+0x2e..+0x6e). Word 0 is scan_start's first argument; every caller passes a constant without bit 9 (cnx_sta_scan_cmd 0x10f, cnx_sta_connect_cmd 0x50f/0x8400 with 0x4000/0xc000, cnx_obss_scan 0x10f) except scan_connect_state, which has no relocation in any archive. Byte 70 is set to 1 by scan_start; bit 1 by scan_op_start and bit 3 by scan_next_channel, both later in a scan.
- `ieee80211_search_node` (blocked, P3): rom_override.py refuses it while it is in PENDING_EQUIV (evidence/c3-snowball-08/rom-equiv-debt/README.md: waits on the L-EB4/L-LLD4 lemma).
- `scan_inter_channel_timeout` (a, S2): as ieee80211_scan_inter_chan (apiz7 phase S).
- `wifi_mesh_parent_candidate_set_progress` (a, S5): as esp_mesh_set_parent_candidate
- `wifi_mesh_roots_ie_set_progress` (a, S4): as esp_wifi_vnd_roots_set

## Not queued for the board

- `cnx_auth_timeout`: reached-pending-merge, apim4 (claude/c3-reach b0ca6b13 README round apim4).
- `cnx_auth_timeout_process`: reached-pending-merge, apim4 (claude/c3-reach b0ca6b13 README round apim4).
- `esp_wifi_sta_get_negotiated_phymode_local`: a-reached-pending, apip2-20261222T003420 (claude/c3-reach b0ca6b13 evidence/c3-snowball-08/libnet80211/apip2-20261222T003420/coverage.json).
- `ieee80211_add_ie_vendor_esp_now`: a-reached-pending, apiy2-20261222T002536 (claude/c3-reach b0ca6b13 evidence/c3-snowball-08/libnet80211/apiy2-20261222T002536/coverage.json).
- `ieee80211_add_supportedchannels`: rig-gap (an AP advertising Spectrum Management on 2.4 GHz channels 1 or 6. hostapd sets it only in 5 GHz; for a C3 SoftAP an offset scan finds no store setting node+42 bit 8 in its own BSS node (offset scan only, no points-to lemma); the C3 is 2.4 GHz only.). Disposition added to `dispositions.json`.
- `ieee80211_auth`: reached-pending-merge, apim4 (claude/c3-reach b0ca6b13 README round apim4).
- `scan_owe_pref_chan`: ruling R1; the only route reads station records loaded from the Wi-Fi NVS namespace; see coordinator before any round targets it.
- `scan_set_max_offchan_duration`: a-reached-pending, apiy2-20261222T002536 (claude/c3-reach b0ca6b13 evidence/c3-snowball-08/libnet80211/apiy2-20261222T002536/coverage.json).

## Prerequisites and requests

- **P3** (rom-equivalence): ieee80211_search_node leaves PENDING_EQUIV once L-EB4/L-LLD4 closes (rom-equiv-debt/README.md); then any apiz7r-style STA round with it in C3_ROM_OVERRIDE_ONLY.
- **P4** (desk): globflow.py --target g_ic:136-155 --target g_ic:536-536 (anchor-aware writer census). Result decides cnx_sta_connect_led_timer_cb and ieee80211_add_ie_vendor_esp_manufacturer.
- **P5** (tool + ruling): Credit the hostap.o copy of ieee80211_is_action_category_robust from apiz8: either list the C helper recv_action (a static in the source of the hostap_recv_mgmt ledger body) as standing for hostap_recv_mgmt in STATIC_COPY_CALLERS, or record all distinct callers per body in coverage_report.py. No board run.
- **P6** (coordinator decision): A-MSDU TX and RX (5 bodies) need a sender whose TX cache queue holds a second frame when the output path runs. The only proposal so far (a configMAX_PRIORITIES-1 sender) was left out after the z7 safety stop. Queue them again only on a new coordinator decision.
- **P7** (points-to): a points-to lemma for vap+324 (bit 28) decides ieee80211_add_htcap_vendor and ieee80211_add_htinfo_vendor (disposition or route).
- **R1** (ruling): scan_owe_pref_chan: see coordinator (details sent privately).

## Regenerate

    python3 -B tools/caller_census.py --archive libnet80211.a --json local/census-full.json   # ESP-IDF sourced
    python3 -B evidence/c3-snowball-08/libnet80211/queue2/build_queue2.py --held-names <coordinator's list>
