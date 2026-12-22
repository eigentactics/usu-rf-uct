#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build ../triage-20261221.json: one status for every libnet80211 ledger candidate (n80-triage).

Inputs: ledger/esp32c3.json, ../dispositions.json, tools/unintegrated-bodies.txt, and the
decisions below (desk work of 2026-12-21; the README section "Triage (2026-12-21)" gives the
reasons). Two unmerged refs are read as pending state, by SHA: the board lane's promotions
(claude/c3-reach) and the libpp desk-4b FTM dispositions (claude/pp-desk-4b).

    python3 -B evidence/c3-snowball-08/libnet80211/triage-20261221/build_triage.py

Statuses (exactly one per candidate):
  disposed                  terminal entry in dispositions.json on main
  disposed-pending-merge    terminal entry on claude/pp-desk-4b (FTM attach/link rulings, 2026-12-21)
  disposed-new              terminal entry added by this triage (dispositions.json)
  reached-pending-merge     promoted by a board round on claude/c3-reach, not yet merged
  held                      held (private); see coordinator. Name only.
  already-run-not-entered   a run round targeted it and it was not entered or not credited;
                            "why" says why, "route" gives the fix (queue round or prerequisite)
  board-route               never targeted by a run round; "route" names the queue round
  blocked                   needs a non-board prerequisite first (named)
  analysis-debt             no terminal disposition without a points-to lemma (heap-field gate)
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EVID = HERE.parent

PENDING = {
    "claude/c3-reach": "d4e250923989e67649fa1104fb4e7365eab8f17e",
    "claude/pp-desk-4b": "d0e86f9ae2fd25f46231ae3ed7d616dfcbcaf638",
}

# Commit that added each disposed key (git blame of dispositions.json) -> where it is argued.
DESK = {
    "f7172e57": "README 'no-c3-caller dispositions (proposal)' (census no-caller group, triple-checked)",
    "58c262fb": "README 'Lifecycle/config group: desk dispositions A, C and D'; re-checked by desk A2 ('K: 37 dispositions stand')",
    "9ce929cb": "README 'Dispatch-handler group, desk dispositions'",
    "48028f29": "README 'Desk B: the other members, dispositions'",
    "c2a6066b": "commit c2a6066b '11 transitive dispositions (only caller already disposed)'",
    "05177e86": "README 'Lifecycle/config group G, desk dispositions'; re-checked by desk A2",
    "fb66fa0d": "README 'Power-management hooks, desk dispositions'; re-checked by desk A2 (K)",
    "6ecd7e35": "README 'GCMP and SMS4 cipher bodies, desk dispositions'; re-checked by desk A2 (K)",
    "be17d904": "README 'Round apih' (3 Kconfig-gated bodies)",
    "14cdadbc": "commit 14cdadbc (inverted #ifndef CONFIG_SAE_PK gate); desk A2 (K)",
}

# Promoted on claude/c3-reach (README 'Round apiz3', 'Rounds apiz4a and apiz4b' on that branch).
REACHED_PENDING = {
    "apiz3": ["is_valid_sta_mac", "wifi_check_and_handle_rmac_timer_pending", "scan_done_restore_mac_wrapper"],
    "apiz4a": ["sta_auth_shared", "update_cs_thres", "ieee80211_alloc_challenge", "ieee80211_handshake",
               "cnx_handshake_timeout_process", "cnx_handshake_timeout", "ieee80211_get_key",
               "esp_wifi_enable_sae_pk_only_mode_internal", "ieee80211_parse_wapi", "ieee80211_addba",
               "addba_timeout", "addba_timeout_process"],
    "apiz4b": ["sta_assoc_comeback", "ieee80211_sta_retry_assoc", "sta_retry_assoc"],
}

