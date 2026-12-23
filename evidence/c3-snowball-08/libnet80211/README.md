<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 08: libnet80211 reach census (desk)

`census.json` summarises `tools/caller_census.py --archive libnet80211.a` for the libnet80211 ledger
bodies that have no reach receipt yet, grouped by how each could be reached:
- a public API, either through a caller or because the body is the API itself;
- an ESP-IDF internal (`esp_private`) caller;
- a table or dispatch entry only (timer and ioctl handlers);
- no caller or reference;
- a ROM linker-script binding.

It began as a desk census only; the board rounds below (apih onward, from 2026-12-20) were planned from it.

`caller_census.py` now treats a ledger entry without an `archive` field as `libnet80211.a`, the
convention `tools/rom-override/rom_override.py` already uses.

Regenerate (then group as described in `census.json`'s note):

    . $IDF_PATH/export.sh
    python3 -B tools/caller_census.py --archive libnet80211.a --json census-full.json

## no-c3-caller dispositions (proposal)

`dispositions.json` proposes `no-c3-caller` for the 93 bodies in the census's "no caller or
reference" group, in the format of `evidence/c3-snowball-05/dispositions.json`. Each was checked
three ways:
1. `caller_census.py` finds no relocation in any pinned C3 archive.
2. A separate `objdump -r` pass over every section of the seven Wi-Fi archives finds no relocation
   naming the body or its section symbol, so neither function-pointer tables in `.data`/`.rodata` nor
   section-relative calls refer to it.
3. No ESP-IDF source, header, ld or lf file mentions it, and the C3 ROM linker scripts don't bind it.

The coordinator approved them on 2026-12-20 (census order, no-caller dispositions first). Dispositions
live in `dispositions.json`, never in the ledger.

## Round apih (2026-12-20): the public-API sweep, scenario h

**Targets.** The census's 39 "public API (the body itself)" bodies.
- Three are declared in ESP-IDF's public headers only under non-default Kconfig, so this
  default-sdkconfig image leaves them out. `dispositions.json` gives them `disabled-by-esp-idf`
  (coordinator, 2026-12-20), citing the Kconfig symbol and the header guard:
  - `esp_wifi_coex_pwr_configure`: `CONFIG_ESP_COEX_POWER_MANAGEMENT`;
  - `esp_wifi_beacon_offset_sample_beacon`: `CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`;
  - `esp_phy_apply_phy_init_data`: `CONFIG_ESP_PHY_MULTIPLE_INIT_DATA_BIN`.
- The other 36 are called in one fixed sequence: `tools/leaf-campaign/probe.c`,
  `C3_MESH_SCENARIOS` with `C3_MESH_SCENARIO=h`.

**Conditions** (`apih-20261220T035231/round.json`):
- one board, with no peer, no AP and no association;
- one passive scan on channel 1, with results counted only;
- TX capped at 10 dBm and read back;
- a random, locally administered STA MAC;
- mesh initialised and configured but never started.

**Image.**
- **Coverage instruments the whole of libnet80211, except `ieee80211_sta_new_state`.**
  Instrumenting a source links the reconstructed C for it. With that body also instrumented, every
  caller of `wl_clear_ap_no_lr` is reconstructed C, and the build's linkage audit then finds no
  retail ancestor. The same failure happens with scenario g, so it is not specific to this scenario.
  Leaving the one non-target caller uninstrumented keeps a retail path.
- **Flashed with the project partition table.** The board's factory partition table allows a 1 MiB
  app, and this image is about 1.05 MB before coverage, so no coverage shard fits. The round
  therefore flashes the build's `flash_args`: bootloader, partition table (factory app 0x280000)
  and app.
- **The board's full 4 MB factory image** was read back and matched before the first flash. It was
  written back and read back to the same hash afterwards.

**Result.** Retail and source both passed. All 37 logged return codes are identical between the
two images. 35 of the 36 targets show a board caller in `coverage.json`.

**Not shown: `esp_wifi_scan_get_ap_records`.** It returned `ESP_OK` in both images, but its
reconstructed source is in `main/`, which this coverage build does not instrument (no profile
hook in the linked body). It stays a candidate until a JTAG plain-reach run.

**Not promoted yet.** `tools/reach_receipts.py promote` refuses libnet80211 (`PROMOTE_FENCED`: the
Rust lane's fence). Promotion waits for the coordinator. (The coordinator lifted the fence on
2026-12-20; the promotions follow.)


## Promotions (2026-12-20): 57 candidate -> whole

`tools/reach_receipts.py promote --fixture c3-snowball-08 --archive libnet80211.a` promoted 57 bodies.
The coordinator lifted the libnet80211 promotion fence that day (`PROMOTE_FENCED` is now empty).
- **55 come from round apih:** the 35 entered targets plus 20 of their callees.
- **2 come from earlier snowball-08 rounds:** `chm_set_snd_chan` and `scan_set_pas_duration`.

The keys:

- `chm_set_snd_chan`
- `dbg_hmac_statis_dump`
- `esp_mesh_allow_root_conflicts`
- `esp_mesh_get_active_duty_cycle`
- `esp_mesh_get_ap_assoc_expire`
- `esp_mesh_get_network_duty_cycle`
- `esp_mesh_get_running_active_duty_cycle`
- `esp_mesh_get_tsf_time`
- `esp_mesh_ps_duty_signaling`
- `esp_mesh_scan_get_ap_ie_len`
- `esp_mesh_scan_get_ap_record`
- `esp_mesh_set_active_duty_cycle`
- `esp_mesh_set_network_duty_cycle`
- `esp_wifi_clear_fast_connect`
- `esp_wifi_config_11b_rate`
- `esp_wifi_config_80211_tx`
- `esp_wifi_config_80211_tx_rate`
- `esp_wifi_connectionless_module_set_wake_interval`
- `esp_wifi_disable_pmf_config`
- `esp_wifi_ftm_resp_set_offset`
- `esp_wifi_ftm_resp_set_offset_local`
- `esp_wifi_get_band`
- `esp_wifi_get_bandwidths`
- `esp_wifi_get_home_channel`
- `esp_wifi_get_promiscuous_ctrl_filter`
- `esp_wifi_get_promiscuous_filter`
- `esp_wifi_get_protocols`
- `esp_wifi_scan_get_cur_ap_info`
- `esp_wifi_scan_get_cur_ap_record`
- `esp_wifi_set_band`
- `esp_wifi_set_band_mode`
- `esp_wifi_set_bandwidth`
- `esp_wifi_set_bandwidths`
- `esp_wifi_set_csi`
- `esp_wifi_set_csi_config`
- `esp_wifi_set_csi_rx_cb`
- `esp_wifi_set_mac`
- `esp_wifi_set_protocol`
- `esp_wifi_set_protocols`
- `esp_wifi_statis_dump`
- `ftm_responder_set_offset`
- `ieee80211_protocol_attach`
- `ieee80211_vnd_ie_size.part.0`
- `scan_set_pas_duration`
- `wifi_configure_wake_interval_process`
- `wifi_disable_pmf_config_process`
- `wifi_get_home_channel_process`
- `wifi_get_protocols_process`
- `wifi_mesh_act_duty_signaling_process`
- `wifi_mesh_ps_duty_cycle_get_process`
- `wifi_mesh_ps_duty_cycle_set_process`
- `wifi_mesh_root_conflicts_set_progress`
- `wifi_phy_bw_is_valid`
- `wifi_set_bw_nvs`
- `wifi_set_bw_process`
- `wifi_set_mac_process`
- `wifi_set_protocol_process`

README counts: libnet80211 whole 830 / candidate 392; total whole 2,744 / candidate 5,574.

## Dispatch-handler group, desk dispositions (2026-12-20)

Of the census's 40 "table or dispatch only" bodies, `dispositions.json` now covers 17:
- **13 transitive `no-c3-caller`.** Each one's only reference, from any section of any pinned
  archive, is a root that is itself `no-c3-caller` in this file. Examples are the ioctl
  `*_process` handlers behind `esp_wifi_restart`, `esp_wifi_set_auto_connect`,
  `esp_wifi_set_home_channel`, `esp_wifi_tbtt_quick_wake_configure`,
  `esp_wifi_update_listen_interval`, the four mesh `*_get_progress` handlers, and the PHY
  second-channel pair.
- **`wifi_nvs_set_sta_listen_interval`:** transitive `no-c3-caller`, through
  `ic_update_listen_interval` and `wifi_update_listen_interval_process`.
- **`wifi_ioctl_ht2040_set`:** `no-c3-caller`. It sits in the `esp_private` ioctl table, and no
  ESP-IDF source passes its command.
- **`cnx_stop_obss_scan`:** transitive `no-c3-caller`, through `wifi_ioctl_ht2040_set`.
- **`wifi_ioctl_ht2040_get`:** `disabled-by-esp-idf`. Its only ESP-IDF caller is compiled only under
  `CONFIG_WNM`, which needs `CONFIG_ESP_WIFI_WNM_SUPPORT`, which in turn depends on
  `CONFIG_ESP_WIFI_11KV_SUPPORT` (default n).

The other 23 are the `g_timer_info` timer handlers and their `*_process` bodies, plus
`wifi_clear_ap_list_process`. Their board round comes next.


## Round apii (2026-12-20): timer handlers on ordinary events, scenario i

**Setup.** One C3 as a station and the rig's own NetworkManager AP: WPA2-CCMP, PMF disabled, channel
1, per-round random SSID and PSK. Host steps `ap-down` and `ap-up` bring that AP profile down and up
with `nmcli` (`capture-passive-pair.py` HostActions). The image setup is as in apih: the whole of
libnet80211 instrumented except `ieee80211_sta_new_state`, and the project partition table. The
factory image was read back before and restored and read back afterwards.

**Steps:**
1. a passive scan of channels 1 and 6, then `esp_wifi_clear_ap_list`;
2. a connect with a wrong PSK;
3. a connect, modem sleep on, then the AP goes away;
4. a connect and a normal disconnect, then the AP goes away and the board joins again.

**Result.** Retail and source both passed, and every step ran in both. All 14 logged return codes
are identical.
- **Targets entered:** 5 of the group's 23. They are `ieee80211_beacon`, `ieee80211_probe_send`,
  `mgd_probe_send_timeout_process`, `ieee80211_cnx_connect_next_ap` and
  `cnx_connect_next_ap_timeout_process`.
- **Not entered:**
  - `ieee80211_handshake` / `cnx_handshake_timeout_process`: the AP ends a wrong-PSK handshake itself.
  - `ieee80211_scan_inter_chan`: no home channel during an unconnected scan.
  - the auth and assoc timeouts.
  - `ieee80211_timer_connect` and the retry/wake-null handlers.
  - `wifi_clear_ap_list_process`: called and returned `ESP_OK`, but its source is in `main/`,
    which is not instrumented. It waits for the JTAG plain-reach batch.

**Promotions.** `promote` moved 22 bodies from candidate to whole:

- `cnx_beacon_timeout`
- `cnx_beacon_timeout_process`
- `cnx_connect_next_ap`
- `cnx_connect_next_ap_timeout`
- `cnx_connect_next_ap_timeout_process`
- `cnx_get_next_rc`
- `cnx_probe_rc`
- `cnx_probe_rc_tx_cb`
- `cnx_remove_from_blacklist`
- `cnx_sta_pm.part.0`
- `cnx_traverse_rc_lis_done`
- `esp_wifi_deauthenticate_internal`
- `esp_wifi_internal_issue_disconnect`
- `esp_wifi_send_deauth_local`
- `ieee80211_beacon`
- `ieee80211_cnx_connect_next_ap`
- `ieee80211_probe_send`
- `mgd_probe_send_timeout`
- `mgd_probe_send_timeout_process`
- `scan_bitmap_to_channel_list`
- `send_ap_probe`
- `update_ic_params_using_bss.part.0`

README counts: libnet80211 whole 852 / candidate 370; total whole 2,766 / candidate 5,552.


## Round apii2 (2026-12-20): scenario i with a connected scan

**Setup.** As in apii, with one added step 5: wait 12 s, connect, run a passive scan of channels 1
and 6 while connected, then disconnect.

**Result.** Retail and source both passed, every step ran in both, and the logged return codes are
identical. The connected scan left the home channel and came back
(`ieee80211_scan_enter_op_chan`, `scan_enter_oper_channel_process`), but every body it entered was
already whole. `ieee80211_scan_inter_chan` was still not entered, and neither were the auth and
assoc timeouts, the handshake timeout, `ieee80211_timer_connect` or the retry/wake-null handlers.

**Promotions.** None: `promote` finds no candidate body with a board caller in this round.


## Round apij (2026-12-20): random-MAC reset idle, scenario j

**Setup.** One C3 alone, as a station that never connects or scans: no AP and no peer. The image
setup is as in apih and apii. The factory image was read back before and restored and read back
afterwards.

**Steps.**
1. Wi-Fi stopped and deinitialised.
2. Wi-Fi re-initialised with privacy enhancements on, a random-MAC reset interval of 1 hour and NVS off.
3. Station mode started with TX capped at 10 dBm.
4. Idle for 3,720 s, so that the reset timer fires once.

**Result.** Retail and source both passed, and every logged return code was `ESP_OK` in both. Both
images generated a fresh random MAC at init and again after about 3,600 s. The reset timer
reached `ieee80211_sta_reset_rmac` through the timer task, then `esp_sta_reset_rmac_process`, and
`sta_set_rmac_restart` re-armed it.

**Promotions.** `promote` moved 7 bodies from candidate to whole:

- `esp_sta_reset_rmac_process`
- `ieee80211_action_vendor_reset_seq_state`
- `ieee80211_sta_reset_rmac`
- `sta_set_rmac_restart`
- `wifi_get_rand_macaddr`
- `wifi_sta_change_mac_internal`
- `wifi_sta_set_random_macaddr`

README counts: libnet80211 whole 859 / candidate 363; total whole 2,773 / candidate 5,546.


## Round apjt (2026-12-20): JTAG plain reach of two `main/` bodies

**Why.** `esp_wifi_scan_get_ap_records` and `wifi_clear_ap_list_process` are reconstructed in
`targets/esp32c3/baseline/main/`, which `C3_COVERAGE` does not instrument. The removed image links them
through `C3_BULK_SCAN_API` and `C3_QUEUE_WRAPPERS`, which are on by default in `check-wifi-workloads.sh`.

**Setup.** The default removed/retail pair with `C3_EXTRA_WORKLOADS`, one C3 board, and our own
throwaway AP on channel 1. The board's own USB-Serial-JTAG gave one temporary hardware breakpoint at
each body's entry (`jtag_breakpoints.py --attach`, `jtag_reach.py --plain`). gdb attached to the running
source image and detached before the retail flash. The factory image was read back before and restored
and read back afterwards.

**Result.** Retail and source both passed. Both breakpoints were armed and hit:
- `esp_wifi_scan_get_ap_records`, from the probe's `run_step`, after an ordinary active scan of
  channel 1 while associated;
- `wifi_clear_ap_list_process`, from `ieee80211_ioctl_process`, behind `esp_wifi_clear_ap_list`.

The run is registered in `JTAG_PLAIN_RUNS` (`tools/reach_receipts.py`).

**Promotions.** `promote` moved both from candidate to whole: `esp_wifi_scan_get_ap_records` and
`wifi_clear_ap_list_process`.

README counts: libnet80211 whole 861 / candidate 361; total whole 2,775 / candidate 5,544.


## Round apjt2 (2026-12-20): JTAG plain reach of five more `main/` bodies

The apjt list missed five sibling bodies. The default removed image also links them from `main/`:
`scan_record.c` and `scan_getter.c` through `C3_REPLACE_AP_RECORD`, which `C3_GETTER_PILOT=removed`
sets, plus `C3_FREE_BSS_SOURCE` and `C3_CLEAR_BSS_SOURCE`. The design is the same as apjt, with five
breakpoints.

**Result.** Retail and source both passed, and all five were armed and hit:
- `wifi_get_ap_list_process` and `wifi_get_ap_record_process`, from `ieee80211_ioctl_process`;
- `wifi_copy_ap_record` and `free_bss_info`, from `wifi_get_ap_record_process`;
- `clear_bss_queue`, from `scan_start_handler`.

**Promotions.** `promote` moved all five from candidate to whole.

README counts: libnet80211 whole 866 / candidate 356; total whole 2,780 / candidate 5,539.


## Power-management hooks, desk dispositions (2026-12-20)

`dispositions.json` now marks eight `ieee80211_api.o` bodies `disabled-by-esp-idf` (coordinator,
2026-12-20). None has a caller in any pinned archive. Each ESP-IDF caller is in
`components/esp_wifi/src/wifi_init.c` and compiles only under power-management options that the
default sdkconfig leaves off:

| Body | Gate |
|---|---|
| `esp_wifi_beacon_monitor_configure` | `CONFIG_ESP_WIFI_SLP_BEACON_LOST_OPT` |
| `esp_wifi_beacon_offset_configure` | `CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE` |
| `esp_wifi_internal_update_light_sleep_default_params` | `CONFIG_ESP_WIFI_SLP_IRAM_OPT` and `CONFIG_PM_ENABLE` |
| `esp_wifi_internal_update_modem_sleep_default_params` | `CONFIG_ESP_WIFI_SLP_IRAM_OPT` (without `CONFIG_PM_ENABLE`) |
| `esp_wifi_internal_is_tsf_active` | `CONFIG_FREERTOS_USE_TICKLESS_IDLE` |
| `esp_wifi_internal_update_light_sleep_wake_ahead_time` | `CONFIG_FREERTOS_USE_TICKLESS_IDLE` |
| `esp_wifi_update_tsf_tick_interval` | `CONFIG_FREERTOS_USE_TICKLESS_IDLE` and a coexistence option |
| `esp_wifi_internal_set_mac_sleep` | `CONFIG_MAC_BB_PD` (renamed `CONFIG_ESP_PHY_MAC_BB_PD`) |

`CONFIG_ESP_WIFI_SLP_IRAM_OPT` defaults to y only on targets with 802.11ax (HE) support, and the C3
has none. `CONFIG_FREERTOS_USE_TICKLESS_IDLE` and `CONFIG_ESP_PHY_MAC_BB_PD` depend on
`CONFIG_PM_ENABLE` (default n). Each entry's `gate` gives the exact lines and guards. Our domain is
the default sdkconfig, so reach shown only under one of these options would not count toward
`whole`.


## Lifecycle/config group: desk dispositions A, C and D (2026-12-20)

The coordinator ruled on three sets of bodies; `dispositions.json` records all 51. Each entry's `gate`
gives the lines and guards.

- **A. Supplicant hooks behind non-default options: 9 bodies, `disabled-by-esp-idf`.** Their only
  ESP-IDF callers are in `esp_supplicant/src/esp_common.c` and `esp_dpp.c`. Those callers compile only
  under `CONFIG_WNM`, `CONFIG_RRM`, `CONFIG_MBO`, `CONFIG_IEEE80211R` or `CONFIG_DPP`, which
  `components/wpa_supplicant/CMakeLists.txt` defines only for `CONFIG_ESP_WIFI_WNM_SUPPORT`,
  `_RRM_SUPPORT` (both depend on `CONFIG_ESP_WIFI_11KV_SUPPORT`, default n), `_MBO_SUPPORT`,
  `_11R_SUPPORT` and `_DPP_SUPPORT` (all default n). The bodies are `esp_wifi_internal_ioctl` and its
  `wifi_internal_ioctl_process`, `esp_wifi_is_{btm,rm,ft,mbo}_enabled_internal`,
  `esp_wifi_op_class_supported_internal`, `esp_wifi_sta_get_bss_channel_internal` and
  `esp_wifi_sta_notify_dpp_config_set_internal`.
- **C. Declared only in a private header: 21 bodies, `no-c3-caller`.** Each is declared only in
  `esp_private/wifi.h` or `esp_wifi_driver.h`. Those headers are not public API (standing ruling).
  No ESP-IDF source calls these bodies, and no archive does either. Examples are the seven `*_md5_check`
  functions, `esp_wifi_internal_get_log`, `esp_wifi_internal_set_fix_rate`, `esp_wifi_set_tx_done_cb`
  and `esp_wifi_set_sigma_internal`.
- **D. Fine timing measurement (FTM): 21 bodies, `disabled-by-esp-idf`.** `ieee80211_ftm_attach`
  registers the FTM handlers in every build. The responder bodies run only after
  `public_recv_action_ftm_req` passes `ftm_is_responder_supported()`. The initiator bodies run only
  from sessions that `esp_wifi_ftm_initiate_session` starts after `ftm_is_initiator_supported()`.
  Each check reads a feature-caps bit that `esp_wifi.h` sets only under
  `CONFIG_ESP_WIFI_FTM_RESPONDER_SUPPORT` or `_INITIATOR_SUPPORT`, and both depend on
  `CONFIG_ESP_WIFI_FTM_ENABLE` (default n). Three more bodies stay candidates: `ftm_record_t1t4_cb`,
  `ftm_set_t1t4_cb` and `ieee80211_ftm_measurement_txcb`. They are FTM timestamp and TX-completion
  callbacks that attach registers in every build, and which frames make the lower layers invoke them
  has not been shown (coordinator 2026-12-20).

The FTM entries already `whole` stay `whole`, as reach on a board through a real caller under a
documented config. Their board reach came only from the opt-in `ftm-fix-01` images
(`C3_FTM=ON`), so 29 of them now carry a ledger note saying so. Two of those, `ieee80211_ftm_attach`
and `ieee80211_register_ftm_timer`, also run at interface attach in default builds, but that reach
is not shown yet.


## Round apik (2026-12-20): lifecycle/config bodies on ordinary events, scenario k

**Setup.** As in apii, with one C3 board and the rig's own NetworkManager AP.
- **k1.** The board attaches the default STA netif and joins the AP. It then stops the DHCP client and
  sets a static address, which posts `IP_EVENT_STA_GOT_IP` with no DHCP and no IP traffic.
- **k2.** The rig AP goes down. The board runs its own WPA2 SoftAP on channel 1 with the same SSID and
  PSK. The rig card joins it with a wrong PSK, through a saved-nowhere nmcli profile that is deleted
  afterwards (`capture-passive-pair` HostActions `softap-join-wrong`).

**Result.** Retail and source both passed, and every step ran in both.

**Promotions.** `promote` moved 2 bodies from candidate to whole:
- `esp_wifi_internal_set_sta_ip`, from ESP-IDF's `wifi_default_action_sta_got_ip`;
- `esp_wifi_ap_deauth_internal`, from the SoftAP authenticator's `wpa_sta_disconnect` after the
  failed 4-way handshake.

README counts: libnet80211 whole 868 / candidate 354; total whole 2,782 / candidate 5,537.

`esp_wifi_sta_disable_sae_pk_internal` is also `disabled-by-esp-idf`, through an inverted gate. Its
only caller (`wpa.c`) is compiled only under `#ifndef CONFIG_SAE_PK`, and the default build defines
`CONFIG_SAE_PK` (`CONFIG_ESP_WIFI_ENABLE_SAE_PK`, default y).


## Round apil, k3 (2026-12-20): Transition Disable and BIP-GMAC, scenario l

**Setup.** One C3 board and the rig's own hostapd AP, using `security_ap` profile `wpa3-sae-td`: SAE
with PMF required, BIP-GMAC-256 group management protection, and a Transition Disable KDE of 0x01
(WPA3-Personal). Channel 1, a per-round random SSID and PSK, and C3 TX capped at 10 dBm. hostapd is
stopped by exact PID, and its config, which holds the PSK, is deleted after the round. The board
joins once with SAE. The AP then sends one BIP-protected broadcast deauthentication to its own BSS,
whose only member is the board.

**Result.** Retail and source both passed. Both images joined, and both left on the protected
deauthentication.

**Promotions.** `promote` moved 2 bodies from candidate to whole:
- `esp_wifi_sta_disable_wpa2_authmode_internal`, from `disable_wpa_wpa2`, which ESP-IDF's
  `wpa_supplicant_transition_disable` calls;
- `ieee80211_crypto_gmac_decrypt`, from `sta_bip_check`.

README counts: libnet80211 whole 870 / candidate 352; total whole 2,784 / candidate 5,535.


## Round apim, k4 (2026-12-20): Transition Disable for Enhanced Open, scenario m

**Setup.** One C3 board and the rig's own hostapd AP, using `security_ap` profile `owe-td`: OWE with
PMF required and a Transition Disable KDE of 0x08 (Enhanced Open). Channel 1, a per-round random SSID,
and C3 TX capped at 10 dBm. The board makes one OWE join, then disconnects normally. An earlier attempt
never joined, because the station config lacked `owe_enabled`; it gives no receipts.

**Result.** Retail and source both passed, and both images joined.

**Promotions.** `promote` moved 1 body from candidate to whole: `esp_wifi_sta_disable_owe_trans_internal`,
from `wpa_supplicant_transition_disable`.

README counts: libnet80211 whole 871 / candidate 351; total whole 2,785 / candidate 5,534.


## GCMP and SMS4 cipher bodies, desk dispositions (2026-12-20)

`gcmp_encap`, `gcmp_decap`, `sms4_encap` and `sms4_decap` are `disabled-by-esp-idf`. They run only
through their cipher descriptors, and the key-install paths attach those only for the GCMP (9) and
SMS4 (4) key algorithms. ESP-IDF's supplicant and authenticator produce the GCMP algorithm only under
`CONFIG_GCMP`, which is defined for `CONFIG_ESP_WIFI_GCMP_SUPPORT` (default n). The SMS4 algorithm
comes only from the WAPI supplicant, which ESP-IDF initialises only under `CONFIG_ESP_WIFI_WAPI_PSK`
(default n). The rig's MT7921 supports GCMP, so it is not the limit here.


## Rounds apin and apio (2026-12-20): legacy WEP and TKIP ciphers, scenarios n and o

**Setup.** One C3 board and the rig's own hostapd AP, with HT off and no PMF:
- `wep-hostapd` for n: WEP-104, open system, the key taken from the round PSK;
- `tkip-hostapd` for o: WPA2-PSK with TKIP as the only pairwise and group cipher.

Channel 1, per-round random credentials, and C3 TX capped at 10 dBm. The board joins and sends 20
data frames to the AP (EtherType 0x88b5). The AP sends it 4 s of frames (`rig_traffic.py`), then the
board disconnects. The first TKIP attempt never joined: the station rates a TKIP-only RSN as WPA-PSK,
which is below a WPA2 threshold. That attempt gives no receipts.

**Result.** Retail and source both passed in both rounds.

**Promotions.** `promote` moved 4 bodies from candidate to whole:
- `wep_decap` and `tkip_decap`, from `ieee80211_crypto_decap`;
- `wep_encap` and `tkip_encap`, from a caller in the C3 mask ROM (0x400458fc). A bare ROM caller
  address counts.

README counts: libnet80211 whole 875 / candidate 347; total whole 2,789 / candidate 5,530.


## Lifecycle/config group G, desk dispositions (2026-12-20)

`dispositions.json` gains 16 entries (coordinator, 2026-12-20). Each entry's `gate` gives the lines.

- **`adc2_wifi_acquire` and `adc2_wifi_release`: `superseded-by-esp-idf`.** libnet80211 defines them
  weak. ESP-IDF's `esp_hw_support/adc_share_hw_ctrl.c` defines them strong, and a tier-2 build's link
  map shows that object linked. On the board, rounds apih and apik entered the instrumented callers
  `wifi_start_process` and `wifi_stop_process`, but never these instrumented bodies.
- **`wifi_set_csi` and `wifi_csi_set_config`: `disabled-by-esp-idf`.** The public
  `esp_wifi_set_csi(_config)` returns early unless `CONFIG_ESP_WIFI_CSI_ENABLED` is set (default n).
- **The WAPI callbacks: `disabled-by-esp-idf`.** These are `ieee80211_register_wapi_cb`,
  `ieee80211_unregister_wapi_cb` and `esp_wifi_sta_is_running_internal`. They are reached only from
  the WAPI supplicant, which needs `CONFIG_ESP_WIFI_WAPI_PSK` (default n).
- **The coexistence callbacks and their `*_process` bodies: 4, `disabled-by-esp-idf`.** ESP-IDF's
  OS adapter registers them only under `CONFIG_SW_COEXIST_ENABLE || CONFIG_EXTERNAL_COEX_ENABLE`. In
  the default sdkconfig neither is set, because Bluetooth is off and the C3 has no 802.15.4. This
  project's own sdkconfig enables Bluetooth, but that does not define the domain.
- **Four A-MSDU TX helpers: `disabled-by-esp-idf`.** Their only caller, `ieee80211_encap_amsdu`,
  returns at once unless `CONFIG_ESP_WIFI_AMSDU_TX_ENABLED` is set (default n).
- **`ieee80211_amsdu_adjust_last_length`: `no-c3-caller`.** No caller exists in any archive. Its only
  reference is the ESP32-C2 ROM linker script.

Eleven more bodies take their only caller's disposition transitively:
- **`no-c3-caller` (7):** the three `esp_wifi_get_*_local` helpers, plus the ioctl `*_process`
  handlers behind `esp_wifi_internal_set_fix_rate`, `esp_wifi_internal_set_log_mod`,
  `esp_wifi_set_vendor_ie_with_ret_cb` and `esp_wifi_softap_set_obss_overlap`;
- **`disabled-by-esp-idf` (4):** the handlers behind `esp_wifi_update_tsf_tick_interval`,
  `esp_wifi_coex_pwr_configure`, `esp_wifi_beacon_offset_sample_beacon` and
  `esp_wifi_sta_get_bss_channel_internal`.


## Round apip (2026-12-20): group G public-API variants, scenario p

**Setup.** One C3 board and the rig's own NetworkManager AP, as in apii. The board:
1. sets the band mode and the band to 2.4 GHz;
2. changes the STA protocol while started, then restores it;
3. joins with the AP's BSSID and channel fixed, and reads the negotiated PHY mode;
4. scans channels 1 and 6 passively while connected, with a 50 ms home-channel dwell;
5. switches to APSTA with its own WPA2 SoftAP on channel 6, then lets the station join the AP on
   channel 1, so the SoftAP follows to channel 1.

**Result.** Retail and source both passed, and all 12 logged return codes are identical.

**Promotions.** `promote` moved 3 bodies from candidate to whole:
- `ieee80211_set_phy_mode`, from `wifi_set_protocol_process`;
- `wifi_set_band_mode_process` and `wifi_set_band_process`, from `ieee80211_ioctl_process`.

**Not entered.** The fixed-BSSID join entered neither `is_valid_sta_mac` nor
`_cnx_start_connect_without_scan`. Reading the PHY mode did not enter
`esp_wifi_sta_get_negotiated_phymode_local`. The SoftAP's move to channel 1 did not enter
`ieee80211_add_csa`, and the dwell scan did not enter `scan_inter_channel_timeout`. These stay
candidates.

README counts: libnet80211 whole 878 / candidate 344; total whole 2,792 / candidate 5,527.


## Round apiq (2026-12-20): encrypted unicast ESP-NOW, scenarios q and r

**Setup.** Two of our own C3 boards, both unconnected stations on channel 1 with TX capped at 10 dBm.
Each adds the other as an encrypted ESP-NOW peer, using a per-round random PMK and LMK that are
deleted after the round. The sender (scenario r, retail image) sends one 32-byte unicast frame every
500 ms. The measured receiver (scenario q) counts frames for 30 s. Both boards' images were read back
before the first flash and restored and read back afterwards.

**Result.** Retail and source both passed, and each received 60 frames.

**Promotions.** None. `ieee80211_decrypt_espnow_pkt` was not entered, so the encrypted unicast
frames were received without it. It stays a candidate.


## Desk A (2026-12-20): the rest of `ieee80211_api.o` and `ieee80211_ioctl.o`

**Scope.** The two members have 119 ledger entries that are not `whole`. 101 of them already have a
disposition in `dispositions.json`, which leaves 18. None of the 18 takes a terminal disposition. The
desk checks were the regenerated `caller_census.py` output (callers and roots), the guards at each call
site in the pinned archives, and ESP-IDF's headers and Kconfig. Each of the 18 is reached through a
public API under the default sdkconfig, or the reach depends on a private lead:
- 14 get a board proposal (below);
- 4 are held (private); see coordinator.

`dispositions.json` is unchanged.

**Why the mesh rounds did not count.** Rounds `meshscen-a` to `meshscen-f` were built with
`coverage=libmesh.a` (`run.json` `workload_flags`). Their libnet80211 entries come from the probe's
traced registry (`integration_targets.py`), plus `scan_send_probe` and `scan_add_ssid*`. They show
nothing about the libnet80211 bodies below, including those whose libmesh callers those rounds
entered. For example, `mesh_parent_select_done` (whole since round b) calls `esp_mesh_is_roots_found`
unconditionally at +0xe8.

**Offsets.** Offsets are call sites in the pinned `libnet80211.a` (sha256 `ce1d11b7…`) and
`libmesh.a` (`5158635a…`). To regenerate a listing:
`riscv32-esp-elf-objdump -dr --disassemble=FUNC MEMBER.o`, after `ar x` of the member.

### Proposed board scenarios

The board agent should run these with `C3_COVERAGE_ARCHIVES=libnet80211.a`, as in apih: everything
instrumented except `ieee80211_sta_new_state`. All radio limits stay as for apii and the mesh rounds.

**A. Random-MAC station.** One board and the rig AP on channel 1. No ESP-NOW, no WPS, no mesh.
- **Init.** `wifi_init_config_t` with `privacy_enhancements = true` and `rmac_auto_reset_int = 1`, as
  in scenario j, then STA mode.
- **A1.** `esp_wifi_set_config` and `esp_wifi_connect` to the AP. `wifi_connect_process` calls
  `wifi_check_and_handle_rmac_timer_pending` (+0xb0) and, for the SSID's first join,
  `is_valid_sta_mac` (+0x27a).
- **A2.** `esp_wifi_disconnect`, then join the same SSID again. That join enters `is_valid_sta_mac`
  through the per-SSID path (+0x154).
- **A3.** Disconnected: `esp_smartconfig_set_type(SC_TYPE_ESPTOUCH)`, then `esp_smartconfig_start`.
  No phone is needed. Wait for the first scan to finish, then call `esp_smartconfig_stop`.
  - smartconfig's `sc_system_init_done` starts an active scan with a done callback
    (`esp_wifi_promiscuous_scan_start`).
  - With privacy on, `wifi_scan_start_process` installs `scan_done_restore_mac_wrapper` (+0x17a).
    At scan done the wrapper runs and calls `wifi_scan_restore_random_mac`, which calls
    `wifi_check_and_handle_rmac_timer_pending` (+0xb8).
  - The public `esp_wifi_scan_start` passes no callback, so it never installs the wrapper. Mesh
    scans skip the random-MAC path.
  - Smartconfig sniffs the channel in RAM only; record counts only.
- **A4 (optional, about 62 min).** Stay joined past the 1 h reset. `esp_sta_reset_rmac_process` then
  sets the pending flag instead of changing the MAC. `esp_wifi_disconnect` runs the flag's branch in
  `wifi_check_and_handle_rmac_timer_pending`, from `ieee80211_sta_disconnect` (+0x2a).
- **Bodies.** `is_valid_sta_mac`, `wifi_check_and_handle_rmac_timer_pending` and
  `scan_done_restore_mac_wrapper`.

**B. Mesh scenarios again, with libnet80211 coverage.**
- **B0 (one board, mesh initialised).** `esp_mesh_set_beacon_interval(1000)` enters
  `esp_mesh_is_roots_found` (+0x44) and `wifi_mesh_is_roots_found_progress`. Intervals of at least
  1000 ms (300 ms with mesh PS) take this arm. The API is declared in
  `components/esp_wifi/include/esp_mesh_internal.h`, a public include directory that is not
  `esp_private`. This step can be added to scenario h.
- **B1 (scenario b as before).** The same two bodies are entered from `mesh_parent_select_done`.
  - Scenario b's child scan also runs `esp_mesh_scan_done`. That function calls the held scan-sort
    bodies unconditionally after `esp_mesh_ie_update_rssi` (+0x1b6). The coordinator decides
    whether b may run with them instrumented.
- **B2 (scenario a plus a channel switch).** The board is the fixed root and the peer has joined.
  - The board calls `esp_mesh_switch_channel(NULL, 6, 15)`. Channel 1 to 6 is within the rig limits.
  - The network is running, so the switch is queued. `mesh_nwk_io_process` then calls
    `mesh_switch_channel`, which enters `esp_mesh_switch_channel_internal` and
    `wifi_mesh_switch_channel_progress`.
- **B3 (scenarios c and e again).**
  - `esp_wifi_get_beacon_interval` is called unconditionally (+0xc) by
    `esp_mesh_map_change_beacon_interval`. That function is reached in two ways:
    - from `esp_mesh_monitor_parent_ie`, when the parent's mesh-PS IE flag differs from the child's;
    - from the beacon-build quick callback `esp_mesh_get_vnd_roots_len`, while root conflicts are
      disallowed.
  - `esp_wifi_vnd_roots_set` and `wifi_mesh_roots_ie_set_progress` come from
    `mesh_send_roots_fixed`, `_gone` and `_stop`, and from `mesh_nwk_add_conflict_roots`.
  - Both routes depend on `mesh_nwk_task_main` state that the desk did not resolve. Plan: run c with
    the roles swapped (the board is the PS child) and run e as before, both with libnet80211
    coverage, before designing anything new.

**C. Three-node parent switch (lowest priority).** The route to `esp_mesh_set_parent_candidate` and
`wifi_mesh_parent_candidate_set_progress`:
- `esp_mesh_parent_select` (+0x1ae) calls `esp_mesh_set_parent_candidate_config` once
  `esp_mesh_is_switch_parent` accepts a candidate other than the current parent.
- This needs a connected node with a second candidate parent. One option is all three rig C3s: a
  fixed root, one peer child, and the measured board re-selecting with
  `esp_mesh_set_self_organized(true, true)`.
- Which parent it picks is not shown at the desk, so run B first.

**D. Long-range protocol.**
- **Steps.** `esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G |
  WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR)`, then start (and join, as in scenario p). For the SoftAP
  side, the same call with `WIFI_IF_AP`.
- **Expected.** `ieee80211_phy_init` calls `esp_wifi_vnd_lora_enable` (+0xca) when the
  interface's LR flag is set. Otherwise it calls `esp_wifi_vnd_lora_disable`, which is what scenario
  p's protocol changes did.
- **Not shown.** Which `ieee80211_phy_init` caller passes the enabling argument has not been shown.
  This could be folded into scenario p.

**E. `esp_wifi_sta_get_negotiated_phymode_local` (a build prerequisite).**
- Its ledger source is `targets/esp32c3/candidates/parallel-rate/`. That is outside
  `C3_RATE_SOURCE_DIR`, so no board image links or instruments it.
- Round apip entered the public wrapper `esp_wifi_sta_get_negotiated_phymode`, which calls it
  unconditionally through `esp_wifi_ipc_internal`. The body that ran was retail's.
- Once the coordinator decides how that source joins the integration, run apip step 3 again, or a
  JTAG plain-reach run.


## Desk A2 (2026-12-20): `disabled-by-esp-idf` re-audit under the hand-written config ruling

The 2026-12-18 ruling on a hand-written `wifi_init_config_t` puts every field in domain except
`osi_funcs` and `wpa_crypto_funcs`, including values that no Kconfig option produces. The arms those
fields drive are in domain. This section re-checks each of the 64 `disabled-by-esp-idf` entries
against that ruling. Each gate falls into one of two classes:
- **K (stands):** every caller is ESP-IDF source compiled out by a non-default Kconfig option, the
  declaration exists only under such an option or in `esp_private`, or the code that would call the
  body is absent from the image.
- **F (withdrawn):** the gate is a runtime value that an app sets through a public struct field.

### The pinned config path

`esp_wifi_init` (`components/esp_wifi/src/wifi_init.c`) passes the struct to
`esp_wifi_init_internal`, which calls `wifi_menuconfig_init`. That function validates only these:
- the magic number (+156);
- the size (52) and version (1) of `wpa_crypto_funcs`;
- the RX, TX and management buffer counts;
- the BA window.

It copies `csi_enable` (+88), `amsdu_tx_enable` (+100) and `feature_caps` (+128) into
`g_wifi_menuconfig` unmasked, at +24, +76 and +64. `esp_wifi_init` rejects none of these values:
- its only FTM edit is a C6 rev ≤ 1 mask under `CONFIG_ESP_WIFI_FTM_ENABLE`;
- its only A-MSDU check is a warning under `CONFIG_SPIRAM_IGNORE_NOTFOUND`.

### F: 27 dispositions withdrawn

The withdrawn entries move to `withdrawn` in `dispositions.json`. Each keeps its previous gate and a
reason. They are board candidates again.

| Group | Bodies | Gate | Hand-written config that opens it |
|---|---:|---|---|
| FTM responder and initiator | 21 | `ftm_is_responder_supported` / `ftm_is_initiator_supported`: `feature_caps` bit 3 / bit 2 | `feature_caps \|= (1<<3)` (responder, SoftAP) and `\|= (1<<2)` (initiator, STA) |
| CSI | 2 (`wifi_set_csi`, `wifi_csi_set_config`) | `esp_wifi_set_csi(_config)` returns early unless `csi_enable` | `csi_enable = 1` |
| A-MSDU TX helpers | 4 | `ieee80211_encap_amsdu` returns at once unless `amsdu_tx_enable` | `amsdu_tx_enable = 1`; Kconfig pairs it with the cache-TX buffers (`cache_tx_buf_num >= 2`, `feature_caps` bit 1) |

The 21 FTM entries are all of group D (the 2026-12-20 FTM ruling), including
`cnx_is_any_node_connected` and `cnx_is_any_node_connecting`.

**Proposed board scenarios** (for the coordinator to approve):
- **FTM.** Use two of our C3s on channel 1 at 10 dBm, with a default sdkconfig and hand-written
  `feature_caps`.
  - **F1, responder.** The measured board runs its own SoftAP with the responder bit set. The peer, a
    station with the initiator bit set, calls `esp_wifi_ftm_initiate_session` against it.
  - **F2, initiator.** The roles are swapped.
  - **F3, initiator timeout.** The initiator calls the same API against a responder whose bit is
    clear. This covers the request timeout (`ftm_request_timeout`, `ieee80211_ftm_req_timeout*`).
- **FTM whole entries.** The 29 FTM entries already `whole` reached the board only in the opt-in
  `ftm-fix-01` images (`C3_FTM=ON`), and their ledger notes say so. Under this ruling, the same
  reach is in domain with a default sdkconfig and a hand-written `feature_caps`. The coordinator can
  decide whether those notes change after F1 and F2.
- **CSI.** One board with `csi_enable = 1`: `esp_wifi_set_csi_config`, `esp_wifi_set_csi(true)`,
  then a join to the rig AP. These are the same calls as scenario h, which returned at the gate.
- **A-MSDU.** Init with `amsdu_tx_enable = 1`, `cache_tx_buf_num = 16` and `feature_caps` bit 1,
  then join our rig AP (HT) and send the same data burst as rounds n and o.
  - A-MSDU TX needs ordinary, standards-conforming traffic with our own AP; no case or note
    describes it.
  - If no A-MSDU forms on this rig, that becomes a rig-gap question. The desk has not shown the
    conditions under which `ieee80211_encap_amsdu` aggregates.

### K: 37 dispositions stand

| Group | Bodies | Why K |
|---|---:|---|
| Declared only under a non-default option (`esp_phy_apply_phy_init_data`, `esp_wifi_beacon_offset_sample_beacon`, `esp_wifi_coex_pwr_configure`) and their handlers (`wifi_sample_beacon_process`, `wifi_coex_pwr_process`) | 5 | Without the option there is no declaration, and headerless exports are not public API. No struct field reaches them. |
| PM hooks (`esp_wifi_beacon_monitor_configure`, `esp_wifi_beacon_offset_configure`, `esp_wifi_internal_*` ×5, `esp_wifi_update_tsf_tick_interval`) and `wifi_update_tsf_tick_interval_process` | 9 | Each is declared only in `esp_private/wifi.h`. Every caller in `wifi_init.c` is compiled out by its option. |
| Supplicant hooks: WNM/RRM/MBO/11R/DPP (`esp_wifi_is_{btm,rm,ft,mbo}_enabled_internal`, `esp_wifi_op_class_supported_internal`, `esp_wifi_sta_get_bss_channel_internal` and its handler, `esp_wifi_sta_notify_dpp_config_set_internal`), `esp_wifi_internal_ioctl` with `wifi_internal_ioctl_process` and `wifi_ioctl_ht2040_get`, and `esp_wifi_sta_disable_sae_pk_internal` (inverted gate) | 12 | The callers are supplicant source compiled out (`CONFIG_WNM`, `_RRM`, `_MBO`, `_IEEE80211R`, `_DPP`, or `#ifndef CONFIG_SAE_PK`). The STA config's `btm_enabled`, `rm_enabled`, `mbo_enabled` and `ft_enabled` fields only feed these bodies' results; they do not create a caller. |
| WAPI (`ieee80211_register_wapi_cb`, `ieee80211_unregister_wapi_cb`, `esp_wifi_sta_is_running_internal`, `sms4_encap`, `sms4_decap`) | 5 | The WAPI supplicant runs only through `esp_wifi_internal_wapi_init` under `CONFIG_ESP_WIFI_WAPI_PSK`, and that function is not public API. Setting a WAPI authmode in the STA config installs no SMS4 key. |
| GCMP (`gcmp_encap`, `gcmp_decap`) | 2 | Key algorithm 9 comes only from `wpa_cipher_to_alg`. Its GCMP cases are inside `#ifdef CONFIG_GCMP` (`src/common/wpa_common.c:1605`), so an app's `WIFI_CIPHER_TYPE_GCMP` (SoftAP config, `esp_hostap.c:152`) installs `WIFI_WPA_ALG_NONE`. The `feature_caps` bit 4 (`WIFI_ENABLE_GCMP`) does not change that compiled-out mapping. |
| Coexistence callbacks (`esp_wifi_internal_on_coex_start`, `_schm_phase`, and their handlers) | 4 | The OS adapter registers them only under `CONFIG_SW_COEXIST_ENABLE \|\| CONFIG_EXTERNAL_COEX_ENABLE` (`esp_adapter.c:510-535`). No struct field registers them. |

### Corrections to desk A

- **B0 is public API.** `esp_mesh_set_beacon_interval` is declared in
  `components/esp_wifi/include/esp_mesh_internal.h`, which is in a public include directory, not
  `esp_private` (coordinator, 2026-12-20). Scenario B0 stands as proposed.
- **The mesh rounds had no libnet80211 coverage.** Rounds `meshscen-a` to `meshscen-f` were built with
  `coverage=libmesh.a` (desk A, above). A libnet80211 body those rounds appear not to have entered
  is unmeasured, not unreached.


## Triage (2026-12-21): one status for every candidate, and the board queue

[`triage-20261221.json`](triage-20261221.json) gives every libnet80211 ledger candidate on main exactly
one status (300 at triage; 299 after the P2 promotion below). [`triage-20261221/build_triage.py`](triage-20261221/build_triage.py) builds it from
the ledger, `dispositions.json`, `tools/unintegrated-bodies.txt` and the decisions below. Two unmerged
refs count as pending state, by SHA: the board lane's promotions (`claude/c3-reach` d4e25092, rounds
apiz3 to apiz4b) and the desk-4b FTM dispositions (`claude/pp-desk-4b` d0e86f9a).

