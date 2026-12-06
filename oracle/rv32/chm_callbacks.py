# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for wl_chm.o RV32 fixtures."""
from struct import unpack_from

CALLBACK_BASE = 0x2E000
RET_SLOT = 0x400850    # ARENA + 0x850: generic fixture return word
OSI4_SLOT = 0x400854   # ARENA + 0x854: g_osi_funcs_p[4]() return word
MINCH_SLOT = 0x400858  # ARENA + 0x858: ieee80211_regdomain_min_chan() return word
MAXCH_SLOT = 0x40085C  # ARENA + 0x85c: ieee80211_regdomain_max_chan() return word

STUB_STRIDE = 16

CALLBACKS = (
    "osi_4",
    "osi_84",
    "osi_88",
    "osi_224",
    "osi_228",
    "osi_232",
    "osi_236",
    "op_start_cb",
    "chm_end_op",
    "ieee80211_timer_process",
    "pm_wake_up",
    "ic_mac_deinit",
    "phy_change_channel",
    "ic_mac_init",
    "pm_wake_done",
    "chm_set_current_channel",
    "chm_set_home_channel",
    "wifi_event_post",
    "chm_change_channel",
    "chm_get_chan_info",
    "ic_set_current_channel",
    "chm_phy_change_channel",
    "chm_mhz2num",
    "ieee80211_regdomain_min_chan",
    "chm_end_op_timeout",
    "chm_cancel_op",
    "ieee80211_regdomain_max_chan",
    "chm_get_snd_chan_mode",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .chm_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"chmcb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "osi_4":
            lines.append(f"    lui a0, %hi({OSI4_SLOT:#x})")
            lines.append(f"    lw a0, %lo({OSI4_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "chm_get_chan_info":
            lines.append(f"    lui a0, %hi({RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "ieee80211_regdomain_min_chan":
            lines.append(f"    lui a0, %hi({MINCH_SLOT:#x})")
            lines.append(f"    lw a0, %lo({MINCH_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "ieee80211_regdomain_max_chan":
            lines.append(f"    lui a0, %hi({MAXCH_SLOT:#x})")
            lines.append(f"    lw a0, %lo({MAXCH_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "chm_get_snd_chan_mode":
            lines.append(f"    lui a0, %hi({RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "chm_mhz2num":
            # Deterministic non-zero function of freq so loop populates distinct channel numbers
            lines.append("    srli a0, a0, 2")
            lines.append("    andi a0, a0, 0x1f")
            lines.append("    addi a0, a0, 1")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if name in ("osi_4", "pm_wake_up", "ic_mac_deinit", "ic_mac_init", "pm_wake_done", "chm_change_channel"):
        machine.band_calls.append((name,))
    elif name in ("osi_84", "osi_88", "osi_228", "osi_232", "chm_end_op", "chm_get_chan_info",
                  "chm_get_snd_chan_mode",
                  "ieee80211_regdomain_min_chan", "ieee80211_regdomain_max_chan"):
        machine.band_calls.append((name, a0))
    elif name == "chm_cancel_op":
        machine.band_calls.append((name,))
    elif name in ("chm_set_current_channel", "chm_set_home_channel", "ic_set_current_channel"):
        machine.band_calls.append((name, bytes(cpu.mem_read(a0, 2))))
    elif name in ("op_start_cb", "chm_phy_change_channel", "chm_mhz2num"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("osi_224", "osi_236", "ieee80211_timer_process"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "phy_change_channel":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "wifi_event_post":
        ev = bytes(cpu.mem_read(a1, 16))
        old_ch = ev[0]
        old_snd = unpack_from("<I", ev, 4)[0]
        new_ch = ev[8]
        new_snd = unpack_from("<I", ev, 12)[0]
        machine.band_calls.append((name, a0, (old_ch, old_snd, new_ch, new_snd), a2))
