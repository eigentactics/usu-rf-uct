# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 28 (wl_cnx.o)."""

CALLBACK_BASE = 0x2b000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x400980
RET_MAP = {
    "chm_get_chan_info": RET_SLOT_BASE + 0,
    "hal_get_tsf_time": RET_SLOT_BASE + 4,
    "ieee80211_setup_rateset": RET_SLOT_BASE + 8,
    "pm_start": RET_SLOT_BASE + 12,
    "pm_stop": RET_SLOT_BASE + 16,
    "ieee80211_timer_process": RET_SLOT_BASE + 20,
    "cnx_do_handoff": RET_SLOT_BASE + 24,
    "cnx_remove_rc": RET_SLOT_BASE + 28,
    "check_bss_queue": RET_SLOT_BASE + 32,
    "chm_get_current_channel": RET_SLOT_BASE + 36,
    "cnx_can_do_obss_scan": RET_SLOT_BASE + 40,
    "cnx_check_bssid_in_blacklist": RET_SLOT_BASE + 44,
    "cnx_connect_to_bss": RET_SLOT_BASE + 48,
    "cnx_get_next_rc": RET_SLOT_BASE + 52,
    "cnx_rc_search": RET_SLOT_BASE + 56,
    "ieee80211_getmgtframe": RET_SLOT_BASE + 60,
    "ieee80211_is_40mhz_valid_bw": RET_SLOT_BASE + 64,
    "ieee80211_mgmt_output": RET_SLOT_BASE + 68,
    "ieee80211_phy_type_get": RET_SLOT_BASE + 72,
    "ieee80211_send_probereq": RET_SLOT_BASE + 76,
    "pm_is_open": RET_SLOT_BASE + 80,
    "scan_start": RET_SLOT_BASE + 84,
    "wifi_nvs_commit": RET_SLOT_BASE + 88,
    "wifi_nvs_get": RET_SLOT_BASE + 92,
    "wifi_nvs_set": RET_SLOT_BASE + 96,
    "osi_malloc_cb": RET_SLOT_BASE + 100,
    "osi_zalloc_cb": RET_SLOT_BASE + 104,
    "osi_rand16_cb": RET_SLOT_BASE + 108,
    "osi_rand32_cb": RET_SLOT_BASE + 112,
    "chm_acquire_lock": RET_SLOT_BASE + 116,
    "chm_check_channel_is_valid": RET_SLOT_BASE + 120,
    "chm_get_current_band": RET_SLOT_BASE + 124,
    "cnx_choose_rc": RET_SLOT_BASE + 128,
    "cnx_softap_csa": RET_SLOT_BASE + 132,
    "cnx_validate_owe_bss": RET_SLOT_BASE + 136,
    "hostap_ht_operation_update": RET_SLOT_BASE + 140,
    "ic_get_next_bcnoffset": RET_SLOT_BASE + 144,
    "ieee80211_cipher_name": RET_SLOT_BASE + 148,
    "ieee80211_is_ht_cipher": RET_SLOT_BASE + 152,
    "ieee80211_parse_wmeparams": RET_SLOT_BASE + 156,
    "ieee80211_regdomain_min_chan": RET_SLOT_BASE + 160,
    "ieee80211_sta_is_connected": RET_SLOT_BASE + 164,
    "scan_bitmap_to_channel_list": RET_SLOT_BASE + 168,
    "scan_get_type": RET_SLOT_BASE + 172,
    "scan_prefer_chan": RET_SLOT_BASE + 176,
    "sta_get_owe_data": RET_SLOT_BASE + 180,
    "wifi_sta_get_prof_password": RET_SLOT_BASE + 184,
    "wifi_wpa2_is_started": RET_SLOT_BASE + 188,
    "wifi_wps_is_started": RET_SLOT_BASE + 192,
    "osi_coex_cb": RET_SLOT_BASE + 196,
    "wpa_cb_8": RET_SLOT_BASE + 200,
    "wpa_cb_36": RET_SLOT_BASE + 204,
    "wpa2_cb_12": RET_SLOT_BASE + 208,
    "mesh_cb_144": RET_SLOT_BASE + 212,
}