*Since the triage (claims audit, main `100692af`):* both pending refs have merged, so the 25
`disposed-pending-merge` bodies are disposed on main and the 18 `reached-pending-merge` bodies are
`whole`. Rounds apiz5/apiz6 have also made `ieee80211_setup_lr_rates`, `wifi_csi_set_config` and
`wifi_set_csi` (`board-route` here) and one `held` body `whole` by reach only. The JSON keeps the
statuses as triaged; the ledger is authoritative for coverage.

| Status | Bodies | Meaning |
|---|---:|---|
| disposed | 193 | in `dispositions.json` on main; each row cites the commit and README section that argued it |
| disposed-pending-merge | 25 | the FTM bodies desk 4b disposes under the two 2026-12-21 FTM rulings |
| disposed-new | 4 | added here (below) |
| reached-pending-merge | 18 | promoted on `claude/c3-reach` (apiz3, apiz4a, apiz4b) |
| held | 14 | held (private); see coordinator |
| already-run-not-entered | 19 | a run round targeted it; the row says why it missed and what fixes it |
| board-route | 21 | never targeted; the row names its queue round |
| blocked | 3 | `ieee80211_search_node` (its ROM-equivalence pair, rom-equiv-triage-04); `ieee80211_add_ie_vendor_esp_manufacturer` and `cnx_sta_connect_led_timer_cb` (the g_ic writer census, P4) |
| analysis-debt | 2 | the two vendor-HT bodies (coordinator ruling 2026-12-21, below) |
| untriaged | 0 | |

