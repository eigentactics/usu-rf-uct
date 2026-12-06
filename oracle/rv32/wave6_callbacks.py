# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 6 (ccmp, gcmp, sms4) RV32 fixtures."""
from struct import pack

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 16

KEY_RET_SLOT = 0x400870    # ARENA + 0x870: get_iav_key return pointer
ENC_RET_SLOT = 0x400874    # ARENA + 0x874: wpa_crypto_funcs.ccmp_encrypt return pointer
ENC_LEN_SLOT = 0x400878    # ARENA + 0x878: encrypted output length to store into *out_len (a6)
TID_RET_SLOT = 0x400864    # ARENA + 0x864: ieee80211_gettid return value

CALLBACKS = (
    "ieee80211_gettid",
    "get_iav_key",
    "wpa_ccmp_encrypt_cb",
    "osi_free_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave6_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w6cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "ieee80211_gettid":
            lines.append(f"    lui a0, %hi({TID_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({TID_RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "get_iav_key":
            lines.append(f"    lui a0, %hi({KEY_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({KEY_RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "wpa_ccmp_encrypt_cb":
            lines.append(f"    lui t0, %hi({ENC_LEN_SLOT:#x})")
            lines.append(f"    lw t0, %lo({ENC_LEN_SLOT:#x})(t0)")
            lines.append("    sw t0, 0(a6)")
            lines.append(f"    lui a0, %hi({ENC_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({ENC_RET_SLOT:#x})(a0)")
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
    if name in ("ieee80211_gettid", "get_iav_key", "osi_free_cb"):
        machine.band_calls.append((name, a0))
    elif name == "wpa_ccmp_encrypt_cb":
        pn = bytes(cpu.mem_read(a4, 6))
        machine.band_calls.append((name, a0, a1, a2, a3, pn, a5))
