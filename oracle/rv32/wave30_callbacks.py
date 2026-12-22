# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 30 (ieee80211_ioctl.o)."""

import log_reentry

CALLBACK_BASE = 0x2c000
STUB_STRIDE = 8

CALLBACKS = (
    # Indirect / OSI / mesh / rmac / ipc / ioctl callbacks
    "osi_cb_4",
    "osi_lock",
    "osi_unlock",
    "osi_cb_164",
    "osi_free",
    "osi_cb_200",
    "osi_cb_204",
    "osi_cb_208",
    "osi_cb_212",
    "osi_cb_220",
    "osi_timer_arm",
    "osi_timer_disarm",
    "osi_timer_done",
    "osi_timer_setfn",
    "osi_cb_244",
    "osi_cb_248",
    "osi_cb_252",
    "osi_cb_316",
    "mesh_cb_48",
    "mesh_cb_152",
    "mesh_cb_156",
    "mesh_cb_164",
    "n80211_cb_204",
    "rmac_orig_scan_cb",
    "wpa2_cb",
    "ipc_cb",
    "ioctl_cb_1",
    "ioctl_cb_2",
    # Wave 30a external & intra-member calls
    "chm_cancel_op",
    "esf_buf_setup_for_mesh",
    "esp_wifi_ipc_internal",
    "ftm_start_initiator_local",
    "ic_csi_set_config",
    "ic_deinit",
    "ic_disable_rx",
    "ic_enable_rx",
    "ic_get_pp_hdl",
    "ic_register_config_cb",
    "ic_register_timer_post_cb",
    "ic_set_csi",
    "ic_set_promis_ctrl_filter",
    "ic_set_promis_filter",
    "ic_update_listen_interval",
    "ic_update_tsf_tick_interval",
    "ieee80211_ifdetach",
    "ieee80211_mesh_quick_deinit",
    "ieee80211_mesh_quick_init",
    "ieee80211_public_action_send_mesh_awake",
    "ieee80211_set_appie",
    "ieee80211_timer_process",
    "ieee80211_vnd_mesh_quick_get",
    "ieee80211_vnd_mesh_quick_set",
    "ieee80211_vnd_mesh_roots_get",
    "ieee80211_vnd_mesh_roots_set",
    "mesh_clear_parent_candidate",
    "mesh_get_parent_candidate",
    "mesh_get_parent_monitor_config",
    "mesh_get_rssi_threshold",
    "mesh_set_ie_crypto_config",
    "mesh_set_parent_candidate",
    "mesh_set_parent_monitor_config",
    "mesh_set_rssi_threshold",
    "misc_nvs_restore",
    "offchan_action_tx_req",
    "offchan_roc_req",
    "offchan_trigger_in_progress",
    "phy_set_most_tpw",
    "pm_coex_pwr_configure",
    "pm_coex_schm_process",
    "pm_connectionless_module_set_wake_interval",
    "pm_on_coex_start",
    "pm_on_sample_beacon",
    "pm_register_connectionless_wake_window",
    "pm_set_sleep_type",
    "pm_tbtt_quick_wake_configure",
    "pm_unregister_connectionless_wake_window",
    "pm_wake_done",
    "pm_wake_up",
    "sta_rx_csa",
    "wifi_ap_reg_rxcb",
    "wifi_deinit",
    "wifi_log",
    "wifi_mesh_sta_disassoc",
    "wifi_nvs_restore",
    "wifi_scan_restore_random_mac",
    "wifi_set_rx_policy",
    "wifi_sta_reg_rxcb",
    "wpa_crypto_funcs_init",
    # Function address references in Wave 30a
    "ieee80211_ioctl_process",
    "wifi_wps_start",
    "wifi_wps_stop",
    # Wave 30b external & intra-member calls
    "_do_wifi_disconnect",
    "_do_wifi_start",
    "_do_wifi_stop",
    "adc2_wifi_acquire",
    "ant_dft_cfg",
    "ant_wifirx_cfg",
    "ant_wifitx_cfg",
    "chm_get_band_from_chan",
    "chm_get_current_channel",
    "chm_get_home_channel",
    "chm_set_home_channel",
    "cnx_sta_scan_cmd",
    "cnx_start_obss_scan",
    "cnx_stop_obss_scan",
    "esp_wifi_get_config",
    "esp_wifi_get_mode",
    "hal_get_tsf_time",
    "hostap_ht_operation_update",
    "ic_mac_deinit",
    "ic_mac_init",
    "ic_register_pm_tx_null_cb",
    "ic_register_timer_cb",
    "ic_set_beacon_int",
    "ic_set_vif",
    "ic_stop_sw_txq",
    "ic_txq_empty",
    "ieee80211_adjust_2nd_chan",
    "ieee80211_cnx_attach",
    "ieee80211_empty_txq",
    "ieee80211_ht_attach",
    "ieee80211_ht_deattach",
    "ieee80211_ifattach",
    "ieee80211_is_40mhz_valid_bw",
    "ieee80211_output_init",
    "ieee80211_phy_2nd_chan_is_valid",
    "ieee80211_phy_init",
    "ieee80211_pm_tx_null_process",
    "ieee80211_regdomain_ap_min_chan",
    "ieee80211_regdomain_check_ap_channel",
    "ieee80211_regdomain_check_channel",
    "ieee80211_regdomain_get_country",
    "ieee80211_send_mgmt",
    "ieee80211_set_hmac_stop",
    "ieee80211_set_phy_2nd_chan",
    "ieee80211_set_phy_bw",
    "ieee80211_timer_do_process",
    "ieee80211_update_phy_country",
    "offchan_in_progress",
    "pm_mac_sleep",
    "pm_mac_wakeup",
    "reset_cs_thres",
    "scan_cancel",
    "scan_flush_all_tx_buf",
    "scan_reset_default_app_params",
    "scan_reset_offchan_duration",
    "sta_set_rmac_restart",
    "wifi_ant_config_check",
    "wifi_check_chan_param",
    "wifi_get_rand_macaddr",
    "wifi_hw_start",
    "wifi_hw_stop",
    "wifi_mode_set",
    "wifi_nvs_commit",
    "wifi_nvs_compare_cfg_diff",
    "wifi_nvs_deinit",
    "wifi_nvs_get",
    "wifi_nvs_reset_current_ap_info",
    "wifi_nvs_set",
    "wifi_set_rmac_timer",
    "wifi_sta_change_mac_internal",
    "wifi_sta_set_scan_default_params",
    "wifi_station_stop",
    # Extra return slots (not stubs, just RET_MAP indices)
    "esp_wifi_get_mode_out",
    "wifi_nvs_set2",
    # Wave 30c1 callbacks
    "osi_sem_give",
    "osi_rand",
    "osi_malloc",
    "osi_malloc2",
    "n80211_cb_196",
    "n80211_cb_200",
    "ioctl_fn_cb",
    "adc2_wifi_release",
    "chm_get_current_band",
    "chm_set_snd_chan",
    "cnx_csa_cancel_pending_connect",
    "cnx_node_leave",
    "cnx_node_search",
    "cnx_remove_all_rc",
    "cnx_sta_connect_cmd",
    "ic_init",
    "ic_set_fix_rate",
    "ic_set_mac",
    "ieee80211_action_vendor_reset_seq_state",
    "ieee80211_espnow_get_init_flag",
    "ieee80211_psq_init",
    "ieee80211_set_phy_mode",
    "ieee80211_sta_disconnect",
    "ieee80211_sta_is_connected",
    "ieee80211_sta_new_state",
    "wifi_check_and_handle_rmac_timer_pending",
    "wifi_destroy_sta",
    "wifi_event_post",
    "wifi_phy_bw_is_valid",
    "wifi_phy_bw_is_valid2",
    "wifi_pmk_is_valid",
    "wifi_set_bw_nvs",
    "wifi_sta_set_random_macaddr",
    "wifi_station_start",
    "wifi_txq_empty",
    "wifi_nvs_compare_cfg_diff2",
    "ieee80211_send_mgmt2",
    "ieee80211_protocol_attach",
    # Wave 30c2 callbacks
    "osi_sem_take",
    "osi_sem_create",
    "osi_cb_256",
    "osi_cb_260",
    "osi_cb_392",
    "osi_cb_396",
    "chip_disable",
    "chip_enable",
    "chm_deinit",
    "chm_init",
    "chm_set_current_channel",
    "cipher_map_net80211_to_public_cipher",
    "cnx_softap_csa",
    "current_task_is_wifi_task",
    "hostap_add_in_mac_list",
    "hostap_del_mac_info_from_list",
    "hostap_query_mac_in_list",
    "ic_clear_interrupt_handler",
    "ic_set_interrupt_handler",
    "ic_stop_hw_txq",
    "ieee80211_regdomain_get_country_info",
    "ieee80211_scan_attach",
    "ieee80211_scan_deattach",
    "ieee80211_sta_scan",
    "is_off_channel",
    "pm_disconnected_start",
    "pm_disconnected_stop",
    "pm_noise_check_disable",
    "pm_noise_check_enable",
    "pp_post",
    "wifi_ant_to_ant_type",
    "wifi_api_lock",
    "wifi_api_unlock",
    "wifi_check_home_channel",
    "wifi_crypto_init",
    "wifi_get_init_state",
    "wifi_hmac_init",
    "wifi_hw_mode_switch",
    "wifi_is_stop_in_progress",
    "wifi_lmac_init",
    "wifi_nvs_init",
    "wifi_reset_mac",
    "wifi_sta_restore_default_mac",
    "wifi_stop_old_mode",
    "wifi_stop_sw_txq",
    "scan_done_restore_mac_wrapper",
    "chm_get_band_from_chan2",
    "wifi_mode_set2",
    "reg_country_ch_min",
    "reg_country_ch_max",
    "reg_country_pwr",
    # Wave 30c3 callbacks
    "ieee80211_is_robust_mgmt_frm",
    "ieee80211_get_robustmgtframe",
    "ieee80211_getmgtframe",
    "ieee80211_set_tx_desc",
    "ieee80211_mgmt_output",
    "ieee80211_sta_connect",
    "is_valid_sta_mac",
    "is_valid_sta_mac2",
    "map_wifi_config_sae_pwe_to_supp",
    "cnx_clear_blacklist",
    "cnx_get_authtype_strength",
    "sta_is_wpa3_enabled",
    "wifi_station_set_config_local_2",
    "band2str",
    "hexstr2bin",
    "ieee80211_regdomain_ap_max_chan",
    "wDev_Set_Beacon_Int",
    "wifi_set_default_ssid",
    "wifi_softap_max_support_num",
    "n80211_cb_208",
    "wpa_cb_80",
    "wpa_cb_88",
    "wpa_cb_104",
    "pbkdf2_cb",
    "wifi_nvs_set_fail_at",
)