The two P4 bodies depend on the anchor-aware g_ic writer census (`globals/globflow.py`), which was
not finished at handover.
- `ieee80211_add_ie_vendor_esp_manufacturer` runs only for a non-NULL user-IE slot at
  g_ic+136..+152. The only relocation to those slots is in `wifi_set_user_ie` (no-c3-caller).
- `cnx_sta_connect_led_timer_cb` is armed only when g_ic+536 == 1 (desk B's debt).

If the census finds no other writer, each becomes disabled-by-esp-idf.

### New dispositions (proposal)

- **`wifi_softap_cur_max_ap_bss_num`, no-c3-caller.** Its address goes only into `net80211_funcs`
  slot 184. Review 56's CFG tracer finds no flash reader of that slot in any of the 17 archives. In the
  rev0, rev3 and rev101 ROMs the only readers are the ROM copies of `cnx_node_search` and
  `cnx_node_is_existing`. ESP-IDF's ROM linker script comments out both bindings, and no ROM code
  calls them.
- **`scan_parse_ht2040_coex` and `ieee80211_parse_obss_scan_param`, disabled-by-esp-idf.** Every
  call is guarded by bit 0 of g_ic+572, the HT20/40 flag of desk B's `cnx_obss_scan` entries. Only the
  private `wifi_ioctl_ht2040_set` sets it, and desk B's writer check covers the word. apiz4a step 7
  (HT40+ with an OBSS interval) entered neither, as predicted.
- **`ieee80211_add_htcap_vendor` and `ieee80211_add_htinfo_vendor`: analysis debt, not disposed.**
  Both need the vendor-form HT path. Only vap+324 bit 28 opens it: the STA tests the bit before the
  call, and the IE parsers capture a vendor HT element only when it is set. No flash store sets that
  bit, but the vap is a heap object. Under the coordinator's 2026-12-21 ruling, a heap-field gate
  without a points-to lemma is analysis debt. apiz4a step 6 (vendor HT elements from hostapd) entered
  neither.
- **`ieee80211_recv_sa_query_resp`, rig-gap.** A response comes only from a peer that is still
  associated with keys when our C3 queries it. Our C3 queries only after a trigger that an ordinary
  peer sends when it has torn down or lost those keys. So only a forged trigger gets a response.
  apif-b reached the query and its timeout, never the response.

### What the earlier rounds missed

- **The A-MSDU TX helpers (apiz1).** `ieee80211_encap_amsdu` aggregates the frames still queued on
  `s_tx_cacheq` behind the one it is encapsulating. `ieee80211_post_hmac_tx` queues each frame and
  wakes the pp task, and that task runs `ieee80211_output_process`, one frame per dequeue. The apiz1
  uplink task ran below the pp task, so it never had a second frame queued. Under review 54's node
  premise (`ampdu_tx_enable = 0`), `send_check` passes ordinary frames, so the README's "no frame
  passed send_check" was not shown. The phase needs a sender above the pp task (Q1-A). In domain,
  app tasks may run at any priority. `ieee80211_amsdu_adjust_last_length` has no caller (disposed).
- **`ieee80211_is_action_category_robust@ieee80211_sta.o` (six rounds).** It was entered from
  `sta_recv_mgmt` in apiq, apiz1, apiz3, apiz3b, apiz4a and apiz4b. Both copies share one C source,
  so the coverage row is ambiguous and nothing was credited. The caller's relocation names its own
  member's static, so the caller tells which copy ran.
  - Coordinator ruling 2026-12-21: credit that copy.
  - `tools/reach_receipts.py` now does so for the (key, caller) pairs in `STATIC_COPY_CALLERS`, each
    checked against the pinned archive. Every other ambiguous row still fails closed.
  - `reach_receipts.py promote --fixture c3-snowball-08/libnet80211` then moved this key to whole,
    from apiq and apiz1.
- **Unlinked sources.** Five bodies are in `tools/unintegrated-bodies.txt`, so no board image
  instruments them, although apiy and apip ran their callers. These are
  `ieee80211_regdomain_get_country_info`, `scan_set_max_offchan_duration`,
  `wifi_nvs_get_sta_listen_interval`, `ieee80211_add_ie_vendor_esp_now` and
  `esp_wifi_sta_get_negotiated_phymode_local` (P1).
- **ROM override (apiz1r).** ROM `ieee80211_search_node` calls `net80211_funcs` slot 24
  (`wifi_is_started`) on every node lookup, and slot 60 (`ieee80211_is_tx_allowed`) on its success
  path. Neither was recorded, so first check what the override image stores in those slots (Q1r).
  `ieee80211_output_pending_eb` needs frames queued off-channel, and z1 never scanned while
  associated.
- **Single conditions.**
  - `band2str` needs the STA in RUN when the SoftAP config fails the channel check (apiz4a step 11).
  - `ieee80211_add_supportedchannels` needs the AP's Spectrum Management bit, which hostapd sets only
    with `ieee80211h=1` (apiz4a step 4).
  - `ieee80211_public_action_recv_mesh_awake` runs on the root, but apif-v measured the child.
- **Mesh.** In apif-x the root was never fixed and no root conflict arose. Two nodes give no second
  candidate parent. Why `_cnx_start_connect_without_scan` was not entered is not shown (Q3).

### Board queue (for the board agent)

It excludes the rounds already run (apih through apiz4b). Full scenarios, configurations and expected
callers are in the JSON's `board_queue`. Radio, image and credential rules are as for apiz1 and
apiq2.

1. **Q1, scenario z5: one board, our hostapd AP, 12 bodies.**
   - A: A-MSDU bursts from an app task at `configMAX_PRIORITIES - 1`. Expected: the length check,
     encap check and adjust-head helpers.
   - S: a passive scan of channels 1 and 6 with `home_chan_dwell_time` while associated and
     streaming. Expected: the inter-channel timer bodies. The timer's arming bit (g_scan word 0
     bit 9) has no writer identified at the desk, so this phase is a test.
   - H: hostapd with `ieee80211d=1`, `ieee80211h=1` and `spectrum_mgmt_required=1`. Expected:
     Supported Channels.
   - W: SAE with a wrong passphrase. Expected: the auth timeout chain.
   - B: APSTA. Set the manual country 1–5 while associated, then a SoftAP config on channel 6.
     Expected: `band2str`.
   - C: `csi_enable = 1` with the CSI APIs. Counts only.
