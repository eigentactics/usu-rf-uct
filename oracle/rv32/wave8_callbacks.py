# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 8 (ieee80211_action.o + ieee80211_ie_vendor.o) RV32 fixtures."""

CALLBACK_BASE = 0x2F000
STUB_STRIDE = 16

CALLBACKS = (
    "send_inval",
    "recv_inval",
    "ieee80211_send_action_register",
    "ieee80211_recv_action_register",
    "action_cb_send",
    "action_cb_recv",
    "action_cb_send_ftm_req",  # verifier-audit-02 R4: a second, distinct public send handler
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave8_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w8cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ("send_inval", "recv_inval"):
            lines.append("    li a0, -1")
            lines.append("    ret")
        elif name == "action_cb_send":
            lines.append("    li a0, 0x42")
            lines.append("    ret")
        elif name == "action_cb_send_ftm_req":
            lines.append("    li a0, 0x43")
            lines.append("    ret")
        elif name == "action_cb_recv":
            lines.append("    li a0, 0x24")
            lines.append("    ret")
        else:
            lines.append("    li a0, 0")
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if name in ("ieee80211_send_action_register", "ieee80211_recv_action_register"):
        machine.band_calls.append((name, a0, a1, a2))
    else:
        machine.band_calls.append((name, a0, a1, a2, a3))
