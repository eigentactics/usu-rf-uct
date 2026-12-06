# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 26 (ieee80211_sta.o)."""

CALLBACK_BASE = 0x2b000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x400980
# Opt-in bytes returned by _get_random for SA Query transaction-ID boundary
# cases.  The arena is otherwise random, so the magic keeps every existing
# case on the deterministic 0x37, 0x48, ... fallback below.
RANDOM_OVERRIDE_TAG = 0x403E00
RANDOM_OVERRIDE_DATA = RANDOM_OVERRIDE_TAG + 4
RANDOM_OVERRIDE_MAGIC = 0x4D444E52  # "RNDM"
RET_MAP = {
    "is_off_channel": RET_SLOT_BASE + 0,
    "ieee80211_sta_is_connected": RET_SLOT_BASE + 4,
    "ieee80211_parse_beacon": RET_SLOT_BASE + 8,
    "scan_parse_beacon": RET_SLOT_BASE + 12,
    "sta_recv_assoc": RET_SLOT_BASE + 16,
    "sta_is_bss_max_idle_enabled": RET_SLOT_BASE + 20,
    "sta_is_wpa3_enabled": RET_SLOT_BASE + 24,
    "ieee80211_parse_wmeparams": RET_SLOT_BASE + 28,
    "ieee80211_is_lr_only": RET_SLOT_BASE + 32,
    "ieee80211_find_ie": RET_SLOT_BASE + 36,
    "ieee80211_get_key": RET_SLOT_BASE + 40,
    "ieee80211_crypto_decap": RET_SLOT_BASE + 44,
    "ieee80211_decap": RET_SLOT_BASE + 48,
    "ieee80211_decap_amsdu": RET_SLOT_BASE + 52,
    "ieee80211_ampdu_reorder": RET_SLOT_BASE + 56,
    "ieee80211_decrypt_espnow_pkt": RET_SLOT_BASE + 60,
    "ieee80211_gettid": RET_SLOT_BASE + 64,
    "ieee80211_is_action_category_robust": RET_SLOT_BASE + 68,
    "ieee80211_parse_action": RET_SLOT_BASE + 72,
    "ieee80211_recv_action": RET_SLOT_BASE + 76,
    "ieee80211_send_action": RET_SLOT_BASE + 80,
    "ieee80211_send_mgmt": RET_SLOT_BASE + 84,
    "ieee80211_alloc_challenge": RET_SLOT_BASE + 88,
    "ieee80211_ccmp_decrypt": RET_SLOT_BASE + 92,
    "ieee80211_crypto_aes_128_cmac_decrypt": RET_SLOT_BASE + 96,
    "ieee80211_crypto_gmac_decrypt": RET_SLOT_BASE + 100,
    "ieee80211w_get_active_igtk_key_id": RET_SLOT_BASE + 104,
    "offchan_in_progress": RET_SLOT_BASE + 108,
    "offchan_recv_action": RET_SLOT_BASE + 112,
    "chm_get_band_from_chan": RET_SLOT_BASE + 116,
    "ic_get_ptk_alg": RET_SLOT_BASE + 120,
    "sta_bip_check": RET_SLOT_BASE + 124,
    "sta_rx_eapol": RET_SLOT_BASE + 128,
    "wifi_nvs_get": RET_SLOT_BASE + 132,
    "wifi_nvs_compare_cfg_diff": RET_SLOT_BASE + 136,
    "wifi_sta_get_prof_password": RET_SLOT_BASE + 140,
    "check_bss_queue": RET_SLOT_BASE + 144,
    "cnx_connect_next_ap": RET_SLOT_BASE + 148,
    "get_iav_key": RET_SLOT_BASE + 152,
    "pm_hmac_rx_data_process": RET_SLOT_BASE + 156,
    "sta_rxcb_fn": RET_SLOT_BASE + 160,
    "mesh_rxcb_fn": RET_SLOT_BASE + 164,
    "mic_fail_cb": RET_SLOT_BASE + 168,
    "eapol_txdone_cb": RET_SLOT_BASE + 172,
    "osi_cb_ret": RET_SLOT_BASE + 176,
    "wpa_cb_ret": RET_SLOT_BASE + 180,
    "mesh_cb_ret": RET_SLOT_BASE + 184,
    "wifi_nvs_set": RET_SLOT_BASE + 188,
    "wifi_nvs_commit": RET_SLOT_BASE + 192,
    "ieee80211_wme_standard_ac_to_esp_ac": RET_SLOT_BASE + 196,
    "osi_coex_cb": RET_SLOT_BASE + 200,
    "mesh_sta_auth_expire_time": RET_SLOT_BASE + 204,
    "wpa_cb_1": RET_SLOT_BASE + 208,
    "wpa_cb_2": RET_SLOT_BASE + 212,
    "wpa_cb_3": RET_SLOT_BASE + 216,
    "mesh_cb_0": RET_SLOT_BASE + 220,
    "mesh_cb_1": RET_SLOT_BASE + 224,
    "mesh_cb_2": RET_SLOT_BASE + 228,
    "mesh_cb_3": RET_SLOT_BASE + 232,
}