2. **Q1r: phases A and S on the ROM-override image, 3 bodies.** Check first what the override ELF
   stores in `net80211_funcs` slots 24 and 60. If they hold the C bodies and Q1r still records
   nothing, use JTAG plain reach.
3. **Q2: the measured SoftAP with our two C3 stations, 10 bodies.** WPA2 with PMF required, LR in the
   protocol, and the default AP netif. Peer 1 has A-MSDU TX and a high-priority sender.
   1. Peer 1 joins.
   2. Peer 1 sends unicast to peer 2 and broadcast bursts.
   3. Peer 1 sends ESP-NOW to the SoftAP.
   4. Peer 1 enters max-modem PS while the SoftAP floods it.
   5. Peer 1 resets without deauthentication and rejoins.
4. **Q3: mesh with libnet80211 coverage, 8 bodies.**
   - M1: the apif-v roles swapped (the measured board is the root).
   - M2: a PS root with a non-PS child.
   - M3: fix and unfix the elected root.
   - M4: the child sends while its root resets.
   - M5: three boards for a second candidate parent (lowest priority).
5. **Q4: OWE transition from our hostapd OWE BSS and a peer C3 open SoftAP, 2 bodies.** The peer
   carries the transition element through `esp_wifi_set_vendor_ie`. The coordinator approved this as
   peer configuration on 2026-12-21.

Prerequisites outside the board:
- **P1:** integrate the five unlinked sources, then rerun apiy steps 2, 3, 6 and 7 and apip step 3.
- **P2 (done):** static-copy attribution (ruling 2026-12-21, applied).
- **P3:** rom-equiv-triage-04 for `ieee80211_search_node`.
- **P4:** finish the g_ic writer census for g_ic+136..155 and +536.

Regenerate: `python3 -B evidence/c3-snowball-08/libnet80211/triage-20261221/build_triage.py`. The
static evidence (relocations, guard offsets, slot tracer runs, the g_ic census) used the pinned
archives and `globals/globflow.py`. No retail disassembly is committed.


## Desk B: the other members, dispositions (2026-12-20)

**Scope.** The 122 libnet80211 candidates outside `ieee80211_api.o` and `ieee80211_ioctl.o` that had no
entry in `dispositions.json`. Each was checked against `tools/caller_census.py` (all pinned archives),
`objdump -r` over every section of the seven Wi-Fi archives (including section-relative references to
the IRAM sections that hold some bodies), the ESP-IDF tree and the C3 ROM linker scripts.
`dispositions.json` gains 16 entries (proposal; the coordinator decides). Writer claims check stores at the
named offsets from any base register, and relocations with a g_ic addend.

