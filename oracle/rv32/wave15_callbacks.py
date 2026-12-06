# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 15 (final 25 functions of ieee80211_supplicant.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 28

RET_SLOT_BASE = 0x4008C0
WIFI_INIT_RET = RET_SLOT_BASE + 0
ZALLOC_RET = RET_SLOT_BASE + 4
MALLOC_RET = RET_SLOT_BASE + 8
IOCTL_RET = RET_SLOT_BASE + 12
HW_KEY_IDX_RET = RET_SLOT_BASE + 16
RC_SEARCH_RET = RET_SLOT_BASE + 20
MESH_DEAUTH_RET = RET_SLOT_BASE + 24
NODE_SEARCH_RET = RET_SLOT_BASE + 28
GET_SPP_RET = RET_SLOT_BASE + 32
GET_PTK_RET = RET_SLOT_BASE + 36
INSTALL_KEY_RET = RET_SLOT_BASE + 40
REGDOMAIN_RET = RET_SLOT_BASE + 44
BAND_MODE_VAL = RET_SLOT_BASE + 48
CHAN_MAX_VAL = RET_SLOT_BASE + 52
MAX_BW_RET = RET_SLOT_BASE + 56
CH_BAND_RET = RET_SLOT_BASE + 60
CC_WORD_VAL = RET_SLOT_BASE + 64

