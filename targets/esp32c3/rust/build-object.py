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
    "cipher_map_net80211_to_public_cipher",
    "cipher_type_map_public_to_internal",
    "esp_wifi_ap_get_gtk_rekeying_config_internal",
    "esp_wifi_ap_get_max_sta_conn",
    "esp_wifi_ap_get_owe_config_internal",
    "esp_wifi_ap_get_prof_ap_ssid_internal",
    "esp_wifi_ap_get_prof_authmode_internal",
    "esp_wifi_ap_get_prof_pairwise_cipher_internal",
    "esp_wifi_ap_get_prof_password_internal",
    "esp_wifi_ap_get_prof_pmk_internal",
    "esp_wifi_ap_get_sae_ext_config_internal",
    "esp_wifi_ap_get_transition_disable_internal",
    "esp_wifi_ap_set_group_mgmt_cipher_internal",
    "esp_wifi_auth_done_internal",
    "esp_wifi_get_appie_internal",
    "esp_wifi_get_macaddr_internal",
    "esp_wifi_get_pmf_config_internal",
    "esp_wifi_get_spp_attrubute_internal",
    "esp_wifi_get_user_init_flag_internal",
    "esp_wifi_get_wps_status_internal",
    "esp_wifi_get_wps_type_internal",
    "esp_wifi_register_eapol_txdonecb_internal",
    "esp_wifi_register_wpa2_cb_internal",
    "esp_wifi_register_wpa_cb_internal",
    "esp_wifi_set_wpa2_ent_state_internal",
    "esp_wifi_set_wps_start_flag_internal",
    "esp_wifi_sta_get_ap_info_prof_pmk_internal",
    "esp_wifi_sta_get_config_sae_pk_internal",
    "esp_wifi_sta_get_group_cipher_internal",
    "esp_wifi_sta_get_pairwise_cipher_internal",
    "esp_wifi_sta_get_prof_authmode_internal",
    "esp_wifi_sta_get_prof_password_internal",
    "esp_wifi_sta_get_prof_ssid_internal",
    "esp_wifi_sta_get_reset_nvs_pmk_internal",
    "esp_wifi_sta_get_sae_identifier_internal",
    "esp_wifi_sta_is_ap_notify_completed_rsne_internal",
    "esp_wifi_sta_pmf_enabled",
    "esp_wifi_sta_set_reset_nvs_pmk_internal",
    "esp_wifi_unregister_wpa2_cb_internal",
    "esp_wifi_unregister_wpa_cb_internal",
    "esp_wifi_unset_appie_internal",
    "esp_wifi_use_supp_pmk_cache",
    "ieee80211_get_cipher_mic_len",
    "ieee80211_get_ptk",
    "ieee80211_espnow_get_init_flag",
    "ieee80211_espnow_set_init_flag",
    "ieee80211_mt_key_clear_mask",
    "ieee80211_mt_key_is_mask",
    "ieee80211_mt_key_is_mask_zero",
    "ieee80211_mt_key_set_mask",
    "chm_get_band_from_chan",
    "ieee80211_sta_is_connected",
    "wifi_ant_to_ant_type",
    "wifi_sta_get_prof_password",
    "wifi_sta_connect_internal_process",
    "ftm_burst_dur_to_usec",
    "ieee80211_parse_action",
    "rsn_cipher",
    "is_non_esp_oui",
    "is_esp_manufacturer_oui",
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