- **`no-c3-caller` (8):**
  - No relocation names `ieee80211_ccmp_encrypt`, `ieee80211_find_ext_ie`, `ieee80211_find_ie_match`,
    `ieee80211_vnd_ie_size` or `sta_get_beacon_timeout`. Their only ESP-IDF mentions are other chips' ROM
    linker scripts. `ieee80211_find_ext_elem` is transitive: its only caller is `ieee80211_find_ext_ie`.
    (`ieee80211_vnd_ie_size.part.0`, which its callers use, is a separate, whole body.)
  - `send_inval` is the default action-send table entry. Every `ieee80211_send_action` call site passes a
    constant pair that the attach code registers over it, and the unregister function has no caller.
  - `ieee80211_timer_connect` is timer id 0. No poster of the net80211 timer signal carries id 0, in flash
    or in the C3 ROMs: the ROM posts through `pp_wdev_funcs`+4 carry a NULL parameter, which the dispatcher
    drops (review 51's slot census, re-run).
- **`disabled-by-esp-idf` (5):**
  - `cnx_obss_scan_timeout`, `cnx_obss_scan` and `cnx_obss_scan_done_cb` run only on the HT20/40 OBSS-scan
    timer. Only `cnx_start_obss_scan` arms it, behind a flag bit that only `wifi_ioctl_ht2040_set` sets.
    That handler is `no-c3-caller` here, and the 2026-12-19 ruling puts this timer path out of domain.
  - `ieee80211_wapi_alloc_tx_buf` needs a cipher descriptor that only the WAPI supplicant installs
    (`CONFIG_ESP_WIFI_WAPI_PSK`).
  - `sta_auth_ft` needs a station-auth IE slot that only FT supplicant code fills (`CONFIG_IEEE80211R`, from
    `CONFIG_ESP_WIFI_11R_SUPPORT`).
- **`rig-gap` (3).** `public_recv_action_ht2040_coex`, `ieee80211_rfid_locp_recv` and
  `sta_michael_mic_failure` need crafted frames. The coordinator did not approve frame injection from
  the rig (2026-12-20).

**Still a candidate (analysis debt):** `cnx_sta_connect_led_timer_cb`. It is armed only when the byte at
g_ic+536 equals 1. No explicit store writes that byte. The bulk-copy census (strength-out's `copies.py`)
leaves many copy destinations symbolically unresolved (pointer loads and arguments), and the desk did no
escape analysis of g_ic's address, so the writer census does not close yet.

**Runtime config gates are not dispositions** (coordinator 2026-12-20, under the 12-18 ruling). A gate that is
only a `wifi_init_config_t` field, such as a `feature_caps` bit, is in domain. The BSS max idle bodies and
`ieee80211_encap_amsdu` (`feature_caps` bits 8 and 1) are therefore board candidates for a hand-written
init config. Cached TX needs no PSRAM on the C3: libpp sets up the cache buffers with
`esf_buf_setup_static`, which allocates dynamically.

**Held (private); see coordinator.** 18 bodies (names not tracked). No cases or proofs are written for
them; any board reach comes from ordinary traffic only.

**FTM callbacks.** `ftm_record_t1t4_cb`, `ftm_set_t1t4_cb` and `ieee80211_ftm_measurement_txcb` stay
candidates. libpp calls `ftm_record_t1t4_cb` only through `wDev_ftm_record_t1t4`, from `lmac_record_txtime`,
and only after `ftm_get_resp_session_for_peer` finds a responder session. The only code that fills a
responder session slot is `ftm_add_resp_session`. Desk A2 withdrew that body's disposition, because its
gate is the FTM-responder `feature_caps` bit, which is in domain. So all three are board candidates for a
measured SoftAP built with a hand-written init config that sets the responder bit, ranged by our peer C3.
`public_recv_action_ftm_req` is entered by any received FTM request, before its responder check.

**The rest** (84 bodies) go to the coordinator as board proposals. Twelve are ROM-bound and need an
override round. The others need ordinary routes: public API variants (including a hand-written init
config), our own hostapd AP, a SoftAP with our own stations, and two of our C3s.
## Round apiq2 (2026-12-20): encrypted ESP-NOW to a PMF-joined receiver, scenarios s and r

**Setup.** As in apiq, with one change: before ESP-NOW starts, the measured receiver (scenario s)
joins the rig's own hostapd AP (`security_ap` profile `wpa3-sae`: SAE, PMF required, channel 1,
per-round random SSID and passphrase). The PMK, LMK, passphrase, hostapd config and logs were
deleted after the round. The sender (scenario r, retail image) and the TX caps are the same as in
apiq. Both boards' images were read back before the first flash, then restored and read back
afterwards.

**Result.** Retail and source both passed, and each received 60 frames. The first attempt that
day failed the SAE join on both images and promoted nothing. The rerun is this round.

**Promotions.** `promote` moved 1 body from candidate to whole: `ieee80211_decrypt_espnow_pkt`,
from `sta_recv_mgmt`. With the station associated under PMF, encrypted ESP-NOW frames take this
path.

README counts: libnet80211 whole 879 / candidate 343; total whole 2,793 / candidate 5,526.


## Rounds apif-e and apif-b (2026-12-20): mesh scenarios e and b with libnet80211 coverage

**Setup.** Two of our own C3 boards on channel 1, with TX capped at 10 dBm and read back on both.
The peer board runs `targets/esp32c3/wifi-peer` (retail image) and is the fixed root. The mesh ID,
mesh-AP password and nonexistent router SSID are random per round and were deleted after it. The
earlier mesh rounds a to f instrumented libmesh only. These runs instrument libnet80211 on the
measured board. Both boards' images were read back before the first flash, then
restored and read back afterwards.

- **e (round F1):** both boards are fixed roots of the same mesh ID. The measured board toggles
  root-conflict permission and asks to waive its root role. As a fixed root, the stack refuses the
  request with `0x4016`. Retail and source both passed. No candidate was entered, because a fixed
  root never scans for a parent.
- **b:** the measured board is the child of the peer's fixed root. Data flows both ways. The root
  then leaves gracefully for 25 s, and later it resets. The child rejoins each time. Retail and
  source both passed.

**Promotions.** From b, `promote` moved 20 bodies from candidate to whole:
- through the mesh parent search: `esp_mesh_is_roots_found`, `wifi_mesh_is_roots_found_progress`
  and the three `esp_wifi_scan_sort_*` bodies;
- through association and SA Query timers: `ieee80211_assoc`, `cnx_assoc_timeout(_process)`,
  `ieee80211_sta_try_sa_query`, `ieee80211_sta_sa_query_timeout`, `sta_try_sa_query(_process)`,
  `sta_sa_query_timeout` and `sta_sa_query_process_timeout`;
- through wake-null sends: `ieee80211_send_wake_null` and `send_wake_null_timeout(_process)`;
- through control-frame receive: `sta_recv_ctl`, `ieee80211_recv_bar` and
  `ieee80211_process_bar_info`.

The scan-sort bodies were reached by ordinary mesh scanning only.

README counts: libnet80211 whole 899 / candidate 323; total whole 2,813 / candidate 5,506.


## Rounds apif-u and apif-w (2026-12-20): mesh channel switch, scenarios u and w

The conditions are the same as in apif-e/b, and the switches use channels 1 and 6 only.

- **u (round F2):** the measured board is the child (allow_channel_switch on). It asks the peer's
  fixed root to switch the mesh 1→6→1. The root switched to 6 (`esp_mesh_switch_channel` returned
  0). The child lost its parent instead of following and stayed on channel 1, so the request to
  switch back failed (no parent). Retail and source both passed. It reached no new candidates; the
  mesh-scan bodies it reached were already promoted from b.
- **w (the coordinator's "a + root channel switch"):** the measured board is the fixed root. The
  peer is its child, built with `C3_PEER_MESH_FOLLOW`. The root sets a 1000 ms mesh beacon interval
  and reads it back as 1000. It then switches the mesh 1→6→1. The child followed both moves, with
  3/3 pongs after each. Retail and source both passed.

**Promotions.** From w, `promote` moved 3 bodies from candidate to whole:
- `esp_mesh_switch_channel_internal`;
- `wifi_mesh_switch_channel_progress`;
- `ieee80211_add_csa`.

README counts: libnet80211 whole 902 / candidate 320; total whole 2,816 / candidate 5,503.


## Round apif-v (2026-12-20): mesh duty signaling under power save, scenario v

**Setup.** The conditions are the same as in apif-e/b, but both boards run mesh power save. The
peer (fixed root) requests a device duty of 25. The measured board, its child, also requests a
duty of 25. It then signals its own duty with `esp_mesh_ps_duty_signaling(3)` three times, sending
non-blocking requests and pings between idle stretches.

The first attempt blocked the child in a `MESH_TOS_P2P` `esp_mesh_send` under PS, which is the
behaviour scenario g documents. That attempt was stopped, and both boards were restored and read
back. In the rerun, the non-blocking default-TOS sends all returned `0x4008`, so the root never
received the request to signal its duty. Retail and source both passed.

**Promotions.** `promote` moved 1 body from candidate to whole:
`ieee80211_public_action_send_mesh_awake`, from the child's own duty signaling.
`ieee80211_public_action_recv_mesh_awake` was not entered and stays a candidate.

README counts: libnet80211 whole 903 / candidate 319; total whole 2,817 / candidate 5,502.


## Round apif-x (2026-12-20): self-organised mesh, the F1 redesign, scenario x

**Setup.** Both boards are self-organised with the same mesh ID: no fixed root, and root conflicts
allowed. The mesh router is the rig's own hostapd WPA2 AP (`security_ap` profile `wpa2-plain`,
channel 1, per-round random SSID and passphrase). Its config, log and keys were deleted after the
round. The peer runs `wifi-peer` with `C3_PEER_MESH_SELF`. The other conditions are those of
apif-e/b.

**Result.** The peer was elected root, and the measured board joined as its child. At the child's
request the root waived its role (vote 0.9, err 0). The child then disconnected and reconnected to
its parent (`esp_mesh_disconnect`/`esp_mesh_connect`). Retail and source both passed.

**Promotions.** None. These bodies were not entered and stay candidates:
- `esp_wifi_vnd_roots_set` and `wifi_mesh_roots_ie_set_progress`;
- `esp_mesh_set_parent_candidate` and `wifi_mesh_parent_candidate_set_progress`;
- `_cnx_start_connect_without_scan`.


## Round apiy (2026-12-20): public-API variants, scenario y (board queue item 3)

**Setup.** One C3 board and the rig's own NetworkManager AP, as in apip. The board runs, in order:
1. a statistics dump (`WIFI_STATIS_RXTX`);
2. country code US with 802.11d;
3. default scan parameters;
4. a scan for the AP's BSSID;
5. vendor IEs in probe and association requests, with an active scan and a join;
6. max-modem PS with listen interval 3;
7. the LR bit on the STA, then ESP-NOW unicast to the AP's BSSID;
8. APSTA with a beacon vendor IE, the LR bit on the SoftAP, and an encrypted ESP-NOW peer on the AP
   interface (PMK and LMK from the per-round PSK);
9. fast reconnect with BSSID and channel set, then the AP brought down before a last connect and
   brought back.

**Result.** Retail and source both passed. Joins use one retry, and some did not complete: retail
joined 3 of 6, source 2 of 6. The BSSID-fixed fast connects did not join on either image. The source
image ran the ESP-NOW unicast step; the retail image did not.

**Promotions.** `promote` moved 6 bodies from candidate to whole:
- `esp_wifi_vnd_lora_enable` and `ieee80211_add_ie_vendor_esp_head`;
- `wl_is_ap_no_lr`;
- `wifi_ap_pmf_enabled`, from `mt_set_lmk_impl`;
- `scan_add_bssid`;
- `dbg_hmac_rxtx_statis_dump`.

README counts: libnet80211 whole 909 / candidate 313; total whole 2,823 / candidate 5,496.


## Round apiz1 (2026-12-21): A-MSDU TX and BSS max idle from a hand-written config, scenario z1 (board queue item 1)

**Setup.** One C3 board and the rig's own hostapd AP (`security_ap` profile `wpa2-plain`: WPA2-PSK/CCMP,
HT, WMM, channel 1, per-round random SSID and passphrase). Board TX is capped at 10 dBm and read back
after every Wi-Fi start. Wi-Fi is re-initialised between phases from hand-written public
`wifi_init_config_t` fields (the 2026-12-18 and 2026-12-20 rulings):
1. **Default config** (as booted): join, an uplink burst of 200 frames to the AP, 2 s of AP-to-board
   frames, leave.
2. **A-MSDU TX:** `amsdu_tx_enable = 1`, `ampdu_tx_enable = 0` (review 54's node premise),
   `cache_tx_buf_num = 16` and `feature_caps |= 1<<1`. Join, 384 uplink frames in back-to-back bursts
   (50-byte and 414-byte frames), AP traffic, a statistics dump, leave.
3. **BSS max idle:** `feature_caps |= 1<<8`. The driver restarts hostapd with `bss_max_idle=1`
   (`ap_max_inactivity=15`); the board joins and stays idle for 45 s. Then the same again with
   `bss_max_idle=2` (protected keep-alive).

Uplink frames go through `esp_wifi_internal_tx` with the local experimental EtherType 0x88b5, as in
rounds n and o. The passphrase, hostapd config and log were deleted after the round. The board's image
was read back before the first flash, then restored and read back afterwards.

**Result.** Retail and source both passed. All four joins completed on both images, and neither
image was disconnected while idle.

**Promotions.** `promote` moved 5 bodies from candidate to whole:
- `ieee80211_encap_amsdu` (from `ieee80211_output_process`) and `ieee80211_amsdu_send_check` (from
  `ieee80211_encap_amsdu`);
- `ieee80211_add_bss_max_idle` (from `ieee80211_assoc_req_construct`),
  `ieee80211_set_bss_max_idle_period` (from `sta_recv_assoc`) and `ieee80211_encap_keep_alive_data`
  (from `ieee80211_pm_tx_null_process`).

The other A-MSDU helpers (`ieee80211_amsdu_length_check`, `_encap_check`, `_adjust_head`,
`_adjust_last_length`) were not entered: no frame passed `send_check` on this rig, so nothing was
aggregated.

**FTM (item 1 F1–F3): not run.** With ESP-IDF's default sdkconfig, `wifi_init.c` defines a strong
`ieee80211_ftm_attach` stub (`#ifndef CONFIG_ESP_WIFI_FTM_ENABLE`) that overrides the archive's weak
definition, so the FTM action handlers are never registered. The default image links none of
`public_recv_action_ftm_req`, `ftm_create_responder_session` or `ftm_send_initial_resp`.
`esp_wifi_ftm_initiate_session` does not link either: its chain reaches `ftm_get_phy_comp`, which needs the
`est_PHY_*` calibration globals that `ftm_load_calibration.c` defines only under the same option.
Setting the `feature_caps` bits cannot change either fact. A default-image initiator round (scenario z2,
feature_caps bit 2) failed to link the retail image on the `est_PHY_*` references. The coordinator's
2026-12-21 ruling ("the FTM initiator API does not link in a default build") makes every FTM body
`disabled-by-esp-idf`, with no further FTM rounds.


## Round apiz1r (2026-12-21): the ROM override list on ordinary STA traffic, scenario z1 (board queue item 2)

**Setup.** Scenario z1 and the conditions of round apiz1, with the source image built with
`C3_ROM_OVERRIDE`, `C3_ROM_OVERRIDE_TABLES=rom` and `C3_ROM_OVERRIDE_ONLY` set to the 11 queue-item-2 bodies.
Under the 2026-12-18 caller-set ruling, this image is the caller set for ROM-bound bodies.
`ieee80211_search_node` is the twelfth body on the list. `rom_override.py` refuses to override it because
its ROM-equivalence pair is still pending (rom-equiv-triage-04), so it stays on mask ROM and was not
measured. `romov_reach.py` pooled the source run's coverage into `reached.json`. The override image's
linked-C coverage is not shipped and gives no receipt.

**Result.** Retail and source both passed, and all four joins completed on both images.

**Promotions.** `promote` moved 8 bodies from candidate to whole (method `override`; the run is
registered in `rom_override.REACHED` and `reach_receipts.OVERRIDE_RUNS`):
- `chm_is_at_home_channel`, from `ieee80211_mgmt_output`;
- `ieee80211_align_eb` and `ieee80211_crypto_encap`, from `ieee80211_encap_esfbuf`;
- `ieee80211_copy_eb_header` and `ieee80211_recycle_cache_eb`, from `ieee80211_output_process`;
- `ieee80211_gettid`, from `sta_input`;
- `ieee80211_set_tx_desc` and `ieee80211_set_tx_pti`, from `ieee80211_send_probereq`.

These were not entered and stay candidates: `ieee80211_is_tx_allowed`, `ieee80211_output_pending_eb` and
`wifi_is_started`.

README counts: libnet80211 whole 922 / candidate 300; total whole 2,836 / candidate 5,483.


## FTM re-audit after the attach-stub ruling (2026-12-21, pp-desk-4b)

Under the coordinator's ruling of 2026-12-21, ESP-IDF's `wifi_init.c` replaces `ieee80211_ftm_attach`
and `ftm_initiator_cleanup` with stubs unless `CONFIG_ESP_WIFI_FTM_ENABLE` is set. The FTM entries were
re-audited on that basis. Method and per-entry basis: `../libpp/desk-4-ftm-audit.json` and
`../libpp/README-desk-4.md` (desk 4b).

**Changes to `dispositions.json`:**
- **18 of desk A2's 21 FTM withdrawals return to `bodies` as disabled-by-esp-idf.** They are
  reachable only through what the real attach installs, or through a responder session that only
  the attach's handler creates.
- **`cnx_is_any_node_connected`, `ftm_initiator_offchan_negotiate_sess` and `ftm_request_timeout`
  stay withdrawn.** They are board candidates under `esp_wifi_ftm_initiate_session` with
  hand-written `feature_caps` bit 2.
- **Four candidates are added as disabled-by-esp-idf:** `ftm_record_t1t4_cb`, `ftm_set_t1t4_cb`,
  `ieee80211_ftm_measurement_txcb` and `public_recv_action_ftm_req`.

**Whole entries.** 11 whole FTM entries are attach-only; the audit lists them in
`whole_but_attach_only`. The initiator API set stays in domain. The ledger is unchanged.

**2026-12-21, later: the FTM initiator API does not link in a default build.** Under that ruling,
`cnx_is_any_node_connected`, `ftm_initiator_offchan_negotiate_sess` and `ftm_request_timeout` move
from `withdrawn` to `bodies` as disabled-by-esp-idf. No FTM entry remains withdrawn, and the whole
entries are unchanged.
## Round apiz3 (2026-12-21): random-MAC STA, a smartconfig scan, and the FTM feature_caps bits on traffic, scenario z3 (board queue item 3)

**Setup.** One C3 board and the rig's own hostapd AP (`security_ap` profile `wpa2-plain` with
`bss_transition=1`, channel 1, per-round random SSID and passphrase). Board TX is capped at 10 dBm and read
back after every Wi-Fi start. Wi-Fi is re-initialised from hand-written public `wifi_init_config_t` fields:
- **F (folded libpp route):** `feature_caps |= (1<<2)|(1<<3)`, with no FTM API call (all FTM bodies are
  `disabled-by-esp-idf` under the 2026-12-21 ruling). The board joins and sends 70 uplink frames. The host
  sends a BSS Transition Management request (`hostapd_cli bss_tm_req`, a unicast WNM action frame) and
  4 s of AP-to-board frames. Then the board leaves.
