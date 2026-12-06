# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 16 (ieee80211_mesh_quick.o + ieee80211_action_vendor.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 36

RET_SLOT_BASE = 0x4008C0
ZALLOC_RET = RET_SLOT_BASE + 0
MALLOC_RET = RET_SLOT_BASE + 4
MGT_EB_RET = RET_SLOT_BASE + 8
MGT_FRM_VAL = RET_SLOT_BASE + 12
SEND_CB_RET = RET_SLOT_BASE + 16
HOME_CHAN_RET = RET_SLOT_BASE + 20
RAND_STATE = RET_SLOT_BASE + 24
ROUNDUP_RET = RET_SLOT_BASE + 28
TX_BUF_RET = RET_SLOT_BASE + 32
ESPNOW_END_RET = RET_SLOT_BASE + 36
BAND_RET = RET_SLOT_BASE + 40
GET_KEY_RET = RET_SLOT_BASE + 44
NODE_SEARCH_RET = RET_SLOT_BASE + 48
ALLOC_AVS_RET = RET_SLOT_BASE + 52
SCHED_RET = RET_SLOT_BASE + 56
RATE_RET = RET_SLOT_BASE + 60
ESPNOW_INIT_RET = RET_SLOT_BASE + 64
OSI_RAND_RET = RET_SLOT_BASE + 68
CONSTRUCT_RET = RET_SLOT_BASE + 72
CONSTRUCT_EB_VAL = RET_SLOT_BASE + 76
POST_TX_RET = RET_SLOT_BASE + 80
RECV_ESPNOW_RET = RET_SLOT_BASE + 84
AVS_ADD_RET = RET_SLOT_BASE + 88