RET_SLOT_BASE = 0x400980
RET_MAP = {name: RET_SLOT_BASE + 4 * i for i, name in enumerate(CALLBACKS)}

ARITY = {
    "osi_cb_4": 0,
    "osi_cb_164": 0,
    "osi_cb_200": 0,
    "osi_cb_204": 0,
    "osi_cb_208": 0,
    "osi_cb_212": 0,
    "osi_cb_244": 0,
    "osi_cb_248": 0,
    "osi_cb_252": 0,
    "n80211_cb_204": 0,
    "_do_wifi_disconnect": 0,
    "adc2_wifi_acquire": 0,
    "chm_get_current_channel": 0,
    "chm_get_home_channel": 0,
    "cnx_start_obss_scan": 0,
    "cnx_stop_obss_scan": 0,
    "ic_deinit": 0,
    "ic_disable_rx": 0,
    "ic_enable_rx": 0,
    "ic_get_pp_hdl": 0,
    "ic_mac_deinit": 0,
    "ic_mac_init": 0,
    "ic_stop_sw_txq": 0,
    "ic_txq_empty": 0,
    "ieee80211_adjust_2nd_chan": 0,
    "ieee80211_cnx_attach": 0,
    "ieee80211_ifattach": 0,
    "ieee80211_ifdetach": 0,
    "ieee80211_mesh_quick_deinit": 0,
    "ieee80211_output_init": 0,
    "ieee80211_regdomain_get_country": 0,
    "ieee80211_set_hmac_stop": 1,
    "ieee80211_update_phy_country": 0,
    "mesh_clear_parent_candidate": 0,
    "misc_nvs_restore": 0,
    "offchan_in_progress": 0,
    "offchan_trigger_in_progress": 0,
    "pm_mac_sleep": 0,
    "pm_mac_wakeup": 0,
    "pm_wake_done": 0,
    "pm_wake_up": 0,
    "reset_cs_thres": 0,
    "scan_cancel": 0,
    "scan_reset_default_app_params": 0,
    "scan_reset_offchan_duration": 0,
    "wifi_deinit": 0,
    "wifi_nvs_commit": 0,
    "wifi_nvs_deinit": 0,
    "wifi_nvs_get": 0,
    "wifi_nvs_reset_current_ap_info": 0,
    "wifi_nvs_restore": 0,
    "wifi_scan_restore_random_mac": 0,
    "wifi_station_stop": 0,
    "osi_rand": 0,
    "n80211_cb_196": 0,
    "n80211_cb_200": 0,
    "adc2_wifi_release": 0,
    "chm_get_current_band": 0,
    "cnx_csa_cancel_pending_connect": 0,
    "cnx_remove_all_rc": 0,
    "ieee80211_action_vendor_reset_seq_state": 0,
    "ieee80211_espnow_get_init_flag": 0,
    "ieee80211_sta_disconnect": 0,
    "ieee80211_sta_is_connected": 0,
    "wifi_check_and_handle_rmac_timer_pending": 0,
    "wifi_destroy_sta": 0,
    "wifi_sta_set_random_macaddr": 0,
    "wifi_txq_empty": 0,
    "osi_sem_create": 0,
    "osi_cb_256": 0,
    "osi_cb_260": 0,
    "osi_cb_392": 0,
    "osi_cb_396": 0,
    "chip_disable": 0,
    "chip_enable": 0,
    "chm_deinit": 0,
    "current_task_is_wifi_task": 0,
    "ic_clear_interrupt_handler": 0,
    "ic_set_interrupt_handler": 0,
    "ic_stop_hw_txq": 0,
    "ieee80211_scan_deattach": 0,
    "is_off_channel": 0,
    "pm_disconnected_start": 0,
    "pm_disconnected_stop": 0,
    "pm_noise_check_disable": 0,
    "pm_noise_check_enable": 0,
    "wifi_api_lock": 0,
    "wifi_api_unlock": 0,
    "wifi_check_home_channel": 0,
    "wifi_get_init_state": 0,
    "wifi_hmac_init": 0,
    "wifi_is_stop_in_progress": 0,
    "wifi_nvs_init": 0,
    "wifi_reset_mac": 0,
    "wifi_sta_restore_default_mac": 0,
    "wifi_stop_sw_txq": 0,
    "ieee80211_sta_connect": 0,
    "cnx_clear_blacklist": 0,
    "sta_is_wpa3_enabled": 0,
    "wifi_set_default_ssid": 0,
    "wifi_softap_max_support_num": 0,
    # 1-arg
    "osi_lock": 1,
    "osi_unlock": 1,
    "osi_free": 1,
    "osi_timer_disarm": 1,
    "osi_timer_done": 1,
    "mesh_cb_48": 1,
    "mesh_cb_164": 1,
    "wpa2_cb": 1,
    "ipc_cb": 1,
    "ioctl_cb_1": 1,
    "ioctl_cb_2": 1,
    "ieee80211_ioctl_process": 1,
    "_do_wifi_start": 1,
    "_do_wifi_stop": 1,
    "ant_dft_cfg": 1,
    "chm_cancel_op": 1,
    "chm_get_band_from_chan": 1,
    "esf_buf_setup_for_mesh": 1,
    "ftm_start_initiator_local": 1,
    "hal_get_tsf_time": 1,
    "hostap_ht_operation_update": 1,
    "ic_csi_set_config": 1,
    "ic_register_config_cb": 1,
    "ic_register_pm_tx_null_cb": 1,
    "ic_register_timer_cb": 1,
    "ic_register_timer_post_cb": 1,
    "ic_set_beacon_int": 1,
    "ic_set_csi": 1,
    "ic_set_promis_ctrl_filter": 1,
    "ic_set_promis_filter": 1,
    "ic_update_listen_interval": 1,
    "ic_update_tsf_tick_interval": 1,
    "ieee80211_empty_txq": 1,
    "ieee80211_ht_attach": 1,
    "ieee80211_ht_deattach": 1,
    "ieee80211_is_40mhz_valid_bw": 1,
    "ieee80211_phy_2nd_chan_is_valid": 1,
    "ieee80211_regdomain_ap_min_chan": 1,
    "ieee80211_regdomain_check_ap_channel": 1,
    "ieee80211_regdomain_check_channel": 1,
    "ieee80211_set_phy_2nd_chan": 1,
    "mesh_get_parent_candidate": 1,
    "mesh_get_parent_monitor_config": 1,
    "mesh_get_rssi_threshold": 1,
    "mesh_set_ie_crypto_config": 1,
    "mesh_set_parent_monitor_config": 1,
    "mesh_set_rssi_threshold": 1,
    "phy_set_most_tpw": 1,
    "pm_coex_pwr_configure": 1,
    "pm_coex_schm_process": 1,
    "pm_connectionless_module_set_wake_interval": 1,
    "pm_on_coex_start": 1,
    "pm_on_sample_beacon": 1,
    "pm_register_connectionless_wake_window": 1,
    "pm_set_sleep_type": 1,
    "pm_tbtt_quick_wake_configure": 1,
    "pm_unregister_connectionless_wake_window": 1,
    "scan_flush_all_tx_buf": 1,
    "wifi_ant_config_check": 1,
    "wifi_ap_reg_rxcb": 1,
    "wifi_hw_start": 1,
    "wifi_hw_stop": 1,
    "wifi_mesh_sta_disassoc": 1,
    "wifi_mode_set": 1,
    "wifi_set_rmac_timer": 1,
    "wifi_set_rx_policy": 1,
    "wifi_sta_reg_rxcb": 1,
    "wifi_sta_set_scan_default_params": 1,
    "wpa_crypto_funcs_init": 1,
    "osi_sem_give": 1,
    "ioctl_fn_cb": 1,
    "chm_set_snd_chan": 1,
    "cnx_node_leave": 1,
    "cnx_node_search": 1,
    "cnx_sta_connect_cmd": 1,
    "wifi_pmk_is_valid": 1,
    "wifi_station_start": 1,
    "chm_init": 1,
    "cipher_map_net80211_to_public_cipher": 1,
    "ieee80211_scan_attach": 1,
    "wifi_ant_to_ant_type": 1,
    "wifi_crypto_init": 1,
    "wifi_lmac_init": 1,
    "map_wifi_config_sae_pwe_to_supp": 1,
    "cnx_get_authtype_strength": 1,
    "band2str": 1,
    "ieee80211_regdomain_ap_max_chan": 1,
    "wDev_Set_Beacon_Int": 1,
    # 2-arg
    "ieee80211_is_robust_mgmt_frm": 2,
    "wifi_station_set_config_local_2": 2,
    # 3-arg
    "ieee80211_mgmt_output": 3,
    "hexstr2bin": 3,
    # 2-arg
    "osi_sem_take": 2,
    "hostap_add_in_mac_list": 2,
    "hostap_del_mac_info_from_list": 2,
    "hostap_query_mac_in_list": 2,
    "ieee80211_sta_scan": 2,
    "pp_post": 2,
    "wifi_hw_mode_switch": 2,
    "wifi_stop_old_mode": 2,
    # 2-arg
    "ic_set_mac": 2,
    "ieee80211_psq_init": 2,
    "wifi_set_bw_nvs": 2,
    # 3-arg
    "ic_init": 3,
    "ic_set_fix_rate": 3,
    "ieee80211_sta_new_state": 3,
    "ieee80211_protocol_attach": 3,
    "n80211_cb_200": 0,
    "n80211_cb_208": 2,
    "wpa_cb_80": 0,
    "wpa_cb_88": 0,
    "wpa_cb_104": 0,
    "pbkdf2_cb": 6,
    # 4-arg
    "ieee80211_set_phy_mode": 4,
    # 2-arg
    "ant_wifitx_cfg": 2,
    "esp_wifi_ipc_internal": 2,
    "ieee80211_vnd_mesh_quick_get": 2,
    "ieee80211_vnd_mesh_quick_set": 2,
    "mesh_cb_152": 2,
    "offchan_action_tx_req": 2,
    "offchan_roc_req": 2,
    "rmac_orig_scan_cb": 2,
    "sta_rx_csa": 2,
    "wifi_check_chan_param": 2,
    # 3-arg
    "ant_wifirx_cfg": 3,
    "cnx_sta_scan_cmd": 3,
    "ieee80211_mesh_quick_init": 3,
    "ieee80211_phy_init": 3,
    "ieee80211_public_action_send_mesh_awake": 3,
    "ieee80211_send_mgmt": 3,
    "ieee80211_set_phy_bw": 3,
    "ieee80211_timer_process": 3,
    "ieee80211_vnd_mesh_roots_get": 3,
    "ieee80211_vnd_mesh_roots_set": 3,
    "mesh_set_parent_candidate": 3,
    "osi_timer_arm": 3,
    "osi_timer_setfn": 3,
    "wifi_log": 3,
    "wifi_nvs_set": 3,
    # 4-arg
    "ieee80211_set_appie": 4,
}


