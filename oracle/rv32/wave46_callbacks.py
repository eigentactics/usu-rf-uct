# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 46 callback stubs for libbtbb.a (bt_bb_v2.o, 35 functions)."""
from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = [
    "bt_agc_gain_max", "bt_bb_corr_set", "bt_bb_detect_set", "bt_bb_dpo_set",
    "bt_bb_filter_sel", "bt_bb_gain_set", "bt_bb_get_tx_pwr_table", "bt_bb_restart_set",
    "bt_bb_rx_inter_opt", "bt_bb_set_max_gain", "bt_bb_set_rx_sense", "bt_bb_target_set",
    "bt_bb_tx_cca_set", "bt_bb_tx_pwr_table_get", "bt_bb_v2_init_cmplx", "bt_bb_v2_recorrect",
    "bt_bb_v2_rx_rssi_thresh", "bt_bb_v2_rx_set", "bt_bb_v2_tx_set", "bt_bb_v2_version",
    "bt_get_channel_pwr", "bt_get_channel_pwr_set", "bt_get_channel_pwr_unset", "bt_rx_gain_comp",
    "bt_rx_sat_gain", "bt_set_chn", "coex_pti_print", "coex_pti_v2",
    "force_coex_timer0_wifi_pti_v2", "force_coex_timer0_wifi_v2",
    "force_coex_timer11_bt_pti_v2", "force_coex_timer11_bt_v2",
    "force_coex_timer1_bt_pti_v2", "force_coex_timer1_bt_v2",
    "ieee802154_set_rx_sense",
    "phy_printf", "set_chan_freq_sw_start",
] + [f"phyfun_slot_{i*4}" for i in range(128)]

ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    "bt_bb_corr_set": 0,
    "bt_bb_detect_set": 0,
    "bt_bb_dpo_set": 0,
    "bt_bb_filter_sel": 0,
    "bt_bb_gain_set": 0,
    "bt_bb_restart_set": 0,
    "bt_bb_rx_inter_opt": 0,
    "bt_bb_target_set": 0,
    "bt_bb_v2_recorrect": 0,
    "bt_bb_v2_rx_set": 0,
    "bt_bb_v2_tx_set": 0,
    "bt_bb_v2_version": 0,
    "bt_rx_gain_comp": 0,
    "bt_agc_gain_max": 1,
    "bt_bb_v2_rx_rssi_thresh": 1,
    "bt_bb_set_rx_sense": 3,
    "bt_bb_get_tx_pwr_table": 1,
    "force_coex_timer11_bt_v2": 1,
    "force_coex_timer11_bt_pti_v2": 2,
    "set_chan_freq_sw_start": 3,
}


def stub_asm(selected):
    lines = ['.section .wave46_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w46_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv_mod):
    if callback == "phy_printf":
        machine.band_calls.append(("phy_printf",))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    n = ARITY.get(callback, 2)
    regs = [a0, a1, a2, a3][:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs))
    if callback == "phyfun_slot_40":
        # ROM rom_get_data_sat clamp (v, hi, lo), as in wave43/wave44 (phy-clamp family audit):
        # bt_bb_get_tx_pwr_table stores clamp(v, 20, -24) per entry, which a RET_MAP constant
        # cannot stand for
        v, hi, lo = (x - (1 << 32) if x & 0x80000000 else x for x in (a0, a1, a2))
        cpu.reg_write(rv.UC_RISCV_REG_A0, (hi if v > hi else (lo if v < lo else v)) & 0xFFFFFFFF)
    elif callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
