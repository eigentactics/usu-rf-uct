# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 11 (ieee80211.o part 2) RV32 fixtures."""

CALLBACK_BASE = 0x28800
STUB_STRIDE = 24

ZALLOC_VAP_SLOT = 0x4008C0      # ARENA + 0x8C0: zalloc(580) return
ZALLOC_BSS_SLOT = 0x4008C4      # ARENA + 0x8C4: zalloc(1008) return
ROBUST_EB_SLOT = 0x4008C8       # ARENA + 0x8C8: ieee80211_get_robustmgtframe return eb
ROBUST_FRM_SLOT = 0x4008CC      # ARENA + 0x8CC: *out_frm written by ieee80211_get_robustmgtframe
MGMT_OUT_RET_SLOT = 0x4008D0    # ARENA + 0x8D0: ieee80211_mgmt_output return
QUERY_MAC_RET_SLOT = 0x4008D4   # ARENA + 0x8D4: hostap_query_mac_in_list return
PHY_STA_RET_SLOT = 0x4008D8     # ARENA + 0x8D8: ieee80211_phy_init return for sta
PHY_AP_RET_SLOT = 0x4008DC      # ARENA + 0x8DC: ieee80211_phy_init return for ap
BAND_RET_SLOT = 0x4008E0        # ARENA + 0x8E0: chm_get_current_band return
CREATE_STA_RET_SLOT = 0x4008E4  # ARENA + 0x8E4: wifi_create_sta return
CREATE_AP_RET_SLOT = 0x4008E8   # ARENA + 0x8E8: net80211_funcs->create_softap (+192) return

STA_VAP_ADDR = 0x401000         # ARENA + 0x1000

CALLBACKS = (
    "ieee80211_get_robustmgtframe",
    "ieee80211_set_tx_desc",
    "ieee80211_mgmt_output",
    "ieee80211_send_sa_query",
    "ieee80211_send_action",
    "hostap_query_mac_in_list",
    "hostap_del_mac_info_from_list",
    "ieee80211_phy_init",
    "ieee80211_crypto_attach",
    "ieee80211_proto_attach",
    "ieee80211_ht_attach",
    "ieee80211_rate_ref_init",
    "ieee80211_scan_attach",
    "ieee80211_action_vendor_spec_attach",
    "ieee80211_ftm_attach",
    "ieee80211_user_ie_init",
    "ieee80211_freedom_init",
    "ieee80211_rfid_locp_recv_reset",
    "ieee80211_freedom_deinit",
    "ieee80211_ftm_detach",
    "ieee80211_scan_deattach",
    "ieee80211_phy_deinit",
    "ieee80211_ht_deattach",
    "ftm_responder_cleanup",
    "ic_register_rx_cb",
    "ic_set_interface",
    "ieee80211_free_beacon_eb",
    "cnx_clear_blacklist",
    "cnx_remove_all_rc",
    "chm_get_current_band",
    "ap_rx_cb",
    "sta_rx_cb",
    "sta_michael_mic_failure",
    "ic_register_michael_mic_failure_cb",
    "ieee80211_setup_pmf",
    "wifi_create_sta",
    "wifi_destroy_sta",
    "n8_create_softap_cb",
    "n8_destroy_softap_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_free_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_zalloc_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave11_callbacks,"ax"']
    ret_slots = {
        "ieee80211_mgmt_output": MGMT_OUT_RET_SLOT,
        "hostap_query_mac_in_list": QUERY_MAC_RET_SLOT,
        "chm_get_current_band": BAND_RET_SLOT,
        "wifi_create_sta": CREATE_STA_RET_SLOT,
        "n8_create_softap_cb": CREATE_AP_RET_SLOT,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w11cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "ieee80211_get_robustmgtframe":
            lines.append(f"    lui t0, %hi({ROBUST_FRM_SLOT:#x})")
            lines.append(f"    lw t0, %lo({ROBUST_FRM_SLOT:#x})(t0)")
            lines.append("    sw t0, 0(a0)")
            lines.append(f"    lui a0, %hi({ROBUST_EB_SLOT:#x})")
            lines.append(f"    lw a0, %lo({ROBUST_EB_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "osi_zalloc_cb":
            lines.append("    li t0, 580")
            lines.append(f"    lui t1, %hi({ZALLOC_VAP_SLOT:#x})")
            lines.append("    bne a0, t0, 1f")
            lines.append(f"    lw a0, %lo({ZALLOC_VAP_SLOT:#x})(t1)")
            lines.append("    ret")
            lines.append(f"1:  lw a0, %lo({ZALLOC_BSS_SLOT:#x})(t1)")
            lines.append("    ret")
        elif name == "ieee80211_phy_init":
            lines.append(f"    lui t0, %hi({STA_VAP_ADDR:#x})")
            lines.append(f"    lui t1, %hi({PHY_STA_RET_SLOT:#x})")
            lines.append("    bne a0, t0, 1f")
            lines.append(f"    lw a0, %lo({PHY_STA_RET_SLOT:#x})(t1)")
            lines.append("    ret")
            lines.append(f"1:  lw a0, %lo({PHY_AP_RET_SLOT:#x})(t1)")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        elif name in ("ieee80211_send_sa_query", "ieee80211_send_action"):
            lines.append("    li a0, 0")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    if name == "ieee80211_get_robustmgtframe":
        machine.band_calls.append((name, a1, a2, a3))
    elif name == "ieee80211_set_tx_desc":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("ieee80211_mgmt_output", "ieee80211_send_sa_query", "ieee80211_phy_init"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_send_action":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("hostap_query_mac_in_list", "hostap_del_mac_info_from_list",
                  "ic_register_rx_cb", "ic_set_interface"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("ieee80211_rate_ref_init", "ieee80211_action_vendor_spec_attach",
                  "ieee80211_ftm_attach", "ieee80211_user_ie_init", "ieee80211_freedom_init",
                  "ieee80211_rfid_locp_recv_reset", "ieee80211_freedom_deinit",
                  "ieee80211_ftm_detach", "ieee80211_scan_deattach", "ieee80211_phy_deinit",
                  "ftm_responder_cleanup", "ieee80211_free_beacon_eb", "cnx_clear_blacklist",
                  "cnx_remove_all_rc", "chm_get_current_band", "ieee80211_setup_pmf",
                  "wifi_create_sta", "wifi_destroy_sta", "n8_create_softap_cb", "n8_destroy_softap_cb"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0))
