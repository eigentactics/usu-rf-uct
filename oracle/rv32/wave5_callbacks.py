# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 5 (ets, proto, rfid, wep, tkip) RV32 fixtures."""

CALLBACK_BASE = 0x2D000
STUB_STRIDE = 16

EBUF_RET_SLOT = 0x400860   # ARENA + 0x860: ic_ebuf_alloc return pointer
TID_RET_SLOT = 0x400864    # ARENA + 0x864: ieee80211_gettid return value

CALLBACKS = (
    "roundup2",
    "ic_ebuf_alloc",
    "ic_register_tx_cb",
    "ic_set_ac_param",
    "ieee80211_sta_new_state",
    "ieee80211_tx_mgt_cb",
    "rfid_recv_cb",
    "ieee80211_gettid",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave5_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w5cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "roundup2":
            # (a0 + a1 - 1) & ~(a1 - 1)
            lines.append("    addi a1, a1, -1")
            lines.append("    add a0, a0, a1")
            lines.append("    not a1, a1")
            lines.append("    and a0, a0, a1")
            lines.append("    ret")
        elif name == "ic_ebuf_alloc":
            lines.append(f"    lui a0, %hi({EBUF_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({EBUF_RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "ieee80211_gettid":
            lines.append(f"    lui a0, %hi({TID_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({TID_RET_SLOT:#x})(a0)")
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
    if name == "roundup2":
        machine.band_calls.append((name, a0, a1))
    elif name in ("ic_ebuf_alloc", "ic_register_tx_cb", "ieee80211_sta_new_state"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ic_set_ac_param":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "rfid_recv_cb":
        # The LOCP handler gets (frame, length, rssi) from hostap_input/sta_input through
        # ieee80211_rfid_locp_recv, which forwards a0..a2 (fixtures/ftm-fix-01 arity sweep).
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_gettid":
        machine.band_calls.append((name, a0))
