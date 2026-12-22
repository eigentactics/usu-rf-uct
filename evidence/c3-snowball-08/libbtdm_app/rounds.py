#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Expected bodies per VHCI board round (ROUNDS.md), from desk-1.json.

    python3 -B evidence/c3-snowball-08/libbtdm_app/rounds.py [--check]

For each round of targets/esp32c3/baseline/main/ble_vhci_rounds.c, the outstanding libbtdm_app bodies
(desk-1.json verdict board or rom-bound; held bodies are not in desk-1.json) that the round is meant
to reach, split two ways:
  targeted   the handlers of the HCI commands and the public APIs the round calls, and the bodies
             those commands are known to drive (named by pattern below);
  route      the rest of the desk routes the round exercises: bodies it may reach incidentally.
and by where the C runs: "flash" bodies (desk verdict board) are reached in the removed image,
"rom" bodies (rom-bound) only in the removed-romov image (C3_ROM_OVERRIDE_BT).
Writes rounds.json next to this file; --check fails if rounds.json is stale or a pattern matches nothing.
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent

DTM = "DTM: HCI LE"
ROUTES = {
    "sweep": ("HCI command over VHCI", "HCI command or event traffic over VHCI",
              "vendor-specific or unknown HCI command", "public controller APIs"),
    "dtm": (DTM,),
    "extadv": ("advertising (legacy/extended/periodic)", "extended/periodic advertising HCI commands"),
    "peradv": ("advertising (legacy/extended/periodic)", "extended/periodic advertising HCI commands"),
    "conn": ("LLCP PDU or procedure", "connection with the C3 peer", "connection events with the C3 peer",
             "encrypted connection with the C3 peer", "central role:", "HCI LE security commands"),
}