CALLBACKS = (
    # mesh_quick
    "mesh_recv_cb",
    "mesh_send_cb",
    "mesh_init_arg_cb",
    "mesh_deinit_arg_cb",
    "pp_register_tx_cb",
    "ieee80211_hostapd_data_txcb",
    "ieee80211_init_mesh_assoc_ie",
    "esp_wifi_internal_set_msdu_lifetime",
    "esp_wifi_internal_set_retry_counter",
    "wDev_Mesh_Enable_Tsf",
    "ieee80211_recv_action_register",
    "ieee80211_public_action_recv_mesh_awake",
    "wDev_Mesh_Disable_Tsf",
    "pp_unregister_tx_cb",
    "wifi_get_macaddr",
    "ieee80211_getmgtframe",
    "ieee80211_send_setup",
    "ieee80211_set_tx_desc",
    "chm_is_at_home_channel",
    "ic_tx_pkt",
    # action_vendor
    "get_key_fn_cb",
    "avs_rx_cb",
    "ic_get_random",
    "roundup2",
    "ieee80211_alloc_tx_buf",
    "ieee80211_add_action_vendor_spec_esp",
    "ieee80211_add_ie_vendor_esp_now",
    "chm_get_current_band",
    "get_iav_key",
    "cnx_node_search",
    "ieee80211_alloc_action_vendor_spec",
    "ic_get_default_sched",
    "ic_get_espnow_rate",
    "ieee80211_set_tx_pti",
    "ieee80211_espnow_get_init_flag",
    "ieee80211_construct_action_vendor_spec",
    "ieee80211_post_hmac_tx",
    "ieee80211_recv_action_vendor_esp_now",
    "ieee80211_recv_action_vendor_spec",
    # osi
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_free_cb",
    "osi_random_cb",
    "osi_malloc_cb",
    "osi_zalloc_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave16_callbacks,"ax"']
    ret_slots = {
        "osi_zalloc_cb": ZALLOC_RET,
        "osi_malloc_cb": MALLOC_RET,
        "mesh_send_cb": SEND_CB_RET,
        "chm_is_at_home_channel": HOME_CHAN_RET,
        "roundup2": ROUNDUP_RET,
        "ieee80211_alloc_tx_buf": TX_BUF_RET,
        "ieee80211_add_action_vendor_spec_esp": AVS_ADD_RET,
        "ieee80211_add_ie_vendor_esp_now": ESPNOW_END_RET,
        "chm_get_current_band": BAND_RET,
        "get_iav_key": GET_KEY_RET,
        "get_key_fn_cb": GET_KEY_RET,
        "cnx_node_search": NODE_SEARCH_RET,
        "ieee80211_alloc_action_vendor_spec": ALLOC_AVS_RET,
        "ic_get_default_sched": SCHED_RET,
        "ic_get_espnow_rate": RATE_RET,
        "ieee80211_espnow_get_init_flag": ESPNOW_INIT_RET,
        "osi_random_cb": OSI_RAND_RET,
        "ieee80211_post_hmac_tx": POST_TX_RET,
        "ieee80211_recv_action_vendor_esp_now": RECV_ESPNOW_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w16cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "ieee80211_getmgtframe":
            lines.append(f"    lui t0, %hi({MGT_FRM_VAL:#x})")
            lines.append(f"    lw t0, %lo({MGT_FRM_VAL:#x})(t0)")
            lines.append("    sw t0, 0(a0)")
            lines.append(f"    lui a0, %hi({MGT_EB_RET:#x})")
            lines.append(f"    lw a0, %lo({MGT_EB_RET:#x})(a0)")
            lines.append("    ret")
        elif name == "wifi_get_macaddr":
            lines.append("    li t0, 0x33221100")
            lines.append("    sw t0, 0(a1)")
            lines.append("    li t0, 0x5544")
            lines.append("    sh t0, 4(a1)")
            lines.append("    li a0, 1")
            lines.append("    ret")
        elif name == "ic_get_random":
            lines.append(f"    lui t0, %hi({RAND_STATE:#x})")
            lines.append(f"    lw a0, %lo({RAND_STATE:#x})(t0)")
            lines.append("    addi t1, a0, 1")
            lines.append(f"    sw t1, %lo({RAND_STATE:#x})(t0)")
            lines.append("    ret")
        elif name == "ieee80211_construct_action_vendor_spec":
            lines.append(f"    lui t0, %hi({CONSTRUCT_EB_VAL:#x})")
            lines.append(f"    lw t0, %lo({CONSTRUCT_EB_VAL:#x})(t0)")
            lines.append("    sw t0, 0(a6)")
            lines.append(f"    lui a0, %hi({CONSTRUCT_RET:#x})")
            lines.append(f"    lw a0, %lo({CONSTRUCT_RET:#x})(a0)")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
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
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    if name == "ieee80211_init_mesh_assoc_ie":
        info = bytes(cpu.mem_read(a1, 58)) if a1 else None
        machine.band_calls.append((name, a0, info, a2))
    elif name == "ieee80211_getmgtframe":
        machine.band_calls.append((name, a1, a2))
    elif name == "mesh_send_cb":
        mac = bytes(cpu.mem_read(a1, 6)) if a1 else None
        machine.band_calls.append((name, a0, mac, a2, a3, a4))
    elif name == "ieee80211_send_setup":
        mac = bytes(cpu.mem_read(a4, 6)) if a4 else None
        bcast = bytes(cpu.mem_read(a5, 6)) if a5 else None
        machine.band_calls.append((name, a0, a1, a2, a3, mac, bcast))
    elif name == "ieee80211_set_tx_desc":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "wifi_get_macaddr":
        machine.band_calls.append((name, a0))
    elif name == "avs_rx_cb":
        info = bytes(cpu.mem_read(a0, 12)) if a0 else None
        machine.band_calls.append((name, info, a1, a2))
    elif name == "get_iav_key":
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else None
        machine.band_calls.append((name, mac))
    elif name == "ieee80211_alloc_action_vendor_spec":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "ieee80211_construct_action_vendor_spec":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name == "ieee80211_recv_action_vendor_esp_now":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("pp_register_tx_cb", "ieee80211_recv_action_register",
                  "ieee80211_alloc_tx_buf", "ieee80211_add_ie_vendor_esp_now"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("mesh_recv_cb", "esp_wifi_internal_set_msdu_lifetime",
                  "esp_wifi_internal_set_retry_counter", "roundup2",
                  "ieee80211_add_action_vendor_spec_esp", "ieee80211_set_tx_pti"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("mesh_init_arg_cb", "mesh_deinit_arg_cb", "wDev_Mesh_Enable_Tsf",
                  "wDev_Mesh_Disable_Tsf", "chm_is_at_home_channel", "ic_get_random",
                  "chm_get_current_band", "ic_get_default_sched",
                  "ieee80211_espnow_get_init_flag", "osi_random_cb"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0))
