<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Hook value audit, parse_wapi and the cnx_do_handoff WPS path (hook-audit2, 2026-12-20)

This follows `README.md` (hook-audit) and applies the coordinator's rulings of 2026-12-20:

1. **Values.** Every class-(a) hook must write a value that the retail writer could produce in
   that case's state (the 12-19 synthetic-output rule). Where that is not shown, the case is
   labelled beyond-domain and coverage is lowered.
2. **`ieee80211_parse_wapi`.** Its cases with a WAPI ops table are beyond domain if the table's
   writers are compiled out in the default sdkconfig (the K class).
3. **`cnx_do_handoff`.** Follow the WPS path in search of a synchronous vap+320 writer.

## 1. Values per (a) group

Each group was judged one of four ways:
- **consistent**: shown to match what the retail writer produces;
- **rebuilt**: the case or the hook was changed so the state is retail-producible;
- **labelled**: the case is marked beyond-domain;
- **held**: not worked, for embargo reasons.

| Body | Callee (hook) | Verdict | Basis |
|---|---|---|---|
| `ieee80211_ampdu_age_all` | `ieee80211_ampdu_age_bss` | consistent | Retail writes \*a1 = 0x927c0, then lowers it to the remaining reorder time. That time is from the TSF (MMIO, unconstrained) and BA state the body never reads, so any value in 1..600000 can occur. The cases use 50000..600000. |
| `ieee80211_ampdu_reorder` | `ampdu_dispatch_upto` | consistent | Retail +0x90 stores a2 unless (a2 - start - 1) & 0xfff > 2046. All four windows have a delta of 0..2039. |
| `ieee80211_encap_esfbuf` | `ieee80211_align_eb` | consistent | The hook repeats retail exactly (desc+4 -= a1; word 0 \| 0xc0000000, & ~0x20000000, length field). |
| `ieee80211_encap_esfbuf` | `ieee80211_crypto_encap` (ENCAP_HDR) | rebuilt + 1 labelled | The header length must be that of the key's cipher (WEP 4, CCMP 8, SMS4 18). The key's cipher type now follows the header. The 18-byte (SMS4) case is labelled because WAPI exists only under `CONFIG_ESP_WIFI_WAPI_PSK`. |
| `addba_response_txcb` | `addba_get_rap_from_private` | rebuilt + 1 labelled | Retail writes \*rap only when it returns a slot 0..7 (\*rap = ni->rx_ba[i], with rap+28 == eb). The success cases now hold that state, the "rap NULL" case returns -1, and the "-1 with a rap" case is labelled. |
| `cnx_node_join` | `wpa_cb_52` (`wpa_ap_get_peer_spp_msg`) | rebuilt | The outputs are `bool`s. The hook wrote spp_req = 2 and now writes 0. |
| `cnx_obss_scan_done_cb` | `ieee80211_getmgtframe` | rebuilt | Retail sets frm = eb->desc->buf + 24. The case's eb pointed frm at the eb itself, with no descriptor. |
| `ieee80211_public_action_send_mesh_awake`, `public_send_action_ftm_req` | `ieee80211_getmgtframe` | consistent | frm = descriptor buffer + 24 (both callers pass headroom 24). The body stores eb+22 itself. |
| `esp_wifi_set_country_code`, `wifi_set_country` | `ieee80211_regdomain_get_country_info` | rebuilt | The hook is now the retail function over ESP-IDF's 2.4 GHz table (`oracle/rv32/regdomain_model.py`). For US it gives channels 1..11 at **30** dBm, adds to the channel count and copies the code. The old hook gave 20 dBm and left the count alone. An unknown code returns -1 and writes nothing; the lookup-failure cases now use "ZZ". |
| `ieee80211_alloc_proberesp`, `ieee80211_beacon_alloc`, `ieee80211_beacon_construct` | `wpa_cb_1` (`wpa_ap_get_wpa_ie`) | rebuilt | Retail returns NULL without writing \*len, or the element with its real length. The cases now return a 22-byte WPA2 RSN element; they had a 16-byte stub (length 14) or arena fill. |
| `ieee80211_auth_construct` | `wpa_cb_2` (`wpa3_build_sae_msg`) | rebuilt | Group 19 gives a 98-byte commit and a 34-byte confirm; the cases had 12. The NULL/0 (WPS ongoing), NULL/unset and NULL/-1 cases match retail. |
| `wifi_get_tsf_time_process` | `esp_wifi_get_mode` | rebuilt | The error return 0x101 is not one of `esp_wifi_get_mode`'s; it is now 0x3001 (not initialised). Mode values 0..3 can all occur. |
| `esp_wifi_op_class_supported_internal` | `esp_wifi_get_band_mode` | 5 labelled | Band mode 2 or 3 is not a C3 state. The stored mode is 0 or 1 (review 29, `PROOF-band-mode.md`). |
| `scan_parse_beacon`, `scan_add_ssid` | `scan_parse_owe_opclass_chan` | 115 + 4 labelled | `tools/hook_value_check.py` replays the retail function on each call's element bytes and g_wifi_nvs+1045. The stub's result disagrees there. |
| `scan_profile_check` | `scan_parse_owe_opclass_chan` (wave22 asm stub) | 1 labelled | Same check. |
| `scan_profile_check` | `wpa_wep_cb` | consistent (review 59) | The slot is `wpa_config_parse_string` over the STA password (g_wifi_nvs+47), which returns any length: a quoted 7-character string gives 7, and 14 or 24 hex digits give 7 or 12. The password is app-set and raw from NVS (12-20 ruling), so lengths 7 and 12 occur. The labels of 2026-12-20 were wrong and are removed. |
| `ftm_initiator_start_session` | `chm_set_snd_chan` | 4 labelled (cases 5, 10, 11, 14) | Retail writes 2 if primary > min+3, else 1 if primary < max-3 and primary < 10, else 0 (channel 14 gives 0). (min, max) is (1, 14) under the auto policy and the stored country's (schan, schan+nchan-1) otherwise (`ieee80211_regdomain_min/max_chan`). `esp_wifi_set_country` accepts schan in the code's range, nchan > 0 and schan+nchan <= 15. A stored country (NVS key 38, read by `wifi_nvs_cfg_init`) survives `wifi_nvs_load` only if `wifi_nvs_validate_country` passes it: schan and nchan 1..14, policy 0 or 1; otherwise it resets it. `tools/hook_value_check.py` checks every such range. No range gives ch10 → 1, ch4 → 2, ch14 → 2 or ch36 → 1 (min >= 1 and the `primary < 10` test hold however max is set), so those four stay labelled. Review 59 showed the other 8 labels of 2026-12-20 (initiator 2, 4, 9, 15; local 19, 21, 25, 26) were producible with a manual country, for example schan 3, nchan 11. They are removed. The bodies do not read the case's country words (arena fill). The domain is the opt-in image: by the coordinator ruling of 2026-12-21 (FTM attach is compiled out by default), the initiator API needs `CONFIG_ESP_WIFI_FTM_ENABLE`, and these bodies are reached from `esp_wifi_ftm_initiate_session` without the attach. |
| `ftm_send_initial_resp` | `ftm_create_responder_session` | consistent | Retail's (status, return) pairs are (0, NULL), (2, NULL), (3, NULL) and (1, session). The cases use exactly those. |
| `ieee80211_send_action_vendor_spec`, `offchan_txop_start` | `ieee80211_construct_action_vendor_spec` | consistent | Retail stores the eb through a6 (+0x336) and returns 0 only on success. Errors leave \*a6 alone, which matches the cases. |
| `hostap_recv_mgmt` | `esp_wifi_get_event_mask` | consistent | The mask is any value an application sets with `esp_wifi_set_event_mask`. |
| `esp_wifi_get_tsf_time` | `ieee80211_ioctl`, `wifi_get_tsf_time_process` | consistent | The TSF is unconstrained (MMIO). |
| `esp_mesh_get_active_duty_cycle`, `esp_mesh_get_network_duty_cycle`, `esp_mesh_get_running_active_duty_cycle`, `esp_mesh_is_roots_found` | `ieee80211_ioctl` | consistent for the arms | The bodies only copy these outputs to the caller's pointers. Their branches test the argument pointers, so no counted arm depends on the hook's values. The values themselves were not checked. |
| `wifi_nvs_compare_cfg_diff` | NVS getters | consistent | The coordinator ruling of 2026-12-20, "Wi-Fi NVS namespace values", covers this: the values are in domain as the retail loader leaves them, raw where it does not validate. The getter hooks write values of the stored type. |
| `cnx_update_bss_more`, `wifi_set_country`, `esp_wifi_scan_sort_ap_records` | the body's own memcpy/memmove | consistent | Real copies. |
| `scan_get_scan_id`, `scan_set_scan_id` | `fixture_unlock` | consistent | The stored ID is any value `scan_set_scan_id` stores. Neither body branches on it. |
| `scan_add_ssid_do` | `wapi_parse_ie` | no arm effect | Reached only through the WAPI ops table, which is disabled-by-esp-idf (part 2). Not labelled, since no counted arm depends on it. |
| `scan_profile_check` | `ieee80211_parse_rsn` | **held** | Embargo-adjacent. Held (private); see coordinator. |