CALLBACKS = (
    "wifi_log",
    "wifi_init_completed",
    "osi_zalloc_cb",
    "osi_malloc_cb",
    "osi_free_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "ieee80211_ioctl",
    "wifi_set_wps_cb_process",
    "wifi_set_rssi_threshold",
    "esp_wifi_get_sta_hw_key_idx_internal",
    "ic_get_key",
    "wifi_sta_get_bss_channel_process",
    "ppInstallKey",
    "wifi_register_mgmt_frame",
    "cnx_rc_search",
    "esp_mesh_map_deauth",
    "wifi_ap_remove_sta_node_process",
    "wifi_wpa2_ent_enable_process",
    "wifi_wpa2_ent_disable_process",
    "wifi_set_appie_process",
    "cnx_node_search",
    "wifi_event_post",
    "wifi_roc_process",
    "wifi_send_mgmt_frame",
    "wifi_action_tx_process",
    "ieee80211_set_sta_gtk_index",
    "ppClearRxFragment",
    "ic_del_key",
    "ieee80211_get_spp",
    "ic_set_key",
    "wifi_init_key",
    "ieee80211_set_key",
    "ieee80211_set_gtk",
    "ieee80211_get_ptk",
    "ic_del_ptk_and_gtk_alg",
    "ic_set_mac",
    "ic_set_bssid",
    "ic_set_rx_policy",
    "ic_set_rx_policy_ubssid_check",
    "esp_wifi_get_country_code",
    "ieee80211_get_regdomain",
    "esp_wifi_get_band_mode",
    "ieee80211_regdomain_chan_in_range",
    "get_channel_max_bandwidth",
    "chm_get_band_from_chan",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave15_callbacks,"ax"']
    ret_slots = {
        "wifi_init_completed": WIFI_INIT_RET,
        "osi_zalloc_cb": ZALLOC_RET,
        "osi_malloc_cb": MALLOC_RET,
        "ieee80211_ioctl": IOCTL_RET,
        "esp_wifi_get_sta_hw_key_idx_internal": HW_KEY_IDX_RET,
        "cnx_rc_search": RC_SEARCH_RET,
        "esp_mesh_map_deauth": MESH_DEAUTH_RET,
        "cnx_node_search": NODE_SEARCH_RET,
        "ieee80211_get_spp": GET_SPP_RET,
        "ieee80211_get_ptk": GET_PTK_RET,
        "ppInstallKey": INSTALL_KEY_RET,
        "ieee80211_get_regdomain": REGDOMAIN_RET,
        "get_channel_max_bandwidth": MAX_BW_RET,
        "chm_get_band_from_chan": CH_BAND_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w15cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "esp_wifi_get_country_code":
            lines.append(f"    lui t0, %hi({CC_WORD_VAL:#x})")
            lines.append(f"    lw t0, %lo({CC_WORD_VAL:#x})(t0)")
            lines.append("    sb t0, 0(a0)")
            lines.append("    srli t0, t0, 8")
            lines.append("    sb t0, 1(a0)")
            lines.append("    sb zero, 2(a0)")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name == "esp_wifi_get_band_mode":
            lines.append(f"    lui t0, %hi({BAND_MODE_VAL:#x})")
            lines.append(f"    lw t0, %lo({BAND_MODE_VAL:#x})(t0)")
            lines.append("    sw t0, 0(a0)")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name == "ieee80211_regdomain_chan_in_range":
            lines.append(f"    lui t0, %hi({CHAN_MAX_VAL:#x})")
            lines.append(f"    lw t0, %lo({CHAN_MAX_VAL:#x})(t0)")
            lines.append("    sltu a0, t0, a0")
            lines.append("    xori a0, a0, 1")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def _read_cstr(cpu, addr, maxlen=128):
    if not addr:
        return None
    try:
        return bytes(cpu.mem_read(addr, maxlen)).split(b"\x00", 1)[0]
    except Exception:
        return addr


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
    a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
    if name == "ic_set_key":
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        arg8 = int.from_bytes(cpu.mem_read(sp, 4), "little")
        key_bytes = bytes(cpu.mem_read(a5, min(a6, 32))) if a5 else None
        machine.band_calls.append((name, a0, a1, a2, a3, a4, key_bytes, a6, a7, arg8))
    elif name == "ppInstallKey":
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        arg8 = int.from_bytes(cpu.mem_read(sp, 4), "little")
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6, a7, arg8))
    elif name == "ic_get_key":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6))
    elif name == "ic_set_rx_policy":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "wifi_event_post":
        data = bytes(cpu.mem_read(a1, min(a2, 32))) if a1 else None
        machine.band_calls.append((name, a0, data, a2))
    elif name == "ieee80211_ioctl":
        if a0:
            raw = bytearray(cpu.mem_read(a0, 24))
            if raw[0] == 116:
                # Mask stack pointer at +12 for esp_wifi_sta_get_bss_channel_internal
                raw[12:16] = b"SPTR" if int.from_bytes(raw[12:16], "little") else b"\x00\x00\x00\x00"
            elif raw[0] == 82:
                # Also capture payload copied at +20..+48
                raw = bytearray(cpu.mem_read(a0, 48))
            buf = bytes(raw)
        else:
            buf = None
        machine.band_calls.append((name, a0, buf))
    elif name == "wifi_log":
        fmt = _read_cstr(cpu, a3)
        if fmt and b"%s" in fmt:
            s4 = _read_cstr(cpu, a4) if a4 >= 0x10000 and a4 < 0x400000 else a4
            if b"%d" in fmt:
                machine.band_calls.append((name, a0, a1, a2, fmt, s4, a5, a6))
            else:
                machine.band_calls.append((name, a0, a1, a2, fmt, s4))
        else:
            machine.band_calls.append((name, a0, a1, a2, fmt))
    elif name == "ieee80211_get_regdomain":
        machine.band_calls.append((name, _read_cstr(cpu, a0, 4)))
    elif name in ("esp_wifi_get_country_code", "esp_wifi_get_band_mode",
                  "wifi_init_completed", "ppClearRxFragment"):
        machine.band_calls.append((name,))
    elif name in ("esp_wifi_get_sta_hw_key_idx_internal", "esp_mesh_map_deauth",
                  "ieee80211_set_sta_gtk_index", "ieee80211_get_spp",
                  "ieee80211_set_key", "ieee80211_set_gtk",
                  "ic_set_mac", "ic_set_bssid", "ic_set_rx_policy_ubssid_check",
                  "get_channel_max_bandwidth"):
        machine.band_calls.append((name, a0, a1))
    else:
        machine.band_calls.append((name, a0))