- **A (random-MAC STA):** `privacy_enhancements = 1`, `rmac_auto_reset_int = 1`.
  1. Join, 20 uplink frames, leave.
  2. Rejoin.
  3. A manual country of channel 1 only, so every scan and sniffer hop stays on channel 1. Then
     `esp_smartconfig_start` (ESPTOUCH, no phone) until its first scan is done, then
     `esp_smartconfig_stop`. Counts only.
  4. The 1 h reset is skipped: round apij covered it.

**Coverage.** libnet80211 plus libpp shards 1, 7 and 8 (`libpp.a@1/8;@7/8;@8/8`). A second run of the same
scenario covered libpp shards 4 and 5 (round apiz3b, below).

**Result.** Retail and source both passed. All three joins completed on both images. Smartconfig reported
its first scan done.

**Promotions.** `promote` moved 5 bodies from candidate to whole:
- libnet80211:
  - `is_valid_sta_mac` and `wifi_check_and_handle_rmac_timer_pending`, from `wifi_connect_process`;
  - `scan_done_restore_mac_wrapper`, from `scan_done`.
- libpp:
  - `wDev_record_ftm_data`, from `wDev_ProcessRxSucData`;
  - `wDev_record_ftm_data_local`, from `wDev_record_ftm_data`.

The other targets of the folded route were not entered in apiz3, because they were not in the
instrumented libpp shards.


## Round apiz3b (2026-12-21): scenario z3 rerun for libpp coverage shards 4 and 5

**Setup.** As apiz3, with coverage of libnet80211 plus libpp shards 4 and 5. Retail and source both
passed, and all three joins completed on both images.

**Promotions.** `promote` moved 2 libpp bodies from candidate to whole:
- `hal_mac_ftm_get_t3`, from `wDev_record_ftm_data_local`: a received unicast frame with `feature_caps`
  bit 2 set;
- `lmac_record_txtime`, from `lmacTxDone`: an uplink TX completion with bit 3 set.

`wDev_ftm_record_t2t3` (shard 4) was not entered. It needs a received FTM frame, which takes a peer built
with the FTM option (a later two-board round).

README counts: libnet80211 whole 925 / candidate 297; libpp whole 592 / candidate 328; total whole 2,843 / candidate 5,476.


## Rounds apiz4a and apiz4b (2026-12-21): hostapd profiles and the desk-b routes, scenario z4 (board queue item 4)

**Setup.** One C3 board and the rig's own hostapd AP on channel 1, with a per-round random SSID and
passphrase. Board TX is capped at 10 dBm and read back after every Wi-Fi start. Before each step the driver
rewrites the hostapd config and restarts hostapd. The steps, in order:
1. WEP-104 shared-key authentication.
2. SAE (PMF required) with `transition_disable=0x02`.
3. WPA-PSK with no local passphrase and `wpa_psk_radius=3`, against an unreachable RADIUS server on
   127.0.0.1. This gives a handshake timeout.
4. `ieee80211d=1` with `spectrum_mgmt_required=1`.
5. `wpa_group_rekey=10`, connected for 35 s.
6. Pre-11n vendor HT capability and information elements, via `vendor_elements`.
7. `ht_capab=[HT40+]` with `obss_interval=10`, brief.
8. An open AP with a well-formed WAPI element (ID 68).
9. A plain open AP: join, max-modem PS, a passive scan started during another, and
   `esp_wifi_set_dynamic_cs`.
10. APSTA while the host asks hostapd to `chan_switch` 1→6→1. On this card `hostapd_cli chan_switch`
    returned FAIL every time, both with and without HT (rig gap). The AP and the board stayed on channel 1.
11. APSTA with a manual country of channels 1–5, then a SoftAP config on channel 6.
12. A PMF-required WPA2 AP.

The OWE transition pair is not run: the card allows one AP interface (rig gap, coordinator 2026-12-21).
There were no injected or crafted frames, and scans were passive on channel 1. The passphrase, RADIUS
secret, hostapd config and log were deleted after each round.

- **apiz4a (first version):** in the PMF step, the board did not notice the hostapd restart within 30 s.
  The reset step was not reached.
- **apiz4b (PMF step reordered):**
  1. Join.
  2. A board reset without deauthentication (`esp_rom_software_reset_system`). The first boot's coverage
     table is printed before the reset and pooled with the second boot's.
  3. A rejoin after the reboot.
  4. A hostapd restart while associated (the board disconnected).
  5. A last join.

**Result.** Retail and source passed in both rounds. Every join completed on both images except the RADIUS
step, which timed out by design.

**Promotions.** `promote` moved 15 bodies from candidate to whole:
- From apiz4a:
  - `sta_auth_shared` and `update_cs_thres`, from `sta_recv_mgmt`;
  - `ieee80211_alloc_challenge`, from `sta_auth_shared`;
  - `ieee80211_handshake` and `cnx_handshake_timeout_process` (from `ieee80211_handshake`), and
    `cnx_handshake_timeout`;
  - `ieee80211_get_key`, from `sta_eapol_txdone_cb`;
  - `esp_wifi_enable_sae_pk_only_mode_internal`, from `wpa_supplicant_transition_disable`;
  - `ieee80211_parse_wapi`, from `scan_profile_check`;
  - three more bodies, reach only, by ordinary traffic from our own AP (held (private); see
    coordinator).
- From apiz4b:
  - `sta_assoc_comeback`;
  - `ieee80211_sta_retry_assoc` and `sta_retry_assoc`, from the rejoin after the reset without
    deauthentication.

README counts: libnet80211 whole 940 / candidate 282; total whole 2,858 / candidate 5,461.

## Triage P1: unintegrated-bodies sources in coverage images (2026-12-21, n80-integrate)

**Correction to desk A E and the triage P1 rows.** The sources in `tools/unintegrated-bodies.txt`
(including `candidates/parallel-rate/` and `oracle/rv32/candidates/`) were linked: since 2026-11-27,
`targets/esp32c3/baseline/CMakeLists.txt` compiles every row into the removal build, edits the retail
body out of the archive and pins the symbol. What they lacked was coverage. `integration.cmake`'s
`C3_COVERAGE` pass runs before those rows are added and matches only `C3_RATE_SOURCE_DIR` paths, so
no board image instrumented them. When rounds apip and apiy reached them, our C ran, but no `COVER`
line recorded it.

**Fix.** Each row's path is now normalised, and the row is instrumented under the same
`coverage_sources.py` selection as other bodies. Images built without `C3_COVERAGE` compile the same
sources as before.

**Check.** Coverage builds of scenarios y and p were made at `ae8b37a3` and with the fix (no board
run). In both, each of the five P1 bodies that the scenario links comes from `libmain.a` (its own
`.c.obj`). At `ae8b37a3` none of them calls `__cyg_profile_func_enter`. With the fix, all five do:
- scenario y: `ieee80211_add_ie_vendor_esp_now`, `ieee80211_regdomain_get_country_info`,
  `scan_set_max_offchan_duration` and `wifi_nvs_get_sta_listen_interval`;
- scenario p: `esp_wifi_sta_get_negotiated_phymode_local`.

The scenario y and p builds show no difference between the two in placement (0 misplaced),
ownership (`link_owners` retail_owned 0) or `graded_built_audit` (0 findings).

**The other parallel-rate bodies** (`esp_wifi_internal_get_fix_rate`, `ftm_map_bw_param_to_phybw`,
`ieee80211_iserp_rateset`, `ieee80211_set_user_sup_rate`, `phymode2str`) link in neither image, so
nothing calls them there. The fix covers them in any image that links them. Their reach still needs
a workload that calls them.

**Next.** Rerun apiy steps 2, 3, 6 and 7 and apip step 3 on a coverage image built at or after
this commit.

## Round apiz5 (2026-12-21): the board's SoftAP with our own stations, scenario z5 (board queue item 5)

**Setup.** Two of our own C3 boards and the rig card; there is no rig AP. The measured board runs its own
SoftAP on channel 1, with a per-round random SSID and passphrase and at most 2 stations. The peer C3 runs
`targets/esp32c3/wifi-peer` with the new option `C3_PEER_STA_RELAY` (a retail image). It is a station of the
SoftAP with the LR protocol bit on, rejoins whenever it is dropped, and sends a frame every 200 ms to the rig
card through the SoftAP. The rig card joins as a station with nmcli: its permanent MAC, a saved-nowhere
profile deleted after each step. The steps:
1. WPA2. Both stations join, and the peer's frames to the rig card are relayed for 10 s.
2. The rig card rejoins with NetworkManager power save on, and the SoftAP sends it a 200-frame downlink
   burst.
3. The SoftAP turns WPA3-SAE (PMF required). The peer and the rig card join with SAE.
4. WPA2 with the LR bit on the SoftAP. The peer rejoins with LR on both ends and gets a downlink.

TX was capped at 10 dBm and read back on both boards. The rig card's radio was set to 10 dBm (reported
3 dBm) and restored to auto. The passphrase was deleted after the round. Both boards' images were read back
before the first flash, then restored and read back afterwards.

**Result.** Retail and source both passed. Every join completed on both images.

**Promotions.** `promote` moved 2 bodies from candidate to whole:
- `ieee80211_setup_lr_rates`, from `recv_assoc`;
- one more body, reach only, by ordinary traffic from our own power-save station (held (private); see
  coordinator).

The SoftAP power-save buffering bodies that ran here (`ieee80211_psq_is_buff_pkt`, `ieee80211_set_tim`,
`ieee80211_hostapd_ps_txcb`) were already whole. The other `ieee80211_psq_*` candidates were not entered.


## Round apiz6 (2026-12-21): CSI from a hand-written config, scenario z6 (board queue item 6)

**Setup.** One C3 board and the rig's own hostapd AP (`wpa2-plain`, channel 1, per-round random SSID and
passphrase). Board TX is capped at 10 dBm and read back. Wi-Fi is re-initialised with `csi_enable = 1`, then:
1. The CSI config and receive callback are set and CSI is turned on. The callback only counts; no CSI data
   is kept or printed.
2. The board joins, sends 50 uplink frames, and receives 4 s of AP-to-board frames.
3. CSI is turned off. A second config with manual scaling is set, and CSI is turned on and off again.
4. The board leaves.

The passphrase, hostapd config and log were deleted after the round. The board's image was read back before
the first flash, then restored and read back afterwards.

**Result.** Retail and source both passed, and the join completed on both images. Callback counts were
about 1,100 per image.

**Promotions.** `promote` moved 2 bodies from candidate to whole, both from `ieee80211_ioctl_process`:
`wifi_set_csi` and `wifi_csi_set_config`. These are two of the 27 entries in `dispositions.json`'s
`withdrawn` group (CSI).

README counts: libnet80211 whole 944 / candidate 278; total whole 2,862 / candidate 5,457.


## Round apiz7 (2026-12-21): n80-triage Q1 phases S, H, W and B, scenario z7

**Setup.** One C3 board and the rig's own hostapd AP on channel 1, with a per-round random SSID and
passphrase. Board TX is capped at 10 dBm and read back after every Wi-Fi start. The image is built from
origin/main and includes the coverage-instrumentation fix (ddfd0dd1). The phases:
- **S:** default config. A normal-priority task streams uplink frames while three passive scans of channels
  1 and 6 run with a 30 ms home-channel dwell.
- **H:** hostapd with `ieee80211d=1`, `ieee80211h=1` and `spectrum_mgmt_required=1`; the board joins.
- **W:** hostapd SAE; one join with a wrong (throwaway) passphrase. The board did not join and was
  disconnected.
- **B:** APSTA. The station joins, then the board sets a manual country of US channels 1–5 and a SoftAP config
  on channel 6. The SoftAP stayed on channel 1.

Q1 phase A (A-MSDU with a high-priority sender) is left out by coordinator decision (2026-12-21). Phase C is
round apiz6. The passphrases, hostapd config and log were deleted after the round. The board's image was read
back before the first flash, then restored and read back afterwards.

**Result.** Retail and source both passed.

**Promotions.** `promote` moved 4 bodies from candidate to whole:
- `wifi_nvs_get_sta_listen_interval`, from `pm_scale_listen_interval`;
- `ieee80211_regdomain_get_country_info`, from `wifi_set_country`. This body and the previous one were
  linked but uninstrumented before ddfd0dd1.
- `band2str`, from `wifi_softap_set_config`;
- 1 held body reached (reach-only), by ordinary traffic from our own AP. It stays held for cases and proofs.

Not entered: `ieee80211_scan_inter_chan`, `scan_inter_channel_timeout`, `ieee80211_add_supportedchannels`,
`ieee80211_auth`, `cnx_auth_timeout` and `cnx_auth_timeout_process`.


## Round apiz7r (2026-12-21): n80-triage Q1r, scenario z7 on the ROM-override image

**Setup.** Round apiz7's scenario and conditions. The source image is built with `C3_ROM_OVERRIDE`,
`C3_ROM_OVERRIDE_ONLY` set to `wifi_is_started`, `ieee80211_is_tx_allowed` and `ieee80211_output_pending_eb`,
and `C3_ROM_OVERRIDE_TABLES=c`.

**ELF precheck.** I checked the override ELF before flashing:
- With `tables=rom`, `net80211_funcs` keeps the ROM addresses. The C `wifi_is_started` and
  `ieee80211_is_tx_allowed` were not linked at all: they have no flash caller.
- With `tables=c`, `net80211_funcs_init` stores the C addresses of all three bodies. That is the image this
  round ran.

`romov_reach.py` pooled the source run's coverage into `reached.json`. The override image's linked-C
coverage is not shipped and gives no receipt.

**Result.** Retail and source both passed.

**Promotions.** `promote` moved 2 bodies from candidate to whole (method `override`; the run is registered in
`rom_override.REACHED` and `reach_receipts.OVERRIDE_RUNS`). Both were called from mask ROM through the C slot:
- `wifi_is_started`, from ROM address 0x40043d28;
- `ieee80211_is_tx_allowed`, from ROM address 0x40043d9a.

`ieee80211_output_pending_eb` was not entered.

README counts: libnet80211 whole 951 / candidate 271; total whole 2,869 / candidate 5,450.


## Round apiz8 (2026-12-21): n80-triage Q2, the board's SoftAP with two C3 stations, scenario z8

**Setup.** Three of our own C3 boards; there is no rig AP. The measured board runs its own SoftAP on channel 1:
WPA2-PSK with PMF required, the LR protocol bit, at most 4 stations, and the default AP netif attached. The
SSID and passphrase are per-round random. Two peer C3 stations run `wifi-peer` with `C3_PEER_STA_RELAY` (retail
images; LR bit on, PMF capable). Each sends a frame every 200 ms to the other through the SoftAP. The lead
(`C3_PEER_Q2_LEAD`) also:
- sends every fifth frame to the broadcast address;
- sends 10 ESP-NOW frames to the SoftAP 5 s after joining;
- runs max-modem power save with listen interval 10;
- resets without deauthentication 75 s after joining, then rejoins.

The SoftAP queued a 300-frame downlink to the sleeping lead. The queue accepted 15 and refused 285.

Q2's A-MSDU sender on the lead (`amsdu_tx_enable` with a `configMAX_PRIORITIES - 1` task) is left out by
coordinator decision after the z7 safety stop. The two A-MSDU receive bodies Q2 targeted therefore stay
candidates.

TX was capped at 10 dBm and read back on all three boards. The passphrase was deleted after the round. All three
boards' images were read back before the first flash, then restored and read back afterwards.

**Result.** Retail and source both passed. Both stations joined, the lead rejoined after its reset, and the
boards logged no asserts or panics.