**Labels.** Labelled cases that come from generators carry a label in their family file. The stored and
searched cases (the scan_beacon pools) are labelled through `oracle/rv32/domain_overrides.json`.
`targets.cases()` applies it by case index and checks each entry against `targets.case_digest`,
the SHA-256 of the case's arguments, memory and extra attributes (review 59: memory alone let
same-memory siblings with other arguments share a key). A wrong index or digest fails closed. So
does a missing table, for every caller, and a `twin_zero` range outside the case memory.

## 2. `ieee80211_parse_wapi`: verified as K class

- **Writers of g_ic+628.** By relocation (`g_ic+0x274`) and by store displacement across
  libnet80211, the only writers are:
  - `ieee80211_register_wapi_cb` +0x16;
  - `ieee80211_unregister_wapi_cb` +0x28.

  `wifi_init_process` also memsets the whole of `g_ic`.
- **Callers.** Both writers are called from libwapi `wapi_sm_init` and `wapi_sm_deinit`, and those
  only from `esp_wifi_internal_wapi_init` and `esp_wifi_internal_wapi_deinit`.
  - Those two are declared only in `esp_private/wifi.h`.
  - ESP-IDF calls them only from `esp_supplicant_init` and `esp_supplicant_deinit`, inside
    `#if CONFIG_ESP_WIFI_WAPI_PSK` (default n).