# Held (private); see coordinator. Names only (desk A, desk B).
HELD = ["ampdu_dispatch_all", "ampdu_dispatch_as_many_as_possible", "ampdu_dispatch_movement",
        "ampdu_dispatch_upto", "ampdu_process_multicast_address_qos_frame", "ht_send_action_ba_delba",
        "ieee80211_ampdu_start_age_timer", "ieee80211_parse_wpa", "wpa_cipher", "sta_is_11r_enabled",
        "hostap_recv_ctl", "ieee80211_send_nulldata", "wifi_nvs_reset_current_ap_info",
        "wifi_sta_restore_default_mac"]

# Terminal dispositions added by this triage (written into dispositions.json "bodies").
NEW_DISPOSITIONS = {
    "wifi_softap_cur_max_ap_bss_num": "no-c3-caller",
    "scan_parse_ht2040_coex": "disabled-by-esp-idf",
    "ieee80211_parse_obss_scan_param": "disabled-by-esp-idf",
    "ieee80211_recv_sa_query_resp": "rig-gap",
}

# Bodies decided here that stay candidates: status, round (queue id or prerequisite), caller, notes.
R = "board-route"
A = "already-run-not-entered"
DECIDED = {
    # Q1: one board, our hostapd AP (scenario z5)
    "ieee80211_amsdu_length_check": (A, "Q1-A", "ieee80211_encap_amsdu",
        "apiz1 phase A: encap_amsdu only walks s_tx_cacheq behind the frame it is encapsulating; "
        "the uplink task ran below the pp task, so the queue never held a second frame when "
        "ieee80211_output_process ran (the README's 'no frame passed send_check' is not shown: "
        "under review 54's node premise send_check returns 1)."),
    "ieee80211_amsdu_encap_check": (A, "Q1-A", "ieee80211_encap_amsdu", "as length_check (apiz1)"),
    "ieee80211_amsdu_adjust_head": (A, "Q1-A", "ieee80211_encap_amsdu", "as length_check (apiz1)"),
    "ieee80211_scan_inter_chan": (R, "Q1-S", "timer dispatch (g_timer_info)",
        "the timer is armed only by scan_inter_channel_timeout_process (+0x84, from scan_start_handler) when "
        "g_scan word 0 bit 9 is set; that bit's writer was not identified at the desk, so Q1-S tests the "
        "likeliest public setting (a connected multi-channel scan with home_chan_dwell_time)."),
    "scan_inter_channel_timeout": (R, "Q1-S", "ieee80211_scan_inter_chan (registered by ieee80211_scan_attach)", ""),
    "ieee80211_add_supportedchannels": (A, "Q1-H", "ieee80211_assoc_req_construct",
        "apiz4a step 4: the STA adds the element only when the AP's capability has Spectrum Management "
        "(ieee80211_getcapinfo echoes the BSS node's bit 8); hostapd sets that bit only with ieee80211h=1, "
        "which step 4 did not set."),
    "ieee80211_auth": (R, "Q1-W", "timer dispatch (g_timer_info)", "STA authentication timeout"),
    "cnx_auth_timeout_process": (R, "Q1-W", "ieee80211_auth", ""),
    "cnx_auth_timeout": (R, "Q1-W", "cnx_auth_timeout_process / sta_auth_sae", ""),
    "band2str": (A, "Q1-B", "wifi_softap_set_config",
        "apiz4a step 11: band2str runs only when the requested SoftAP channel fails "
        "ieee80211_regdomain_check_ap_channel (+0x450) while the STA vap is in RUN (+0x46a); the "
        "station was not associated when the SoftAP config was set."),
    "wifi_csi_set_config": (R, "Q1-C", "esp_wifi_set_csi_config", "desk A2 CSI proposal; never run with csi_enable=1"),
    "wifi_set_csi": (R, "Q1-C", "esp_wifi_set_csi", "desk A2 CSI proposal"),
    # Q1r: the same scenario on the ROM-override image
    "wifi_is_started": (A, "Q1r", "ROM ieee80211_search_node via net80211_funcs slot 24",
        "apiz1r: ROM ieee80211_search_node (kept on mask ROM) calls slot 24 unconditionally and slot 60 on "
        "its success path for every TX node lookup, yet romov_reach.py recorded no entry. Check first that "
        "the override ELF's net80211_funcs_init stores the C addresses (nm); else use JTAG plain reach."),
    "ieee80211_is_tx_allowed": (A, "Q1r", "ROM ieee80211_search_node via net80211_funcs slot 60", "as wifi_is_started (apiz1r)"),
    "ieee80211_output_pending_eb": (A, "Q1r", "ieee80211_output_process",
        "apiz1r: called only when g_ic+420 is nonzero at home channel, i.e. frames were queued while the "
        "radio was off-channel; z1 never scanned while associated."),
    # Q2: measured SoftAP, two of our C3 stations
    "ieee80211_setup_lr_rates": (R, "Q2", "hostap_recv_mgmt", "peer STA association carrying the ESP LR element"),
    "ieee80211_decap_amsdu": (R, "Q2", "hostap_input", "received QoS data with the A-MSDU-present bit"),
    "ieee80211_decap1": (R, "Q2", "ieee80211_decap_amsdu", ""),
    "ieee80211_output": (R, "Q2", "hostap_deliver_data / ieee80211_decap_amsdu",
        "SoftAP forwarding of a station's group-addressed or other-station frame; needs an AP RX callback "
        "(esp_netif default AP)"),
    "ieee80211_is_action_category_robust": (R, "Q2", "hostap_recv_mgmt",
        "the ieee80211_hostap.o copy; credited by the 2026-12-21 static-copy ruling (STATIC_COPY_CALLERS)"),
    "ieee80211_psq_find_max_bss": (R, "Q2", "ieee80211_psq_is_buff_pkt", "SoftAP PS queue at its limit"),
    "ieee80211_psq_drop_one_pkt": (R, "Q2", "ieee80211_psq_is_buff_pkt", ""),
    "ieee80211_psq_send_one_pkt": (R, "Q2", "ieee80211_psq_is_buff_pkt", ""),
    "ieee80211_psq_take_head": (R, "Q2", "ieee80211_psq_drop_one_pkt / ieee80211_psq_send_one_pkt", ""),
    "ieee80211_is_robust_mgmt_frm": (R, "Q2", "wifi_send_mgmt_frame",
        "SoftAP management TX (esp_send_assoc_resp) to a PMF-associated, authorised node"),
    # Q3: mesh with libnet80211 coverage
    "ieee80211_public_action_recv_mesh_awake": (A, "Q3-M1", "ieee80211_mesh_quick_init (registered action handler)",
        "apif-v: the measured board was the child that sent the duty signal; the receive handler runs on the root."),
    "esp_wifi_get_beacon_interval": (R, "Q3-M2", "esp_mesh_map_change_beacon_interval (libmesh)",
        "desk A B3: parent and child mesh-PS flags differ"),
    "esp_wifi_vnd_roots_set": (A, "Q3-M3", "mesh_send_roots_fixed/_gone/_stop, mesh_nwk_add_conflict_roots (libmesh)",
        "apif-x: no root fixing or root conflict happened (desk A B3 left the libmesh state unresolved)."),
    "wifi_mesh_roots_ie_set_progress": (A, "Q3-M3", "esp_wifi_vnd_roots_set", "as esp_wifi_vnd_roots_set (apif-x)"),
    "get_wifi_internal_state": (R, "Q3-M4", "esp_wifi_mesh_tx",
        "esp_wifi_mesh_tx's 0x3006 arm (jump-table index 4): ieee80211_output_do found the vap not in RUN"),
    "_cnx_start_connect_without_scan": (A, "Q3-M4", "cnx_sta_connect_cmd",
        "apif-x: needs a non-root self-organised mesh node, no scan running, a cached candidate from "
        "cnx_choose_rc whose BSSID and channel equal the configured (bssid_set) parent; which condition failed "
        "is not shown."),
    "esp_mesh_set_parent_candidate": (A, "Q3-M5", "esp_mesh_set_parent_candidate_config (libmesh)",
        "apif-x: two nodes give no second candidate parent (desk A C)."),
    "wifi_mesh_parent_candidate_set_progress": (A, "Q3-M5", "esp_mesh_set_parent_candidate", "as above"),
    # Q4: OWE transition from two of our devices
    "scan_owe_pref_chan": (R, "Q4", "scan_prefer_chan", "OWE transition SSID match"),
    "cnx_owe_resync_data": (R, "Q4", "cnx_choose_rc", "candidate carrying OWE transition data (node +812/+816)"),
    # P1: build prerequisite (tools/unintegrated-bodies.txt)
    "ieee80211_regdomain_get_country_info": (A, "P1", "esp_wifi_set_country_code / wifi_set_country",
        "apiy step 2 called esp_wifi_set_country_code, which calls it unconditionally, but the C source "
        "(oracle/rv32/candidates/) is not in any board image."),
    "scan_set_max_offchan_duration": (A, "P1", "scan_set_default_params",
        "apiy step 3 ran scan_set_default_params (whole); the C source is not in the image."),
    "wifi_nvs_get_sta_listen_interval": (A, "P1", "pm_scale_listen_interval (libpp)",
        "apiy step 6 (max-modem PS, listen interval 3); the C source is not in the image."),
    "ieee80211_add_ie_vendor_esp_now": (A, "P1", "ieee80211_alloc_action_vendor_spec",
        "apiy step 7 entered ieee80211_alloc_action_vendor_spec, which calls it unconditionally; the C source "
        "is listed in tools/unintegrated-bodies.txt."),
    "esp_wifi_sta_get_negotiated_phymode_local": (A, "P1", "esp_wifi_sta_get_negotiated_phymode",
        "apip step 3 (desk A E): the source is in targets/esp32c3/candidates/parallel-rate/."),
    # P2: attribution
    "ieee80211_is_action_category_robust@ieee80211_sta.o": (A, "P2", "sta_recv_mgmt",
        "Entered in apiq, apiz1, apiz3, apiz3b, apiz4a and apiz4b with caller sta_recv_mgmt, but both ledger "
        "keys share one C source and image symbol, so coverage_report.py files the row as ambiguous and "
        "reach_receipts.py credits neither. sta_recv_mgmt (ieee80211_sta.o) calls only its own member's static "
        "copy (R_RISCV_CALL to the local symbol), so the caller identifies the copy."),
    # P4: g_ic writer census (globflow.py), started 2026-12-21, not finished at handover
    "ieee80211_add_ie_vendor_esp_manufacturer": ("blocked", "P4", "beacon/probe/assoc construct (g_ic+136..+152 slots)",
        "every call is guarded by a non-NULL user-IE slot at g_ic+136/+140/+144/+148/+152. Relocation scan: the "
        "only g_ic+0x88 reference is in wifi_set_user_ie (no-c3-caller), and ieee80211_user_ie_init only zeroes "
        "the slots. If the anchor-aware census (globflow g_ic:136-155) finds no other writer: "
        "disabled-by-esp-idf. apiy's vendor-IE steps did not enter it, as this predicts."),
    "cnx_sta_connect_led_timer_cb": ("blocked", "P4", "cnx_sta_connect_cmd (timer armed when g_ic+536 == 1)",
        "desk B analysis debt; globflow g_ic:536-536 decides it: no writer of 1 -> disabled-by-esp-idf (or "
        "no-c3-caller if the only writer is unreachable); a public-API writer -> a board route."),
    # Analysis debt (coordinator ruling 2026-12-21: a heap-field gate needs a points-to lemma)
    "ieee80211_add_htcap_vendor": ("analysis-debt", "points-to lemma for vap+324", "ieee80211_assoc_req_construct / ieee80211_assoc_resp_construct",
        "both calls need the vendor-form HT path, which only vap+324 bit 28 opens (assoc_req_construct +0x400; "
        "the IE parsers capture a vendor HT element only with the bit set, and node flag 0x80 comes only from "
        "that capture). No flash store sets the bit (ht_attach, ht_deattach, ifattach, "
        "max_bandwidth_negotiation_process); the vap is heap, so without a points-to lemma this stays debt. "
        "apiz4a step 6 did not enter it, as the census predicts."),
    "ieee80211_add_htinfo_vendor": ("analysis-debt", "points-to lemma for vap+324", "ieee80211_assoc_resp_construct",
        "same node-flags 0xc0 arm as ieee80211_add_htcap_vendor's SoftAP call (vap+324 bit 28); debt as above."),
    # P3: ROM equivalence
    "ieee80211_search_node": ("blocked", "P3", "ieee80211_output_process / ieee80211_output_do / A-MSDU helpers (override image)",
        "rom_override.py refuses it until rom-equiv-triage-04 accepts its ROM-equivalence pair (apiz1r); then "
        "any STA TX round on the override image reaches it."),
}