def stub_asm(selected=None):
    lines = [
        '.section .wave30_callbacks, "ax", @progbits',
        ".option norvc",
        ".balign 4",
    ]
    for index, name in enumerate(CALLBACKS):
        lines.append(f".org {index * STUB_STRIDE}")
        if selected is None or name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        lines.append("    ret")
    lines.append("")
    return "\n".join(lines)


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)

    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        # Opt-in re-entrant app log hook (log_reentry.py); a no-op for cases without one.
        log_reentry.on_wifi_log(machine, cpu, rv)
        return

    if callback == "osi_cb_316":
        machine.band_calls.append(("osi_cb_316", a0, a1))
        if a0 and a1:
            pat = bytes((0x55 + i * 17) & 0xff for i in range(min(a1, 32)))
            cpu.mem_write(a0, pat)
        return

    if callback == "osi_cb_220":
        machine.band_calls.append(("osi_cb_220", a1))
        if a0:
            cpu.mem_write(a0, b"\x30\xed\xa0\x5c\x00\xe0")
        return

    if callback == "wifi_get_rand_macaddr":
        machine.band_calls.append(("wifi_get_rand_macaddr",))
        if a0:
            cpu.mem_write(a0, b"\x56\x66\x77\x88\x99\xaa")
        return

    if callback == "wifi_sta_change_mac_internal":
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else b""
        machine.band_calls.append(("wifi_sta_change_mac_internal", mac, a1))
        return

    if callback == "esp_wifi_get_config":
        machine.band_calls.append(("esp_wifi_get_config", a0))
        if a1:
            cpu.mem_write(a1 + 101, b"\xde\xad\xbe\xef\x11\x22")
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "esp_wifi_get_mode":
        machine.band_calls.append(("esp_wifi_get_mode",))
        if a0:
            cpu.mem_write(a0, _u32(cpu, RET_MAP["esp_wifi_get_mode_out"]).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "hal_get_tsf_time":
        machine.band_calls.append(("hal_get_tsf_time", a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0x11223344)
        cpu.reg_write(rv.UC_RISCV_REG_A1, 0x55667788)
        return

    if callback == "chm_set_home_channel":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append(("chm_set_home_channel", ch))
        return

    if callback == "chm_set_current_channel":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append(("chm_set_current_channel", ch))
        return

    if callback == "cnx_softap_csa":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append(("cnx_softap_csa", ch, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "chm_get_band_from_chan":
        n = sum(1 for c in machine.band_calls if c[0] == "chm_get_band_from_chan")
        machine.band_calls.append(("chm_get_band_from_chan", a0))
        slot = RET_MAP["chm_get_band_from_chan2"] if n > 0 else RET_MAP["chm_get_band_from_chan"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "wifi_mode_set":
        n = sum(1 for c in machine.band_calls if c[0] == "wifi_mode_set")
        machine.band_calls.append(("wifi_mode_set", a0))
        slot = RET_MAP["wifi_mode_set2"] if n > 0 else RET_MAP["wifi_mode_set"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "ieee80211_regdomain_get_country_info":
        # Value audit (hook-audit2): the retail function, from ESP-IDF's regulatory table
        # (regdomain_model.py). Previously the case's ch_min/pwr/ch_max words and return word.
        import regdomain_model
        cc = bytes(cpu.mem_read(a0, 3)) if a0 else b""
        machine.band_calls.append(("ieee80211_regdomain_get_country_info", cc))
        ret, info, end = regdomain_model.country_info(cc, bytes(cpu.mem_read(a1, 6)))
        if ret == 0:
            cpu.mem_write(a1, info)
            cpu.mem_write(a2, bytes([end]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    if callback in ("ieee80211_get_robustmgtframe", "ieee80211_getmgtframe"):
        args = (a1, a2, a3) if callback == "ieee80211_get_robustmgtframe" else (a1, a2)
        machine.band_calls.append((callback, *args))
        ret = _u32(cpu, RET_MAP[callback])
        if a0 and ret:
            cpu.mem_write(a0, (arena + 0x1e00).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    if callback == "ieee80211_set_tx_desc":
        machine.band_calls.append(("ieee80211_set_tx_desc", a0, a1, a2, a3, a4))
        return

    if callback == "is_valid_sta_mac":
        n = sum(1 for c in machine.band_calls if c[0] == "is_valid_sta_mac")
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else b""
        machine.band_calls.append(("is_valid_sta_mac", mac))
        slot = RET_MAP["is_valid_sta_mac2"] if n > 0 else RET_MAP["is_valid_sta_mac"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "hexstr2bin":
        machine.band_calls.append(("hexstr2bin", a2))
        if a1 and a2:
            cpu.mem_write(a1, bytes((0x10 + i) & 0xff for i in range(min(a2, 64))))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "ic_set_vif":
        mac = bytes(cpu.mem_read(a2, 6)) if a2 else b""
        machine.band_calls.append(("ic_set_vif", a0, a1, mac, a3, a4, a5))
        return

    if callback == "mesh_cb_156":
        machine.band_calls.append(("mesh_cb_156", a0, a1, a2, a3, a4))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "cnx_get_authtype_strength":
        machine.band_calls.append(("cnx_get_authtype_strength", a0))
        rc = 5 if a0 == 9 else _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, rc)
        return

    if callback == "ieee80211_regdomain_check_ap_channel":
        n = sum(1 for c in machine.band_calls if c[0] == "ieee80211_regdomain_check_ap_channel")
        machine.band_calls.append(("ieee80211_regdomain_check_ap_channel", a0))
        rc = 1 if (n > 0 and a0 == 6) else _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, rc)
        return

    if callback == "pbkdf2_cb":
        machine.band_calls.append(("pbkdf2_cb", a0, a1, a2, a3, a4, a5))
        if a4 and a5:
            cpu.mem_write(a4, bytes((0x50 + i) & 0xff for i in range(min(a5, 64))))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "wifi_nvs_compare_cfg_diff":
        n = sum(1 for c in machine.band_calls if c[0] == "wifi_nvs_compare_cfg_diff")
        if a1:
            if a0 in (34, 71, 72):
                val = int(cpu.mem_read(a1, 1)[0])
            elif a0 == 23:
                val = (_u32(cpu, a1), bytes(cpu.mem_read(a1 + 4, 32)))
            else:
                val = _u32(cpu, a1)
        else:
            val = 0
        machine.band_calls.append(("wifi_nvs_compare_cfg_diff", a0, val))
        slot = RET_MAP["wifi_nvs_compare_cfg_diff2"] if n > 0 else RET_MAP["wifi_nvs_compare_cfg_diff"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "wifi_phy_bw_is_valid":
        n = sum(1 for c in machine.band_calls if c[0] == "wifi_phy_bw_is_valid")
        machine.band_calls.append(("wifi_phy_bw_is_valid", a0, a1, a2))
        slot = RET_MAP["wifi_phy_bw_is_valid2"] if n > 0 else RET_MAP["wifi_phy_bw_is_valid"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "ieee80211_send_mgmt":
        n = sum(1 for c in machine.band_calls if c[0] == "ieee80211_send_mgmt")
        machine.band_calls.append(("ieee80211_send_mgmt", a0, a1, a2))
        slot = RET_MAP["ieee80211_send_mgmt2"] if (n % 2 == 1) else RET_MAP["ieee80211_send_mgmt"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "osi_malloc":
        n = sum(1 for c in machine.band_calls if c[0] == "osi_malloc")
        machine.band_calls.append(("osi_malloc", a0))
        slot = RET_MAP["osi_malloc2"] if n > 0 else RET_MAP["osi_malloc"]
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, slot))
        return

    if callback == "wifi_event_post":
        data = bytes(cpu.mem_read(a1, min(a2, 64))) if (a1 and a2) else b""
        machine.band_calls.append(("wifi_event_post", a0, a2, data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "wifi_nvs_set":
        n = sum(1 for c in machine.band_calls if c[0] == "wifi_nvs_set")
        machine.band_calls.append(("wifi_nvs_set", a0, a1, a2))
        fail_at = _u32(cpu, RET_MAP["wifi_nvs_set_fail_at"])
        if 0 < fail_at < 64:
            rc = 1 if (n + 1) == fail_at else 0
        else:
            slot = RET_MAP["wifi_nvs_set2"] if n > 0 else RET_MAP["wifi_nvs_set"]
            rc = _u32(cpu, slot)
        cpu.reg_write(rv.UC_RISCV_REG_A0, rc)
        return

    if callback == "esp_wifi_ipc_internal":
        w0 = _u32(cpu, a0) if a0 else 0
        w4 = _u32(cpu, a0 + 4) if a0 else 0
        w8 = _u32(cpu, a0 + 8) if a0 else 0
        machine.band_calls.append(("esp_wifi_ipc_internal", w0, w4, w8, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "sta_rx_csa":
        data = bytes(cpu.mem_read(a1, 5)) if a1 else b""
        machine.band_calls.append(("sta_rx_csa", a0, data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "mesh_set_ie_crypto_config":
        data = bytes(cpu.mem_read(a0, 36)) if a0 else b""
        machine.band_calls.append(("mesh_set_ie_crypto_config", data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    n = ARITY.get(callback, 4)
    args = (a0, a1, a2, a3)[:n]
    machine.band_calls.append((callback, *args))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
