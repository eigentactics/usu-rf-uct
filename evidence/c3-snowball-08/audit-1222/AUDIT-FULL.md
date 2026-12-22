<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full: all still-strong C3 promotions since 2026-12-17, outside the A-1222 sample

> Tracked copy (2026-12-22) of the A-1222 auditor's report. Edits from the scratch original: held material reduced to
> counts, retail instruction and data-byte quotes paraphrased, scratch paths shortened (the work files stay local and are not
> published). Holds applied from it: `HOLDS.md`.

Auditor: independent Claude subagent (audit A-1222-full), 2026-12-22. Read-only on the repository.
Graded tree: `git archive main` at `4014be75` (local main; origin/main is `cc9186ec`; the only
verifier-relevant change since the sample's `6466fab1` is ledger/infeasible_sites from review 66).
Method as in the sample audit (`AUDIT-SAMPLE.md`); scripts copied (not modified) from there.

## Population

- `transitions.py` over the 125 first-parent commits touching `ledger/esp32c3.json` in
  `f69733b0..main`: 157 entries promoted to strong since 2026-12-17 are still strong
  (the sample's 153 plus 4 promoted by review 66 at `4014be75`: ieee80211_phy_init,
  chm_set_home_channel, ieee80211_recv_action, ieee80211_crypto_decap).
- Held (claims-audit-held-names.json): **3 entries** (libnet80211), counts only, not audited.
- Sample (A-1222): 30. **Audited here: 124** (`targets.json`, `keys.txt`, `groups/`).

## Method

1. **Regrade** on a build host (nice 15, ulimit -v 16 GB, oom_score_adj 1000), `tools/regress.py --keys
   keys.txt --receipts --case-edges`, generated tables copied from the sample tree (hashes in
   `generated-tables.sha256`). 43 bodies first failed for lack of searched pools; their 47 manifest
   steps were regenerated with the manifest's iteration bounds (`pool-steps.txt`, `pool-step-*.log`).
   Final: **124/124 accepted; every branch_coverage equals the ledger; every one-way site is an
   approved infeasible site** (rom_agc_reg_init is branch-free).
2. **Counted arms**: `arms2.py` (from the sample's arms.py) lists, per body, every arm of every
   two-way site with its unlabelled witness cases and their provenance (base / searched-or-hand):
   2,766 counted arms, 49 bodies with arms reached only by non-base cases (`arms2-summary.txt`).
   `casedump.py` gives each case's arguments, labels and byte diff. Each arm's driver (argument,
   global, stub result, frame field) was judged against the rulings: real callers for arguments,
   anchor-aware writers for globals, callee return sets plus the 12-19 consistency rule for stubs,
   documented preconditions, received-frame fields any value. `tools/hook_audit.py` on all 124
   (9 bodies with hits; all examined).
3. **Infeasible sites**: one independent scan per site (relocation/anchor/store census, caller
   census, instruction re-derivation), not the authors' scripts: about 530 site checks.
4. The work was split over 10 forks by archive group (`fork-*.md` hold per-arm evidence). I
   re-checked by hand: `chm_get_current_band`/`chm_get_band_from_chan` return the constant 1; the 8
   ieee80211_phy_init call sites; `net80211_softap_funcs_init` stores slots 192/196
   (wifi_create_softap/destroy_softap) and is stubbed only with SoftAP off; no referrer to
   `sc_recv_callback_ht40_ctrl` in any C3 archive; `sc_add_bss`'s argument is the loop node tested
   non-NULL at sc_wifi_scan_done+0x104 and dereferenced at +0xa4; mesh_send_process_flag's two
   call sites; `ESP_WIFI_GCMP_SUPPORT` default n (SOC supports it).

## Results

**Totals (124): 41 OK, 42 DOUBT, 41 WRONG.** Held: 3 (not audited).

| Archive | OK | DOUBT | WRONG |
|---|---:|---:|---:|
| libespnow (36) | 1 | 27 | 8 |
| libmesh (17) | 2 | 3 | 12 |
| libnet80211 (22) | 8 | 3 | 11 |
| libphy (2) | 2 | 0 | 0 |
| libpp (8) | 6 | 1 | 1 |
| libsmartconfig (27) | 15 | 4 | 8 |
| libwapi (12) | 7 | 4 | 1 |

By promotion reason: infeasible-proof 114 (34 OK / 40 DOUBT / 40 WRONG); case-driven 10
(7 / 2 / 1). Infeasible sites: all hold for the facts they state, with three exceptions that do not
change strength (mesh1: esp_mesh_set_attempts 0x26 and esp_mesh_flush_upstream_packets 0x3c are
contradicted by the esp_wifi_init window, root cause I; sc_recv_callback_ht40_ctrl's 18 entries
misstate the caller, root cause N). Two WRONG verdicts (cnx_auth_done, cnx_sta_scan_cmd) depend on
the 12-21 compiled-out-gate ruling as applied to coex status.

| # | Key | Archive | Reason | bc (ledger = regrade) | Verdict | Problem |
|---:|---|---|---|---|---|---|
| 1 | esp_now_init | libespnow | inf (8) | 6/14 | **WRONG** | 0x116->0x118 only via esp_wifi_ipc_internal=7 (real: 0, 0x101, 0x3005); stub unscreened; also A |
| 2 | esp_now_set_peer_rate_config | libespnow | inf (14) | 17/31 | **WRONG** | 0x1e6->0x22c only via mt_get_peer=1 (real: 0, 0x3066, 0x3069); body missing from w48_stub_callers.json; also A |
| 3 | mt_copy_peer | libespnow | inf (2) | 3/5 | **WRONG** | 0x50->0xbc needs wpa_crypto_funcs.aes_128_decrypt NULL (domain pins the default table) |
| 4 | mt_get_lmk | libespnow | inf (2) | 3/5 | **WRONG** | 0xa->0xc (mac NULL) only searched case 15; sole invoker get_iav_key returns before calling with NULL |
| 5 | mt_get_peer_info | libespnow | inf (2) | 3/5 | **WRONG** | 0x8->0xa (mac NULL) only case 0; both callers pass p+17 / p+4 |
| 6 | mt_send | libespnow | inf (5) | 10/15 | **WRONG** | 0xe->0x22 (dest NULL) only case 0; esp_now_send never passes NULL |
| 7 | mt_send_cb | libespnow | inf (4) | 3/7 | **WRONG** | 0x24->0x26 (eb NULL) only case 12; ppProcTxDone tests eb non-NULL; 0x62->0x64 unshown |
| 8 | mt_set_lmk | libespnow | inf (2) | 6/8 | **WRONG** | 0x78->0xe0 needs aes_128_encrypt NULL; 0x12a->0xf2 needs ifidx outside {0,1}, only inside W-ESPNOW |
| 9 | esp_now_deinit | libespnow | inf (5) | 3/8 | DOUBT | A: class A pre-init gap |
| 10 | esp_now_del_peer | libespnow | inf (4) | 3/7 | DOUBT | A |
| 11 | esp_now_fetch_peer | libespnow | inf (4) | 3/7 | DOUBT | A |
| 12 | esp_now_get_peer | libespnow | inf (4) | 3/7 | DOUBT | A |
| 13 | esp_now_get_peer_num | libespnow | inf (4) | 3/7 | DOUBT | A |
| 14 | esp_now_get_user_oui | libespnow | inf (2) | 2/4 | DOUBT | A |
| 15 | esp_now_get_version | libespnow | inf (2) | 2/4 | DOUBT | A |
| 16 | esp_now_is_peer_exist | libespnow | inf (4) | 3/7 | DOUBT | A |
| 17 | esp_now_mod_peer | libespnow | inf (4) | 3/7 | DOUBT | A |
| 18 | esp_now_register_recv_cb | libespnow | inf (4) | 3/7 | DOUBT | A |
| 19 | esp_now_register_send_cb | libespnow | inf (4) | 3/7 | DOUBT | A |
| 20 | esp_now_send | libespnow | inf (6) | 7/13 | DOUBT | A |
| 21 | esp_now_set_pmk | libespnow | inf (4) | 3/7 | DOUBT | A |
| 22 | esp_now_set_user_oui | libespnow | inf (2) | 2/4 | DOUBT | A |
| 23 | esp_now_set_wake_window | libespnow | inf (4) | 3/7 | DOUBT | A |
| 24 | esp_now_unregister_recv_cb | libespnow | inf (4) | 3/7 | DOUBT | A |
| 25 | mt_add_peer | libespnow | inf (28) | 20/48 | DOUBT | 0x2be needs mt_get_key_idx=0xffff (sample finding 4 open question); A |
| 26 | mt_deinit | libespnow | inf (10) | 7/17 | DOUBT | A |
| 27 | mt_del_peer | libespnow | inf (2) | 9/11 | DOUBT | A |
| 28 | mt_fetch_peer | libespnow | inf (2) | 6/8 | DOUBT | A |
| 29 | mt_get_peer | libespnow | inf (2) | 4/6 | DOUBT | A |
| 30 | mt_get_peer_num | libespnow | inf (2) | 1/3 | DOUBT | A |
| 31 | mt_get_version | libespnow | inf (2) | 1/3 | DOUBT | A |
| 32 | mt_init | libespnow | inf (4) | 2/6 | DOUBT | 0x50->0x52 needs pp_register_tx_cb=1 (slot 7 already registered), unscreened, state unshown; A |
| 33 | mt_is_peer_exist | libespnow | inf (2) | 3/5 | DOUBT | A |
| 34 | mt_mod_peer | libespnow | inf (6) | 10/16 | DOUBT | 0x9e same all-masked question; A |
| 35 | mt_set_pmk | libespnow | inf (2) | 1/3 | DOUBT | A |
| 36 | esp_now_switch_channel_tx | libespnow | inf (2) | 8/10 | OK | wifi_init_completed tested before any osi load |
| 37 | esp_mesh_flush_upstream_packets | libmesh | inf (8) | 9/15 | **WRONG** | log>2 arms 0x98, 0xaa, 0xcc only with g_log_level 0xb9d179e0/0x80 |
| 38 | esp_mesh_nvs_operate | libmesh | inf (14) | 16/29 | **WRONG** | 0x9a->0x82 needs op>5 (callers pass 0..3); 7 arms on out-of-set NVS adapter results; 2 on bad g_log_level; ~6/29 in domain |
| 39 | esp_mesh_ps_duty_cycle_get_process | libmesh | inf (2) | 12/13 | **WRONG** | 0x36, 0x48 only bad g_log_level; 0x98 only g_mesh_is_root=0x38 (writers store bool) |
| 40 | mesh_get_subnet_nodes_list | libmesh | inf (4) | 12/14 | **WRONG** | wrapper-rejected NULL/0 arg arms 0x8, 0x14, 0x66, 0x72, 0x96 counted; table arms need g_mesh_ext_cfg+189 in {0xe0,0xfe,0xf3} (API: 1..10); ~1/14 in domain |
| 41 | mesh_get_tx_pending | libmesh | inf (12) | 18/24 | **WRONG** | 8 log>2 arms only bad g_log_level or NULL adapter; 6 class A sites overcounted; 8/24 in domain |
| 42 | mesh_nwk_process_no_parent | libmesh | inf (2) | 8/9 | **WRONG** | 0x2e, 0xa2, 0xb6 only NULL g_osi_funcs_p cases (after mesh start); 0xb0 channel 0x80 DOUBT |
| 43 | mesh_nwk_process_nvs_settings | libmesh | inf (6) | 20/22 | **WRONG** | 0x116->0x16 only g_log_level 0x64/0x62; 0x7e counter 0xe8 DOUBT; 4 sites overcounted |
| 44 | mesh_parse_conflict_roots_ie | libmesh | inf (10) | 20/26 | **WRONG** | wrapper-rejected NULL a0/a2 (0x1e, 0x28); inconsistent is_zero_addr (0x186); out-of-width mesh_is_new_root_invalid (0x154); g_mesh_topology 0x402601 (writer stores 0/1) at 0x26a, 0x35a |
| 45 | mesh_print_txQ_waiting | libmesh | inf (2) | 9/10 | **WRONG** | 0xba->0xbc only g_log_level 0x2bb5c; 6 queue-handle arms on synthetic handles (DOUBT) |
| 46 | mesh_ps_control_get_min_duty | libmesh | inf (2) | 18/19 | **WRONG** | 0x112->0x116 only g_log_level 0x46; duty field values not checked |
| 47 | mesh_send_process_flag | libmesh | inf (4) | 14/16 | **WRONG** | NULL ctx/ctx->data excluded by both callers (0x8, 0x6a); 4 flag-bit arms only flags 0/1/0x10, which no caller passes; ~4/16 in domain |
| 48 | print_txupQ_pending | libmesh | inf (8) | 12/16 | **WRONG** | 0x20->0x84 and 0x1c0->0x2da only NULL g_osi_funcs_p cases; 4 sites overcounted |
| 49 | esp_mesh_lookup_route | libmesh | inf (5) | 12/16 | DOUBT | 0x32 counted only via NULL-adapter case (entry holds); a0-NULL arms 0x14/0x20 rest on a0=0 cases, caller chain over 10 sites not proven |
| 50 | esp_mesh_set_attempts | libmesh | inf (2) | 11/12 | DOUBT | 0x26->0x5e in domain only through the esp_wifi_init window, contradicting its approved class A entry (needs ruling) |
| 51 | mesh_nwk_process_ie_change | libmesh | inf (2) | 36/37 | DOUBT | 65/72 arms rest only on searched message words; message senders not traced (not checked) |
| 52 | mesh_flush_upstream_packets | libmesh | inf (2) | 2/4 | OK | base cases only; no caller anywhere (no-c3-caller body, see N) |
| 53 | wifi_event_id2str | libmesh | inf (1) | 0/1 | OK | no counted arms; 0x6 holds |
| 54 | cnx_auth_done | libnet80211 | inf (1) | 33/34 | **WRONG (ruling-dependent)** | 0x266 needs _coex_status_get != 0 (12-21 compiled-out-gate ruling: out); same case sole witness of 5 more arms; 27/34 in domain |
| 55 | cnx_sta_scan_cmd | libnet80211 | inf (1) | 28/29 | **WRONG (ruling-dependent)** | coex gate: 0x280 one-way and 0x284..0x2bc unexecuted in domain; 7 arms only coex=1; 0x214 stub 1 (real {0,-1}); 11/29 in domain |
| 56 | esp_wifi_mesh_tx | libnet80211 | inf (1) | 4/5 | **WRONG** | 0x22, 0x30 use ieee80211_output_do results 0x3017 and 83, outside its return set; 2/5 in domain |
| 57 | ieee80211_add_extcap | libnet80211 | inf (1) | 9/10 | **WRONG** | 0x7e needs g_ic+572 bit 0 (only writer via esp_private HT2040 ioctl); 0x6e same case |
| 58 | ieee80211_ioctl_process | libnet80211 | inf (1) | 13/14 | **WRONG** | 0x5c (op>116) and 0xee (flags 3, NULL sem) rejected by ieee80211_ioctl before posting; 0x62 handler NULL unshown |
| 59 | ieee80211_phy_init | libnet80211 | inf (1) | 9/10 | **WRONG** | 0x9a->0xd2 band != 1 only band-2 cases; all 8 callers pass 1 (chm_get_current_band returns the constant 1) |
| 60 | ieee80211_recv_action | libnet80211 | inf (1) | 11/12 | **WRONG** | 0x94->0x96 NULL handler slot only case 4; tables never NULL |
| 61 | ieee80211_setup_ratetable | libnet80211 | inf (1) | 7/8 | **WRONG** | 0xa6 needs band 2; 0xe2 needs vap+416 != 0 (writer ieee80211_set_user_sup_rate never runs); 5/8 in domain |
| 62 | scan_profile_check | libnet80211 | inf (2) | 123/125 | **WRONG** | stubs contradict case state (scan_check_hidden, no-op scan_reset_cipher_and_akm, cnx_get_authtype_strength); NULL wpa_funcs +56/+60 the body's own proof excludes; <=114/125 in domain; also depends on 1 held value check (counts only) |
| 63 | wifi_mode_set | libnet80211 | inf (2) | 11/13 | **WRONG** | 0x34, 0xb8, 0xce need net80211_funcs slots 192/196 NULL; net80211_softap_funcs_init always fills them (SoftAP default y) |
| 64 | wifi_softap_set_config | libnet80211 | inf (1) | 119/120 | **WRONG** | 8 arms only out of domain: NULL config, band 2, NULL wpa_funcs+80, NULL pbkdf2_sha1, NULL net80211_funcs+200/+204, hexstr2bin=-1 on valid hex; 111/120 in domain |
| 65 | wifi_set_channel_process | libnet80211 | inf (2) | 22/23 | DOUBT | 0x170 counted two-way only via unlabelled case 5 (band stub 2); proof holds; 21/23 |
| 66 | wifi_set_protocol_process | libnet80211 | inf (2) | 14/15 | DOUBT | 0x22 same pattern via case 1; proof holds; 13/15 |
| 67 | wifi_station_set_config_local_2.constprop.0 | libnet80211 | inf (2) | 38/39 | DOUBT | bookkeeping: 0x1ca counted two-way via unlabelled cases 2/3 though approved infeasible; 37/39 honest |
| 68 | chm_set_home_channel | libnet80211 | inf (1) | 2/3 | OK |  |
| 69 | ieee80211_add_htcap | libnet80211 | inf (1) | 0/1 | OK |  |
| 70 | ieee80211_ampdu_request | libnet80211 | inf (1) | 5/6 | OK |  |
| 71 | ieee80211_crypto_decap | libnet80211 | inf (1) | 8/9 | OK |  |
| 72 | ieee80211_ht_deattach | libnet80211 | inf (1) | 2/3 | OK |  |
| 73 | ieee80211_ht_node_init | libnet80211 | inf (1) | 5/6 | OK |  |
| 74 | ieee80211_setup_basic_htrates | libnet80211 | inf (1) | 6/7 | OK |  |
| 75 | wifi_scan_start_process | libnet80211 | inf (1) | 15/16 | OK |  |
| 76 | bias_dreg_i2c_set | libphy | case (0) | 1/1 | OK |  |
| 77 | rom_agc_reg_init | libphy | case (0) | None | OK | branch-free |
| 78 | hal_crypto_set_key_entry | libpp | inf (4) | 5/9 | **WRONG** | 0x18a, 0x19a (both), 0xe6 only alg 9 (GCMP; CONFIG_ESP_WIFI_GCMP_SUPPORT default n; body's own 0x24 proof assumes default sdkconfig) |
| 79 | lmacSetTxFrame | libpp | inf (6) | 21/27 | DOUBT | 0x162->0x62 only AC 8; 0x17e->0x18a only AC 3/TID 5 or AC 15 (earlier audit L3 unfixed); arms driven by consistent stubs |
| 80 | hal_deinit | libpp | case (0) | 1/1 | OK |  |
| 81 | hal_init | libpp | case (0) | 2/2 | OK | hook hits on stack/MMIO only |
| 82 | pm_allow_tx | libpp | case (0) | 6/6 | OK |  |
| 83 | pm_coex_recalculate_wifi_time_slice | libpp | inf (4) | 6/10 | OK |  |
| 84 | pm_coex_separate_connectionless_window | libpp | inf (6) | 23/29 | OK |  |
| 85 | pp_create_task | libpp | case (0) | 8/8 | OK |  |
| 86 | KISS_Deal_with_ht20 | libsmartconfig | inf (23) | 61/84 | **WRONG** | 0x6c->0x70 and 0x13c->0x14a infeasible in domain, counted, no proof; 4 more arms only out-of-domain hand/searched cases |
| 87 | KISS_Get_sequ_data | libsmartconfig | inf (6) | 47/53 | **WRONG** | 0x21c->0xd0 and 0x3f8->0x442 infeasible in domain, no proof; 9 more arms only out-of-domain searched/hand cases |
| 88 | esp_smartconfig_stop_local | libsmartconfig | inf (6) | 10/16 | **WRONG** | 0x35c->0x4e needs SnifGlob+20 outside {0..3}; only fill-pattern cases; writers store {0,1,3}; body's own 0x286 proof says so |
| 89 | sc_add_bss | libsmartconfig | inf (2) | 4/6 | **WRONG** | 0x0->0x134 bss NULL; both callers pass a bnez-guarded node |
| 90 | sc_get_ssid_passwd | libsmartconfig | inf (43) | 67/110 | **WRONG** | pool varies slot arg a0 (caller loads a byte: 0/1) and enable_log unscreened; 8 arms (0x1ac, 0x52a, 0x58e, band loop 0x7ba, 0x85c x2, 0x866 x2) only on a0=0x402800/5/-2; 4 DOUBT arms |
| 91 | sc_ieee80211_data_extract | libsmartconfig | inf (2) | 26/28 | **WRONG** | 10 counted sites only out of domain: length <=100 or 23 (domain [123,1196]), NULL frame, AP-node cipher 12 (writers store {0..4,255}); 16/28 in domain |
| 92 | sc_recv_callback_broadcast | libsmartconfig | inf (9) | 46/55 | **WRONG** | 3 arms infeasible in domain with no proof (0x464, 0x2b8, 0x27c); 21 sites rest only on hand cases whose in-archive stub results contradict s1 |
| 93 | sc_set_key | libsmartconfig | inf (2) | 2/4 | **WRONG** | 0xa->0x12 key NULL; sole caller guarded by a NULL test at start_local+0x25a; no proof |
| 94 | ht40_scanning_sync_frame | libsmartconfig | inf (7) | 13/20 | DOUBT | no in-domain caller (N); 0x162 also needs channel >= 256 |
| 95 | sc_ht40_get_qos_auth_group_info | libsmartconfig | inf (4) | 14/18 | DOUBT | only caller sc_recv_callback_ht40_ctrl has no referrer (N) |
| 96 | sc_recv_callback_ht40_ctrl | libsmartconfig | inf (18) | 38/56 | DOUBT | no referrer anywhere (N); its 18 log-guard proofs say "reached from smartconfig callbacks", which is false |
| 97 | sc_wifi_scan_done | libsmartconfig | inf (12) | 25/37 | DOUBT | 0x50->0x54 (status != 0) only generic fill-pattern statuses 32/20/12/100/48; real status 1 takes same arm; twin fixes |
| 98 | KISS_Find_channel_end | libsmartconfig | inf (14) | 8/22 | OK |  |
| 99 | KISS_Find_channel_trans | libsmartconfig | inf (9) | 25/34 | OK |  |
| 100 | KISS_Init_Glob_Trans | libsmartconfig | inf (4) | 2/6 | OK |  |
| 101 | KISS_Init_guide_glob | libsmartconfig | inf (2) | 2/4 | OK |  |
| 102 | TOUCH_Find_sync_ht20_end.constprop.0 | libsmartconfig | inf (14) | 10/24 | OK | 48 hook hits = fixture aliasing feeding log args only |
| 103 | TOUCH_Find_sync_ht40 | libsmartconfig | inf (10) | 27/37 | OK | not every arm traced |
| 104 | TOUCH_Init_guide_glob | libsmartconfig | inf (1) | 3/4 | OK |  |
| 105 | TOUCH_v2_init_glob | libsmartconfig | inf (2) | 4/6 | OK |  |
| 106 | esp_smartconfig_get_rvd_data | libsmartconfig | inf (3) | 5/8 | OK |  |
| 107 | sc_dec_to_bin | libsmartconfig | inf (2) | 1/3 | OK |  |
| 108 | sc_init_sniffer_glob | libsmartconfig | inf (3) | 1/4 | OK |  |
| 109 | sc_is_sync_frame | libsmartconfig | inf (10) | 14/24 | OK |  |
| 110 | sc_smartconfig_restart_local | libsmartconfig | inf (2) | 1/3 | OK |  |
| 111 | sc_sniffer_cb | libsmartconfig | inf (2) | 3/5 | OK |  |
| 112 | sc_try_to_sync_pos | libsmartconfig | inf (4) | 30/34 | OK | callers' args checked roughly |
| 113 | wapi_supplicant_key_neg_complete | libwapi | case (0) | 4/4 | **WRONG** | 0x2e->0x94, 0x48->0xa8 only fill-pattern sm+372/+376; writer wapi_sm_set_param stores {0,1,1024,1025}/{0,1,1024} |
| 114 | wapi_parse_wapi_ie | libwapi | inf (1) | 2/3 | DOUBT | 0x22->0x24 stub 0 on fill IE / len 0 (12-19); valid-IE twin trivial |
| 115 | wapi_set_assoc_wapi_ie | libwapi | inf (1) | 1/2 | DOUBT | 0x28->0x2a stub 0 inconsistent with NULL/fill sm (12-19) |
| 116 | wapi_sm_get_param | libwapi | case (0) | 5/5 | DOUBT | no caller anywhere, undeclared: empty domain (see N) |
| 117 | wapi_sm_wpi_calc_mic | libwapi | case (0) | 4/4 | DOUBT | same (N) |
| 118 | wapi_derive_base_key | libwapi | inf (2) | 1/3 | OK |  |
| 119 | wapi_get_bssid | libwapi | inf (2) | 0/2 | OK |  |
| 120 | wapi_mk_mic.constprop.0.isra.0 | libwapi | inf (1) | 0/1 | OK |  |
| 121 | wapi_set_bssid | libwapi | inf (1) | 1/2 | OK |  |
| 122 | wapi_set_key | libwapi | case (0) | 1/1 | OK |  |
| 123 | wapi_sm_set_ap_wapi_ie | libwapi | inf (2) | 2/4 | OK |  |
| 124 | wapi_sm_set_assoc_wapi_ie_default | libwapi | inf (4) | 7/11 | OK |  |

## Grouped root causes

Each WRONG body has at least one counted arm with no in-domain witness and no proof. The causes:

- **S. Stub results not screened or inconsistent with the case (12-19).** esp_now_init
  (esp_wifi_ipc_internal), esp_now_set_peer_rate_config (mt_get_peer; body missing from
  `w48_stub_callers.json`), esp_wifi_mesh_tx (output_do), cnx_sta_scan_cmd, scan_profile_check
  (deterministic callees stubbed with constants; no-op stubs omitting retail writes, which
  hook_audit cannot see), wifi_softap_set_config (hexstr2bin, band), esp_mesh_nvs_operate (OS-adapter
  results never screened: `w5x_stub_callers.json` lists named callees only),
  mesh_parse_conflict_roots_ie, sc_recv_callback_broadcast (in-archive pure callees never
  screened by `_w49_stub_domain` or the 12-18 stub audit). DOUBT: mt_init, wapi_set_assoc_wapi_ie,
  wapi_parse_wapi_ie, lmacSetTxFrame.
- **G. Fill-pattern or out-of-writer-range globals and state fields.** esp_smartconfig_stop_local
  (SnifGlob+20), wapi_supplicant_key_neg_complete (wave47 sm words), KISS_Deal_with_ht20 /
  KISS_Get_sequ_data (decoder state), sc_ieee80211_data_extract (AP-node cipher 12),
  g_log_level outside 0..7 in 7 libmesh bodies, g_mesh_topology, g_mesh_is_root, g_mesh_ext_cfg+189,
  ieee80211_setup_ratetable (vap+416), ieee80211_add_extcap (esp_private-only writer). Same family
  as the sample's g_SC_Select.
- **A2. Arguments the real callers exclude (NULL, range, flags), no proof.** mt_get_lmk,
  mt_get_peer_info, mt_send, mt_send_cb, sc_set_key, sc_add_bss, sc_get_ssid_passwd (slot a0),
  sc_ieee80211_data_extract (length), mesh_send_process_flag, mesh_get_subnet_nodes_list,
  mesh_parse_conflict_roots_ie, esp_mesh_nvs_operate (op), ieee80211_ioctl_process,
  ieee80211_phy_init / setup_ratetable (band 2), wifi_softap_set_config (config NULL). Screens check
  register arguments only, and accept anything when a caller passes a non-constant; pointed-to
  argument fields are never checked.
- **T. Pinned or default-build function tables with NULL slots.** mt_copy_peer, mt_set_lmk
  (wpa_crypto_funcs, pinned by the 12-18 domain), wifi_mode_set and wifi_softap_set_config
  (net80211_funcs softap slots, wpa_funcs+80), scan_profile_check (wpa_funcs +56/+60, which the
  body's own approved proof says are always set), ieee80211_recv_action (action tables).
- **K. Non-default Kconfig or compiled-out gates.** hal_crypto_set_key_entry (GCMP),
  cnx_auth_done and cnx_sta_scan_cmd (coex status nonzero).
- **P. Arms infeasible in domain but counted, with no proof** (retail state invariants):
  KISS_Deal_with_ht20 (2), KISS_Get_sequ_data (2), sc_recv_callback_broadcast (3),
  esp_smartconfig_stop_local 0x35c (its own 0x286 proof already states the fact), mt_set_lmk 0x12a.
- **M. NULL g_osi_funcs_p after mesh start (known mesh_filter gap).** mesh_nwk_process_no_parent,
  print_txupQ_pending, mesh_get_tx_pending as sole witnesses; overcounts elsewhere.

DOUBT-only causes:
- **A. libespnow class A pre-init gap (sample DOUBT A):** 24 bodies are DOUBT on A alone (16 esp_now_*, 8 mt_*;
  every other arm has an in-domain witness); A also applies to 18 esp_now_* and 6 more mt_* bodies
  listed under other verdicts (not mt_get_lmk, mt_send_cb, mt_get_peer_info, switch_channel_tx). Resolved by whatever
  a1222-fix adopts (hardware trap citation or pre-init cases).
- **N. No-caller bodies graded strong:** sc_recv_callback_ht40_ctrl (promoted 07bad8a4 despite its
  no-c3-caller disposition), ht40_scanning_sync_frame, sc_ht40_get_qos_auth_group_info,
  wapi_sm_get_param, wapi_sm_wpi_calc_mic (also mesh_flush_upstream_packets, rated OK by its fork).
  sc2 counts 15 libsmartconfig no-c3-caller bodies currently strong. Needs a ruling on what strong
  means with an empty domain.
- **B. Bookkeeping overcounts:** unlabelled documented out-of-domain cases make infeasible sites count
  two-way (wifi_set_channel_process 21/23, wifi_set_protocol_process 13/15,
  wifi_station_set_config_local_2 37/39, and libmesh NULL-adapter sites).
- **I. esp_wifi_init window** (new, mesh1): wifi_init.c sets g_log_level=3 before
  esp_wifi_init_internal registers the adapter, so a concurrent public call sees log 3 with NULL
  g_osi_funcs_p. If pre-init calls are in domain (12-18), class A entries on public APIs without a
  started check are false (esp_mesh_set_attempts 0x26, esp_mesh_flush_upstream_packets 0x3c). Both
  arms are counted anyway; needs a ruling, may extend to other archives' public log guards.
- **H. Held value check:** scan_profile_check was promoted strong (c32f59af) while 1 value check it
  depends on is held (counts only); by the 12-21 hold ruling it should carry strength_hold.
- **Open question from sample finding 4** (mt_get_key_idx all-masked): mt_add_peer, mt_mod_peer.

Screen gaps beyond those a1222-fix is fixing: w48 (no caller-argument, global or wpa_crypto_funcs
checks; missing callers and STUB_RETURNS for mt_get_peer, esp_wifi_ipc_internal,
ieee80211_espnow_get_init_flag, pp_register_tx_cb; auto-twin picks codes the call's own args
exclude); w5x (adapter results; pointed-to argument fields; globals marked escape/non_constant/
initialized_data are effectively unscreened; is_zero_addr-style consistency); wave49 (fixture-stated
length domain, cipher byte, SnifGlob+16/+17/+20/+24, a0 slot, in-archive stubs); wave47 (sm words);
libnet80211 (no screen for fixture-chosen arguments or globals; return sets for output_do,
scan_bitmap_to_channel_list); wave22 (deterministic callees as constants).

## Likely fix per WRONG

| Key | Fix kind | Likely fix |
|---|---|---|
| esp_now_init | twin | twin with esp_wifi_ipc_internal = 0x101 or 0x3005; add STUB_RETURNS + w48_stub_callers entries |
| esp_now_set_peer_rate_config | label+twin | label the 10 mt_get_peer=1 cases; twins with 0x3069 set by hand (auto-twin picks impossible 0x3066); add body to w48_stub_callers.json |
| mt_copy_peer | label+proof | label case 14; proof from the wpa_crypto_funcs pin (single writer wpa_crypto_funcs_init) |
| mt_set_lmk | label+proof | label 21/23 and ifidx cases; proofs: crypto-table pin (0x78), W-ESPNOW window (0x12a) |
| mt_get_lmk | label+proof | label searched 15; proof through get_iav_key's NULL guard (address-taken: callback chain) |
| mt_get_peer_info | label+proof | non-NULL-argument proof (callers pass p+17, p+4) |
| mt_send | label+proof | non-NULL proof (esp_now_send 0xe0 / malloc-checked) |
| mt_send_cb | label+proof | proof via ppProcTxDone bnez (flash + ROM eco3 invoker); 0x62 stays debt |
| esp_mesh_flush_upstream_packets | twin | g_log_level=3 twins (screen gap) |
| esp_mesh_nvs_operate | label+twin+proof | proof for 0x9a from 4 constant call sites; real esp_err_t NVS results; log twins |
| esp_mesh_ps_duty_cycle_get_process | twin | log=3 twins; g_mesh_is_root=1 twin |
| mesh_get_subnet_nodes_list | label+proof+twin | non-NULL/nonzero-argument proofs from the wrapper; twins with max connections 1..10 |
| mesh_get_tx_pending | twin | log=3 twins; label NULL-adapter cases |
| mesh_nwk_process_no_parent | twin | in-domain twins (adapter set) for 0x2e/0xa2/0xb6 |
| mesh_nwk_process_nvs_settings | twin | log=3 twin for 0x116 |
| mesh_parse_conflict_roots_ie | label+proof+twin | non-NULL proofs (wrapper); consistent is_zero_addr; byte-width root_invalid; topology 0/1 twins |
| mesh_print_txQ_waiting | twin | log twin; pointer-like handle twins |
| mesh_ps_control_get_min_duty | twin | log twin |
| mesh_send_process_flag | proof+twin | non-NULL ctx proofs; twins with flags 0x2/0x8 (caller-producible) |
| print_txupQ_pending | twin | twins with adapter set (a0=0 is legal) |
| scan_profile_check | model+twin+proof+hold | model scan_check_hidden / scan_reset_cipher_and_akm / cnx_get_authtype_strength (or twins); proof from S3 for slot-NULL arms; strength_hold until the held value check (1, counts only) |
| wifi_softap_set_config | label+proof+twin | proofs (entry NULL, band, Kconfig SAE, crypto pin, softap slots); non-hex password twin |
| ieee80211_phy_init | label+proof | band-1 proof (chm_get_current_band returns 1; update_channel) |
| ieee80211_recv_action | label+proof | register-only-defined-functions proof |
| ieee80211_setup_ratetable | label+proof | band proof; vap+416 writer proof |
| esp_wifi_mesh_tx | label+twin | real output_do codes (0x300f/0x3016 etc.) |
| ieee80211_add_extcap | twin+proof | ic572=0 twin; esp_private-only writer proof |
| ieee80211_ioctl_process | label+proof | ieee80211_ioctl pre-post checks; handler-NULL census |
| wifi_mode_set | label+proof | softap slots always filled (K: SOFTAP_SUPPORT default y) |
| cnx_auth_done | twin+proof | coex=0 twins; coex-is-0 proof (review-46 basis) unless coex builds ruled in |
| cnx_sta_scan_cmd | twin+proof | coex=0 twins + proof; scan_bitmap_to_channel_list {0,-1} |
| hal_crypto_set_key_entry | label+proof/ruling | label alg-9 cases; GCMP Kconfig scope ruling or infeasible entries; CCMP/TKIP twin with hw index>3 |
| wapi_supplicant_key_neg_complete | twin | (pairwise,group) = (0,1024),(1025,1024),(1024,0) twins; wave47 fill-pattern screen |
| sc_set_key | label+proof | guarded non-NULL proof (start_local NULL test at 0x25a) |
| sc_add_bss | label+proof | non-NULL chain proof (non-NULL test at 0x104, deref at 0xa4) |
| esp_smartconfig_stop_local | label+proof | add 0x35c to infeasible_sites citing PROOF-snifglob-state; screen SnifGlob+20 in {0,1,3} |
| KISS_Deal_with_ht20 | label+proof+twin | proofs for 0x6c, 0x13c; consistent twin of case 20; twin for 0x2da |
| KISS_Get_sequ_data | label+proof+twin | proofs for 0x21c, 0x3f8; twins for 0x17c/0x188/0x1fc/0x426; fix [26] in hand 53/65 |
| sc_get_ssid_passwd | label+twin | screen a0 in {0,1}, enable_log in {0,1}; regenerate pool; twins |
| sc_ieee80211_data_extract | label+proof | length [123,1196], frame non-NULL, cipher byte in {0..4,255}: one proof for 10 sites |
| sc_recv_callback_broadcast | proof+twin | proofs 0x464/0x2b8/0x27c; consistent in-archive stub results (model sc_get_data_index etc.) |

Rough rate: 41 of 124 (33%) audited promotions do not support strong as recorded, against 6/30 in the
sample; with the sample, 47 of 154 audited (31%). Most are fixable with labels, twins and short
proofs from facts recorded in the fork files. Honest in-domain counts, where computed, are in the
table and fork files.

## Files (auditor's local work directory, not published)

- Population: `transitions.py`, `transitions.json`, `population.py`, `population.json`,
  `targets.json`, `keys.txt`, `groups/`
- Regrade: `run.sh`, `run-pools.sh`, `pool-steps.txt`, `pool-step-*.log`, `regress-report.json`,
  `regress.log`, `regress-sc1.json`, `regress-sc2.json` (if written by forks), `receipts/`,
  `case-edges/`, `generated-tables.sha256`; machine copy of the tree kept on the build host
- Arms: `casedump.py`, `casedump-all.json`, `arms2.py`, `arms2.json`, `arms2-summary.txt`,
  `hook-audit/`, `hook-summary.txt`
- Verdicts: `verdicts.tsv`, `fixes.tsv`, `table.md`; per-group evidence `fork-*.md` and work dirs
  (`n80a/`, `sc2/`, `mesh2/`, helper scripts). `*.dis`, `obj/` are local retail listings: do not commit.
