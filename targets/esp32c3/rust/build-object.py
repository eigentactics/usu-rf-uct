#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build and hash the relocatable object graded by the RV32 oracle."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUTS = (HERE / "src/lib.rs", HERE / "Cargo.toml", HERE / "Cargo.lock",
          HERE / "rust-toolchain.toml")
FUNCTIONS = (
    "clear_ic_key",
    "cipher_map_net80211_to_public_cipher",
    "cipher_type_map_public_to_internal",
    "esp_wifi_ap_get_gtk_rekeying_config_internal",
    "esp_wifi_ap_get_sta_aid",
    "esp_wifi_ap_get_max_sta_conn",
    "esp_wifi_ap_get_owe_config_internal",
    "esp_wifi_ap_get_prof_ap_ssid_internal",
    "esp_wifi_ap_get_prof_authmode_internal",
    "esp_wifi_ap_get_prof_pairwise_cipher_internal",
    "esp_wifi_ap_get_prof_password_internal",
    "esp_wifi_ap_get_prof_pmk_internal",
    "esp_wifi_ap_get_sae_ext_config_internal",
    "esp_wifi_ap_get_transition_disable_internal",
    "esp_wifi_ap_is_sta_sae_reauth_node",
    "esp_wifi_ap_notify_node_sae_auth_done",
    "esp_wifi_ap_set_group_mgmt_cipher_internal",
    "esp_wifi_auth_done_internal",
    "esp_wifi_get_appie_internal",
    "esp_wifi_get_assoc_bssid_internal",
    "esp_wifi_get_config_sae_pwe_h2e_internal",
    "esp_wifi_get_hostap_private_internal",
    "esp_wifi_get_event_mask",
    "esp_wifi_get_promiscuous",
    "esp_wifi_get_ps",
    "esp_wifi_get_macaddr_internal",
    "esp_wifi_get_pmf_config_internal",
    "esp_wifi_get_spp_attrubute_internal",
    "esp_wifi_get_sta_hw_key_idx_internal",
    "esp_wifi_get_sta_key_internal",
    "esp_wifi_get_user_init_flag_internal",
    "esp_wifi_get_wps_status_internal",
    "esp_wifi_get_wps_type_internal",
    "esp_wifi_register_eapol_txdonecb_internal",
    "esp_wifi_register_80211_tx_cb",
    "esp_wifi_register_wpa2_cb_internal",
    "esp_wifi_register_wpa_cb_internal",
    "esp_wifi_set_rssi_threshold",
    "esp_wifi_set_keep_alive_time",
    "esp_wifi_set_mode",
    "esp_wifi_set_promiscuous_rx_cb",
    "esp_wifi_set_sleep_min_active_time",
    "esp_wifi_set_sleep_wait_broadcast_data_time",
    "esp_wifi_set_storage",
    "esp_wifi_set_wpa2_ent_state_internal",
    "esp_wifi_set_wps_start_flag_internal",
    "esp_wifi_set_wps_status_internal",
    "esp_wifi_set_wps_type_internal",
    "esp_wifi_sta_get_ap_info_prof_pmk_internal",
    "esp_wifi_sta_get_config_sae_pk_internal",
    "esp_wifi_sta_get_group_cipher_internal",
    "esp_wifi_sta_get_pairwise_cipher_internal",
    "esp_wifi_sta_get_prof_authmode_internal",
    "esp_wifi_sta_get_prof_password_internal",
    "esp_wifi_sta_get_prof_ssid_internal",
    "esp_wifi_sta_get_reset_nvs_pmk_internal",
    "esp_wifi_sta_get_sae_identifier_internal",
    "esp_wifi_sta_get_mgmt_group_cipher",
    "esp_wifi_sta_is_ap_notify_completed_rsne_internal",
    "esp_wifi_sta_pmf_enabled",
    "esp_wifi_sta_prof_is_wapi_internal",
    "esp_wifi_sta_prof_is_wpa2_internal",
    "esp_wifi_sta_prof_is_wpa_internal",
    "esp_wifi_sta_set_reset_nvs_pmk_internal",
    "esp_wifi_unregister_wpa2_cb_internal",
    "esp_wifi_unregister_wpa_cb_internal",
    "esp_wifi_unset_appie_internal",
    "esp_wifi_use_supp_pmk_cache",
    "esp_wifi_disarm_sta_connection_timer_internal",
    "esp_wifi_enable_sta_privacy_internal",
    "esp_wifi_is_wpa3_compatible_mode_enabled",
    "esp_wifi_set_wps_cb_internal",
    "esp_wifi_sta_update_ap_info_internal",
    "esp_wifi_start",
    "esp_wifi_restore",
    "esp_wifi_clear_ap_list",
    "esp_wifi_disconnect_internal",
    "esp_wifi_internal_set_log_level",
    "ieee80211_get_cipher_mic_len",
    "ieee80211_get_ptk",
    "ieee80211_set_key",
    "ieee80211_set_sta_gtk_index",
    "ieee80211w_get_active_igtk_key_id",
    "ieee80211w_get_igtk_from_keyidx",
    "ieee80211_espnow_get_init_flag",
    "ieee80211_espnow_set_init_flag",
    "ieee80211_mt_key_clear_mask",
    "ieee80211_mt_key_is_mask",
    "ieee80211_mt_key_is_mask_zero",
    "ieee80211_mt_key_set_mask",
    "chm_get_band_from_chan",
    "ieee80211_sta_is_connected",
    "wifi_ant_to_ant_type",
    "wifi_init_key",
    "wifi_sta_get_prof_password",
    "wifi_sta_connect_internal_process",
    "ftm_burst_dur_to_usec",
    "ieee80211_parse_action",
    "rsn_cipher",
    "is_non_esp_oui",
    "is_esp_manufacturer_oui",
    "net80211_funcs_deinit",
    "wifi_ant_update_empty_func",
    "wifi_api_unlock",
    "wifi_assert",
    "wifi_check_chan_param",
    "wifi_event_post",
    "wifi_get_init_state",
    "wifi_init_completed",
    "wifi_is_stop_in_progress",
    "esp_wifi_connect_internal",
    "esp_wifi_scan_stop",
    "esp_wifi_get_max_tx_power",
    "esp_wifi_get_mode",
    "esp_wifi_set_promiscuous",
    "esp_wifi_sta_get_aid",
    "esp_wifi_sta_get_negotiated_phymode",
    "esp_wifi_set_event_mask",
    "esp_wifi_get_inactive_time",
    "esp_wifi_get_mac",
    "esp_wifi_set_channel",
    "esp_wifi_set_dynamic_cs",
    "esp_wifi_set_vendor_ie_cb",
    "esp_wifi_deauth_sta",
    "esp_wifi_force_wakeup_acquire",
    "esp_wifi_force_wakeup_release",
    "esp_wifi_get_channel",
    "esp_wifi_internal_offchan_cancel",
    "esp_wifi_set_max_tx_power",
    "esp_wifi_set_ps",
    "wifi_api_lock",
    "esp_wifi_ap_get_sta_list",
    "esp_wifi_get_config",
    "esp_wifi_get_country",
    "esp_wifi_get_scan_parameters",
    "get_channel_max_bandwidth",
    "ieee80211_add_countryie",
    "ieee80211_get_regdomain",
    "ieee80211_is_40mhz_valid_bw",
    "ieee80211_regdomain_ap_max_chan",
    "ieee80211_regdomain_ap_min_chan",
    "ieee80211_regdomain_chan_num",
    "ieee80211_regdomain_get_country",
    "ieee80211_regdomain_max_chan",
    "ieee80211_regdomain_min_chan",
    "ieee80211_regdomain_policy",
    "ieee80211_regdomain_update",
    "ieee80211_regdomain_update_in_connect",
    "ieee80211_regdomain_update_in_scan",
    "ieee80211_update_phy_country",
    "chm_deinit",
    "chm_end_op_timeout_process",
    "chm_get_current_band",
    "chm_get_current_channel",
    "chm_get_home_channel",
    "chm_init",
    "chm_release_lock",
    "chm_return_home_channel",
    "chm_set_current_channel",
    "chm_set_home_channel",
    "chm_start_op",
    "ieee80211_find_elem",
    "ieee80211_find_elem_match",
    "ieee80211_find_ie",
    "ieee80211_freedom_deinit",
    "ieee80211_freedom_init",
    "ieee80211_ifattach",
    "ieee80211_ifdetach",
    "ieee80211_rate_ref_init",
    "ieee80211_setup_pmf",
    "ieee80211_user_ie_init",
    "wifi_create_sta",
    "wifi_destroy_sta",
    "wifi_mode_set",
    "cnx_get_authtype_strength",
    "ieee80211_cipher_name",
    "ieee80211_scan_attach",
    "ieee80211_scan_deattach",
    "scan_add_probe_ssid",
    "scan_build_chan_list",
    "scan_cancel",
    "scan_enter_oper_channel_process",
    "scan_flush_all_tx_buf",
    "scan_get_scan_id",
    "scan_get_type",
    "scan_inter_channel_timeout_process",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("function", choices=FUNCTIONS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--trace", action="store_true",
                        help="call the firmware probe at entry (not for oracle grading)")
    args = parser.parse_args()
    if args.output is None:
        args.output = ROOT / f"local/c3-rust/{args.function}.o"
    if args.manifest is None:
        args.manifest = ROOT / f"local/c3-rust/{args.function}.build.json"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "rustc", "--crate-name", f"usu_c3_radio_{args.function}", "--edition=2024",
        "--crate-type=lib", "--target=riscv32imc-unknown-none-elf",
        "--cfg", f'port_name="{args.function}"',
        *(["--cfg", "rust_trace"] if args.trace else []),
        "-C", "opt-level=s", "-C", "panic=abort", "-C", "codegen-units=1",
        "-C", "overflow-checks=on", "--emit", f"obj={args.output.resolve()}",
        str((HERE / "src/lib.rs").resolve()),
    ]
    subprocess.run(command, cwd=HERE, check=True)
    rustc = subprocess.check_output(["rustc", "-vV"], cwd=HERE, text=True)
    manifest = {
        "schema": "usu-c3-rust-object/1",
        "function": args.function,
        "trace": args.trace,
        "target": "riscv32imc-unknown-none-elf",
        "rustc_vV": rustc,
        "inputs": {str(path.relative_to(ROOT)): sha256(path) for path in INPUTS},
        "object": {"sha256": sha256(args.output), "bytes": args.output.stat().st_size},
    }
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{args.output}: {manifest['object']['bytes']} bytes {manifest['object']['sha256']}")
    print(args.manifest)


if __name__ == "__main__":
    main()
