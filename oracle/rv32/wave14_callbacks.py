# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 14 (ieee80211_supplicant.o part 3) RV32 fixtures."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 24

RET_SLOT_BASE = 0x4008C0
DEL_KEY_RET = RET_SLOT_BASE + 0
GET_KEY_RET = RET_SLOT_BASE + 4
WPS_FLAG_RET = RET_SLOT_BASE + 8
SET_APPIE_RET = RET_SLOT_BASE + 12
GET_MAC_RET = RET_SLOT_BASE + 16
CIPHER_MAP_RET = RET_SLOT_BASE + 20
NODE_SEARCH_RET = RET_SLOT_BASE + 24
HANDOFF_RET = RET_SLOT_BASE + 28
WIFI_INIT_RET = RET_SLOT_BASE + 32
IPC_RET = RET_SLOT_BASE + 36
GET_SPP_RET = RET_SLOT_BASE + 40
SET_KEY_RET = RET_SLOT_BASE + 44
ZALLOC_RET = RET_SLOT_BASE + 48
IOCTL_RET = RET_SLOT_BASE + 52

CALLBACKS = (
    "ic_del_key",
    "ic_get_key",
    "wifi_set_wps_start_flag",
    "esp_wifi_set_appie_internal",
    "cnx_auth_done",
    "wifi_sta_reg_eapol_txdone_cb",
    "wifi_get_macaddr",
    "ic_register_tx_cb",
    "cipher_type_map_public_to_internal",
    "cnx_node_search",
    "esp_wifi_unregister_wpa2_cb_internal",
    "ieee80211_unregister_wapi_cb",
    "esp_wifi_unregister_wpa_cb_internal",
    "cnx_do_handoff_internal",
    "wifi_nvs_set",
    "wifi_nvs_commit",
    "wifi_log",
    "ieee80211_sta_new_state",
    "wifi_init_completed",
    "esp_wifi_ipc_internal",
    "wifi_sta_connect_internal_process",
    "ieee80211_get_spp",
    "ic_set_key",
    "osi_zalloc_cb",
    "wifi_ap_sta_sae_auth_done_process",
    "ieee80211_ioctl",
    "net80211_printf",
    "wifi_set_wps_type_process",
    "wifi_set_wps_status_process",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave14_callbacks,"ax"']
    ret_slots = {
        "ic_del_key": DEL_KEY_RET,
        "ic_get_key": GET_KEY_RET,
        "wifi_set_wps_start_flag": WPS_FLAG_RET,
        "esp_wifi_set_appie_internal": SET_APPIE_RET,
        "wifi_get_macaddr": GET_MAC_RET,
        "cipher_type_map_public_to_internal": CIPHER_MAP_RET,
        "cnx_node_search": NODE_SEARCH_RET,
        "cnx_do_handoff_internal": HANDOFF_RET,
        "wifi_init_completed": WIFI_INIT_RET,
        "esp_wifi_ipc_internal": IPC_RET,
        "ieee80211_get_spp": GET_SPP_RET,
        "ic_set_key": SET_KEY_RET,
        "osi_zalloc_cb": ZALLOC_RET,
        "ieee80211_ioctl": IOCTL_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w14cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        else:
            lines.append("    ret")
    lines.append(f".org {len(CALLBACKS) * STUB_STRIDE}")
    # Minimal RV32 strlen and strncmp for md5_check
    lines.extend([
        ".global strlen",
        ".type strlen, @function",
        "strlen:",
        "    mv t0, a0",
        "1:  lbu t1, 0(t0)",
        "    beqz t1, 2f",
        "    addi t0, t0, 1",
        "    j 1b",
        "2:  sub a0, t0, a0",
        "    ret",
        ".global strncmp",
        ".type strncmp, @function",
        "strncmp:",
        "    beqz a2, 3f",
        "1:  lbu t0, 0(a0)",
        "    lbu t1, 0(a1)",
        "    bne t0, t1, 2f",
        "    beqz t0, 3f",
        "    addi a0, a0, 1",
        "    addi a1, a1, 1",
        "    addi a2, a2, -1",
        "    bnez a2, 1b",
        "3:  li a0, 0",
        "    ret",
        "2:  sub a0, t0, t1",
        "    ret",
    ])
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
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6, a7, arg8))
    elif name == "ic_get_key":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5, a6))
    elif name in ("ic_del_key", "ic_register_tx_cb", "wifi_nvs_set", "ieee80211_sta_new_state"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "esp_wifi_set_appie_internal":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("wifi_get_macaddr", "ieee80211_get_spp"):
        machine.band_calls.append((name, a0, a1))
    elif name == "esp_wifi_ipc_internal":
        cfg = bytes(cpu.mem_read(a0, 12)) if a0 else None
        machine.band_calls.append((name, cfg, a1))
    elif name == "ieee80211_ioctl":
        buf = bytes(cpu.mem_read(a0, 16)) if a0 else None
        machine.band_calls.append((name, a0, buf))
    elif name == "wifi_log":
        fmt = _read_cstr(cpu, a3)
        if fmt == b"DPP credentials %s":
            machine.band_calls.append((name, a0, a1, a2, fmt, _read_cstr(cpu, a4)))
        elif fmt and b"%s" in fmt:
            machine.band_calls.append((name, a0, a1, a2, fmt, a4))
        else:
            machine.band_calls.append((name, a0, a1, a2, fmt))
    elif name == "net80211_printf":
        machine.band_calls.append((name, _read_cstr(cpu, a0), _read_cstr(cpu, a1), _read_cstr(cpu, a2)))
    elif name in ("cnx_auth_done", "esp_wifi_unregister_wpa2_cb_internal",
                  "ieee80211_unregister_wapi_cb", "esp_wifi_unregister_wpa_cb_internal",
                  "wifi_nvs_commit", "wifi_init_completed"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0))
