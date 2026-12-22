# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 29 (ieee80211_api.o)."""

CALLBACK_BASE = 0x2c000
STUB_STRIDE = 8

RET_SLOT_BASE = 0x400980
RET_MAP = {
    "current_task_is_wifi_task": RET_SLOT_BASE + 0,
    "wifi_api_lock": RET_SLOT_BASE + 4,
    "wifi_init_completed": RET_SLOT_BASE + 8,
    "pm_get_sleep_type": RET_SLOT_BASE + 12,
    "ic_get_promis_filter": RET_SLOT_BASE + 16,
    "ic_get_promis_ctrl_filter": RET_SLOT_BASE + 20,
    "ic_register_promis_rx_cb": RET_SLOT_BASE + 24,
    "ic_register_csi_rx_cb": RET_SLOT_BASE + 28,
    "ic_is_sta_tsf_active": RET_SLOT_BASE + 32,
    "ic_update_light_sleep_wake_ahead_time": RET_SLOT_BASE + 36,
    "ic_update_modem_sleep_default_params": RET_SLOT_BASE + 40,
    "ic_update_light_sleep_default_params": RET_SLOT_BASE + 44,
    "ic_set_sleep_min_active_time": RET_SLOT_BASE + 48,
    "ic_set_keep_alive_time": RET_SLOT_BASE + 52,
    "ic_beacon_monitor_configure": RET_SLOT_BASE + 56,
    "ic_set_sleep_wait_broadcast_data_time": RET_SLOT_BASE + 60,
    "ic_beacon_offset_configure": RET_SLOT_BASE + 64,
    "ic_beacon_offset_set_rx_beacon_standard": RET_SLOT_BASE + 68,
    "esp_wifi_ipc_internal": RET_SLOT_BASE + 72,
    "ic_register_pp_tx_done_cb": RET_SLOT_BASE + 76,
    "chm_get_current_channel": RET_SLOT_BASE + 80,
    "esp_wifi_scan_get_cur_ap_info": RET_SLOT_BASE + 84,
    "esp_wifi_scan_get_cur_ap_record": RET_SLOT_BASE + 88,
    "ieee80211_ioctl": RET_SLOT_BASE + 92,
    "ftm_initiator_end_session_local": RET_SLOT_BASE + 96,
    "ftm_initiator_get_report_local": RET_SLOT_BASE + 100,
    "ftm_responder_set_offset": RET_SLOT_BASE + 104,
    "wifi_station_get_config_local": RET_SLOT_BASE + 108,
    "osi_cb_4": RET_SLOT_BASE + 112,
    "osi_zalloc": RET_SLOT_BASE + 116,
    # Wave 29b
    "osi_rmutex_create": RET_SLOT_BASE + 120,
    "osi_event_post": RET_SLOT_BASE + 124,
    "wifi_nvs_get": RET_SLOT_BASE + 128,
    "ieee80211_regdomain_check_channel": RET_SLOT_BASE + 132,
    "chm_get_snd_chan_mode": RET_SLOT_BASE + 136,
    "phy_get_most_tpw": RET_SLOT_BASE + 140,
    "chm_get_current_band": RET_SLOT_BASE + 144,
    "esp_wifi_stop": RET_SLOT_BASE + 148,
    # Wave 29c1
    "scan_get_apnum": RET_SLOT_BASE + 152,
    "n80211_cb_212": RET_SLOT_BASE + 156,
    # Wave 29c2
    "osi_is_in_isr": RET_SLOT_BASE + 160,
    "osi_spin_lock_create": RET_SLOT_BASE + 164,
    "osi_mutex_create": RET_SLOT_BASE + 168,
    "wifi_nvs_set": RET_SLOT_BASE + 172,
    "wifi_menuconfig_init": RET_SLOT_BASE + 176,
    "misc_nvs_init": RET_SLOT_BASE + 180,
    "ic_create_wifi_task": RET_SLOT_BASE + 184,
    "ieee80211_ioctl_init": RET_SLOT_BASE + 188,
    "ieee80211_regdomain_get_country_info": RET_SLOT_BASE + 192,
    "ic_set_80211_tx_rate": RET_SLOT_BASE + 196,
    # Wave 29d1
    "osi_malloc": RET_SLOT_BASE + 200,
    "osi_malloc2": RET_SLOT_BASE + 204,
    "ftm_is_initiator_supported": RET_SLOT_BASE + 208,
    "ftm_validate_initiator_config": RET_SLOT_BASE + 212,
    "ieee80211_regdomain_policy": RET_SLOT_BASE + 216,
    "ieee80211_regdomain_chan_num": RET_SLOT_BASE + 220,
    # Wave 29d2
    "osi_zalloc2": RET_SLOT_BASE + 224,
    "osi_zalloc3": RET_SLOT_BASE + 228,
    "osi_calloc": RET_SLOT_BASE + 232,
    "osi_ms_to_ticks": RET_SLOT_BASE + 236,
    "osi_malloc_fail_idx": RET_SLOT_BASE + 240,
    "ieee80211_ioctl2": RET_SLOT_BASE + 244,
    "wifi_osi_funcs_register": RET_SLOT_BASE + 248,
    "pm_funcs_init": RET_SLOT_BASE + 252,
    "wdev_funcs_init": RET_SLOT_BASE + 256,
    "net80211_funcs_init": RET_SLOT_BASE + 260,
    "wifi_init_in_caller_task": RET_SLOT_BASE + 264,
    "ieee80211_regdomain_check_ap_channel": RET_SLOT_BASE + 268,
    "ieee80211_regdomain_ap_min_chan": RET_SLOT_BASE + 272,
    "wifi_softap_max_support_num": RET_SLOT_BASE + 276,
    "get_total_scan_time": RET_SLOT_BASE + 280,
    "scan_get_scan_id": RET_SLOT_BASE + 284,
    "esp_net80211_rom_version_get": RET_SLOT_BASE + 288,
}
TRACE_CONTROL = RET_SLOT_BASE + 292