**Promotions.** `promote` moved 1 body from candidate to whole: `ieee80211_output`, from `hostap_deliver_data`.

Not entered:
- the power-save queue bodies Q2 targeted (the downlink burst was mostly refused at the queue);
- `ieee80211_is_action_category_robust` (hostap copy) and `ieee80211_is_robust_mgmt_frm`;
- `ieee80211_decap_amsdu` and `ieee80211_decap1`.

README counts: libnet80211 whole 952 / candidate 270; total whole 2,870 / candidate 5,449.


## Rounds m1-m4 (2026-12-21/22): n80-triage Q3 mesh follow-ups

**Setup.** Two of our own C3 boards on channel 1, with TX capped at 10 dBm and read back on both. The mesh ID,
mesh-AP password and router SSID are per-round random. The peer runs `wifi-peer` (retail image). Both boards'
images were read back before the first flash, then restored and read back afterwards. Retail and source behaved
the same in every round, and no board logged an assert or panic.

- **m1 (apif-v with the roles swapped).** This board is the fixed root, with mesh PS; the peer child requests
  duty 25. The root asked the child three times to signal its duty. The child signalled (`err=0`, source run),
  but `ieee80211_public_action_recv_mesh_awake` was not entered on the root. No promotion.
- **m2.** The peer is a fixed root with mesh PS, and this board a child without mesh PS. The child never found
  the parent in 90 s, on either image (a PS mesh does not take a non-PS child here). No promotion.
- **m3 (apif-x follow-up).** A self-organised pair with the rig's hostapd router. The peer was elected root.
  The board asked it to waive (the first attempt's non-blocking request failed with 0x4008; the rerun used the
  blocking P2P send, as x does). The board was still not root after 60 s, so the fix/release step did not run.
  No promotion.
- **m4 (apif-b follow-up), round `apim4`.**
  - Setup: both mesh configs carry the rig AP's locally administered BSSID as router BSSID; no AP was up. The
    first attempt, with the BSSID on the board only, never formed. The peer got a matching option,
    `C3_PEER_MESH_ROUTER_BSSID`.
  - Steps: the board joined as the child of the peer's fixed root and asked the root to reset. It then sent a
    non-blocking packet every 50 ms for 20 s across the reset (none was accepted) and rejoined after the root
    came back.
  - Promotions: `promote` moved 3 bodies from candidate to whole: `ieee80211_auth` (from
    `ieee80211_timer_do_process`), `cnx_auth_timeout` (timer) and `cnx_auth_timeout_process` (from
    `ieee80211_auth`).
  - Not entered: `get_wifi_internal_state` and `_cnx_start_connect_without_scan`.

M5 (three boards, lowest priority) was not run.

README counts: libnet80211 whole 955 / candidate 267; total whole 2,873 / candidate 5,446.


## Rounds apiy2 and apip2 (2026-12-22): scenarios y and p rerun on the coverage-instrumentation fix

**Setup.** Scenarios y and p unchanged, with their conditions as in rounds apiy and apip. The images are
rebuilt from origin/main with ddfd0dd1, which instruments bodies that apiy and apip linked but could not
measure. Retail and source passed in both rounds.

**Promotions.** `promote` moved 3 bodies from candidate to whole:
- from apiy2:
  - `scan_set_max_offchan_duration`, from `scan_set_default_params`;
  - `ieee80211_add_ie_vendor_esp_now`, from `ieee80211_alloc_action_vendor_spec`;
- from apip2: `esp_wifi_sta_get_negotiated_phymode_local`, from `wifi_ipc_process`.

The other two bodies the fix made visible were promoted in round apiz7.


## Round apiz9 (2026-12-22): n80-triage Q4 attempt, OWE transition from two of our devices, scenario z9

**Setup.** Two of our own devices plus the rig card, on channel 1:
- The rig's hostapd runs an OWE BSS. `owe_transition_ssid` and `owe_transition_bssid` name the peer's open
  BSS.
- The peer C3 (`wifi-peer` `C3_PEER_OWE_OPEN`) runs an open SoftAP. Its beacons and probe responses carry a
  standard OWE Transition Mode element (OUI 50:6F:9A, type 0x1C) naming the hostapd BSS, set through
  `esp_wifi_set_vendor_ie`. The coordinator ruled this peer configuration, not injection.

**Result.** The board's passive scan saw both of our BSSes: OWE (authmode 9) and open.
- A plain open join of the open SSID worked.
- Both joins of the open SSID with `owe_enabled` ended in "no suitable AP", on both images. A first try with
  the OWE joins only gave the same result.
- No candidate was entered: `scan_owe_pref_chan` and `cnx_owe_resync_data` stay candidates. This is recorded
  as an attempt (coordinator 2026-12-22).

README counts: libnet80211 whole 958 / candidate 264; total whole 2,876 / candidate 5,443.

## Board round apiqs1 (QUEUE-2 S1): 4 bodies whole (2026-12-22)

S1 of `QUEUE-2.md`, run as probe scenario `qs1` with wifi-peer `C3_PEER_S1`. The board's own SoftAP runs on
channel 1 with WPA3-SAE and PMF required. One of our C3 stations joins with SAE and enters max-modem power
save 10 s later. It sends nothing, and 45 s after joining it resets without deauthentication and rejoins.
The board sends with `esp_wifi_internal_tx` on the AP interface (the z8 precedent), in four steps:
- unicast to the dozing station until the first refusal: 15 accepted, then 0x101;
- one broadcast frame;
- 3 s later, broadcast until the first refusal: 16 accepted, then 0x101;
- one unicast frame.

There is no A-MSDU sender. Retail and source passed with the same counts. TX was 10 dBm, read back on both
boards, and both boards were restored and read back. Evidence: `apiqs1-20261222T024034/`.

**Promoted candidate → whole (4):**
- `ieee80211_psq_find_max_bss`, `ieee80211_psq_drop_one_pkt` and `ieee80211_psq_send_one_pkt` (caller
  `ieee80211_psq_is_buff_pkt`);
- `ieee80211_psq_take_head` (first recorded caller `ieee80211_psq_drop_one_pkt`).

**Not entered:** `ieee80211_is_robust_mgmt_frm`. The station's rejoin went through the SoftAP's SAE
reauthentication ("WPA3 SAE … start reauthentication" in the board log), and no SA Query lines were logged.
`wifi_send_mgmt_frame` ran (first recorded caller `ieee80211_ioctl_process`), but the PMF-node arm at +0x1c8
was not shown.

## Board rounds apiqs4a, apiqs4a2 and apiqs4b (QUEUE-2 S4): 2 bodies whole (2026-12-22)

These are S4 of `QUEUE-2.md`: probe scenarios `qs4a`/`qs4b` with wifi-peer `C3_PEER_MESH_BI1000` and the
`c3m duty30` / `c3m deauth` commands. Our hostapd AP (wpa2-plain, channel 1, the bench card at its floor)
is the mesh router. TX was 10 dBm, read back on both boards. Both boards were restored and read back after
every round.

- **apiqs4a** (`apiqs4a-20261222T025106/`) ran A1–A3. The peer is the fixed root, connected to the router,
  and beacons at 1000 TU. The board is its child.
  - A2: the root's `esp_mesh_ps_duty_signaling(1)` returned 0 for 30 of 30 calls (mesh PS off).
  - A3: the cue went out as a blocking send, the root deauthenticated the child each time, and the
    child's 30 non-blocking sends that followed were all refused.
- **apiqs4a2** (`apiqs4a2-20261222T032411/`) repeated A1–A3 with A3 reworked: 15 non-blocking sends, a
  non-blocking cue, then 15 more. Every non-blocking `esp_mesh_send` to the root (default TOS) returned
  `ESP_ERR_MESH_ARGUMENT` (0x4008), so the cue never reached the root and no deauthentication happened.
  A blocking P2P-TOS send is the only form the root received. That is the blocking form that stalled
  scenario g's first run when the parent dropped, so A3 was not iterated further.
- **apiqs4b** (`apiqs4b-20261222T031302/`, attempt) ran B.
  - The peer is self-organised and root first. 45 s later the board starts as a designated root on the
    same mesh ID and router.
  - Over 90 s both stayed root (total nodes 1 each), and neither posted `MESH_EVENT_ROOT_ASKED_YIELD` or
    `MESH_EVENT_ROOT_FIXED`.
  - No candidate was entered.

**Promoted candidate → whole (2):**
- `ieee80211_public_action_recv_mesh_awake` (apiqs4a, caller `ieee80211_recv_action`; A2);
- `esp_wifi_get_beacon_interval` (apiqs4a2, caller `esp_mesh_map_change_beacon_interval`; A1). apiqs4a ran
  the same A1 without entering it.

**Not entered:**
- `get_wifi_internal_state` (A3; see above);
- `esp_wifi_vnd_roots_set` and `wifi_mesh_roots_ie_set_progress` (B).

The mirror step was not run.

## Board rounds apiqs2 and apiqr1 (QUEUE-2 S2 and R1): attempts, no promotion (2026-12-22)

S2 was specified with `tools/owe_pair.py`, but its two-BSS hostapd configuration does not start on the
bench card: hostapd reports "Could not set channel for kernel driver" and the card returned to idle. Both
rounds therefore used the round-z9 rig, on channel 1:
- our hostapd OWE BSS (`security_ap` owe), whose transition element names the peer's open BSS;
- the peer C3's open SoftAP (wifi-peer `C3_PEER_OWE_OPEN`), advertising a standard OWE Transition Mode
  element that names the hostapd BSS.

Both boards were restored and read back after each round.

- **apiqs2** (`apiqs2-20261222T034220/`) ran S2's three steps:
  - Steps 1–2 connected with OWE enabled and `bssid_set`, first to the open BSS, then to the OWE BSS.
    Neither joined, and no authentication was attempted, in retail or source. `cnx_choose_rc` ran
    without entering `cnx_owe_resync_data`.
  - Step 3: 20 pairs of non-blocking passive scans of channels 1 and 6, started 5–40 ms apart. All 40
    starts returned 0, and 20 of 20 scan-done events arrived. `scan_inter_channel_timeout` and
    `ieee80211_scan_inter_chan` were not entered.
- **apiqr1** (`apiqr1-20261222T035253/`) is reach-only:
  - Wi-Fi NVS was on (`nvs_enable` 1, `WIFI_STORAGE_FLASH`). The board connected once with OWE enabled,
    and the stack stored the configuration.
  - The board then re-initialised Wi-Fi from NVS and connected twice with the stored configuration.
  - No connect joined. The target was not entered. Nothing was written to NVS by hand.

Both rounds depend on an OWE-transition join that never starts authentication on this rig, the same
failure as round apiz9 (Q4). It is still undiagnosed.

**S5 (three-board mesh) was not run.** Its step 3 restores a free slot on the root with
`esp_mesh_set_ap_connections`, which esp_mesh.h documents as "shall be called before mesh is started".
Calling it on the running root is outside the domain (documented API preconditions). The fallback, lowering
the root's TX power, does not force the measured board under the peer child. S5 needs a redesign.

## Board round apiqs3 (QUEUE-2 S3): ieee80211_output_pending_eb whole (2026-12-22)

S3 of `QUEUE-2.md`, run as probe scenario `qs3` on the ROM-override image: `C3_ROM_OVERRIDE_ONLY` set to
`ieee80211_output_pending_eb` with `C3_ROM_OVERRIDE_TABLES=c`, as in round apiz7r.

The board joins our hostapd AP (wpa2-plain, channel 1). A normal-priority task streams uplink frames
(1,300 sent, none refused) while, five times, the station remains on channel 6 for 200 ms with
`esp_wifi_remain_on_channel` (`WIFI_ROC_REQ`, listen only; 5 of 5 accepted and done). After each request
it streams for 2 s.

Retail and source passed. TX was 10 dBm, read back. The board was restored and read back (factory-ok).
`romov_reach.py` pooled the source run into `apiqs3-20261222T040458/reached.json`. The run is registered in
`rom_override.REACHED` and `reach_receipts.OVERRIDE_RUNS`. The override image's linked-C coverage is not
shipped.

**Promoted candidate → whole (1):** `ieee80211_output_pending_eb` (method `override`; caller
`ieee80211_output_process`). This is the route QUEUE-2 predicted: `roc_op_end` returns to the home channel
without flushing the off-channel list, unlike the scans in apiz7r.

## Board round apiqs5 (QUEUE-2 S5 redesign): attempt, no promotion (2026-12-22)

This is the coordinator-approved S5 redesign, probe scenario `qs5`. Three of our own C3 boards use our hostapd
router on channel 1:
- peer R: the fixed root, with two child slots from boot;
- peer P: R's child;
- max layer 3 on all three.

Before `esp_mesh_start`, the measured board names P's mesh AP as its parent with `esp_mesh_set_parent`
(MESH_NODE, layer 3). P's BSSID was seen in a passive scan, but without an SSID, so the stack's `ESPM_` form was
used. The call returned `ESP_ERR_MESH_ARGUMENT` (0x4008) in both retail and source. The board then joined R
directly at layer 2. Turning self-organised selection on and setting the high parent-RSSI threshold both
returned 0, but no parent switch followed. None of `esp_mesh_set_parent_candidate`,
`wifi_mesh_parent_candidate_set_progress` or `_cnx_start_connect_without_scan` was entered. All three boards
were restored and read back. Evidence: `apiqs5-20261222T092453/`.

## OWE join diagnosis: rounds apiqs2d, apiqs2c and apiqs2c2 (2026-12-22)

These rounds diagnose why no OWE-transition join starts authentication on the round-z9 rig (rounds apiz9,
apiqs2 and apiqr1). The rig is our hostapd OWE BSS plus the peer C3's open BSS with an OWE Transition Mode
element, on channel 1. Each round first runs a count-only passive scan of channel 1 for our own two BSSIDs,
and every connect logs its disconnect reason.

Results, the same in retail and source:
- Both BSSes are visible: open with authmode 0, OWE with authmode 9; both on channel 1, neither hidden.
- The control join to the open BSS with OWE off and no `bssid_set` joined.
- Every OWE-enabled connect ended with reason 201 (no AP found) without an authentication attempt:
  - the open SSID with `bssid_set`;
  - the OWE SSID with `bssid_set`;
  - the OWE SSID alone, with scan threshold `WIFI_AUTH_OPEN` (ESP-IDF's documented setting for transition
    mode);
  - the OWE SSID alone, with scan threshold `WIFI_AUTH_OWE`.

So the station never selects this hostapd OWE BSS as a candidate. The blocker is in OWE candidate selection
against this hostapd configuration, not in discovery, `bssid_set` or the transition element. The next step
needs a look at hostapd's OWE/RSN settings (`security_ap` owe profile) or verbose station logs. No promotion.
Evidence: `apiqs2d-20261222T094115/`, `apiqs2c-20261222T095200/`, `apiqs2c2-20261222T100051/`.

## Board round apiqs6 (cnx_update_bss_more 0x54 witness): attempt (2026-12-22)

This round tests the witness proposed in `sweep2/README.md` (in domain per review 78), as probe scenario
`qs6`. The board is the fixed mesh root, joined to our hostapd router on channel 1. It then:
1. turns self-organised networking off: `esp_mesh_set_self_organized(0, 0)` returned 0;
2. switches to AP-only mode: `esp_wifi_set_mode(WIFI_MODE_AP)` returned 0;
3. re-caps TX and reads it back;
4. runs five passive scans of channel 1.

Every scan returned `ESP_FAIL`, in both retail and source. So no beacon was parsed in AP-only mode with the
mesh started, and the 0x54 NULL arm was not reached. Had it been reached, retail would fault at the vap
dereference that follows the test; no fault occurred. The board was restored and read back (factory-ok).
Evidence: `apiqs6-20261222T101301/`.

