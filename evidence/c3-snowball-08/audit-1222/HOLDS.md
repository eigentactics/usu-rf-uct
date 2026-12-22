<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# A-1222 strength holds (2026-12-22)

Applied from the two A-1222 audits (`AUDIT-SAMPLE.md`, 30 sampled; `AUDIT-FULL.md`, the other 124) under the
coordinator's 2026-12-22 rulings ("audit A-1222" and "audit A-1222-full"). Every entry below was `strong` (mt_set_lmk: already
lowered to `partial` on main by the espnow-refresh lane); each now
carries `strength_hold`, is `partial` (ledger_sync never sets a held entry strong), has no `infeasible_sites` list,
and has a dated notes line naming this audit (the grading-receipt claim check). Coverage (whole/candidate) is
unchanged. A fix lane lifts a hold per body when it regrades strong under the fixed screens, cases and proofs.

- 46 of the 47 WRONG verdicts (6 sample + 41 full): counted arms with no in-domain witness and no proof.
  mt_get_lmk is not held: its only WRONG arm (0xa, a0 NULL) became a reviewed infeasible site
  (review 69, PROOF-mt_get_lmk-a0) on main after the audit, and the body regraded strong.
- 1 body whose strength rested on a withdrawn infeasible-site entry (below).
- Held entries: the audits excluded 3 held entries (counts only); none is in this table.

## No-caller bodies (root cause N): not held

The full audit's root cause N (bodies with no in-domain caller graded strong) is handled under the
coordinator's revised ruling (2026-12-22), not by holds, and the same ruling was extended to
disabled-by-esp-idf bodies. Every body whose terminal disposition is `no-c3-caller` or
`disabled-by-esp-idf` keeps its graded evidence_strength in the ledger. The README's C3 table
counts `strong` and `partial` only for bodies with an in-domain caller, and counts strong or
partial bodies outside the default domain in their own column, "Not in the default domain"
(`tools/c3_dispositions.py`, `tools/test_readme_figures.py`; 3,332 bodies when the column was
extended). All 19 of the audit's N bodies are in it: the 16 libsmartconfig no-c3-caller bodies
(snowball-06), libmesh mesh_flush_upstream_packets (snowball-08), and libwapi wapi_sm_get_param and
wapi_sm_wpi_calc_mic, which are now disabled-by-esp-idf
(`evidence/c3-snowball-08/libwapi/dispositions-supersede-wapi-psk.json`). The 17 non-libwapi
entries carry a dated note that points here; the note's "no-c3-caller column" is the column since
renamed. An interim commit had held all 19; those holds were not kept.

## Withdrawn infeasible-site entries (esp_wifi_init window)

`wifi_init.c` sets the log level before `esp_wifi_init_internal` registers the OS adapter, so a concurrent public
call sees log level 3 with a NULL adapter pointer. Pre-init public calls are in domain (12-18 ruling), so these two
class A entries are contradicted and were removed from `tools/infeasible_sites.json`:

| Key | Archive | Site | Was approved by |
|---|---|---|---|
| esp_mesh_set_attempts | libmesh | 0x26 | infeasible-review-06 |
| esp_mesh_flush_upstream_packets | libmesh | 0x3c | infeasible-review-06 |

Both sites keep their `oracle/rv32/verify.py` `assert_hangs` exemption, whose comment already reads "one-way, not
reached" (12-21 rejected-proof ruling); verify.py is unchanged. esp_mesh_flush_upstream_packets is also a WRONG
verdict above. esp_mesh_set_attempts (DOUBT in the full audit) loses its strong claim through the withdrawal
(`tools/strength_audit.py check` refuses strong on an unproven exemption site) and is held so that a regrade
cannot re-promote it.

## Held entries

| # | Key | Archive | Source | strength_hold |
|---:|---|---|---|---|
| 1 | mt_get_key_idx.constprop.0 | libespnow | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22); lifted 2026-12-22: construction v2 approved on review 70's re-review; strong at 3/5 |
| 2 | mt_set_peer_rate_config | libespnow | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 3 | mesh_get_subnet_nodes_num | libmesh | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 4 | mesh_nwk_process_scan_done | libmesh | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 5 | set_rx_sense | libphy | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 6 | esp_smartconfig_start_local | libsmartconfig | A-1222 sample: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 7 | esp_now_init | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 8 | esp_now_set_peer_rate_config | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 9 | mt_copy_peer | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 10 | mt_set_lmk | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 11 | mt_get_peer_info | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 12 | mt_send | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 13 | mt_send_cb | libespnow | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 14 | esp_mesh_flush_upstream_packets | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 15 | esp_mesh_nvs_operate | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 16 | esp_mesh_ps_duty_cycle_get_process | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 17 | mesh_get_subnet_nodes_list | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 18 | mesh_get_tx_pending | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 19 | mesh_nwk_process_no_parent | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 20 | mesh_nwk_process_nvs_settings | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 21 | mesh_parse_conflict_roots_ie | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 22 | mesh_print_txQ_waiting | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 23 | mesh_ps_control_get_min_duty | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 24 | mesh_send_process_flag | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 25 | print_txupQ_pending | libmesh | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 26 | scan_profile_check | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 27 | wifi_softap_set_config | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 28 | ieee80211_phy_init | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 29 | ieee80211_recv_action | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 30 | ieee80211_setup_ratetable | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 31 | esp_wifi_mesh_tx | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 32 | ieee80211_add_extcap | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 33 | ieee80211_ioctl_process | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 34 | wifi_mode_set | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 35 | cnx_auth_done | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 36 | cnx_sta_scan_cmd | libnet80211 | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 37 | hal_crypto_set_key_entry | libpp | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 38 | wapi_supplicant_key_neg_complete | libwapi | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 39 | sc_set_key | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 40 | sc_add_bss | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 41 | esp_smartconfig_stop_local | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 42 | KISS_Deal_with_ht20 | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 43 | KISS_Get_sequ_data | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 44 | sc_ieee80211_data_extract | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 45 | sc_recv_callback_broadcast | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 46 | sc_get_ssid_passwd | libsmartconfig | A-1222-full: WRONG | audit A-1222: counted arms without in-domain witness; pending fix (2026-12-22) |
| 47 | esp_mesh_set_attempts | libmesh | I: infeasible site 0x26 withdrawn | audit A-1222: infeasible site 0x26 withdrawn (esp_wifi_init window, 2026-12-22 ruling); assert_hangs keeps it as one-way, not reached; pending fix (2026-12-22) |

By archive: libespnow 9, libmesh 15, libnet80211 11, libphy 1, libpp 1, libsmartconfig 9, libwapi 1; total 47.
