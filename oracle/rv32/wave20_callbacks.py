# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 20 (ieee80211_nvs.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x4008C0
CHM_SND_RET = RET_SLOT_BASE + 0
REG_CHK_AP_RET = RET_SLOT_BASE + 4
REG_AP_MIN_RET = RET_SLOT_BASE + 8
ITEM_INIT_RET = RET_SLOT_BASE + 12
CFG_INIT_RET = RET_SLOT_BASE + 16
NVS_SET_RET = RET_SLOT_BASE + 20
NVS_COMMIT_RET = RET_SLOT_BASE + 24
NVS_LOAD_RET = RET_SLOT_BASE + 28
NVS_OP_RET = RET_SLOT_BASE + 32
NVS_GET_VAL = RET_SLOT_BASE + 36
NVS_OPEN_RET = RET_SLOT_BASE + 40
ZALLOC_RET = RET_SLOT_BASE + 44
MALLOC_RET = RET_SLOT_BASE + 48
ITEM_INIT_COUNT = RET_SLOT_BASE + 52
ITEM_INIT_FAIL_AT = RET_SLOT_BASE + 56
# Opt-in "read succeeds without storing" mode for the osi_nvs_get_* stubs. A case
# opts in by writing NVS_GET_SKIP_MAGIC to NVS_GET_SKIP; any other value (the
# arena fill here is 0x8c67d9b5) keeps the default stubs, which store
# NVS_GET_VAL. In skip mode a get stub returns NVS_OP_RET and leaves its output
# untouched.
#
# This is in the ABI domain: g_osi_funcs_p is filled by the integrator's
# adapter, and the only contract retail relies on is "rc == 0". A shim that
# succeeds without storing (a no-op NVS layer, or nvs_get_blob on a zero-length
# entry, which returns ESP_OK and writes nothing) is a real configuration, and
# retail defines its behaviour there: wifi_nvs_compare_cfg_diff zeroes each
# scalar output slot (sb/sb/sh zero to 8/9/10(sp)) before the call, so the
# stored value it compares is then 0. Only opt in where retail initializes the
# output; wifi_nvs_load does not (it would read stale stack).
NVS_GET_SKIP = RET_SLOT_BASE + 60
NVS_GET_SKIP_MAGIC = 0x50494B53  # "SKIP"