CALLBACKS = (
    # External functions
    "chip_v7_set_chan_misc",
    "chm_get_current_channel",
    "current_task_is_wifi_task",
    "dbg_hmac_statis_dump",
    "dbg_lmac_statis_dump",
    "esp_wifi_deauthenticate_internal",
    "esp_wifi_ipc_internal",
    "esp_wifi_scan_get_cur_ap_info",
    "esp_wifi_scan_get_cur_ap_record",
    "ftm_initiator_end_session_local",
    "ftm_initiator_get_report_local",
    "ftm_responder_set_offset",
    "ic_beacon_monitor_configure",
    "ic_beacon_offset_configure",
    "ic_beacon_offset_set_rx_beacon_standard",
    "ic_get_promis_ctrl_filter",
    "ic_get_promis_filter",
    "ic_is_sta_tsf_active",
    "ic_register_csi_rx_cb",
    "ic_register_pp_tx_done_cb",
    "ic_register_promis_rx_cb",
    "ic_set_keep_alive_time",
    "ic_set_sleep_min_active_time",
    "ic_set_sleep_wait_broadcast_data_time",
    "ic_update_light_sleep_default_params",
    "ic_update_light_sleep_wake_ahead_time",
    "ic_update_modem_sleep_default_params",
    "ieee80211_ioctl",
    "ieee80211_reg_netstack_buf_cb",
    "pm_get_sleep_type",
    "pm_mac_sleep_deinit",
    "pm_mac_sleep_init",
    "register_chipv7_phy_init_param",
    "wifi_log",
    "wifi_mesh_parent_candidate_clear_progress",
    "wifi_restart_process",
    "wifi_station_get_config_local",
    # Same-member functions (Wave 29a)
    "esp_wifi_ap_get_sta_aid_local",
    "esp_wifi_band_get_config_channel_local",
    "esp_wifi_get_config_channel_local",
    "esp_wifi_get_negotiated_bw_local",
    "esp_wifi_get_negotiated_channel_local",
    "esp_wifi_internal_reg_netstack_buf_cb_local",
    "esp_wifi_send_deauth_local",
    "esp_wifi_sta_get_aid_local",
    "esp_wifi_sta_get_negotiated_phymode_local",
    "wifi_api_lock",
    "wifi_api_unlock",
    "wifi_init_completed",
    # OSI function pointer table slots
    "osi_cb_4",
    "osi_unlock",
    "osi_free",
    "osi_zalloc",
    # Wave 29b external & handler functions
    "chm_get_current_band",
    "chm_get_snd_chan_mode",
    "esp_wifi_get_inactive_time_local",
    "esp_wifi_set_inactive_time_local",
    "esp_wifi_stop",
    "ic_delete_wifi_task",
    "ieee80211_ioctl_deinit",
    "ieee80211_regdomain_check_channel",
    "misc_nvs_deinit",
    "net80211_printf",
    "phy_get_most_tpw",
    "wifi_clear_ap_list_process",
    "wifi_coex_pwr_process",
    "wifi_configure_wake_interval_process",
    "wifi_connect_process",
    "wifi_disconnect_process",
    "wifi_get_macaddr",
    "wifi_mesh_is_roots_found_progress",
    "wifi_mesh_ps_duty_cycle_get_process",
    "wifi_mesh_ps_duty_ext_get_process",
    "wifi_mesh_sta_disassoc_progress",
    "wifi_nvs_get",
    "wifi_on_coex_schm_phase_process",
    "wifi_on_coex_start_process",
    "wifi_restore_process",
    "wifi_sample_beacon_process",
    "wifi_scan_stop_process",
    "wifi_set_auto_connect_process",
    "wifi_set_country",
    "wifi_set_event_mask",
    "wifi_set_mode_process",
    "wifi_set_promis_ctrl_filter_process",
    "wifi_set_promis_filter_process",
    "wifi_set_ps_process",
    "wifi_softap_set_obss_overlap_process",
    "wifi_start_process",
    "wifi_update_listen_interval_process",
    "wifi_update_tsf_tick_interval_process",
    "osi_spin_lock_delete",
    "osi_rmutex_create",
    "osi_mutex_delete",
    "osi_lock",
    "osi_event_post",
    # Wave 29b missing local IPC targets + Wave 29c1 callbacks
    "esp_wifi_ftm_end_session_local",
    "esp_wifi_ftm_get_report_local",
    "esp_wifi_ftm_resp_set_offset_local",
    "puts",
    "scan_get_apnum",
    "n80211_cb_212",
    "hostap_input",
    "ieee80211_register_hostap_timer",
    "wifi_create_softap",
    "wifi_destroy_softap",
    "wifi_softap_cur_max_ap_bss_num",
    "wifi_softap_get_config",
    "wifi_softap_set_config",
    "wifi_softap_start",
    "wifi_softap_stop",
    "wifi_configure_wake_window_process",
    "wifi_deauth_sta_process",
    "wifi_disable_pmf_config_process",
    "wifi_force_wakeup_process",
    "wifi_get_ap_info_process",
    "wifi_get_channel_process",
    "wifi_get_country",
    "wifi_get_scan_params_process",
    "wifi_get_sta_list_process",
    "wifi_internal_ioctl_process",
    "wifi_mesh_act_duty_signaling_process",
    "wifi_mesh_ie_crypto_funcs_set_progress",
    "wifi_mesh_parent_candidate_get_progress",
    "wifi_mesh_parent_monitor_get_progress",
    "wifi_mesh_parent_monitor_set_progress",
    "wifi_mesh_ps_duty_cycle_set_process",
    "wifi_mesh_root_conflicts_set_progress",
    "wifi_mesh_router_bssid_get_progress",
    "wifi_mesh_router_bssid_set_progress",
    "wifi_mesh_rssi_threshold_get_progress",
    "wifi_mesh_rssi_threshold_set_progress",
    "wifi_mesh_switch_channel_progress",
    "wifi_offchan_cancel_process",
    "wifi_set_dynamic_cs_process",
    "wifi_set_log_mod_process",
    "wifi_set_promis_process",
    "wifi_set_rxcb_process",
    "wifi_set_vnd_ie_cb_process",
    "wifi_set_vnd_ie_cb_with_ret_process",
    "wifi_set_vnd_ie_process",
    "wifi_tbtt_quick_wake_configure_process",
    # Wave 29c2 callbacks
    "osi_is_in_isr",
    "osi_spin_lock_create",
    "osi_mutex_create",
    "wifi_nvs_set",
    "wifi_menuconfig_init",
    "misc_nvs_init",
    "ic_create_wifi_task",
    "ieee80211_ioctl_init",
    "wifi_deinit_in_caller_task",
    "ic_set_80211_tx_rate",
    "ieee80211_regdomain_get_country_info",
    "wifi_scan_start_process",
    "wifi_set_scan_params_process",
    "wifi_get_ap_record_process",
    "wifi_set_config_process",
    "wifi_get_protocols_process",
    "wifi_set_bw_process",
    "wifi_get_bw_process",
    "wifi_set_channel_process",
    "wifi_set_home_channel_process",
    "wifi_get_home_channel_process",
    "wifi_set_mac_process",
    "wifi_set_max_tpw",
    "wifi_set_csi",
    "wifi_csi_set_config",
    "wifi_set_fix_rate_process",
    "wifi_get_tsf_time_process",
    "wifi_mesh_assoc_expire_set_progress",
    "wifi_mesh_set_beacon_interval_progress",
    "wifi_ap_remove_sta_node_process",
    "wifi_mesh_ie_init_progress",
    "wifi_mesh_ie_deinit_progress",
    "wifi_mesh_ie_set_progress",
    "wifi_mesh_ie_get_progress",
    "wifi_mesh_roots_ie_set_progress",
    "wifi_mesh_roots_ie_get_progress",
    "wifi_mesh_ie_crypto_key_set_progress",
    "wifi_mesh_parent_candidate_set_progress",
    "wifi_set_band_process",
    "wifi_set_band_mode_process",
    # Wave 29d1 callbacks
    "osi_malloc",
    "ftm_is_initiator_supported",
    "ftm_validate_initiator_config",
    "wifi_ftm_start_initiator_process",
    "wifi_set_protocol_process",
    "wifi_get_protocol_process",
    "ieee80211_add_ie_vendor_esp_head",
    "ieee80211_regdomain_policy",
    "ieee80211_regdomain_chan_num",
    "ic_set_bar_rate",
    "ic_trc_update_def_rate",
    # Wave 29d2 callbacks
    "osi_task_delay",
    "osi_ms_to_ticks",
    "osi_calloc",
    "wifi_osi_funcs_register",
    "pm_funcs_init",
    "pm_funcs_deinit",
    "wdev_funcs_init",
    "wdev_funcs_deinit",
    "net80211_funcs_init",
    "net80211_funcs_deinit",
    "net80211_data_ptr_init",
    "net80211_softap_funcs_init",
    "wifi_init_in_caller_task",
    "wifi_init_process",
    "wifi_deinit_process",
    "wifi_ipc_process",
    "wifi_stop_process",
    "reset_cs_thres",
    "free_bss_info",
    "wifi_set_default_ssid",
    "ieee80211_regdomain_check_ap_channel",
    "ieee80211_regdomain_ap_min_chan",
    "wifi_softap_max_support_num",
    "get_total_scan_time",
    "scan_set_scan_id",
    "scan_get_scan_id",
    "ic_set_80211_tx_rate_config",
    "esp_net80211_rom_version_get",
    # Function pointer table targets for net80211_funcs_init
    "cnx_node_is_existing",
    "cnx_node_search",
    "chm_is_at_home_channel",
    "ieee80211_copy_eb_header",
    "ieee80211_output_process",
    "ieee80211_output_pending_eb",
    "ieee80211_recycle_cache_eb",
    "wifi_is_started",
    "ieee80211_search_node",
    "ieee80211_classify",
    "ieee80211_output_raw_process",
    "ic_ebuf_alloc",
    "ic_ebuf_recycle_tx",
    "ieee80211_encap_esfbuf",
    "ieee80211_pwrsave",
    "ieee80211_is_tx_allowed",
    "ieee80211_crypto_encap",
    "ieee80211_align_eb",
    "ieee80211_ampdu_request",
    "ieee80211_set_tx_desc",
    "sta_input",
    "ieee80211_ampdu_reorder",
    "ieee80211_crypto_decap",
    "ieee80211_decap",
    "sta_rx_eapol",
    "ieee80211_decap_amsdu",
    "ic_ebuf_recycle_rx",
    "sta_bip_check",
    "sta_recv_mgmt",
    "sta_recv_ctl",
    "ampdu_dispatch",
    "ampdu_dispatch_as_many_as_possible",
    "ampdu_dispatch_movement",
    "ampdu_dispatch_all",
    "ampdu_dispatch_upto",
    "ieee80211_ampdu_start_age_timer",
    "ic_reset_rx_ba",
    "ieee80211_set_tx_pti",
    "esp_wifi_get_mode",
    "wifi_ant_update_empty_func",
    "wifi_rf_phy_enable",
    "wifi_rf_phy_disable",
    "ieee80211_gettid",
)