- **So** g_ic+628 is NULL in domain. Every case that sets it is labelled: 5 family cases and
  the fuzz variants on bases 3..8.
- **Result:** 7/8 → 2/8, partial.
- **Not settled:** `tools/objscan.py` over g_ic also reports indexed stores whose offsets it cannot
  bound (in `ieee80211_set_appie`, `ampdu_free_rx_ba_index`, `hostap_recv_mgmt` and
  `wifi_connect_process`). Treating those as other g_ic arrays is not proven. That gap can only
  make the labels too strict, never too lenient.

## 3. `cnx_do_handoff`: the WPS path restores vap+320 = 0

With a WPS session pending (`esp_wifi_wps_enable`/`esp_wifi_wps_start`; `esp_wps.c` is always built),
a retail write of 0 to vap+320 happens inside the window, on the Wi-Fi task:

1. `wpa_sta_disconnected_cb` calls `wps_sm_notify_deauth` (status PENDING).
2. That calls `wps_handle_failure`, which calls `esp_wifi_disconnect`.
3. `esp_wifi_disconnect` goes through `ieee80211_ioctl`. On the Wi-Fi task,
   `current_task_is_wifi_task` holds, so it runs `ieee80211_ioctl_process` inline.
4. That reaches `wifi_disconnect_process`, then `_do_wifi_disconnect` +0x70:
   `sb zero,320(sta vap)`. The store is guarded by the STA mode bit, vap+152 == 0 and
   +320 != 0. `cnx_do_handoff` reads neither vap+152 nor the mode byte, so case 14 does not pin
   them (they hold arena fill). A WPS session in this state has them as the guard needs, which is
   consistent with the case under the 12-19 rule.

Preconditions of the chain, beyond the WPS PENDING status: g_ic+489 > 1 (otherwise
`esp_wifi_disconnect_internal` returns 0x3002 without an ioctl; the case holds fill), Wi-Fi init
completed, and the ioctl block allocation succeeds. All hold in a running station.