## OWE join diagnosis resolved; cnx_owe_resync_data whole (2026-12-22)

The OWE join matrix (probe `qs2`) was run against our hostapd OWE BSS in three configurations. Each round
also joins the peer C3's open BSS, which advertises a standard OWE Transition Mode element naming the
hostapd BSS. Results were the same in retail and source.

| hostapd OWE BSS | OWE SSID joined directly (threshold OPEN or OWE, PMF capable or required) | open SSID with OWE on (threshold OPEN, PMF capable or required; also with `bssid_set`) |
|---|---|---|
| broadcast, with `owe_transition_*` (round-z9 rig; `apiqs2owet1-20261222T110052/`) | no (reason 201) | no (201) |
| broadcast, without `owe_transition_*` (`apiqs2owet0-20261222T111800/`) | yes (authmode 9) | no (201) |
| hidden, with `owe_transition_*` (`apiqs2owet2-20261222T113200/`) | no (201) | **yes, over OWE (authmode 9)** |

**Diagnosis.**
- The station never joins a transition-mode OWE BSS (one carrying `owe_transition_*`) directly.
- The station follows an open BSS's transition element only when the OWE BSS is hidden with its own
  transition element back. That is the canonical OWE transition setup, the one `tools/owe_pair.py` builds
  but which does not start on the bench card.
- `security_ap`'s owe profile broadcasts the OWE SSID. Earlier rounds apiz9, apiqs2, apiqr1 and
  apiqs2d/c/c2 therefore never had a joinable OWE BSS.
- The OWE SSID with `bssid_set` failed in every configuration (201). It joined only by SSID, and only
  without the transition lines.

**Promoted candidate → whole (1):** `cnx_owe_resync_data` (round apiqs2owet2; first recorded caller
`finish_choice`).

**R1 rerun on the working rig (`apiqr1t2-20261222T114500/`, reach-only).**
- With Wi-Fi NVS on, the OWE-transition connect and both reconnects from the stored configuration joined
  over OWE.
- The R1 target was still not entered. Recorded as an attempt.

All boards were restored and read back after every round.

## R1 redesigned on the hidden-BSS rig: scan_owe_pref_chan whole (2026-12-22)

`security_ap`'s owe and owe-td profiles now take an `owe_transition=(open_ssid, open_bssid)` option. The OWE
BSS is then the hidden half of a transition pair, with `owe_transition_ssid`/`owe_transition_bssid` naming the
open BSS. `tools/test_security_ap.py` covers it.

**Round apiqr1h (`apiqr1h-20261222T131800/`, reach-only, ordinary connections only).**
- The rig was that hidden pair on channel 1, with the peer C3's open BSS advertising the OWE Transition Mode
  element back.
- Wi-Fi ran with NVS on. The board joined the open SSID with OWE enabled and no channel set, and joined over
  OWE.
- Then twice: Wi-Fi was re-initialised from NVS. The config was set with `esp_wifi_set_config` to the OWE
  SSID and back to the stored open-SSID config, both with channel 0. (An update to the same SSID keeps the
  stored channel, and with a stored channel a connect scans it first instead of choosing from the station's
  own state.) The board then connected, and joined over OWE.
- Retail and source behaved the same. Nothing was written to NVS by hand.

**Promoted candidate → whole (1):** `scan_owe_pref_chan` (first recorded caller `scan_prefer_chan`). This is
a reach-only receipt.

The earlier qr1 rounds set channel 1 in every station config, so the connect never chose a channel this way.
Scans with an SSID set do not take this route, because they register a probe SSID first.

All boards were restored and read back after every round.

**S2 on the hidden-BSS rig (`apiqs2h-20261222T133000/`): attempt.**
- The join matrix repeated round apiqs2owet2's results.
- Step 3 was 20 back-to-back passive scan starts. It added two variants:
  - 3b: 20 start / `esp_wifi_scan_stop` / immediate start sequences, 0–57 ms apart;
  - 3c: 20 back-to-back starts, 0–38 ms apart, while joined over OWE through the open SSID.
- All starts and stops returned 0, and every pair completed.
- `scan_inter_channel_timeout` and `ieee80211_scan_inter_chan` were not entered. They stay candidates.
- Retail and source behaved the same.
- Follow-up round `apiqs2d2-20261222T141200/` added step 3d: an `esp_wifi_connect` issued 0–57 ms after a
  non-blocking passive scan start, 20 times. The connect path cancels the running scan and starts its own.
  - All 20 scans started and all 20 connects returned 0 and joined over OWE, in retail and source.
  - The pair was still not entered.

## QUEUE-2 P5: the hostap.o copy of ieee80211_is_action_category_robust whole (2026-12-23)

The coordinator ruled on 2026-12-22 that the static helper `recv_action` may stand for `hostap_recv_mgmt`. Our
`hostap_recv_mgmt.c` splits the action branch of retail `hostap_recv_mgmt` into `recv_action`. The ruling
applies once a reference scan shows that `recv_action`'s only caller is `hostap_recv_mgmt`.

`tools/reach_receipts.py` now has a `STATIC_HELPER_OF` table, `{recv_action: hostap_recv_mgmt}`. It also has
the pair `(ieee80211_is_action_category_robust, recv_action)` in `STATIC_COPY_CALLERS`. `helper_body` runs the
reference scan each time the pair is used, with comments ignored, and fails closed unless all of these hold:
- the helper is a `static` defined once, in the body entry's own source file;
- no other file under `targets/` names it;
- every other reference in that file (a prototype aside) lies inside the body's definition.

The existing member checks then apply to the body the helper stands for. The `ieee80211_sta.o` copy's row with
the same caller therefore still credits nothing. `tools/test_reach_receipts.py` (`StaticHelperAttribution`) tests
the passing case, five fail-closed variants and the real tree.

`reach_receipts.py promote --fixture c3-snowball-08/libnet80211 --archive libnet80211.a` then moved
`ieee80211_is_action_category_robust` (`ieee80211_hostap.o`) from candidate to whole. The receipt has two
coverage observations, both with caller `recv_action`: round apiz8 and the libpp round pq2. No board run was
needed.

## Board rounds apiqs4c and apiqs4d (QUEUE-2 S4 B redo): attempts (2026-12-23)

**Why apiqs4b could not work.** Every libmesh path that leads to `esp_wifi_vnd_roots_set` is gated on root
conflicts being disallowed (`esp_mesh_is_root_conflicts_allowed()` returning 0):
- `mesh_parent_check_root_conflict`;
- the conflict-element parsing in `esp_mesh_parse_beacon`;
- `esp_mesh_get_vnd_roots_len`.

The default allows conflicts: `g_mesh_root_conflicts_allowed` is initialised to 1. Round apiqs4b's peer also
called `esp_mesh_allow_root_conflicts(true)` explicitly. The callers of `esp_wifi_vnd_roots_set` are:
- `mesh_nwk_add_conflict_roots`, from nwk events 27 and 28;
- `mesh_send_roots_gone`, `mesh_send_roots_fixed` and `mesh_send_roots_stop`, from
  `mesh_nwk_check_conflict_roots` (events 27–30) and from `mesh_nwk_task_main` event 26. Event 26 sends the
  roots-fixed message unconditionally when byte 6 of the event is not 1. The root-yield handlers post it with 2.

**The rounds.** Both use probe scenarios `qs4c`/`qs4d` (probe.c) and wifi-peer `C3_PEER_MESH_NOCONFLICT`. Both
nodes call `esp_mesh_allow_root_conflicts(false)` before `esp_mesh_start`, and both read the setting back as 0.
Otherwise the set-up is as in apiqs4b:
- the peer is self-organised and root first, connected to our hostapd router (wpa2-plain, channel 1);
- 45 s later the measured board starts as a designated root on the same mesh ID;
- the run lasts 150 s.

`qs4d` adds a passive scan of channel 1 by the measured root every 30 s. Every scan returned 0. In both rounds,
in retail and source:
- both nodes stayed root (one node each);
- neither posted `MESH_EVENT_ROOT_ASKED_YIELD` or `MESH_EVENT_ROOT_FIXED`;
- no candidate was entered.

TX was 10 dBm, read back on both boards. Both boards were restored and read back. Evidence:
`apiqs4c-20261223T164357/` and `apiqs4d-20261223T165709/`.

`esp_wifi_vnd_roots_set` and `wifi_mesh_roots_ie_set_progress` stay candidates. Every conflict path above also
needs another root's roots or conflict element in a beacon that `esp_mesh_parse_beacon` reads, and two lone roots
never produced one.

## QUEUE-2 S1 residual and S2 step 3: rulings (2026-12-23)

**`ieee80211_is_robust_mgmt_frm` is rig-gap** (coordinator ruling 2026-12-23). The gate analysis and both attempts
(apiz8 and apiqs1) are in `dispositions.json`. In short, the only call, at `wifi_send_mgmt_frame` +0x1c8, needs a
destination node that has PMF (node+763) and is authorised (node+12 bit 0).

In the default configuration the frames that can get there are ESP-IDF's SoftAP SAE replies. `hostap_recv_mgmt`
(+0x7dc..+0x848) answers an SAE commit from an authorised node by posting a station disconnect and clearing
node+763 before the reply is sent. Round apiqs1 took that route and did not enter the body. Only an SAE confirm
sent by an authorised PMF station without a commit first keeps the flag. Conforming stations always commit first,
so that frame would have to be crafted, and the rig may not send crafted frames.

**`scan_inter_channel_timeout` and `ieee80211_scan_inter_chan` are parked** (coordinator ruling 2026-12-23).
They stay candidates with no disposition, and no further board time is to be spent on them. Four rounds tried the
window with six variants, and none entered either body:
- apiz7 phase S (connected scans);
- apiqs2 (step 3);
- apiqs2h (steps 3, 3b and 3c);
- apiqs2d2 (step 3d).

Desk finding:
- `scan_start` takes the channel-manager lock (`chm_acquire_lock`), sets g_scan byte 70 to 1, and only then
  defers `scan_start_handler` through `scan_pm_offchan`.
- The timer arm needs bit 1 or bit 3 of that byte, set by `scan_op_start` or `scan_next_channel` of the same scan,
  before the handler runs.
- No ordering of public API calls was found that does this.

## Board rounds apiqs5b, apiqs5c and apiqs5d (QUEUE-2 S5 redo): attempts (2026-12-23)

Three of our own C3 boards ran on our hostapd router (wpa2-plain, channel 1):
- peer R: the fixed root, with two child slots;
- peer P: R's child;
- the measured board: told to take P as its parent with `esp_mesh_set_parent`.

Max layer was 4 on all three. Round apiqs5 got `ESP_ERR_MESH_ARGUMENT` from `esp_mesh_set_parent` for two reasons:
- `mesh_set_parent` rejects `MESH_NODE` at a layer equal to the max layer;
- it rejects a parent password in this configuration.

With max layer 4 and no password the call returned 0 in all three rounds:
- **apiqs5b**: SSID formed from P's mesh-AP MAC. This was wrong: the mesh AP's SSID uses the base MAC.
- **apiqs5c**: SSID formed from P's base MAC, before `esp_mesh_start`.
- **apiqs5d**: follows ESP-IDF's `examples/mesh/manual_networking`:
  - self-organised networking is turned off before start;
  - a passive scan that shows hidden APs, then `esp_mesh_scan_get_ap_record` gives P's record;
  - `esp_mesh_set_parent` is called with P's layer + 1 and P's mesh ID.

In every round, in retail and source, each manual connect to P's mesh AP ended with reason 201 (no AP found), and
the board never joined. These were set-up failures, not target behaviour. No candidate was entered. All three
boards were restored and read back.

Hypothesis: `esp_mesh_set_parent` turns self-organised networking off. `cnx_sta_connect_cmd` then skips the
cached-candidate connect, whose gate at +0x42..+0x5c requires self-organised mode, and scans for the SSID instead.
P's mesh AP is hidden, so that scan finds nothing. If this holds, the manual-parent route cannot put the measured
board under P on this rig, and S5 needs another way to get it there. The three S5 bodies stay candidates.

## Board round apiqs4e (QUEUE-2 S4 A3 redo): attempt (2026-12-23)

`get_wifi_internal_state` is reached only when `esp_wifi_mesh_tx` gets 0x3006: the mesh TX task sends a packet it
had already queued after the station has left RUN. Round apiqs4a2 could not queue anything, because every
non-blocking send was refused with 0x4008.

Probe scenario `qs4e` keeps the queue full instead. A priority-5 task sends 600-byte packets to the root, blocking,
with P2P TOS, with `esp_mesh_send_block_time(300)` set. Three seconds in, the measured board sends the deauth cue,
and the fixed root (wifi-peer `C3_PEER_MESH_ROOT`) deauthenticates it by AID. This was repeated five times, on our
hostapd router on channel 1.

In retail and source:
- each round sent about 1,500–1,850 packets and had a few dozen refused with 0x400b;
- the root deauthenticated the child 5 times out of 5, and the child lost its parent and rejoined each time;
- `get_wifi_internal_state` was not entered.

TX was 10 dBm, read back on both boards, and both boards were restored and read back. Evidence:
`apiqs4e-20261223T175732/`.

## S5 TX steering: rounds apiqs5t1, apiqs5t2 and apiqs5t3; S5 parked (2026-12-23)

The coordinator approved a TX-steering design capped at three rounds (ruling 2026-12-23). It uses probe scenario
`qs5t` and the wifi-peer options `C3_PEER_MESH_TXSTEP_UP` and `C3_PEER_MESH_TXSTEP_DOWN`. TX power was only ever
lowered or restored, never above 10 dBm, and each step was read back.

- Peer R, the fixed root, starts at 2 dBm. Peer P, R's child, starts at the cap.
- 150 s after their mesh start, R steps up to the cap and P steps down to 2 dBm.
- The measured board stays self-organised. A scan before start sets its parent-selection threshold between P's
  and R's RSSI.

Rounds:
- **apiqs5t1:** R stayed the stronger AP even at 2 dBm, because of where the boards sit. The board joined R
  directly, so no switch was possible.
- **apiqs5t2:** the two peer boards swapped roles. The board joined P at layer 3, and P's RSSI dropped by 7 dB
  after the step. The weak-parent scans that ran soon after joining, while R was still at 2 dBm, all failed, and
  the parent monitor re-armed at a 385 s interval. That is longer than the 240 s window, so no switch.
- **apiqs5t3:** the weak and select thresholds were set only after P's drop. The parent monitor's later
  weak-parent scans found no candidate mesh AP (`AP:0`) and failed each time.

In every round, retail and source behaved the same, and no candidate was entered. All boards were restored and
read back.

**S5 is parked.** `esp_mesh_set_parent_candidate`, `wifi_mesh_parent_candidate_set_progress` and
`_cnx_start_connect_without_scan` stay candidates. QUEUE-2 S5 attempts so far:
- apif-x and m4 (before QUEUE-2);
- apiqs5;
- apiqs5b, apiqs5c and apiqs5d (manual parent);
- apiqs5t1, apiqs5t2 and apiqs5t3 (TX steering).

The manual-parent route rests on one hypothesis, from the 201 results:
1. `esp_mesh_set_parent` turns self-organised networking off.
2. `cnx_sta_connect_cmd` then skips its cached-candidate connect. Its gate at +0x42..+0x5c needs mesh on, not
   root and self-organised.
3. Instead it scans for the parent's SSID. A mesh AP's SSID is hidden, so the scan finds nothing (reason 201).
