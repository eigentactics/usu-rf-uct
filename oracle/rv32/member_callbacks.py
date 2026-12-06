# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for phy and regdomain_update RV32 fixtures."""
from struct import unpack_from

CALLBACK_BASE = 0x2F000
RET_SLOT = 0x400850   # ARENA + 0x850: fixture-controlled return word
BAND_SLOT = 0x400854  # ARENA + 0x854: fixture-controlled band word

CALLBACKS = (
    "esp_wifi_vnd_lora_disable",
    "esp_wifi_vnd_lora_enable",
    "wDev_enable_low_rate",
    "wDev_disable_low_rate",
    "ic_trc_update_ifx_phy_mode",
    "ieee80211_setup_ratetable",
    "phy_get_most_tpw",
    "osi_set_country",
    "ieee80211_update_phy_country",
    "ieee80211_regdomain_update",
    "chm_get_current_band",
)

# Each stub is 16 bytes aligned so hook addresses are CALLBACK_BASE + 16 * index.
STUB_STRIDE = 16


def stub_asm(selected):
    lines = ['.section .member_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ("ieee80211_setup_ratetable", "phy_get_most_tpw", "ieee80211_regdomain_update"):
            lines.append(f"    lui a0, %hi({RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "chm_get_current_band":
            lines.append(f"    lui a0, %hi({BAND_SLOT:#x})")
            lines.append(f"    lw a0, %lo({BAND_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "ieee80211_update_phy_country":
            lines.append("    li a0, 0")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    if name in ("esp_wifi_vnd_lora_disable", "esp_wifi_vnd_lora_enable"):
        machine.band_calls.append((name, a0))
    elif name in ("wDev_enable_low_rate", "wDev_disable_low_rate", "phy_get_most_tpw", "ieee80211_update_phy_country", "chm_get_current_band"):
        machine.band_calls.append((name,))
    elif name in ("ic_trc_update_ifx_phy_mode", "ieee80211_regdomain_update"):
        machine.band_calls.append((name, a0, a1))
    elif name == "ieee80211_setup_ratetable":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "osi_set_country":
        machine.band_calls.append((name, a0, bytes(cpu.mem_read(a0, 12))))