QUEUE = [
    {"id": "Q1", "name": "z5: one board, our hostapd AP, six phases", "boards": "the measured board",
     "reaches": ["ieee80211_amsdu_length_check", "ieee80211_amsdu_encap_check", "ieee80211_amsdu_adjust_head",
                 "ieee80211_scan_inter_chan", "scan_inter_channel_timeout", "ieee80211_add_supportedchannels",
                 "ieee80211_auth", "cnx_auth_timeout_process", "cnx_auth_timeout", "band2str",
                 "wifi_csi_set_config", "wifi_set_csi"],
     "coverage": "C3_COVERAGE_ARCHIVES=libnet80211.a;!ieee80211_sta_new_state",
     "phases": {
        "A": "security_ap wpa2-plain (HT, WMM, ch1). Re-init with amsdu_tx_enable=1, ampdu_tx_enable=0, "
             "cache_tx_buf_num=16, feature_caps|=1<<1. Join. An app task created at configMAX_PRIORITIES-1 "
             "(above the Wi-Fi and pp tasks) sends 50 bursts of 8 unicast 50-byte frames to the AP "
             "(esp_wifi_internal_tx, EtherType 0x88b5) with no yield inside a burst, then vTaskDelay(1). "
             "Expected: ieee80211_amsdu_length_check, ieee80211_amsdu_encap_check and "
             "ieee80211_amsdu_adjust_head from ieee80211_encap_amsdu.",
        "S": "Same AP, default config. While associated, a normal-priority task streams uplink frames and "
             "the board runs esp_wifi_scan_start with a passive scan, channel_bitmap {1, 6} and "
             "home_chan_dwell_time 30 ms, three times. Expected: ieee80211_scan_inter_chan and "
             "scan_inter_channel_timeout (timer), and on Q1r ieee80211_output_pending_eb.",
        "H": "hostapd restarted with country_code=US, ieee80211d=1, ieee80211h=1, spectrum_mgmt_required=1 "
             "(ch1, no DFS). Join. Expected: ieee80211_add_supportedchannels from ieee80211_assoc_req_construct.",
        "W": "security_ap wpa3-sae; the board joins with a wrong passphrase (one attempt). hostapd drops the "
             "board's confirm, so the board's authentication times out. Expected: ieee80211_auth (timer) -> "
             "cnx_auth_timeout_process -> cnx_auth_timeout.",
        "B": "APSTA: the STA joins wpa2-plain on ch1 and reaches RUN; then esp_wifi_set_country (cc 'US', "
             "schan 1, nchan 5, WIFI_COUNTRY_POLICY_MANUAL); then esp_wifi_set_config(WIFI_IF_AP) with "
             "channel 6. Expected: band2str from wifi_softap_set_config (the SoftAP stays on ch1).",
        "C": "Re-init with csi_enable=1; esp_wifi_set_csi_config, esp_wifi_set_csi(true), join, 5 s of AP "
             "traffic, esp_wifi_set_csi(false). The CSI callback counts calls only. Expected: "
             "wifi_csi_set_config and wifi_set_csi."},
     "notes": "Radio rules as apiz1 (10 dBm read back, ch1 and passive listening on ch6 only, per-round "
              "random SSID/passphrase deleted afterwards). Phase W's wrong passphrase is a throwaway too."},
    {"id": "Q1r", "name": "z5 phases A and S on the ROM-override image", "boards": "the measured board",
     "reaches": ["wifi_is_started", "ieee80211_is_tx_allowed", "ieee80211_output_pending_eb"],
     "coverage": "as apiz1r: C3_ROM_OVERRIDE, C3_ROM_OVERRIDE_TABLES=rom, C3_ROM_OVERRIDE_ONLY=the three bodies",
     "precheck": "Before flashing: confirm in the override ELF that net80211_funcs_init stores the C "
                 "wifi_is_started/ieee80211_is_tx_allowed addresses (apiz1r recorded no entry although ROM "
                 "ieee80211_search_node calls slots 24 and 60 on every TX lookup). If it does and they are "
                 "still not entered, use jtag_reach.py (plain reach, as apjt) instead of coverage."},
    {"id": "Q2", "name": "measured SoftAP with two of our C3 stations", "boards": "the measured board (SoftAP), "
     "peer 1 (STA), peer 2 (STA, steps 2-3 only)",
     "reaches": ["ieee80211_setup_lr_rates", "ieee80211_decap_amsdu", "ieee80211_decap1", "ieee80211_output",
                 "ieee80211_is_action_category_robust", "ieee80211_psq_find_max_bss",
                 "ieee80211_psq_drop_one_pkt", "ieee80211_psq_send_one_pkt", "ieee80211_psq_take_head",
                 "ieee80211_is_robust_mgmt_frm"],
     "coverage": "C3_COVERAGE_ARCHIVES=libnet80211.a;!ieee80211_sta_new_state on the measured board",
     "setup": "Measured: SoftAP ch1, WPA2-PSK, pmf_cfg.required=true, protocol 11B|11G|11N|LR, "
              "esp_netif_create_default_wifi_ap() so an AP RX callback is registered, max_connection 4. "
              "Peers (wifi-peer, retail, new C3_PEER modes): STA with pmf required, protocol 11B|11G|11N|LR; "
              "peer 1 re-inits with amsdu_tx_enable=1, ampdu_tx_enable=0, cache_tx_buf_num=16, "
              "feature_caps|=1<<1 and sends from a task at configMAX_PRIORITIES-1.",
     "steps": [
        "1. Peer 1 joins (expected: ieee80211_setup_lr_rates from hostap_recv_mgmt).",
        "2. Peer 1 sends 30 bursts of 8 unicast frames to peer 2's MAC and 30 bursts to the broadcast "
        "address (expected: ieee80211_decap_amsdu from hostap_input, ieee80211_decap1, ieee80211_output from "
        "hostap_deliver_data and from ieee80211_decap_amsdu). Peer 2 counts what it receives.",
        "3. Peer 1 sends 10 ESP-NOW unicast frames to the SoftAP MAC (expected: "
        "ieee80211_is_action_category_robust, the hostap.o copy, from hostap_recv_mgmt).",
        "4. Peer 1 sets WIFI_PS_MAX_MODEM with listen_interval 10; the measured SoftAP sends 300 unicast "
        "frames to it as fast as the queue accepts (expected: ieee80211_psq_find_max_bss, "
        "ieee80211_psq_drop_one_pkt and/or ieee80211_psq_send_one_pkt, ieee80211_psq_take_head from "
        "ieee80211_psq_is_buff_pkt).",
        "5. Peer 1 resets without deauthentication (esp_rom_software_reset_system, as apiz4b) and rejoins "
        "(expected: ieee80211_is_robust_mgmt_frm from wifi_send_mgmt_frame, via esp_send_assoc_resp's "
        "temporary rejection to the still-associated PMF node)."],
     "notes": "Both peers' images read back, restored and verified as for apiq2. If step 2 forms no A-MSDU "
              "(the peer's send_check is the gate), report it; the two A-MSDU RX bodies then need a fresh desk look."},
    {"id": "Q3", "name": "mesh rounds with libnet80211 coverage (apif follow-ups)", "boards": "the measured board, "
     "peer 1, peer 2 (M5 only)",
     "reaches": ["ieee80211_public_action_recv_mesh_awake", "esp_wifi_get_beacon_interval", "esp_wifi_vnd_roots_set",
                 "wifi_mesh_roots_ie_set_progress", "get_wifi_internal_state", "_cnx_start_connect_without_scan",
                 "esp_mesh_set_parent_candidate", "wifi_mesh_parent_candidate_set_progress"],
     "coverage": "as apif-b",
     "steps": [
        "M1 (apif-v with roles swapped): the measured board is the fixed root with mesh PS; the peer child "
        "requests duty 25 and calls esp_mesh_ps_duty_signaling(3) three times. Expected: "
        "ieee80211_public_action_recv_mesh_awake on the measured root.",
        "M2: the peer is a fixed root with mesh PS enabled; the measured child joins without mesh PS. "
        "Expected: esp_wifi_get_beacon_interval from esp_mesh_map_change_beacon_interval.",
        "M3 (apif-x follow-up): self-organised pair with our hostapd router; once the measured board is "
        "elected root it calls esp_mesh_fix_root(true), waits 20 s, then esp_mesh_fix_root(false). Expected: "
        "esp_wifi_vnd_roots_set and wifi_mesh_roots_ie_set_progress (libmesh state not resolved at the desk).",
        "M4 (apif-b follow-up): the measured child sends non-blocking esp_mesh_send every 50 ms while the "
        "peer root resets; the router config carries the router BSSID. Expected: get_wifi_internal_state from "
        "esp_wifi_mesh_tx (0x3006 arm) and, on the rejoin, _cnx_start_connect_without_scan.",
        "M5 (three boards, lowest priority, desk A C): peer 1 fixed root, peer 2 its child, measured board "
        "self-organised and re-selecting. Expected: esp_mesh_set_parent_candidate and "
        "wifi_mesh_parent_candidate_set_progress."]},
    {"id": "Q4", "name": "OWE transition from two of our devices", "boards": "the measured board (STA), peer 1 (open SoftAP)",
     "reaches": ["scan_owe_pref_chan", "cnx_owe_resync_data"],
     "setup": "hostapd OWE BSS on ch1 (security_ap owe profile, owe_transition_ssid = the open SSID). The "
              "peer C3 runs an open SoftAP on ch1 and adds, through esp_wifi_set_vendor_ie on its beacon and "
              "probe response, a standard OWE Transition Mode element naming the hostapd BSSID and SSID. The "
              "measured STA connects to the open SSID.",
     "ruling": "Approved (coordinator 2026-12-21): a peer C3 advertising a standard-format element through the "
               "public esp_wifi_set_vendor_ie is peer configuration, not frame injection."},
]

