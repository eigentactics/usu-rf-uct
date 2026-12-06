# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 21 (ieee80211_hostap.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x4008C0
TBTT_RET = RET_SLOT_BASE + 0
STA_CONN_RET = RET_SLOT_BASE + 4
PM_OPEN_RET = RET_SLOT_BASE + 8
NODE_SEARCH_RET = RET_SLOT_BASE + 12
MAX_SUP_RET = RET_SLOT_BASE + 16
QUERY_MAC_RET = RET_SLOT_BASE + 20
ZALLOC_RET = RET_SLOT_BASE + 24
NODE_ALLOC_RET = RET_SLOT_BASE + 28
NODE_EXIST_RET = RET_SLOT_BASE + 32
SEND_MGMT_RET = RET_SLOT_BASE + 36
IGTK_KEYID_RET = RET_SLOT_BASE + 40
BIP_ENC_RET = RET_SLOT_BASE + 44
ROBUST_CAT_RET = RET_SLOT_BASE + 48
NET132_RET = RET_SLOT_BASE + 52
WPA28_RET = RET_SLOT_BASE + 56
BCN_ALLOC_RET0 = RET_SLOT_BASE + 60
BCN_ALLOC_RET1 = RET_SLOT_BASE + 64
BCN_ALLOC_CNT = RET_SLOT_BASE + 68
BCN_TIM_PTR = RET_SLOT_BASE + 72
MESH40_RET = RET_SLOT_BASE + 76
ADD_MAC_RET = RET_SLOT_BASE + 80
AT_HOME_RET = RET_SLOT_BASE + 84
# Wave 21c return slots (0x400918..0x4009a0, well below 0x401000)
IF_EN_RET = RET_SLOT_BASE + 88
MESH16_RET = RET_SLOT_BASE + 92
DUTY_RET = RET_SLOT_BASE + 96
HOME_CH_RET = RET_SLOT_BASE + 100
TSF_LO_RET = RET_SLOT_BASE + 104
BAND_RET = RET_SLOT_BASE + 108
TX_PKT_RET = RET_SLOT_BASE + 112
NVS_GET_RET = RET_SLOT_BASE + 116
NVS_SET_RET = RET_SLOT_BASE + 120
NVS_COMMIT_RET = RET_SLOT_BASE + 124
BW40_RET = RET_SLOT_BASE + 128
GETTID_RET = RET_SLOT_BASE + 132
REORDER_RET = RET_SLOT_BASE + 136
DECAP_CRYPTO_RET = RET_SLOT_BASE + 140
DECAP_RET = RET_SLOT_BASE + 144
DECAP_AMSDU_RET = RET_SLOT_BASE + 148
FIND_IE_RET = RET_SLOT_BASE + 152
MESH_ASSOC_RET = RET_SLOT_BASE + 156
IAV_KEY_RET = RET_SLOT_BASE + 160
HWDECR_RET = RET_SLOT_BASE + 164
OFFCHAN_IN_RET = RET_SLOT_BASE + 168
OFFCHAN_RX_RET = RET_SLOT_BASE + 172
CCMP_DEC_RET = RET_SLOT_BASE + 176
ESPNOW_DEC_RET = RET_SLOT_BASE + 180
MESH8_RET = RET_SLOT_BASE + 184
MESH32_RET = RET_SLOT_BASE + 188
MESH36_RET = RET_SLOT_BASE + 192
MESH76_RET = RET_SLOT_BASE + 196
MESH104_RET = RET_SLOT_BASE + 200
ESP_MFR_RET = RET_SLOT_BASE + 204
NON_ESP_RET = RET_SLOT_BASE + 208
IC692_RET = RET_SLOT_BASE + 212
EV_MASK_RET = RET_SLOT_BASE + 216
WPA80_RET = RET_SLOT_BASE + 220
HT_OP_RET = RET_SLOT_BASE + 224
SETUP_RATES_RET = RET_SLOT_BASE + 228
LR_ONLY_RET = RET_SLOT_BASE + 232
NODE_SEARCH_RET2 = RET_SLOT_BASE + 236
NODE_SEARCH_CNT = RET_SLOT_BASE + 240
SEND_MGMT_RET2 = RET_SLOT_BASE + 244
SEND_MGMT_DEAUTH_ONE = 0x534d4701
FILL_RANDOM_VALUE = RET_SLOT_BASE + 248
FILL_RANDOM_MARKER = RET_SLOT_BASE + 252
FILL_RANDOM_OVERRIDE = 0x524e4401
# Opt-in assertion stop (C2-1): a case that stores ASSERT_STOP_MARK at ASSERT_STOP asks the
# wifi_log stub to check retail's assert-and-spin shape, wifi_log(..., "%s %d\n", file, line)
# followed by a jump to itself, which would otherwise hang the run. See assert_stop().
ASSERT_STOP = RET_SLOT_BASE + 256
ASSERT_STOP_MARK = 0x41535354