CALLBACKS = (
    # External functions
    "check_bss_queue",
    "chm_acquire_lock",
    "chm_check_channel_is_valid",
    "chm_get_band_from_chan",
    "chm_get_chan_info",
    "chm_get_current_band",
    "chm_get_current_channel",
    "chm_release_lock",
    "chm_return_home_channel",
    "chm_start_op",
    "clear_bss_queue",
    "clear_ic_key",
    "cnx_get_authtype_strength",
    "ftm_initiator_on_disconnect",
    "ftm_responder_on_peer_leave",
    "hal_get_tsf_time",
    "hostap_del_mac_info_from_list",
    "hostap_ht_operation_update",
    "ic_del_key",
    "ic_del_key_all",
    "ic_del_ptk_and_gtk_alg",
    "ic_get_next_bcnoffset",
    "ic_register_tx_cb",
    "ic_set_trc",
    "ieee80211_adjust_2nd_chan",
    "ieee80211_amsdu_negotiate",
    "ieee80211_cipher_name",
    "ieee80211_getmgtframe",
    "ieee80211_ht_node_cleanup",
    "ieee80211_ht_updateparams",
    "ieee80211_is_40mhz_valid_bw",
    "ieee80211_is_ht_cipher",
    "ieee80211_mgmt_output",
    "ieee80211_mlme_connect_bss",
    "ieee80211_parse_obss_scan_param",
    "ieee80211_parse_wmeparams",
    "ieee80211_phy_mode_show",
    "ieee80211_phy_type_get",
    "ieee80211_pwrsave_node_cleanup",
    "ieee80211_regdomain_chan_in_range",
    "ieee80211_regdomain_min_chan",
    "ieee80211_regdomain_update_in_connect",
    "ieee80211_send_mgmt",
    "ieee80211_send_probereq",
    "ieee80211_set_max_rate",
    "ieee80211_set_phy_bw",
    "ieee80211_set_shortslottime",
    "ieee80211_set_tim",
    "ieee80211_set_tx_desc",
    "ieee80211_setup_phy_mode",
    "ieee80211_setup_rates",
    "ieee80211_setup_rateset",
    "ieee80211_sta_is_connected",
    "ieee80211_sta_new_state",
    "ieee80211_timer_process",
    "ieee80211_update_channel",
    "ieee80211_update_phy_country",
    "ieee80211_wme_updateparams",
    "pm_coex_set_reconnect_policy",
    "pm_disable_keep_alive_timer",
    "pm_enable_keep_alive_timer",
    "pm_is_open",
    "pm_on_coex_schm_process_restart",
    "pm_on_coex_schm_status_config",
    "pm_send_probe_start",
    "pm_send_probe_stop",
    "pm_set_bss_max_idle",
    "pm_start",
    "pm_stop",
    "pm_wake_done",
    "ppInstallKey",
    "scan_add_bssid",
    "scan_add_probe_ssid",
    "scan_bitmap_to_channel_list",
    "scan_build_chan_list",
    "scan_cancel",
    "scan_get_type",
    "scan_prefer_chan",
    "scan_remove_bssid",
    "scan_remove_probe_ssid",
    "scan_set_act_duration",
    "scan_set_current_scan_times",
    "scan_set_desChan",
    "scan_set_pas_duration",
    "scan_start",
    "scan_update_scan_history",
    "sta_get_owe_data",
    "wifi_event_post",
    "wifi_get_macaddr",
    "wifi_log",
    "wifi_mesh_event_post",
    "wifi_nvs_commit",
    "wifi_nvs_get",
    "wifi_nvs_set",
    "wifi_set_rx_policy",
    "wifi_sta_get_prof_password",
    "wifi_station_save_ap_channel",
    "wifi_wpa2_is_started",
    "wifi_wps_is_started",
    # Same-member functions
    "_cnx_start_connect_without_scan",
    "cnx_add_to_blacklist",
    "cnx_beacon_timeout",
    "cnx_bss_init",
    "cnx_cal_rc_util",
    "cnx_can_do_obss_scan",
    "cnx_check_bssid_in_blacklist",
    "cnx_choose_rc",
    "cnx_clear_blacklist",
    "cnx_connect_next_ap_timeout",
    "cnx_connect_op",
    "cnx_connect_to_bss",
    "cnx_csa_fn",
    "cnx_do_handoff",
    "cnx_get_next_rc",
    "cnx_handshake_timeout",
    "cnx_node_leave",
    "cnx_node_remove",
    "cnx_obss_scan",
    "cnx_obss_scan_done_cb",
    "cnx_obss_scan_timeout",
    "cnx_owe_resync_data",
    "cnx_probe_rc",
    "cnx_probe_rc_tx_cb",
    "cnx_rc_search",
    "cnx_rc_update_state_metric",
    "cnx_remove_all_rc",
    "cnx_remove_from_blacklist",
    "cnx_remove_rc",
    "cnx_remove_rc_except",
    "cnx_softap_csa",
    "cnx_sta_connect_led_timer_cb",
    "cnx_sta_pm.part.0",
    "cnx_start_handoff_cb",
    "cnx_start_obss_scan",
    "cnx_traverse_rc_lis_done",
    "cnx_validate_owe_bss",
    "ic_set_sta",
    "mgd_probe_send_timeout",
    "send_ap_probe",
    "update_ic_params_using_bss.part.0",
    # Indirect callback stubs
    "probe_rc_cb",
    "wpa2_cb_0",
    "wpa2_cb_4",
    "wpa2_cb_12",
    "wps_cb_12",
    "wapi_cb_16",
    "wpa_cb_8",
    "wpa_cb_12",
    "wpa_cb_16",
    "wpa_cb_36",
    "wpa_cb_40",
    "wpa_cb_52",
    "wpa_cb_100",
    "mesh_cb_12",
    "mesh_cb_116",
    "mesh_cb_144",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_timer_arm_cb",
    "osi_timer_setfn_cb",
    "osi_free_cb",
    "osi_malloc_cb",
    "osi_zalloc_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_rand16_cb",
    "osi_rand32_cb",
    "osi_coex_cb",
)