def addr(name):
    return CALLBACK_BASE + STUB_STRIDE * CALLBACKS.index(name)


def stub_asm(selected=None):
    lines = ['.section .wave29_callbacks, "ax"', ".option norelax"]
    for index, name in enumerate(CALLBACKS):
        lines.append(f".org {index * STUB_STRIDE}")
        if selected is None or name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"__w29_unused_{index}:")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, ptr):
    return int.from_bytes(cpu.mem_read(ptr, 4), "little")


def _u8(cpu, ptr):
    return cpu.mem_read(ptr, 1)[0]


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        return

    if callback == "net80211_printf":
        machine.band_calls.append(("net80211_printf", a1, a2))
        return

    if callback == "puts":
        # puts(const char *): the text, as wave42/53/56 record it (arity sweep, verifier-audit-02/arity).
        import wave43_callbacks as w43
        machine.band_calls.append(("puts", w43._cstr(cpu, a0)))
        return

    if callback == "osi_event_post":
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        machine.band_calls.append(("osi_event_post", a0, a1, a2, a3, a4))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "esp_wifi_ipc_internal":
        fn = _u32(cpu, a0)
        arg_ptr = _u32(cpu, a0 + 4)
        arg_size = _u32(cpu, a0 + 8)
        target = machine.name
        if target in ("esp_wifi_sta_get_aid", "esp_wifi_sta_get_negotiated_phymode",
                      "esp_wifi_ftm_end_session", "esp_wifi_internal_on_coex_start",
                      "esp_wifi_internal_on_coex_schm_phase"):
            payload = ("direct", arg_ptr)
        elif target in ("esp_wifi_internal_reg_netstack_buf_cb", "esp_wifi_ap_get_sta_aid",
                        "esp_wifi_get_inactive_time"):
            payload = (_u32(cpu, arg_ptr), _u32(cpu, arg_ptr + 4))
        elif target == "esp_wifi_ftm_get_report":
            payload = (_u32(cpu, arg_ptr), _u8(cpu, arg_ptr + 4))
        elif target == "esp_wifi_ftm_resp_set_offset":
            payload = (int.from_bytes(cpu.mem_read(arg_ptr, 2), "little"),)
        elif target == "esp_wifi_set_inactive_time":
            sec_ptr = _u32(cpu, arg_ptr + 4)
            payload = (_u32(cpu, arg_ptr), int.from_bytes(cpu.mem_read(sec_ptr, 2), "little"))
        elif target == "esp_wifi_internal_issue_disconnect":
            payload = (_u8(cpu, arg_ptr),)
        elif target == "esp_wifi_internal_band_get_config_channel":
            payload = (_u32(cpu, arg_ptr), _u32(cpu, arg_ptr + 4),
                       _u32(cpu, arg_ptr + 8), _u32(cpu, arg_ptr + 12))
        elif target in ("esp_wifi_internal_get_config_channel",
                        "esp_wifi_internal_get_negotiated_channel",
                        "esp_wifi_internal_get_negotiated_bandwidth"):
            payload = (_u32(cpu, arg_ptr), _u8(cpu, arg_ptr + 4),
                       _u32(cpu, arg_ptr + 8), _u32(cpu, arg_ptr + 12),
                       _u32(cpu, arg_ptr + 16))
        else:
            payload = ("ptr", arg_ptr)
        machine.band_calls.append(("esp_wifi_ipc_internal", fn, arg_size, a1, payload))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "ieee80211_ioctl":
        op = _u8(cpu, a0)
        handler = _u32(cpu, a0 + 4)
        b8, b9, b10 = _u8(cpu, a0 + 8), _u8(cpu, a0 + 9), _u8(cpu, a0 + 10)
        w12 = _u32(cpu, a0 + 12)
        w20 = _u32(cpu, a0 + 20)
        if machine.name in ("esp_mesh_is_roots_found", "esp_mesh_get_running_active_duty_cycle"):
            ret_val = _u32(cpu, RET_MAP[callback])
            cpu.mem_write(w12, bytes([ret_val & 0xff]))
            cpu.mem_write(a0 + 12, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, "stack_out", w20))
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
            return
        if machine.name == "esp_wifi_get_country_code":
            cpu.mem_write(w12, b"US\x00")
            cpu.mem_write(a0 + 12, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, "stack_out", w20))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name == "esp_wifi_set_country_code":
            data = bytes(cpu.mem_read(w12, 12))
            cpu.mem_write(a0 + 12, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, data, w20))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name == "esp_mesh_map_deauth":
            data = bytes(cpu.mem_read(w12, 6))
            cpu.mem_write(a0 + 12, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, data, w20))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name == "esp_wifi_get_tsf_time":
            cpu.mem_write(w20, (0x0000000287654321).to_bytes(8, "little"))
            cpu.mem_write(a0 + 20, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, w12, "stack_out"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name == "esp_mesh_set_parent_candidate":
            pair = (_u32(cpu, w20), _u32(cpu, w20 + 4))
            cpu.mem_write(a0 + 20, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, w12, pair))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name in ("esp_mesh_get_active_duty_cycle", "esp_mesh_get_network_duty_cycle"):
            cpu.mem_write(w20, bytes(range(0x10, 0x20)))
            cpu.mem_write(a0 + 20, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, w12, "stack_out"))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name in ("esp_mesh_set_network_duty_cycle", "esp_mesh_set_active_duty_cycle"):
            data = bytes(cpu.mem_read(w20, 16))
            cpu.mem_write(a0 + 20, (0xdeadc0de).to_bytes(4, "little"))
            machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, w12, data))
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
            return
        if machine.name == "esp_wifi_stop":
            n = sum(1 for c in machine.band_calls if c[0] == "ieee80211_ioctl")
            call = ("ieee80211_ioctl", a0, op, handler, b8)
            if _u8(cpu, arena + 0x3f80) == 1:
                call += ("stop_state", _u8(cpu, arena + 0x3404))
            machine.band_calls.append(call)
            ret = _u32(cpu, RET_MAP["ieee80211_ioctl"]) if n == 0 else _u32(cpu, RET_MAP["ieee80211_ioctl2"])
            cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
            return
        machine.band_calls.append(("ieee80211_ioctl", a0, op, handler, b8, b9, b10, w12, w20))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "wifi_get_tsf_time_process":
        b8 = _u8(cpu, a0 + 8)
        w20 = _u32(cpu, a0 + 20)
        cpu.mem_write(w20, (0x0000000112345678).to_bytes(8, "little"))
        machine.band_calls.append(("wifi_get_tsf_time_process", b8))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return

    if callback == "ieee80211_regdomain_get_country_info":
        # Value audit (hook-audit2): the retail function, from ESP-IDF's regulatory table
        # (regdomain_model.py). Previously a fixed ch 1..11 with the case's return word.
        import regdomain_model
        cc = bytes(cpu.mem_read(a0, 3)) if a0 else b""
        preimage = bytes(cpu.mem_read(a1, 12))
        ret, info, end = regdomain_model.country_info(cc, preimage)
        if ret == 0:
            cpu.mem_write(a1, info)
            cpu.mem_write(a2, bytes([end]))
        call = ("ieee80211_regdomain_get_country_info", cc)
        if machine.name == "esp_wifi_set_country_code" and _u8(cpu, TRACE_CONTROL) == 0x53:
            call += ("country_preimage", preimage)
        machine.band_calls.append(call)
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    if callback == "osi_zalloc":
        n = sum(1 for c in machine.band_calls if c[0] == "osi_zalloc")
        machine.band_calls.append(("osi_zalloc", a0))
        if machine.name == "esp_wifi_ipc_internal":
            slot = ("osi_zalloc", "osi_zalloc2", "osi_zalloc3")[min(n, 2)]
            ret = _u32(cpu, RET_MAP[slot])
        else:
            ret = _u32(cpu, RET_MAP[callback])
        if ret:
            cpu.mem_write(ret, b"\x00" * min(a0, 256))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    if callback == "osi_malloc":
        n = sum(1 for c in machine.band_calls if c[0] == "osi_malloc")
        machine.band_calls.append(("osi_malloc", a0))
        if machine.name == "esp_wifi_stop":
            fail_idx = _u32(cpu, RET_MAP["osi_malloc_fail_idx"])
            ret = 0 if (fail_idx != 0xffffffff and n == fail_idx) else _u32(cpu, RET_MAP["osi_malloc"])
        else:
            ret = _u32(cpu, RET_MAP["osi_malloc"])
            nxt = _u32(cpu, RET_MAP["osi_malloc2"])
            cpu.mem_write(RET_MAP["osi_malloc"], nxt.to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    if callback == "osi_calloc":
        machine.band_calls.append(("osi_calloc", a0, a1))
        ret = _u32(cpu, RET_MAP["osi_calloc"])
        if ret:
            cpu.mem_write(ret, b"\x00" * min(a0 * a1, 512))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret)
        return

    # 0-arg functions
    if callback in ("current_task_is_wifi_task", "wifi_api_lock", "wifi_api_unlock",
                    "wifi_init_completed", "pm_get_sleep_type", "ic_is_sta_tsf_active",
                    "chm_get_current_channel", "ftm_initiator_end_session_local",
                    "pm_mac_sleep_init", "pm_mac_sleep_deinit", "osi_cb_4",
                    "osi_rmutex_create", "wifi_nvs_get", "ieee80211_ioctl_deinit",
                    "ic_delete_wifi_task", "misc_nvs_deinit", "esp_wifi_stop",
                    "phy_get_most_tpw", "chm_get_current_band",
                    "ieee80211_register_hostap_timer", "scan_get_apnum",
                    "osi_is_in_isr", "osi_spin_lock_create", "osi_mutex_create",
                    "misc_nvs_init", "ic_create_wifi_task", "ieee80211_ioctl_init",
                    "wifi_deinit_in_caller_task",
                    "ftm_is_initiator_supported", "ieee80211_regdomain_policy",
                    "pm_funcs_init", "pm_funcs_deinit", "wdev_funcs_deinit",
                    "net80211_funcs_init", "net80211_funcs_deinit",
                    "net80211_data_ptr_init", "net80211_softap_funcs_init",
                    "reset_cs_thres", "wifi_set_default_ssid",
                    "wifi_softap_max_support_num", "scan_get_scan_id",
                    "esp_net80211_rom_version_get"):
        machine.band_calls.append((callback,))
        if callback in RET_MAP:
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    # 1-arg functions
    if callback in ("osi_unlock", "osi_free", "osi_lock", "osi_spin_lock_delete",
                    "osi_mutex_delete", "register_chipv7_phy_init_param",
                    "chip_v7_set_chan_misc", "dbg_lmac_statis_dump", "dbg_hmac_statis_dump",
                    "esp_wifi_deauthenticate_internal", "ftm_responder_set_offset",
                    "wifi_station_get_config_local", "ic_get_promis_filter",
                    "ic_get_promis_ctrl_filter", "ic_register_promis_rx_cb",
                    "ic_update_light_sleep_wake_ahead_time", "ic_set_sleep_min_active_time",
                    "ic_set_keep_alive_time", "ic_beacon_monitor_configure",
                    "ic_set_sleep_wait_broadcast_data_time", "ic_beacon_offset_configure",
                    "ic_beacon_offset_set_rx_beacon_standard", "ic_register_pp_tx_done_cb",
                    "ieee80211_regdomain_check_channel", "chm_get_snd_chan_mode",
                    "n80211_cb_212", "wifi_menuconfig_init",
                    "ftm_validate_initiator_config", "ieee80211_regdomain_chan_num",
                    "ic_set_bar_rate",
                    "osi_task_delay", "osi_ms_to_ticks", "wifi_osi_funcs_register",
                    "wifi_init_in_caller_task", "free_bss_info",
                    "ieee80211_regdomain_check_ap_channel",
                    "ieee80211_regdomain_ap_min_chan",
                    "get_total_scan_time", "scan_set_scan_id"):
        machine.band_calls.append((callback, a0))
        if callback in RET_MAP:
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    # 2-arg functions
    if callback in ("ieee80211_reg_netstack_buf_cb", "ftm_initiator_get_report_local",
                    "ic_register_csi_rx_cb", "ic_update_light_sleep_default_params",
                    "esp_wifi_scan_get_cur_ap_info", "wifi_get_macaddr",
                    "ic_set_80211_tx_rate",
                    "wdev_funcs_init", "ic_set_80211_tx_rate_config"):
        machine.band_calls.append((callback, a0, a1))
        if callback in RET_MAP:
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    # 3-arg functions
    if callback in ("ic_update_modem_sleep_default_params", "esp_wifi_scan_get_cur_ap_record",
                    "wifi_nvs_set", "ic_trc_update_def_rate"):
        machine.band_calls.append((callback, a0, a1, a2))
        if callback in RET_MAP:
            cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    machine.band_calls.append((callback, a0, a1, a2, a3))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