CALLBACKS = (
    # Direct external callees
    "ieee80211_timer_process",
    "ic_get_next_tbtt",
    "ieee80211_sta_is_connected",
    "pm_is_open",
    "pwrsave_flushq",
    "wifi_log",
    "cnx_node_search",
    "ieee80211_pwrsave_txcb",
    "ic_ebuf_recycle_tx",
    "ic_ebuf_recycle_rx",
    "wifi_softap_max_support_num",
    "ic_del_key",
    "ieee80211_output",
    "cnx_node_alloc",
    "ieee80211_send_deauth_no_bss",
    "ieee80211_psq_init",
    "cnx_node_is_existing",
    "ieee80211_send_mgmt",
    "cnx_node_leave",
    "ieee80211w_get_active_igtk_key_id",
    "ieee80211_crypto_bip_encrypt",
    "wifi_get_macaddr",
    "ieee80211_gpsq_init",
    "ic_register_tx_cb",
    "ieee80211_beacon_alloc",
    "ic_reset_tbtt",
    "wifi_event_post",
    "ieee80211_recv_bar",
    "ieee80211_send_nulldata",
    "ieee80211_set_tim",
    "chm_is_at_home_channel",
    "ic_tx_pkt",
    "ftm_responder_cleanup",
    "ieee80211_empty_txq",
    "hal_disable_softap_tsf",
    "ic_disable_crypto",
    "ic_del_key_all",
    "clear_ic_key",
    "ic_set_vif",
    "ieee80211_send_action",
    # Wave 21c external callees
    "ic_interface_enabled",
    "esp_mesh_get_running_active_duty_cycle",
    "wifi_mesh_event_post",
    "chm_get_home_channel",
    "hal_get_tsf_time",
    "__divdi3",
    "__moddi3",
    "chm_get_band_from_chan",
    "wifi_gpio_debug",
    "wifi_set_default_ssid",
    "ic_set_beacon_int",
    "chm_get_current_band",
    "chm_set_snd_chan",
    "wifi_nvs_get",
    "wifi_nvs_set",
    "ieee80211_adjust_2nd_chan",
    "wifi_nvs_commit",
    "ieee80211_phy_init",
    "ieee80211_ht_deattach",
    "ieee80211_set_phy_bw",
    "ieee80211_is_40mhz_valid_bw",
    "chm_set_home_channel",
    "chm_set_current_channel",
    "ieee80211_update_channel",
    "ieee80211_rfid_locp_recv",
    "ieee80211_gettid",
    "cnx_rc_update_rssi",
    "ieee80211_crypto_decap",
    "ieee80211_node_pwrsave",
    "ieee80211_ampdu_reorder",
    "ieee80211_decap",
    "ieee80211_decap_amsdu",
    "ieee80211_find_ie",
    "is_esp_mesh_assoc",
    "get_iav_key",
    "ic_is_mgmt_hwdecr_enabled",
    "offchan_in_progress",
    "offchan_recv_action",
    "ieee80211_recv_action",
    "ieee80211_parse_beacon",
    "esp_wifi_get_event_mask",
    "ieee80211_send_proberesp",
    "ieee80211_pwrsave_node_cleanup",
    "ieee80211_ht_node_cleanup",
    "hostap_ht_operation_update",
    "ieee80211_setup_lr_rates",
    "ieee80211_ht_node_init",
    "ieee80211_ht_updatehtcap",
    "ieee80211_setup_rates",
    "ieee80211_is_lr_only",
    "ieee80211_setup_phy_mode",
    "cnx_node_join",
    "ieee80211_ccmp_decrypt",
    "ieee80211_decrypt_espnow_pkt",
    # Same-member callees
    "free_mac_info",
    "clear_mac_queue",
    "hostap_query_mac_in_list",
    "hostap_add_in_mac_list",
    "hostap_del_mac_info_from_list",
    "hostap_handle_timer",
    "create_new_bss_for_sa_query_failed_sta",
    "ieee80211_is_action_category_robust",
    "hostap_delete_ptk",
    "ieee80211_hostapd_beacon_txcb",
    "ieee80211_hostapd_ps_txcb",
    "ieee80211_hostap_send_beacon",
    "ap_sa_query_timeout",
    "ap_sa_query_timeout_process",
    "ap_try_sa_query",
    "ieee80211_hostap_attach",
    "hostap_deliver_data",
    "hostap_recv_ctl",
    "hostap_recv_mgmt",
    "is_esp_manufacturer_oui",
    "is_non_esp_oui",
    "hostap_auth_open",
    "ap_try_sa_query_process",
    # Indirect callbacks
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_free_cb",
    "osi_zalloc_cb",
    "osi_timer_arm_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_timer_setfn_cb",
    "osi_fill_random_cb",
    "net_132_cb",
    "net_200_cb",
    "mesh_rxcb_fn",
    "ap_rxcb_fn",
    "wpa_28_cb",
    "wpa_32_cb",
    "wpa_48_cb",
    "wpa_80_cb",
    "mesh_8_cb",
    "mesh_16_cb",
    "mesh_24_cb",
    "mesh_32_cb",
    "mesh_36_cb",
    "mesh_40_cb",
    "mesh_76_cb",
    "mesh_104_cb",
    "ic_156_cb",
    "ic_200_cb",
    "ic_692_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave21_callbacks,"ax"']
    ret_slots = {
        "ic_get_next_tbtt": TBTT_RET,
        "ieee80211_sta_is_connected": STA_CONN_RET,
        "pm_is_open": PM_OPEN_RET,
        "wifi_softap_max_support_num": MAX_SUP_RET,
        "hostap_query_mac_in_list": QUERY_MAC_RET,
        "osi_zalloc_cb": ZALLOC_RET,
        "cnx_node_alloc": NODE_ALLOC_RET,
        "cnx_node_is_existing": NODE_EXIST_RET,
        "ieee80211_send_mgmt": SEND_MGMT_RET,
        "ieee80211w_get_active_igtk_key_id": IGTK_KEYID_RET,
        "ieee80211_crypto_bip_encrypt": BIP_ENC_RET,
        "ieee80211_is_action_category_robust": ROBUST_CAT_RET,
        "net_132_cb": NET132_RET,
        "wpa_28_cb": WPA28_RET,
        "mesh_40_cb": MESH40_RET,
        "hostap_add_in_mac_list": ADD_MAC_RET,
        "chm_is_at_home_channel": AT_HOME_RET,
        "ic_interface_enabled": IF_EN_RET,
        "mesh_16_cb": MESH16_RET,
        "esp_mesh_get_running_active_duty_cycle": DUTY_RET,
        "chm_get_home_channel": HOME_CH_RET,
        "chm_get_band_from_chan": BAND_RET,
        "chm_get_current_band": BAND_RET,
        "ic_tx_pkt": TX_PKT_RET,
        "wifi_nvs_get": NVS_GET_RET,
        "wifi_nvs_set": NVS_SET_RET,
        "wifi_nvs_commit": NVS_COMMIT_RET,
        "ieee80211_is_40mhz_valid_bw": BW40_RET,
        "ieee80211_gettid": GETTID_RET,
        "ieee80211_ampdu_reorder": REORDER_RET,
        "ieee80211_crypto_decap": DECAP_CRYPTO_RET,
        "ieee80211_decap": DECAP_RET,
        "ieee80211_decap_amsdu": DECAP_AMSDU_RET,
        "ieee80211_find_ie": FIND_IE_RET,
        "is_esp_mesh_assoc": MESH_ASSOC_RET,
        "get_iav_key": IAV_KEY_RET,
        "ic_is_mgmt_hwdecr_enabled": HWDECR_RET,
        "offchan_in_progress": OFFCHAN_IN_RET,
        "offchan_recv_action": OFFCHAN_RX_RET,
        "ieee80211_ccmp_decrypt": CCMP_DEC_RET,
        "ieee80211_decrypt_espnow_pkt": ESPNOW_DEC_RET,
        "mesh_8_cb": MESH8_RET,
        "mesh_32_cb": MESH32_RET,
        "mesh_36_cb": MESH36_RET,
        "mesh_76_cb": MESH76_RET,
        "mesh_104_cb": MESH104_RET,
        "is_esp_manufacturer_oui": ESP_MFR_RET,
        "is_non_esp_oui": NON_ESP_RET,
        "ic_692_cb": IC692_RET,
        "wpa_80_cb": WPA80_RET,
        "hostap_ht_operation_update": HT_OP_RET,
        "ieee80211_setup_rates": SETUP_RATES_RET,
        "ieee80211_is_lr_only": LR_ONLY_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w21cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "ieee80211_beacon_alloc":
            lines.append(f"    lui t0, %hi({BCN_ALLOC_CNT:#x})")
            lines.append(f"    lw t1, %lo({BCN_TIM_PTR:#x})(t0)")
            lines.append("    sw t1, 12(a1)")
            lines.append(f"    lw t2, %lo({BCN_ALLOC_CNT:#x})(t0)")
            lines.append("    addi t3, t2, 1")
            lines.append(f"    sw t3, %lo({BCN_ALLOC_CNT:#x})(t0)")
            lines.append("    bnez t2, 1f")
            lines.append(f"    lw a0, %lo({BCN_ALLOC_RET0:#x})(t0)")
            lines.append("    ret")
            lines.append("1:")
            lines.append(f"    lw a0, %lo({BCN_ALLOC_RET1:#x})(t0)")
            lines.append("    ret")
        elif name == "cnx_node_search":
            # 1st call returns NODE_SEARCH_RET; subsequent calls return NODE_SEARCH_RET2 if non-zero else NODE_SEARCH_RET
            lines.append(f"    lui t0, %hi({NODE_SEARCH_CNT:#x})")
            lines.append(f"    lw t1, %lo({NODE_SEARCH_CNT:#x})(t0)")
            lines.append("    addi t2, t1, 1")
            lines.append(f"    sw t2, %lo({NODE_SEARCH_CNT:#x})(t0)")
            lines.append("    beqz t1, 1f")
            lines.append(f"    lw a0, %lo({NODE_SEARCH_RET2:#x})(t0)")
            lines.append("    bnez a0, 2f")
            lines.append("1:")
            lines.append(f"    lui t0, %hi({NODE_SEARCH_RET:#x})")
            lines.append(f"    lw a0, %lo({NODE_SEARCH_RET:#x})(t0)")
            lines.append("2:")
            lines.append("    ret")
        elif name == "ieee80211_send_mgmt":
            # An exact opt-in marker makes deauthentication (subtype 192)
            # return one. Preserve the temporary registers that the original
            # single-slot stub left untouched so legacy retail streams stay exact.
            lines.append("    addi sp, sp, -16")
            lines.append("    sw t0, 0(sp)")
            lines.append("    sw t1, 4(sp)")
            lines.append("    sw t2, 8(sp)")
            lines.append(f"    lui t0, %hi({SEND_MGMT_RET2:#x})")
            lines.append(f"    lw t1, %lo({SEND_MGMT_RET2:#x})(t0)")
            lines.append(f"    li t2, {SEND_MGMT_DEAUTH_ONE:#x}")
            lines.append("    bne t1, t2, 1f")
            lines.append("    li t2, 192")
            lines.append("    bne a1, t2, 1f")
            lines.append("    li a0, 1")
            lines.append("    j 2f")
            lines.append("1:")
            lines.append(f"    lui t0, %hi({SEND_MGMT_RET:#x})")
            lines.append(f"    lw a0, %lo({SEND_MGMT_RET:#x})(t0)")
            lines.append("2:")
            lines.append("    lw t0, 0(sp)")
            lines.append("    lw t1, 4(sp)")
            lines.append("    lw t2, 8(sp)")
            lines.append("    addi sp, sp, 16")
            lines.append("    ret")
        elif name == "wifi_get_macaddr":
            # Write deterministic AP MAC aa:bb:cc:dd:ee:02 into a1[0..5], return 0
            lines.append("    li t0, 0xddccbbaa")
            lines.append("    sw t0, 0(a1)")
            lines.append("    li t0, 0x02ee")
            lines.append("    sh t0, 4(a1)")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name == "esp_wifi_get_event_mask":
            lines.append(f"    lui t0, %hi({EV_MASK_RET:#x})")
            lines.append(f"    lw t1, %lo({EV_MASK_RET:#x})(t0)")
            lines.append("    sw t1, 0(a0)")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name == "hal_get_tsf_time":
            lines.append(f"    lui t0, %hi({TSF_LO_RET:#x})")
            lines.append(f"    lw a0, %lo({TSF_LO_RET:#x})(t0)")
            lines.append("    li a1, 0")
            lines.append("    ret")
        elif name == "__divdi3":
            lines.append("    div a0, a0, a2")
            lines.append("    li a1, 0")
            lines.append("    ret")
        elif name == "__moddi3":
            lines.append("    rem a0, a0, a2")
            lines.append("    li a1, 0")
            lines.append("    ret")
        elif name == "osi_fill_random_cb":
            lines.append(f"    lui t1, %hi({FILL_RANDOM_MARKER:#x})")
            lines.append(f"    lw t1, %lo({FILL_RANDOM_MARKER:#x})(t1)")
            lines.append(f"    li t0, {FILL_RANDOM_OVERRIDE:#x}")
            lines.append("    bne t1, t0, 1f")
            lines.append(f"    lui t1, %hi({FILL_RANDOM_VALUE:#x})")
            lines.append(f"    lhu t0, %lo({FILL_RANDOM_VALUE:#x})(t1)")
            lines.append("    j 2f")
            lines.append("1:")
            lines.append("    li t0, 0x1234")
            lines.append("2:")
            lines.append("    sh t0, 0(a0)")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        else:
            lines.append("    li a0, 0")
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def _jump_target(cpu, pc):
    """Target of the unconditional direct jump (c.j or jal x0) at pc, else None."""
    half = int.from_bytes(cpu.mem_read(pc, 2), "little")
    if half & 3 != 3:
        if half & 0xe003 != 0xa001:
            return None
        bit = lambda i: (half >> i) & 1
        imm = (bit(12) << 11 | bit(11) << 4 | ((half >> 9) & 3) << 8 | bit(8) << 10
               | bit(7) << 6 | bit(6) << 7 | ((half >> 3) & 7) << 1 | bit(2) << 5)
        return pc + (imm - 0x1000 if imm & 0x800 else imm)
    word = int.from_bytes(cpu.mem_read(pc, 4), "little")
    if word & 0xfff != 0x06f:
        return None
    imm = ((word >> 31) & 1) << 20 | ((word >> 12) & 0xff) << 12 | ((word >> 20) & 1) << 11 | ((word >> 21) & 0x3ff) << 1
    return pc + (imm - 0x200000 if imm & 0x100000 else imm)


def assert_stop(machine, cpu, rv):
    """Opt-in (ASSERT_STOP_MARK): end the run at a retail-style assertion stop.

    Retail net80211 asserts with wifi_log(1, 0x800, 1, "%s %d\\n", "<file>.c", line) and
    then spins in `j .`. At the wifi_log stub's entry, follow unconditional direct jumps
    from the return address (at most four, so a shared loop label still counts). If they
    reach a jump to itself, record the decoded report and the stop, then end the run as
    wave41's ppTask hang does: restore the entry register file, so the stub returns to the
    stop address and the comparison is the arena and the call trace up to the hang. If the
    caller would continue after the report instead, record that and let it run on, so a
    body that logs but does not stop differs from retail.
    """
    pc = cpu.reg_read(rv.UC_RISCV_REG_RA)
    for _ in range(4):
        target = _jump_target(cpu, pc)
        if target is None:
            break
        if target == pc:
            regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
            fmt, values = machine.decode_log(cpu, regs, 3)
            machine.band_calls.append(("assert_stop", fmt, tuple(values)))
            for i in range(1, 32):
                cpu.reg_write(rv.UC_RISCV_REG_X0 + i, machine.entry_regs[i])
            return
        pc = target
    machine.band_calls.append(("assert_no_stop",))


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    if callback == "wifi_log":
        machine.band_calls.append((callback, a0, a1, a2))
        if int.from_bytes(cpu.mem_read(ASSERT_STOP, 4), "little") == ASSERT_STOP_MARK:
            assert_stop(machine, cpu, rv)
    elif callback == "wifi_get_macaddr":
        machine.band_calls.append((callback, a0))
    elif callback == "ieee80211_beacon_alloc":
        if machine.name == "ieee80211_hostap_attach":
            beacon_idx = bytes(cpu.mem_read(arena + 0x3720, 1))[0]
            machine.band_calls.append((callback, a0, beacon_idx))
        else:
            machine.band_calls.append((callback, a0))
    elif callback == "esp_wifi_get_event_mask":
        machine.band_calls.append((callback,))
    elif callback == "ieee80211_parse_beacon":
        machine.band_calls.append((callback, a0, a1, a3, a4))
    elif callback in ("wifi_event_post", "wifi_mesh_event_post"):
        payload = bytes(cpu.mem_read(a1, a2)) if (a1 and a2 and a2 <= 32) else b""
        machine.band_calls.append((callback, a0, a2, payload))
    elif callback in ("ic_set_vif", "ic_156_cb", "hostap_auth_open"):
        machine.band_calls.append((callback, a0, a1, a2, a3, a4, a5))
    elif callback in ("net_132_cb", "mesh_rxcb_fn", "hostap_recv_mgmt", "ic_200_cb", "ic_692_cb", "wpa_80_cb"):
        machine.band_calls.append((callback, a0, a1, a2, a3, a4))
    elif callback in ("ieee80211_send_action", "ieee80211_decap", "wpa_48_cb",
                      "ieee80211_recv_action", "offchan_recv_action", "ieee80211_setup_rates"):
        machine.band_calls.append((callback, a0, a1, a2, a3))
    elif callback == "mesh_24_cb":
        # retail hostap_recv_mgmt sets a3, a stack address, in the call's block
        # (arity sweep, verifier-audit-02/arity).
        machine.band_calls.append((callback, a0, a1, a2, "SP" if 0x700000 <= a3 <= 0x900000 else a3))
    elif callback == "mesh_8_cb":
        mac = bytes(cpu.mem_read(a1, 6)) if a1 else b""
        machine.band_calls.append((callback, a0, mac))
    elif callback in ("ieee80211_timer_process", "ieee80211_output", "ieee80211_send_deauth_no_bss",
                      "ieee80211_send_mgmt", "ieee80211_crypto_bip_encrypt",
                      "osi_timer_arm_cb", "osi_timer_setfn_cb", "ap_rxcb_fn", "ic_register_tx_cb",
                      "ieee80211_recv_bar", "wifi_nvs_set", "ieee80211_phy_init", "ieee80211_set_phy_bw",
                      "ieee80211_rfid_locp_recv", "cnx_rc_update_rssi", "ieee80211_crypto_decap",
                      "hostap_recv_ctl", "ieee80211_find_ie", "ieee80211_send_proberesp",
                      "ieee80211_setup_lr_rates"):
        machine.band_calls.append((callback, a0, a1, a2))
    elif callback in ("pwrsave_flushq", "ieee80211_pwrsave_txcb", "ieee80211_psq_init",
                      "ieee80211_set_tim", "ic_disable_crypto", "ic_del_key_all", "osi_fill_random_cb",
                      "wifi_gpio_debug", "ieee80211_node_pwrsave", "ieee80211_ampdu_reorder",
                      "ieee80211_decap_amsdu", "hostap_deliver_data", "mesh_32_cb", "mesh_36_cb",
                      "ieee80211_ht_updatehtcap", "ieee80211_setup_phy_mode", "cnx_node_join",
                      "ieee80211_ccmp_decrypt"):
        machine.band_calls.append((callback, a0, a1))
    elif callback in ("hostap_query_mac_in_list", "hostap_add_in_mac_list", "hostap_del_mac_info_from_list"):
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else b""
        machine.band_calls.append((callback, mac, a1))
    elif callback == "create_new_bss_for_sa_query_failed_sta":
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else b""
        machine.band_calls.append((callback, mac))
    elif callback in ("ic_get_next_tbtt", "ieee80211_sta_is_connected", "pm_is_open",
                      "wifi_softap_max_support_num", "net_200_cb", "hostap_delete_ptk",
                      "ic_reset_tbtt", "wpa_28_cb", "mesh_40_cb", "chm_is_at_home_channel",
                      "ftm_responder_cleanup", "hal_disable_softap_tsf", "mesh_16_cb",
                      "esp_mesh_get_running_active_duty_cycle", "chm_get_home_channel",
                      "wifi_set_default_ssid", "chm_get_current_band", "wifi_nvs_get",
                      "ieee80211_adjust_2nd_chan", "wifi_nvs_commit", "offchan_in_progress",
                      ):
        machine.band_calls.append((callback,))
    elif callback in ("__divdi3", "__moddi3"):
        # long long (long long, long long): a0..a3 (arity sweep, verifier-audit-02/arity).
        machine.band_calls.append((callback, a0, a1, a2, a3))
    else:
        machine.band_calls.append((callback, a0))