Residual (review 59): no later non-zero writer of vap+320 inside the window is excluded. After
`esp_wifi_disconnect`, `wps_handle_failure` runs `wps_send_event_and_disable`. Its reconnect
(`esp_wifi_connect`) is under `CONFIG_ESP_WIFI_WPS_RECONNECT_ON_FAIL` (default n). Otherwise it
posts an event (handlers run on the event task, not here) and calls `wifi_wps_disable_internal`,
which disconnects again, stops the scan and deinitialises WPS. In `cnx_do_handoff` itself, between
the callback (+0x120) and the re-read (+0x192), there are only memset, memcpy, `wifi_log`,
`wifi_event_post` and `pm_coex_set_reconnect_policy`. A full writer census of vap+320 across those
callees was not done.

The cb_state = 0 case is therefore (a) and back in domain, which restores 0x196's other arm. No
writer of 2 in that window is shown, so the cb_state = 2 case stays labelled. Result: 15/19 →
16/19.

## Ledger effect (lowering exceptions needed)

These changes are against origin/main as merged into this branch (d5ac3b97). That includes
review 53's `scan_profile_check` strong. The whole libnet80211 archive was regraded, normal and
strict (1,211 pass), and then `ledger_sync` was applied.

| Key | Before (main) | After |
|---|---|---|
| `scan_parse_beacon` | 177/179, partial | 164/179, partial |
| `scan_add_ssid.isra.0` | 22/26, partial | 20/26, partial |
| `scan_add_ssid_do.constprop.0` | 135/138, partial | 132/138, partial |
| `scan_profile_check` | 123/125, strong (0x618, 0x820 infeasible) | 120/125, **partial** |
| `ieee80211_parse_wapi` | 8/8, strong | 2/8, **partial** |
| `esp_wifi_op_class_supported_internal` | 34/37, partial | 33/37, partial |
| `ftm_initiator_start_session` | 5/5, strong | 5/5, strong |
| `ftm_start_initiator_local` | 32/32, strong | 32/32, strong |
| `addba_response_txcb` | 11/11, strong | 10/11, **partial** |
| `ieee80211_assoc_req_construct` | 54/57, partial | 52/57, partial |
| `cnx_connect_op` | 10/10, strong | 8/10, **partial** |
| `cnx_sta_leave` | 17/17, strong | 15/17, **partial** |
| `sta_rx_eapol` | 25/28, partial | 23/28, partial |
| `ieee80211_sta_new_state` | 110/112, partial | 106/112, partial |
| `cnx_do_handoff` | 17/19, partial | 16/19, partial |

Notes on the table:
- `cnx_do_handoff`: on main, 0x196 and 0x320 were both reached through the wpa_cb_16 hook. The
  WPS path keeps 0x196, but 0x320 needed the unproven value 2.
- `scan_profile_check`: the two reviewed infeasible sites stay in `tools/infeasible_sites.json`.
- `ledger_sync` also set `strict_logs: true` on 7 entries that the strict run graded for the first
  time.
- README C3 table: libnet80211 strong 1,131, partial 89, both ways 6,733 / 6,969 (after review 59).

**In-domain twins.** For the WAPI-table labels, the override entry's `twin_zero` field makes
`targets.cases()` emit the same case with g_ic+628 cleared, which is the default-sdkconfig state.
Twins run after every other case, so the indexed entries never move. Without twins,
`ieee80211_assoc_req_construct` fell to 28/57 and `cnx_sta_leave` to 10/17, because their
multi-feature cases also set the WAPI table.

## Notes for the coordinator

- **Other readers of g_ic+628 (done in the follow-up batch).** The same label now applies to every
  case in which the body itself reads g_ic+628 as non-NULL. Each case was found by a read hook on
  that word during the retail preflight, then checked against its SHA-256:

  | Body | Cases | Reading pc |
  |---|---|---|
  | `ieee80211_assoc_req_construct` | 11 | +0x13c |
  | `cnx_connect_op` | 2 | +0xd0 |
  | `cnx_sta_leave` | 2 | +0x144 |
  | `sta_rx_eapol` | 4 | +0x18e |
  | `ieee80211_sta_new_state` | 3 | +0xe7c |
  | `scan_add_ssid_do` | 14 | +0x1b8 |

  For `ieee80211_sta_new_state` the work is labelling only, with no case or proof work near its
  INIT path.
- **Hashing.** `oracle/rv32/domain_overrides.json` is now in verify.py's `oracle_files`, as the
  ruling of 2026-12-20 requires.
- **Other stubs not judged.** This audit covers the hook-audit (a) groups. Other stubs in these
  bodies (for example the country-code getter in `esp_wifi_op_class_supported_internal`) were not
  value-judged here.