H = r"^(f_)?hci_"  # a command handler and its patched twin
TARGETED = {
    "sweep": [
        H + r"le_(rd_supp_states|rd_adv_ch_tx_pw|rd_tx_pwr|rd_rf_path_comp|wr_rf_path_comp|rd_max_data_len"
            r"|rd_suggted_dft_data_len|wr_suggted_dft_data_len|rd_wl_size|clear_wlst|add_dev_to_wlst"
            r"|rmv_dev_from_wlst|rd_rslv_list_size|rmv_dev_from_rslv_list|rd_peer_rslv_addr|rd_loc_rslv_addr"
            r"|set_rslv_priv_addr_to|set_rand_addr|set_host_ch_class|set_dft_phy|set_scan_param|set_scan_en"
            r"|create_con_cancel|enc|rd_chnl_map|rd_phy|set_phy|start_enc|ltk_req_reply|ltk_req_neg_reply"
            r"|rem_con_param_req_neg_reply|con_upd|rd_max_adv_data_len|rd_nb_supp_adv_sets|set_ext_adv_param"
            r"|set_adv_set_rand_addr|set_ext_adv_data|set_ext_adv_en|rmv_adv_set|clear_adv_sets"
            r"|set_per_adv_param|set_per_adv_data|set_per_adv_en)_cmd_(pre_)?handler$",
        H + r"(host_buf_size|host_nb_cmp_pkts|set_ctrl_to_host_flow_ctrl|rd_rssi|rd_tx_pwr_lvl|rd_auth_payl_to"
            r"|wr_auth_payl_to|unknown_hci)_cmd_handler$",
        H + r"vendor_ble_",
        r"^r_llm_update_duplicate_scan_exceptional_list$",
        r"^r_hci_fc_host_nb_acl_pkts_complete$",
        r"^(ble_txpwr_get|ble_txpwr_set|bt_controller_txpwr_index_2_level|r_rf_txpwr_dbm_get_hack"
        r"|r_rf_txpwr_cs_get_hack)$",
        r"^(btdm_controller_disable|btdm_controller_deinit|btdm_controller_deinit_internal|llm_hci_env_deinit"
        r"|r_emi_deinit|r_emi_em_base_deinit|r_hci_tl_env_deinit|r_intc_deinit|r_intc_disable|r_lld_env_deinit"
        r"|r_llm_env_deinit|r_vhci_deinit|r_ble_util_buf_env_deinit|r_misc_deinit|r_rf_rw_v9_le_disable)$",
        r"^(r_vhci_|r_hci_tl_c2h_data_flow_on|r_hci_tl_inc_nb_h2c_cmd_pkts|r_hci_cmd_reject|r_hci_cmd_get_max_param_size)",
        r"^(llm_hci_command_handler_wrapper|r_esp_vendor_hci_command_handler|r_vnd_hci_command_handler)$",
        r"^r_llm_(rx_path_comp_get|tx_path_comp_get|get_preferred_phys|is_wl_accessible|dev_list_empty_entry)$",
        r"^r_lld_(white_list_add|white_list_rem|res_list_clear_hack|res_list_rem_hack|res_list_is_empty)$",
        r"^lld_wl_",
    ],
    "dtm": [
        H + r"le_(enh_)?(rx|tx)_test_cmd_handler$",
        H + r"le_test_end_cmd_handler$",
        r"^(r_lld_test_|lld_test_end_ind_handler|rw_rf_le_enter_test_mode|r_rf_rw_v9_le_enable"
        r"|r_rw_v9_init_em_radio_table)",
    ],
    "extadv": [
        H + r"le_(rd_nb_supp_adv_sets|set_ext_adv_param|set_adv_set_rand_addr|set_ext_adv_data|set_ext_adv_en"
            r"|rmv_adv_set|clear_adv_sets|rd_adv_ch_tx_pw)_cmd_handler$",
        r"^(adv_itf_version_is_legacy|llm_clear_adv|lld_adv_end_ind_handler|r_llm_adv_set_release_hack)$",
        r"^r_lld_adv_(adv_data_update_hack|scan_rsp_data_update_hack|end_hack|evt_canceled_cbk_hack"
        r"|evt_start_cbk|evt_start_cbk_hook|evt_canceled_cbk|frm_isr|frm_isr_hook|frm_skip_isr|restart"
        r"|start_init_evt_param|start_init_evt_param_hook|rand_addr_update|dynamic_pti_process)$",
    ],
    "peradv": [
        H + r"le_(set_per_adv_param|set_per_adv_data|set_per_adv_en|set_ext_adv_param|set_ext_adv_data"
            r"|set_ext_adv_en)_cmd_handler$",
        r"^r_lld_per_adv_",
        r"^(lld_per_adv_end_ind_handler|r_llm_per_adv_slot_dur)$",
        r"^r_lld_adv_(ext_chain_none_construct_hack|ext_pkt_prepare|ext_pkt_prepare_set_hack|sync_info_set"
        r"|sync_info_update)$",
        r"^r_lld_ext_adv_dynamic_pti_",
    ],
    "conn": [
        H + r"le_(create_con|ext_create_con|create_con_cancel|start_enc|ltk_req_reply|ltk_req_neg_reply"
            r"|rem_con_param_req_neg_reply|con_upd|set_phy|rd_phy|rd_chnl_map|set_host_ch_class)_cmd_(pre_)?handler$",
        H + r"(rd_rssi|rd_tx_pwr_lvl|rd_auth_payl_to|wr_auth_payl_to)_cmd_handler$",
        r"^(f_)?ll_(enc_req|enc_rsp|pause_enc_req|pause_enc_rsp|phy_req|phy_rsp|phy_update_ind|ping_req|ping_rsp"
        r"|start_enc_req|start_enc_rsp|channel_map_ind|connection_param_req|connection_param_rsp"
        r"|connection_update_ind|slave_feature_req|reject_ext_ind|reject_ind)_handler",
        r"^(f_)?llc_(op_|ll_|llcp_|loc_|rem_|auth_payl_|encrypt_ind)",
        r"^r_llc_(le_ping|ll_|loc_|rem_|con_|ch_map|dle|ver_|disconnect|hci_disconnected|init_term|proc_collision)",
        r"^(lld_acl_tx_cfm_handler|lld_ch_map_upd_cfm_handler|lld_disc_ind_handler|(f_)?lld_phy_upd_cfm_handler"
        r"|llm_ch_map_update_ind_handler|lld_con_param_upd_cfm_handler|lld_con_offset_upd_ind_handler"
        r"|(lld_init_end_ind_(pre_)?handler)|llm_new_host_class_to_handler|llm_ch_map_to_handler|r_llm_ch_map_update_hack"
        r"|hci_acl_data_handler|r_dl_upd_proc_start|lld_llcp_tx_cfm_handler|lld_llcp_rx_ind_handler_wrapper)$",
        r"^r_lld_init_(start|start_hack|start_hook|stop|end|sched|sched_hook|evt_|frm_|set_tx_power|cal_anchor"
        r"|process_pkt_tx)",
        r"^r_lld_con_",
        r"^(r_aes_|r_rw_crypto_aes_|r_rw_cryto_aes_cmac|rw_crypto_aes_encrypt_sync|rwip_aes_encrypt_sync"
        r"|llm_encrypt_ind_handler|r_llm_aes_res_cb)",
    ],
}
# One image per round; the conn rounds share the "conn" patterns (both roles).
IMAGES = {
    "sweep": ["sweep"], "dtm": ["dtm"], "extadv": ["extadv"], "peradv": ["peradv"],
    "conn": ["conn-central", "conn-peripheral"],
}


