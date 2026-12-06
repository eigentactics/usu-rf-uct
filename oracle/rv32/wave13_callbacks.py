# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 13 (ieee80211_supplicant.o branched leaves) RV32 fixtures."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 16

CALLBACKS = (
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_free_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm():
    lines = ['.section .wave13_callbacks,"ax"']
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        lines.append(f"w13cb_{name}:")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    machine.band_calls.append((name, a0))