PREREQS = [
    {"id": "P1", "kind": "build", "what": "Integrate the five sources listed in tools/unintegrated-bodies.txt "
     "(ieee80211_regdomain_get_country_info, scan_set_max_offchan_duration, wifi_nvs_get_sta_listen_interval, "
     "ieee80211_add_ie_vendor_esp_now, esp_wifi_sta_get_negotiated_phymode_local) into the board image, then rerun "
     "scenario y (apiy) steps 2, 3, 6, 7 and apip step 3; no new scenario is needed."},
    {"id": "P2", "kind": "ruling (done)", "what": "Coordinator 2026-12-21: credit the static copy the caller's "
     "relocation names. Applied in tools/reach_receipts.py (STATIC_COPY_CALLERS); "
     "ieee80211_is_action_category_robust@ieee80211_sta.o promoted to whole from the committed rounds (apiq, "
     "apiz1); Q2 step 3 credits the hostap.o copy."},
    {"id": "P4", "kind": "desk", "what": "Finish the anchor-aware g_ic writer census (globals/globflow.py "
     "--target g_ic:136-155 --target g_ic:536-536, the README 'Commands' of globals/) and apply the outcome stated "
     "in the two P4 rows."},
    {"id": "P3", "kind": "rom-equivalence", "what": "rom-equiv-triage-04 accepts ieee80211_search_node's pair; "
     "then add it to C3_ROM_OVERRIDE_ONLY in Q1r."},
]