def build(desk):
    live = {n: e for n, e in desk.items() if e["verdict"] in ("board", "rom-bound")}
    out, problems = {}, []
    for rnd, patterns in TARGETED.items():
        targeted = set()
        for pattern in patterns:
            hits = {n for n in live if re.search(pattern, n)}
            if not hits:
                problems.append(f"{rnd}: pattern matches no outstanding body: {pattern}")
            targeted |= hits
        route = {n for n, e in live.items() if any(e["route"].startswith(r) for r in ROUTES[rnd])} - targeted

        def split(names):
            return {"flash": sorted(n for n in names if live[n]["verdict"] == "board"),
                    "rom": sorted(n for n in names if live[n]["verdict"] == "rom-bound")}
        out[rnd] = {"images": IMAGES[rnd], "routes": list(ROUTES[rnd]),
                    "targeted": split(targeted), "route": split(route)}
    covered = {n for r in out.values() for part in ("targeted", "route") for k in ("flash", "rom") for n in r[part][k]}
    summary = {
        "outstanding_live": len(live),
        "in_some_round": len(covered),
        "not_in_any_round": sorted(set(live) - covered),
    }
    return {"about": "Expected bodies per VHCI board round; generated by rounds.py from desk-1.json "
                     "(held bodies excluded there). See ROUNDS.md.",
            "rounds": out, "summary": summary}, problems


def main():
    desk = json.loads((HERE / "desk-1.json").read_text())["bodies"]
    data, problems = build(desk)
    text = json.dumps(data, indent=1, sort_keys=True) + "\n"
    target = HERE / "rounds.json"
    if "--check" in sys.argv[1:]:
        if problems:
            sys.exit("\n".join(problems))
        if not target.exists() or target.read_text() != text:
            sys.exit("rounds.json is stale: run rounds.py")
        print("rounds.json: current")
        return
    for problem in problems:
        print("warning:", problem, file=sys.stderr)
    target.write_text(text)
    for rnd, r in data["rounds"].items():
        print(f"{rnd:7} targeted flash {len(r['targeted']['flash']):3} rom {len(r['targeted']['rom']):3}   "
              f"route flash {len(r['route']['flash']):3} rom {len(r['route']['rom']):3}")
    print(f"in some round: {data['summary']['in_some_round']} of {data['summary']['outstanding_live']}")


if __name__ == "__main__":
    main()