CALLBACKS = (
    "wifi_log",
    "ieee80211_timer_process",
    "ieee80211_recv_bar",
    "ic_register_tx_cb",
    "is_off_channel",
    "pm_enable_send_wake_null_on_channel",
    "pm_send_nullfunc",
    "set_rx_sense",
    "wifi_event_post",
    "wifi_mesh_event_post",
    "wifi_get_macaddr",
    "wifi_disconnect_process",
    "wifi_set_rx_policy",
    "wifi_sta_get_prof_password",
    "wifi_nvs_commit",
    "wifi_nvs_compare_cfg_diff",
    "wifi_nvs_get",
    "wifi_nvs_reset_current_ap_info",
    "wifi_nvs_set",
    "wl_clear_ap_no_lr",
    "check_bss_queue",
    "clear_bss_queue",
    "chm_get_band_from_chan",
    "cnx_add_to_blacklist",
    "cnx_assoc_timeout",
    "cnx_auth_done",
    "cnx_auth_timeout",
    "cnx_beacon_timeout_process",
    "cnx_connect_next_ap",
    "cnx_csa_fn",
    "cnx_remove_all_rc",
    "cnx_sta_associated",
    "cnx_sta_leave",
    "ftm_initiator_cleanup",
    "get_iav_key",
    "hal_crypto_enable",
    "hal_disable_sta_tsf",
    "hal_enable_sta_tsf",
    "ic_del_ptk_and_gtk_alg",
    "ic_ebuf_recycle_rx",
    "ic_get_ptk_alg",
    "ic_set_vif",
    "ic_update_sta_tsf",
    "ieee80211_alloc_challenge",
    "ieee80211_ampdu_reorder",
    "ieee80211_ccmp_decrypt",
    "ieee80211_crypto_aes_128_cmac_decrypt",
    "ieee80211_crypto_decap",
    "ieee80211_crypto_gmac_decrypt",
    "ieee80211_decap",
    "ieee80211_decap_amsdu",
    "ieee80211_decrypt_espnow_pkt",
    "ieee80211_find_ie",
    "ieee80211_get_key",
    "ieee80211_gettid",
    "ieee80211_ht_node_init",
    "ieee80211_ht_updateparams",
    "ieee80211_is_lr_only",
    "ieee80211_parse_action",
    "ieee80211_parse_beacon",
    "ieee80211_recv_action",
    "ieee80211_send_action",
    "ieee80211_send_mgmt",
    "ieee80211_set_shortslottime",
    "ieee80211_setup_basic_htrates",
    "ieee80211_setup_htrates",
    "ieee80211_setup_lr_rates",
    "ieee80211_setup_phy_mode",
    "ieee80211_setup_rates",
    "ieee80211_sta_is_connected",
    "ieee80211_wme_updateparams",
    "ieee80211w_get_active_igtk_key_id",
    "mesh_sta_auth_expire_time",
    "offchan_in_progress",
    "offchan_recv_action",
    "pm_coex_set_reconnect_policy",
    "pm_hmac_rx_data_process",
    "pm_on_coex_schm_process_restart",
    "pm_on_coex_schm_status_config",
    "pm_on_probe_resp_rx",
    "pm_send_probe_stop",
    "pm_wake_done",
    "pm_wake_up",
    "scan_parse_beacon",
    # Same-member functions
    "ieee80211_is_action_category_robust",
    "ieee80211_parse_obss_scan_param",
    "ieee80211_parse_wmeparams",
    "ieee80211_set_bss_max_idle_period",
    "ieee80211_sta_new_state",
    "ieee80211_sta_tx_disconnect_cb",
    "ieee80211_wme_standard_ac_to_esp_ac",
    "reset_cs_thres",
    "send_wake_null_timeout",
    "send_wake_null_timeout_process",
    "sta_assoc_comeback",
    "sta_auth_ft",
    "sta_auth_open",
    "sta_auth_sae",
    "sta_auth_shared",
    "sta_bip_check",
    "sta_eapol_txdone_cb",
    "sta_input",
    "sta_is_bss_max_idle_enabled",
    "sta_is_wpa3_enabled",
    "sta_michael_mic_failure",
    "sta_recv_assoc",
    "sta_recv_ctl",
    "sta_recv_mgmt",
    "sta_rx_csa",
    "sta_rx_eapol",
    "sta_sa_query_process_timeout",
    "sta_sa_query_timeout",
    "sta_try_sa_query",
    "sta_try_sa_query_process",
    "sta_update_power_off_reset_flag",
    "update_cs_thres",
    # Indirect function-pointer stubs
    "sta_rxcb_fn",
    "mesh_rxcb_fn",
    "mic_fail_cb",
    "eapol_txdone_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_timer_setfn_cb",
    "osi_timer_arm_cb",
    "osi_timer_arm_us_cb",
    "osi_get_random_cb",
    "osi_coex_cb",
    "osi_led_cb",
    "osi_malloc_cb",
    "osi_free_cb",
    "osi_time_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "wpa_cb_0",
    "wpa_cb_1",
    "wpa_cb_2",
    "wpa_cb_3",
    "mesh_cb_0",
    "mesh_cb_1",
    "mesh_cb_2",
    "mesh_cb_3",
    "mesh_apply_extra_cb",
    "vendor_ie_cb",
    "vendor_ie_cb2",
    # Per-slot stubs (verifier-audit-02/labels), appended so every earlier stub keeps its
    # address. wpa_cb_2 and mesh_cb_1 each stand in several table slots whose routines take
    # different arguments; the appended cases of sta_rx_eapol / sta_recv_assoc store these instead.
    "wpa_sta_rx_eapol_cb",      # wpa_funcs+0x14 wpa_sta_rx_eapol(src, buf, len)
    "wpa2_sm_rx_eapol_cb",      # wpa2_funcs+0x0 wpa2_sm_rx_eapol(src, buf, len, bssid)
    "wps_sm_rx_eapol_cb",       # wps_funcs+0x8 wps_sm_rx_eapol(src, buf, len)
    "wapi_rx_eapol_cb",         # wapi table (g_ic+0x274)+0x0, three arguments at the retail site
    "mesh_qf_monitor_parent_ie_cb",   # esp_mesh_quick_funcs+0x4 (arg, peer, ie, rssi)
    "mesh_qf_parse_ext_assoc_ie_cb",  # esp_mesh_quick_funcs+0x14 (peer, ie)
    "mesh_qf_is_assoc_cb",            # esp_mesh_quick_funcs+0x4c (ie)
)
# A per-slot stub returns the word of the shared stub it replaces, so a case's scripted
# results apply unchanged.
SPLIT_RET = {
    "wpa_sta_rx_eapol_cb": "wpa_cb_2", "wpa2_sm_rx_eapol_cb": "wpa_cb_2", "wps_sm_rx_eapol_cb": "wpa_cb_2",
    "wapi_rx_eapol_cb": "wpa_cb_2", "mesh_qf_monitor_parent_ie_cb": "mesh_cb_1",
    "mesh_qf_parse_ext_assoc_ie_cb": "mesh_cb_1", "mesh_qf_is_assoc_cb": "mesh_cb_1",
}
SPLIT_ARITY = {
    "wpa_sta_rx_eapol_cb": 3, "wpa2_sm_rx_eapol_cb": 4, "wps_sm_rx_eapol_cb": 3, "wapi_rx_eapol_cb": 3,
    "mesh_qf_monitor_parent_ie_cb": 4, "mesh_qf_parse_ext_assoc_ie_cb": 2, "mesh_qf_is_assoc_cb": 1,
}

