# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 7 (ieee80211_power.o) RV32 fixtures."""

CALLBACK_BASE = 0x2E000
STUB_STRIDE = 16

TAKE_HEAD_RET_SLOT = 0x400880   # ARENA + 0x880: ieee80211_psq_take_head return pointer
AT_HOME_RET_SLOT = 0x400884     # ARENA + 0x884: chm_is_at_home_channel return value
MAX_BSS_RET_SLOT = 0x400888     # ARENA + 0x888: ieee80211_psq_find_max_bss return pointer
IS_BUFF_RET_SLOT = 0x40088C     # ARENA + 0x88C: ieee80211_psq_is_buff_pkt return value

MMIO_BASE = 0x60035000          # Hardware MAC timer word read by pwrsave_flushq & txcb

CALLBACKS = (
    "ieee80211_psq_take_head",
    "ieee80211_set_tim",
    "ieee80211_psq_find_max_bss",
    "ieee80211_psq_drop_one_pkt",
    "ieee80211_psq_send_one_pkt",
    "ieee80211_psq_is_buff_pkt",
    "pwrsave_flushq",
    "ic_ebuf_recycle_tx",
    "chm_is_at_home_channel",
    "ic_tx_pkt",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave7_callbacks,"ax"']
    ret_slots = {
        "ieee80211_psq_take_head": TAKE_HEAD_RET_SLOT,
        "chm_is_at_home_channel": AT_HOME_RET_SLOT,
        "ieee80211_psq_find_max_bss": MAX_BSS_RET_SLOT,
        "ieee80211_psq_is_buff_pkt": IS_BUFF_RET_SLOT,
    }
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w7cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ret_slots:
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
    if name in ("ieee80211_set_tim", "pwrsave_flushq"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("chm_is_at_home_channel", "ieee80211_psq_find_max_bss"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0))