CALLBACKS = (
    "chm_get_snd_chan_mode",
    "ieee80211_regdomain_check_ap_channel",
    "ieee80211_regdomain_ap_min_chan",
    "sprintf",
    "strncpy",
    # same-member callees
    "wifi_nvs_cfg_item_init",
    "wifi_nvs_cfg_init",
    "wifi_nvs_set",
    "wifi_nvs_commit",
    "wifi_set_default_ssid",
    "wifi_nvs_load",
    "wifi_nvs_deinit",
    "ieee80211_adjust_2nd_chan",
    "wifi_nvs_validate_ap_ssid",
    "wifi_nvs_validate_ap_password",
    "wifi_nvs_validate_sta_password",
    "wifi_nvs_validate_sta_sae_identifier",
    "wifi_nvs_validate_country",
    "wifi_nvs_validate_ap_chan",
    "wifi_nvs_validate_ap_num",
    "wifi_nvs_validate_sta_listen_interval",
    "wifi_nvs_validate_lr_info",
    # indirect g_osi_funcs_p callbacks
    "osi_free_cb",
    "osi_nvs_set_i8",
    "osi_nvs_get_i8",
    "osi_nvs_set_u8",
    "osi_nvs_get_u8",
    "osi_nvs_set_u16",
    "osi_nvs_get_u16",
    "osi_nvs_open",
    "osi_nvs_close",
    "osi_nvs_commit",
    "osi_nvs_set_blob",
    "osi_nvs_get_blob",
    "osi_zalloc_cb",
    "osi_malloc_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave20_callbacks,"ax"']
    ret_slots = {
        "chm_get_snd_chan_mode": CHM_SND_RET,
        "ieee80211_regdomain_check_ap_channel": REG_CHK_AP_RET,
        "ieee80211_regdomain_ap_min_chan": REG_AP_MIN_RET,
        "wifi_nvs_cfg_item_init": ITEM_INIT_RET,
        "wifi_nvs_cfg_init": CFG_INIT_RET,
        "wifi_nvs_set": NVS_SET_RET,
        "wifi_nvs_commit": NVS_COMMIT_RET,
        "wifi_nvs_load": NVS_LOAD_RET,
        "osi_nvs_set_i8": NVS_OP_RET,
        "osi_nvs_set_u8": NVS_OP_RET,
        "osi_nvs_set_u16": NVS_OP_RET,
        "osi_nvs_commit": NVS_OP_RET,
        "osi_nvs_set_blob": NVS_OP_RET,
        "osi_zalloc_cb": ZALLOC_RET,
        "osi_malloc_cb": MALLOC_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w20cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "sprintf":
            # Write deterministic "ESP_112233\0" to a0, return 10
            lines.append("    li t0, 0x5f505345")
            lines.append("    sw t0, 0(a0)")
            lines.append("    li t0, 0x32323131")
            lines.append("    sw t0, 4(a0)")
            lines.append("    li t0, 0x3333")
            lines.append("    sh t0, 8(a0)")
            lines.append("    sb zero, 10(a0)")
            lines.append("    li a0, 10")
            lines.append("    ret")
        elif name == "strncpy":
            lines.append("    mv t0, a0")
            lines.append("    mv t1, a1")
            lines.append("    mv t2, a2")
            lines.append("1:")
            lines.append("    beqz t2, 3f")
            lines.append("    lbu t3, 0(t1)")
            lines.append("    sb t3, 0(t0)")
            lines.append("    addi t0, t0, 1")
            lines.append("    addi t1, t1, 1")
            lines.append("    addi t2, t2, -1")
            lines.append("    bnez t3, 1b")
            lines.append("2:")
            lines.append("    beqz t2, 3f")
            lines.append("    sb zero, 0(t0)")
            lines.append("    addi t0, t0, 1")
            lines.append("    addi t2, t2, -1")
            lines.append("    j 2b")
            lines.append("3:")
            lines.append("    ret")
        elif name in ("osi_nvs_get_i8", "osi_nvs_get_u8", "osi_nvs_get_u16"):
            store = "sh" if name == "osi_nvs_get_u16" else "sb"
            lines.append(f"    lui t0, %hi({NVS_GET_VAL:#x})")
            lines.append(f"    lw t1, %lo({NVS_GET_SKIP:#x})(t0)")
            lines.append(f"    li t2, {NVS_GET_SKIP_MAGIC:#x}")
            lines.append("    beq t1, t2, 1f")
            lines.append(f"    lw t1, %lo({NVS_GET_VAL:#x})(t0)")
            lines.append(f"    {store} t1, 0(a2)")
            lines.append("1:")
            lines.append(f"    lw a0, %lo({NVS_OP_RET:#x})(t0)")
            lines.append("    ret")
        elif name == "osi_nvs_get_blob":
            lines.append("    beqz a2, 1f")
            lines.append(f"    lui t0, %hi({NVS_GET_VAL:#x})")
            lines.append(f"    lw t1, %lo({NVS_GET_SKIP:#x})(t0)")
            lines.append(f"    li t2, {NVS_GET_SKIP_MAGIC:#x}")
            lines.append("    beq t1, t2, 1f")
            lines.append(f"    lw t1, %lo({NVS_GET_VAL:#x})(t0)")
            lines.append("    sw t1, 0(a2)")
            lines.append("1:")
            lines.append(f"    lui t0, %hi({NVS_OP_RET:#x})")
            lines.append(f"    lw a0, %lo({NVS_OP_RET:#x})(t0)")
            lines.append("    ret")
        elif name == "osi_nvs_open":
            lines.append("    li t0, 0x1234")
            lines.append("    sw t0, 0(a2)")
            lines.append(f"    lui t0, %hi({NVS_OPEN_RET:#x})")
            lines.append(f"    lw a0, %lo({NVS_OPEN_RET:#x})(t0)")
            lines.append("    ret")
        elif name == "wifi_nvs_cfg_item_init":
            # Increment counter; if ITEM_INIT_FAIL_AT != 0 and counter == ITEM_INIT_FAIL_AT, return 258 else 0
            lines.append(f"    lui t0, %hi({ITEM_INIT_COUNT:#x})")
            lines.append(f"    lw t1, %lo({ITEM_INIT_COUNT:#x})(t0)")
            lines.append("    addi t1, t1, 1")
            lines.append(f"    sw t1, %lo({ITEM_INIT_COUNT:#x})(t0)")
            lines.append(f"    lw t2, %lo({ITEM_INIT_FAIL_AT:#x})(t0)")
            lines.append("    beqz t2, 1f")
            lines.append("    bne t1, t2, 1f")
            lines.append("    li a0, 258")
            lines.append("    ret")
            lines.append("1:")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    if callback == "sprintf":
        fmt = bytes(cpu.mem_read(a1, 24)).split(b"\x00", 1)[0] if a1 else b""
        machine.band_calls.append((callback, a0, fmt, a2, a3, a4))
    elif callback == "strncpy":
        machine.band_calls.append((callback, a0, a1, a2))
    elif callback == "wifi_nvs_set":
        machine.band_calls.append((callback, a0, a1, a2))
    elif callback in ("osi_nvs_set_i8", "osi_nvs_set_u8", "osi_nvs_set_u16"):
        machine.band_calls.append((callback, a0, a1, a2))
    elif callback == "osi_nvs_set_blob":
        machine.band_calls.append((callback, a0, a1, a2, a3))
    elif callback in ("osi_nvs_get_i8", "osi_nvs_get_u8", "osi_nvs_get_u16"):
        # a2 is stack pointer; observe (handle, key_ptr)
        machine.band_calls.append((callback, a0, a1))
    elif callback == "osi_nvs_get_blob":
        # a3 is stack pointer to len; observe (handle, key_ptr, dst_buf, *len_ptr)
        ln = int.from_bytes(cpu.mem_read(a3, 4), "little") if a3 else 0
        machine.band_calls.append((callback, a0, a1, a2, ln))
    elif callback == "osi_nvs_open":
        ns = bytes(cpu.mem_read(a0, 24)).split(b"\x00", 1)[0] if a0 else b""
        machine.band_calls.append((callback, ns, a1, a2))
    elif callback == "wifi_nvs_cfg_item_init":
        a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
        a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
        a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
        key = bytes(cpu.mem_read(a0, 32)).split(b"\x00", 1)[0] if a0 else b""
        machine.band_calls.append((callback, key, a1 & 0xFF, a2 & 0xFF, a3 & 0xFFFF, a4, a5 & 0xFFFF, a6, a7))
    elif callback in ("chm_get_snd_chan_mode", "ieee80211_regdomain_check_ap_channel",
                      "ieee80211_regdomain_ap_min_chan", "wifi_nvs_load",
                      "osi_free_cb", "osi_nvs_close", "osi_nvs_commit", "osi_zalloc_cb", "osi_malloc_cb"):
        machine.band_calls.append((callback, a0))
    else:
        machine.band_calls.append((callback,))