ALREADY_RUN = ["apih", "apii", "apii2", "apij", "apjt", "apjt2", "apik", "apil", "apim", "apin", "apio", "apip",
               "apiq", "apiq2", "apif-e", "apif-b", "apif-u", "apif-w", "apif-v", "apif-x", "apiy", "apiz1",
               "apiz1r", "apiz3", "apiz3b", "apiz4a", "apiz4b"]


def blame_commits():
    out = subprocess.run(["git", "blame", "--line-porcelain", str(EVID / "dispositions.json")],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    found, sha = {}, None
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and len(parts[0]) == 40 and all(c in "0123456789abcdef" for c in parts[0]):
            sha = parts[0][:8]
        elif line.startswith("\t") and line.rstrip().endswith(": {"):
            key = line.strip()[:-3].strip('"')
            found.setdefault(key, sha)
    return found


def main():
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    disp = json.loads((EVID / "dispositions.json").read_text())
    desk4b = json.loads(subprocess.run(["git", "show", PENDING["claude/pp-desk-4b"] +
                                        ":evidence/c3-snowball-08/libnet80211/dispositions.json"],
                                       capture_output=True, text=True, check=True, cwd=ROOT).stdout)["bodies"]
    cand = sorted(k for k, v in ledger.items() if "archive" not in v and v.get("coverage") != "whole")
    blame = blame_commits()
    reached = {k: r for r, ks in REACHED_PENDING.items() for k in ks}
    rows = {}
    for key in cand:
        row = {"member": ledger[key]["member"]}
        if key in NEW_DISPOSITIONS:
            row.update(status="disposed-new", disposition=NEW_DISPOSITIONS[key],
                       cite="dispositions.json bodies (n80-triage 2026-12-21); README 'Triage (2026-12-21)'")
        elif key in disp["bodies"]:
            sha = blame.get(key, "?")
            row.update(status="disposed", disposition=disp["bodies"][key]["disposition"],
                       cite=f"dispositions.json bodies, added in {sha}: {DESK.get(sha, 'commit ' + sha)}")
        elif key in desk4b:
            row.update(status="disposed-pending-merge", disposition=desk4b[key]["disposition"],
                       cite=f"claude/pp-desk-4b {PENDING['claude/pp-desk-4b'][:8]} dispositions.json "
                            "(desk 4b FTM re-audit; 2026-12-21 attach-stub and initiator-link rulings)")
        elif key in reached:
            row.update(status="reached-pending-merge", round=reached[key],
                       cite=f"claude/c3-reach {PENDING['claude/c3-reach'][:8]} README round {reached[key]}")
            if key in ("ieee80211_addba", "addba_timeout", "addba_timeout_process"):
                row["note"] = "reach only, by ordinary traffic from our own AP; held for cases and proofs"
        elif key in HELD:
            row.update(status="held", cite="held (private); see coordinator")
        elif key in DECIDED:
            status, rnd, caller, why = DECIDED[key]
            row.update(status=status, route=rnd, expected_caller=caller)
            if why:
                row["why" if status != "board-route" else "note"] = why
        else:
            row.update(status="untriaged")
        rows[key] = row
    counts = {}
    for row in rows.values():
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    for q in QUEUE:
        for k in q["reaches"]:
            assert rows[k]["status"] in ("board-route", "already-run-not-entered"), (k, rows[k])
    report = {
        "schema": "c3-snowball-triage/1",
        "archive": "libnet80211.a (ce1d11b7...)",
        "date": "2026-12-21",
        "base": "origin/main at the commit that adds this file",
        "pending_refs": PENDING,
        "candidates": len(rows),
        "counts": dict(sorted(counts.items())),
        "rounds_already_run": ALREADY_RUN,
        "board_queue": QUEUE,
        "prerequisites": PREREQS,
        "bodies": rows,
    }
    (EVID / "triage-20261221.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["counts"]), "of", len(rows))


if __name__ == "__main__":
    main()