CALLBACK_ADDRS = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
ADDR_TO_NAME = {addr: name for name, addr in CALLBACK_ADDRS.items()}


def stub_asm(selected=None):
    lines = [".section .wave28_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if selected is None or name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"__w28_unused_{i}:")
        if name == "cnx_get_authtype_strength":
            lines.append("  ret")
        elif name == "chm_get_band_from_chan":
            lines.append("  sltiu t0, a0, 15")
            lines.append("  xori a0, t0, 1")
            lines.append("  addi a0, a0, 1")
            lines.append("  ret")
        elif name == "cnx_cal_rc_util":
            lines.append("  lw a0, 200(a0)")
            lines.append("  ret")
        elif name == "ieee80211_regdomain_chan_in_range":
            lines.append("  addi a0, a0, -1")
            lines.append("  sltiu a0, a0, 14")
            lines.append("  ret")
        elif name in RET_MAP:
            addr = RET_MAP[name]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
            lines.append("  ret")
        else:
            lines.append("  li a0, 0")
            lines.append("  ret")
    lines.extend([
        ".section .text.memmove, \"ax\"",
        ".global memmove",
        "memmove:",
        "  mv t0, a0",
        "  beqz a2, 3f",
        "  bltu a0, a1, 1f",
        "  add a3, a0, a2",
        "  add a4, a1, a2",
        "2:",
        "  addi a3, a3, -1",
        "  addi a4, a4, -1",
        "  lbu a5, 0(a4)",
        "  sb a5, 0(a3)",
        "  addi a2, a2, -1",
        "  bnez a2, 2b",
        "  mv a0, t0",
        "  ret",
        "1:",
        "  lbu a5, 0(a1)",
        "  sb a5, 0(a0)",
        "  addi a0, a0, 1",
        "  addi a1, a1, 1",
        "  addi a2, a2, -1",
        "  bnez a2, 1b",
        "3:",
        "  mv a0, t0",
        "  ret",
    ])
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
    a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("chm_return_home_channel", "chm_release_lock",
                  "pm_disable_keep_alive_timer", "pm_enable_keep_alive_timer",
                  "cnx_do_handoff", "wpa2_cb_0", "wpa2_cb_4", "wpa2_cb_12", "wps_cb_12",
                  "wpa_cb_100", "mesh_cb_144", "osi_coex_cb",
                  "chm_get_current_channel", "chm_get_current_band",
                  "clear_bss_queue", "cnx_can_do_obss_scan", "cnx_get_next_rc",
                  "cnx_obss_scan", "cnx_start_obss_scan", "ieee80211_adjust_2nd_chan",
                  "ieee80211_is_ht_cipher", "ieee80211_sta_is_connected",
                  "ieee80211_update_phy_country", "ftm_initiator_on_disconnect",
                  "ic_get_next_bcnoffset", "pm_coex_set_reconnect_policy",
                  "pm_is_open", "pm_on_coex_schm_process_restart",
                  "pm_send_probe_start", "pm_send_probe_stop",
                  "pm_wake_done", "scan_cancel", "scan_get_type", "scan_remove_bssid",
                  "send_ap_probe", "sta_get_owe_data", "wifi_nvs_commit", "wifi_nvs_get",
                  "wifi_sta_get_prof_password", "wifi_wpa2_is_started", "wifi_wps_is_started",
                  "_cnx_start_connect_without_scan", "cnx_clear_blacklist",
                  "cnx_remove_all_rc", "update_ic_params_using_bss.part.0",
                  "osi_rand16_cb", "osi_rand32_cb"):
        machine.band_calls.append((name,))
    elif name == "cnx_choose_rc":
        machine.band_calls.append((name,))
        if machine.name == "cnx_do_handoff" and sum(1 for c in machine.band_calls if c[0] == "cnx_choose_rc") >= 2:
            cpu.mem_write(RET_MAP["cnx_choose_rc"], b"\x00\x00\x00\x00")
    elif name in ("chm_get_chan_info", "chm_check_channel_is_valid", "chm_get_band_from_chan",
                  "clear_ic_key", "cnx_add_to_blacklist", "cnx_cal_rc_util",
                  "cnx_get_authtype_strength", "cnx_node_leave", "cnx_node_remove",
                  "cnx_owe_resync_data", "cnx_remove_from_blacklist", "cnx_remove_rc_except",
                  "cnx_validate_owe_bss", "ftm_responder_on_peer_leave", "pm_stop",
                  "hal_get_tsf_time", "hostap_ht_operation_update",
                  "ic_del_ptk_and_gtk_alg", "ieee80211_cipher_name",
                  "ieee80211_ht_node_cleanup", "ieee80211_pwrsave_node_cleanup",
                  "ieee80211_regdomain_chan_in_range", "ieee80211_regdomain_min_chan",
                  "ieee80211_set_max_rate", "pm_on_coex_schm_status_config",
                  "pm_set_bss_max_idle", "scan_add_bssid", "scan_prefer_chan",
                  "scan_set_desChan", "scan_set_pas_duration", "wifi_set_rx_policy",
                  "wapi_cb_16", "wpa_cb_8", "wpa_cb_12", "wpa_cb_16", "wpa_cb_40", "mesh_cb_12",
                  "cnx_remove_rc", "cnx_sta_pm.part.0", "check_bss_queue",
                  "cnx_check_bssid_in_blacklist", "cnx_connect_to_bss",
                  "cnx_probe_rc", "cnx_rc_search", "ic_del_key",
                  "ieee80211_is_40mhz_valid_bw", "ieee80211_phy_type_get",
                  "ieee80211_update_channel", "scan_remove_probe_ssid",
                  "wifi_station_save_ap_channel",
                  "osi_timer_disarm_cb", "osi_timer_done_cb", "osi_free_cb",
                  "osi_malloc_cb", "osi_zalloc_cb", "osi_lock_cb", "osi_unlock_cb"):
        if name == "wpa_cb_16" and machine.name == "cnx_do_handoff":
            state = cpu.mem_read(arena + 0x3f81, 1)[0]
            if state != 0xff:
                vap = int.from_bytes(cpu.mem_read(arena + 0x20 + 16, 4), "little")
                cpu.mem_write(vap + 320, bytes([state]))
        machine.band_calls.append((name, a0))
    elif name == "wpa_cb_36":
        blob = bytes(cpu.mem_read(a0, 40)).hex() if a0 >= 0x1000 else ""
        machine.band_calls.append((name, blob))
    elif name == "wpa_cb_52":
        # wpa_ap_get_peer_spp_msg(sm_data, spp_cap, spp_req) (esp_wpa_main.c): sm_data is a
        # struct sta_info, whose wpa_sm is at +24 (next, hnext, addr[6], flags, eapol_sm).
        # With sta or sta->wpa_sm NULL it returns without writing either output.
        sm = int.from_bytes(cpu.mem_read(a0 + 24, 4), "little") if a0 else 0
        if sm:
            if a1 >= 0x1000:
                cpu.mem_write(a1, b"\x01")
            if a2 >= 0x1000:
                # bool *spp_req (value audit: a bool is 0 or 1; 0 keeps cap and req distinguishable)
                cpu.mem_write(a2, b"\x00")
        # a1/a2 are set at every retail call; record them, a stack slot as "SP" (arity sweep, verifier-audit-02/arity).
        machine.band_calls.append((name, a0, ("SP" if 0x700000 <= a1 <= 0x900000 else a1), ("SP" if 0x700000 <= a2 <= 0x900000 else a2)))
    elif name == "ieee80211_phy_mode_show":
        if a1 >= 0x1000:
            cpu.mem_write(a1, b"11n\x00")
        machine.band_calls.append((name, a0))
    elif name == "scan_set_current_scan_times":
        blob = bytes(cpu.mem_read(a0, 12)).hex() if a0 >= 0x1000 else ""
        machine.band_calls.append((name, blob, a1))
    elif name == "ppInstallKey":
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        arg8 = int.from_bytes(cpu.mem_read(sp, 4), "little")
        seq = bytes(cpu.mem_read(a4, 8)).hex() if a4 >= 0x1000 else ""
        machine.band_calls.append((name, a0, a1, a2, a3, seq, a5, a6, a7, arg8))
    elif name == "wifi_mesh_event_post":
        blob = bytes(cpu.mem_read(a1, a2)).hex() if (a1 >= 0x1000 and 0 < a2 <= 32) else ""
        machine.band_calls.append((name, a0, a2, blob))
    elif name == "wifi_get_macaddr":
        if a1 >= 0x1000:
            cpu.mem_write(a1, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, a0 & 0xff]))
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_getmgtframe":
        ret = int.from_bytes(cpu.mem_read(RET_MAP["ieee80211_getmgtframe"], 4), "little")
        if ret and a0 >= 0x1000:
            cpu.mem_write(a0, (arena + 0x1e00).to_bytes(4, "little"))
        machine.band_calls.append((name, a1, a2))
    elif name == "ic_set_trc":
        blob = bytes(cpu.mem_read(a0, 28)).hex() if a0 >= 0x1000 else ""
        machine.band_calls.append((name, blob))
    elif name == "wifi_event_post":
        if a1 >= 0x1000 and a2 == 41 and machine.name == "cnx_start_handoff_cb":
            blob = bytes(cpu.mem_read(a1 + 39, 1)).hex()
        elif a1 >= 0x1000 and 0 < a2 <= 64:
            blob = bytes(cpu.mem_read(a1, a2)).hex()
        else:
            blob = ""
        machine.band_calls.append((name, a0, a2, blob))
    elif name == "ieee80211_send_probereq":
        sa = bytes(cpu.mem_read(a1, 6)).hex() if a1 >= 0x1000 else ""
        machine.band_calls.append((name, a0, sa, a2, a3, a4, a5, a6, a7))
    elif name in ("probe_rc_cb", "cnx_bss_init", "cnx_connect_op", "cnx_softap_csa",
                  "cnx_traverse_rc_lis_done", "hostap_del_mac_info_from_list",
                  "ic_del_key_all", "ic_set_sta", "ieee80211_parse_obss_scan_param",
                  "ieee80211_parse_wmeparams", "ieee80211_regdomain_update_in_connect",
                  "ieee80211_set_shortslottime", "ieee80211_set_tim",
                  "ieee80211_setup_phy_mode", "ieee80211_wme_updateparams",
                  "scan_bitmap_to_channel_list", "scan_build_chan_list", "scan_set_act_duration"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("chm_acquire_lock", "ieee80211_amsdu_negotiate", "ieee80211_ht_updateparams",
                  "ieee80211_mlme_connect_bss", "ieee80211_send_mgmt", "ieee80211_set_phy_bw",
                  "ieee80211_timer_process", "ic_register_tx_cb", "ieee80211_sta_new_state",
                  "cnx_rc_update_state_metric", "ieee80211_mgmt_output", "wifi_nvs_set",
                  "osi_timer_arm_cb", "osi_timer_setfn_cb"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("ieee80211_setup_rates", "ieee80211_setup_rateset",
                  "mesh_cb_116", "scan_add_probe_ssid", "scan_start", "scan_update_scan_history"):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "ieee80211_set_tx_desc":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "chm_start_op":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name == "pm_start":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6))
    else:
        machine.band_calls.append((name, a0, a1, a2))