CALLBACK_ADDRS = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
ADDR_TO_NAME = {addr: name for name, addr in CALLBACK_ADDRS.items()}


def stub_asm(selected=None):
    lines = [".section .wave26_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if selected is None or name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"__w26_unused_{i}:")
        if name in RET_MAP or name in SPLIT_RET:
            addr = RET_MAP[SPLIT_RET.get(name, name)]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
        elif name in ("osi_malloc_cb",):
            addr = RET_MAP["osi_cb_ret"]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
        elif name.startswith("wpa_cb_"):
            addr = RET_MAP["wpa_cb_ret"]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
        elif name.startswith("mesh_cb_"):
            addr = RET_MAP["mesh_cb_ret"]
            hi = (addr + 0x800) >> 12
            lo = addr - (hi << 12)
            lines.append(f"  lui t0, {hi:#x}")
            lines.append(f"  lw a0, {lo}(t0)")
        else:
            lines.append("  li a0, 0")
        lines.append("  ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("wifi_event_post", "wifi_mesh_event_post"):
        data = bytes(cpu.mem_read(a1, min(a2, 64))) if (a1 >= 0x1000 and a2 > 0) else b""
        machine.band_calls.append((name, a0, a2, data.hex()))
    elif name == "wifi_get_macaddr":
        if a1 >= 0x1000:
            cpu.mem_write(a1, b"\xaa\xbb\xcc\xdd\xee\x01")
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_timer_process":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "set_rx_sense":
        machine.band_calls.append((name, a0 & 0xffffffff))
    elif name in ("ic_register_tx_cb",):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("sta_input",):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("ieee80211_recv_bar", "mic_fail_cb"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "pm_send_nullfunc":
        machine.band_calls.append((name, a0))
    elif name in ("pm_enable_send_wake_null_on_channel", "is_off_channel"):
        machine.band_calls.append((name,))
    elif name == "wifi_nvs_compare_cfg_diff":
        b0 = bytes(cpu.mem_read(a1, 1))[0] if 0x400000 <= a1 < 0x410000 else -1
        machine.band_calls.append((name, a0, b0))
    elif name == "osi_get_random_cb":
        if 0x400000 <= a0 < 0x410000 and a1 > 0:
            use_override = (
                machine.name == "sta_try_sa_query_process" and
                int.from_bytes(cpu.mem_read(RANDOM_OVERRIDE_TAG, 4), "little") ==
                    RANDOM_OVERRIDE_MAGIC
            )
            if use_override:
                data = bytes(cpu.mem_read(RANDOM_OVERRIDE_DATA, min(a1, 16)))
            else:
                data = bytes((0x37 + i * 17) & 0xff for i in range(min(a1, 16)))
            cpu.mem_write(a0, data)
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_wme_standard_ac_to_esp_ac":
        ac_map = (2, 3, 1, 0)
        val = ac_map[a0] if a0 < 4 else a0
        cpu.mem_write(RET_MAP["ieee80211_wme_standard_ac_to_esp_ac"], val.to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_alloc_challenge":
        ret = int.from_bytes(cpu.mem_read(RET_MAP["ieee80211_alloc_challenge"], 4), "little")
        if ret and 0x400000 <= a0 < 0x410000:
            cpu.mem_write(a0 + 176, (arena + 0x2400).to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name in ("ieee80211_sta_new_state", "ieee80211_send_mgmt", "wifi_nvs_set",
                  "osi_timer_setfn_cb", "osi_timer_arm_cb", "osi_timer_arm_us_cb", "eapol_txdone_cb"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_send_action":
        d = bytes(cpu.mem_read(a3, 2)).hex() if 0x400000 <= a3 < 0x410000 else ""
        machine.band_calls.append((name, a0, a1, a2, d))
    elif name == "ic_set_vif":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name in ("osi_timer_disarm_cb", "osi_timer_done_cb", "osi_free_cb",
                  "ieee80211w_get_active_igtk_key_id", "ieee80211_is_action_category_robust",
                  "ieee80211_get_key", "wifi_disconnect_process", "pm_on_coex_schm_status_config"):
        machine.band_calls.append((name, a0))
    elif name in ("ieee80211_crypto_gmac_decrypt", "ieee80211_crypto_aes_128_cmac_decrypt"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("wifi_nvs_get", "wifi_nvs_commit", "sta_is_wpa3_enabled", "hal_enable_sta_tsf",
                  "hal_disable_sta_tsf", "ftm_initiator_cleanup", "clear_bss_queue",
                  "sta_sa_query_process_timeout", "pm_on_coex_schm_process_restart", "osi_coex_cb"):
        machine.band_calls.append((name,))
    elif name in ("wpa_cb_0", "wpa_cb_1"):
        if name == "wpa_cb_0" and machine.name == "wifi_station_start":
            machine.band_calls.append((name, a0))
        else:
            machine.band_calls.append((name,))
    elif name == "wpa_cb_3":
        if machine.name == "ieee80211_sta_new_state":
            machine.band_calls.append((name, a0, a1))
        else:
            machine.band_calls.append((name, a0))
    elif name == "wpa_cb_2":
        if machine.name == "sta_rx_eapol":
            machine.band_calls.append((name, a0, a1, a2))
        elif machine.name == "ieee80211_sta_new_state":
            machine.band_calls.append((name, a0))
        elif machine.name == "sta_recv_mgmt":
            a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
            a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
            machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6, a7))
        else:
            machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "osi_led_cb":
        machine.band_calls.append((name, a0))
    elif name == "mesh_cb_0":
        if machine.name == "sta_recv_assoc":
            machine.band_calls.append((name, a0, a1))
        else:
            machine.band_calls.append((name,))
    elif name in SPLIT_ARITY:
        machine.band_calls.append((name, *(a0, a1, a2, a3)[:SPLIT_ARITY[name]]))
    elif name == "mesh_cb_1":
        if machine.name == "sta_input":
            machine.band_calls.append((name, a0, a1, a2))
        elif machine.name == "sta_recv_assoc":
            machine.band_calls.append((name, a0))
        elif machine.name == "sta_recv_mgmt":
            params = bytes(cpu.mem_read(a4, 8)).hex() if a4 >= 0x1000 else ""
            ies = bytes(cpu.mem_read(a5, 16)).hex() if a5 >= 0x1000 else ""
            machine.band_calls.append((name, a0, a1, a2, a3, params, ies))
        else:
            machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "mesh_apply_extra_cb":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("mesh_cb_2", "mesh_cb_3"):
        if machine.name == "sta_recv_assoc":
            machine.band_calls.append((name, a0))
        else:
            machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "vendor_ie_cb":
        # retail sta_recv_assoc sets a5 for this call (arity sweep, verifier-audit-02/arity).
        machine.band_calls.append((name, a0, a1, a2, a3, a4, ("SP" if 0x700000 <= a5 <= 0x900000 else a5)))
    elif name == "vendor_ie_cb2":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("sta_rxcb_fn",):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("mesh_rxcb_fn",):
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("chm_get_band_from_chan",):
        ret = 1 if a0 <= 11 else 2
        cpu.mem_write(RET_MAP["chm_get_band_from_chan"], ret.to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name == "ieee80211_parse_beacon":
        if a2 >= 0x1000:
            cpu.mem_write(a2, (arena + 0x2600).to_bytes(4, "little"))
            ch = bytes(cpu.mem_read(arena + 0x2628, 1))[0]
            cpu.mem_write(a2 + 4, bytes([ch]))
            leave_optional = (machine.name == "sta_recv_mgmt" and
                              bytes(cpu.mem_read(arena + 0x26a4, 1))[0])
            if not leave_optional:
                csa_ptr = int.from_bytes(cpu.mem_read(arena + 0x2620, 4), "little")
                mesh_ptr = int.from_bytes(cpu.mem_read(arena + 0x2624, 4), "little")
                cpu.mem_write(a2 + 76, csa_ptr.to_bytes(4, "little"))
                if machine.name == "sta_recv_mgmt":
                    cpu.mem_write(a2 + 83, bytes(cpu.mem_read(arena + 0x268f, 1)))
                cpu.mem_write(a2 + 84, mesh_ptr.to_bytes(4, "little"))
                if machine.name == "sta_recv_mgmt":
                    cpu.mem_write(a2 + 88, bytes(cpu.mem_read(arena + 0x2690, 16)))
                    cpu.mem_write(a2 + 104, bytes(cpu.mem_read(arena + 0x26a0, 4)))
        machine.band_calls.append((name, a0, a1, a3, a4))
    elif name in ("ic_ebuf_recycle_rx", "ieee80211_gettid", "check_bss_queue", "sta_bip_check",
                  "ieee80211_ht_node_init", "ieee80211_is_lr_only", "wifi_set_rx_policy",
                  "update_cs_thres", "get_iav_key", "ieee80211_decrypt_espnow_pkt",
                  "sta_update_power_off_reset_flag", "cnx_add_to_blacklist", "ic_get_ptk_alg",
                  "ic_del_ptk_and_gtk_alg"):
        machine.band_calls.append((name, a0))
    elif name == "sta_rx_csa" and machine.name == "sta_recv_mgmt":
        csa = bytes(cpu.mem_read(a1, 5)).hex() if a1 >= 0x1000 else ""
        machine.band_calls.append((name, a0, csa))
    elif name in ("ieee80211_ampdu_reorder", "ieee80211_decap_amsdu", "pm_hmac_rx_data_process",
                  "ieee80211_parse_wmeparams", "ieee80211_wme_updateparams",
                  "ieee80211_setup_basic_htrates", "ieee80211_set_bss_max_idle_period",
                  "ieee80211_parse_obss_scan_param", "ieee80211_set_shortslottime",
                  "ieee80211_setup_phy_mode", "sta_rx_csa", "ieee80211_ccmp_decrypt",
                  "cnx_sta_leave"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("ieee80211_crypto_decap", "sta_rx_eapol", "sta_recv_ctl",
                  "ieee80211_find_ie", "ieee80211_ht_updateparams", "ieee80211_setup_htrates",
                  "ieee80211_setup_lr_rates", "ic_update_sta_tsf", "scan_parse_beacon",
                  "cnx_sta_associated"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("ieee80211_decap", "ieee80211_setup_rates", "pm_on_probe_resp_rx",
                  "offchan_recv_action", "ieee80211_parse_action", "ieee80211_recv_action",
                  "hal_crypto_enable"):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("sta_recv_mgmt", "sta_recv_assoc", "sta_auth_sae"):
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("sta_auth_open", "sta_auth_ft"):
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name in ("sta_auth_shared",):
        a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
        a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6, a7))
    elif name in ("sta_is_bss_max_idle_enabled", "ieee80211_sta_is_connected",
                  "cnx_beacon_timeout_process", "pm_send_probe_stop", "sta_try_sa_query_process",
                  "offchan_in_progress", "cnx_auth_done", "pm_wake_done",
                  "pm_coex_set_reconnect_policy", "cnx_remove_all_rc", "wl_clear_ap_no_lr",
                  "pm_wake_up", "cnx_connect_next_ap", "wifi_nvs_reset_current_ap_info",
                  "mesh_sta_auth_expire_time", "wifi_sta_get_prof_password"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
