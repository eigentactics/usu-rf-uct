# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 44 callback stubs and soft-float/math handlers for remaining 7 libphy.a members (149 fns)."""
import math
import struct
from unicorn import riscv_const as rv

import phy_hooks

from wave43_callbacks import PAYLOAD_ARITY, fill_pointer_args, pointed_bytes, record_print_call, slot40_clamp, iq_value_model, slot_result_model

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['RFChannelSel', '__adddf3', '__addsf3', '__divdf3', '__divdi3', '__divsf3', '__extendsfdf2', '__fixdfsi', '__fixsfsi', '__floatsidf', '__floatsisf', '__ltsf2', '__mulsf3', '__nedf2', '__subdf3', '__subsf3', '__truncdfsf2', 'ant_btrx_cfg', 'ant_bttx_cfg', 'ant_dft_cfg', 'ant_rx_cfg', 'ant_tx_cfg', 'ant_wifirx_cfg', 'ant_wifitx_cfg', 'atan', 'bb_init', 'bias_dreg_i2c_set', 'bias_dreg_i2c_set.part.0', 'bias_reg_set', 'bt_chan_pwr_interp', 'bt_track_pll_cap', 'bt_tx_gain_init', 'bt_tx_pwctrl_init', 'bt_txdc_cal', 'bt_txiq_cal', 'bt_txpwr_freq', 'btbb_wifi_bb_cfg2', 'chan14_mic_cfg', 'chan14_mic_enable', 'chip726_phyrom_version_num', 'chip_v7_set_chan', 'chip_v7_set_chan_ana', 'chip_v7_set_chan_misc', 'chip_v7_set_chan_offset', 'correct_rfpll_offset', 'esp_tx_state_out', 'ets_delay_us', 'force_txrx_off', 'freq_get_i2c_data', 'freq_i2c_data_write', 'freq_i2c_write_set', 'gen_rx_gain_table', 'get_bias_ref_code', 'get_chip_version', 'get_dc_value', 'get_fm_sar_dout', 'get_iq_value', 'get_max_power', 'get_phy_version_str', 'get_pll_ref_code', 'get_power_atten', 'get_power_db', 'get_rc_dout', 'get_rf_freq_cap', 'get_rf_freq_init', 'get_rfcal_rxiq_data', 'get_rfrx_sat', 'get_sar_sig_ref', 'get_temp_init', 'get_tone_sar_dout', 'get_txcap_data', 'i2c_bbpll_set', 'mac_debug', 'meas_tone_pwr_db', 'noise_check_loop', 'pa_i2c_track', 'pbus_print', 'pbus_rx_dco_cal', 'pbus_rx_dco_cal_1step_new', 'phy_11p_set', 'phy_bbpll_en_usb', 'phy_bt_power_track', 'phy_cal_print', 'phy_chan_dump_cfg', 'phy_chan_filt_set', 'phy_chan_pwr_backoff', 'phy_change_channel', 'phy_check_rx_sat', 'phy_close_pa', 'phy_close_rf', 'phy_current_level_set', 'phy_delay_cal_phase', 'phy_dig_ldo_cal', 'phy_dig_reg_backup', 'phy_disable_low_rate', 'phy_eco_version_sel', 'phy_enable_low_rate', 'phy_fft_scale_force', 'phy_force_rx_gain', 'phy_force_rx_gain_trig', 'phy_freq_correct', 'phy_freq_mem_backup', 'phy_freq_module_resetn', 'phy_ftm_delay_cal', 'phy_get_adc_rand', 'phy_get_cca', 'phy_get_cca_cnt', 'phy_get_fetx_delay', 'phy_get_i2c_data', 'phy_get_mac_addr', 'phy_get_most_tpw', 'phy_get_noise_floor', 'phy_get_rf_cal_version', 'phy_get_rfdata_num', 'phy_get_romfunc_addr', 'phy_get_romfuncs', 'phy_get_rssi', 'phy_get_rx_gain', 'phy_get_sig_phase', 'phy_get_tsens_value', 'phy_get_tx_rate', 'phy_get_txpwr_param', 'phy_get_vdd33', 'phy_i2c_bbtop_wakeup', 'phy_i2c_check', 'phy_i2c_enter_critical', 'phy_i2c_exit_critical', 'phy_i2c_init2', 'phy_init_flag', 'phy_init_param_set', 'phy_param_set', 'phy_param_track', 'phy_param_track_tot', 'phy_printf', 'phy_reg_check', 'phy_rfcal_data_check', 'phy_rfcal_data_check_value', 'phy_rfcal_data_sub', 'phy_rx11blr_cfg', 'phy_rx_band_set', 'phy_rx_gain_check', 'phy_rx_rifs_en', 'phy_rx_sense_set', 'phy_rx_table_init', 'phy_set_11b_param', 'phy_set_cca_cnt', 'phy_set_freq', 'phy_set_mac_data', 'phy_set_most_tpw', 'phy_set_pwdet_power', 'phy_set_rate', 'phy_set_rate_xiaomi', 'phy_set_tsens_power', 'phy_set_wifi_mode_only', 'phy_track_temp_debug', 'phy_tx_gain_print', 'phy_txpwr_backoff', 'phy_txtone_start', 'phy_txtone_stop', 'phy_version_print', 'phy_wait_freq_hw_hop_done', 'phy_wakeup_init', 'phy_wifi_enable_set', 'phy_xpd_tsens', 'pll_cap_print', 'pocket_sar_power', 'pwdet_code_cal', 'pwdet_ref_code', 'pwdet_tone_start', 'ram1_bt_track_pll_cap', 'ram1_fe_i2c_reg_renew', 'ram1_phy_close_rf', 'ram1_phy_dis_hw_set_freq', 'ram1_phy_wakeup_init', 'ram1_set_pbus_reg', 'ram1_wifi_set_tx_gain', 'ram2_rfpll_cap_correct', 'ram2_rfpll_cap_track', 'ram_check_noise_floor', 'ram_iq_est_enable', 'ram_pbus_force_mode', 'ram_pkdet_vol_start', 'ram_pll_vol_cal', 'ram_tx_pwctrl_background', 'rc_cal', 'read_hw_noisefloor', 'register_chipv7_phy', 'register_chipv7_phy_init_param', 'restart_cal', 'rf_cal_data_backup', 'rf_cal_data_recovery', 'rf_cal_level_check', 'rf_init', 'rfcal_pwrctrl', 'rfcal_rxiq', 'rfcal_track', 'rfcal_txcap', 'rfcal_txiq', 'rfpll_cap_init_cal', 'rfpll_set_freq', 'rfrx_sat_cal_init', 'rfrx_sat_check', 'rfrx_sat_rst', 'rfrx_sat_rst.part.1', 'rom1_bt_get_tx_gain_new', 'rom1_bt_set_tx_gain', 'rom1_chip_i2c_readReg', 'rom1_chip_i2c_writeReg', 'rom1_disable_wifi_agc', 'rom1_enable_wifi_agc', 'rom1_get_chan_target_power', 'rom1_get_i2c_hostid', 'rom1_get_rate_fcc_index', 'rom1_i2c_master_reset', 'rom1_phy_en_hw_set_freq', 'rom1_phy_i2c_init1', 'rom1_read_sar2_code', 'rom1_set_noise_floor', 'rom1_tsens_temp_read', 'rom1_tx_paon_set', 'rom1_txpwr_cal_track', 'rom1_wifi_get_tx_gain', 'rom1_wifi_tx_dig_gain', 'rom2_get_tx_gain_value1', 'rom2_pll_cap_mem_update', 'rom2_read_pll_cap', 'rom2_temp_to_power1', 'rom2_tsens_read_init1', 'rom2_ulp_code_track', 'rom2_ulp_ext_code_set', 'rom2_wait_hw_freq_busy_new', 'rom2_write_pll_cap', 'rom_agc_reg_init', 'rom_bb_reg_init', 'rom_bt_filter_reg', 'rom_bt_track_tx_power', 'rom_bt_tx_dig_gain', 'rom_i2c_sar2_init_code', 'rom_index_to_txbbgain', 'rom_noise_check_loop', 'rom_open_i2c_xpd', 'rom_pbus_xpd_tx_on', 'rom_phy_ant_init', 'rom_phy_bbpll_cal', 'rom_phy_dig_reg_backup', 'rom_phy_freq_mem_backup', 'rom_phy_param_addr', 'rom_phy_reg_init', 'rom_phy_xpd_rf', 'rom_phy_xpd_tsens', 'rom_set_chan_reg', 'rom_set_tx_dig_gain', 'rom_set_tx_gain_mem', 'rom_set_txcap_reg', 'rom_tsens_code_read', 'rom_txbbgain_to_index', 'rom_wifi_agc_sat_gain', 'rom_wifi_track_tx_power', 'rom_write_txrate_power_offset', 'rx_11b_opt', 'rx_agc_reg_opt', 'rx_blocking_set', 'rx_chan_dc_sort', 'rx_table_track', 'rxdc_est_min_new', 'rxiq_cover_mg_mp', 'rxiq_get_mis', 'rxiq_set_reg', 'save_pbus_reg', 'set_adc_rand', 'set_chan_freq_hw_init', 'set_chan_freq_sw_start', 'set_chanfreq', 'set_channel_rfpll_freq', 'set_pbus_mem', 'set_rf_freq_offset', 'set_rfpll_freq', 'set_rx_gain_cal_dc', 'set_rx_gain_cal_iq', 'set_rx_gain_param', 'set_rx_gain_table', 'set_rx_sense', 'sprintf', 'start_tx_tone', 'start_tx_tone_step', 'stop_tx_tone', 'target_power_backoff', 'tsens_dac_cal1', 'tsens_dac_to_index', 'tsens_temp_read1', 'tx_cap_init', 'tx_ict_stg0_cal', 'tx_pwctrl_background', 'tx_pwctrl_init', 'tx_pwctrl_init_cal', 'tx_state_set', 'txcal_debuge_mode', 'txcal_gain_check', 'txcal_work_mode', 'txdc_cal_init', 'txdc_cal_v70', 'txiq_cal_init', 'txiq_cover', 'txiq_get_mis_pwr', 'txiq_set_reg', 'txpwr_offset', 'txtone_linear_pwr', 'wait_freq_set_busy', 'wait_rfpll_cal_end', 'wifi_rifs_mode_en', 'wr_rf_freq_mem', 'wr_rx_gain_mem', 'write_freq_mem_all', 'write_rfpll_sdm', 'phyfun_slot_0', 'phyfun_slot_4', 'phyfun_slot_8', 'phyfun_slot_12', 'phyfun_slot_16', 'phyfun_slot_20', 'phyfun_slot_24', 'phyfun_slot_28', 'phyfun_slot_32', 'phyfun_slot_36', 'phyfun_slot_40', 'phyfun_slot_44', 'phyfun_slot_48', 'phyfun_slot_52', 'phyfun_slot_56', 'phyfun_slot_60', 'phyfun_slot_64', 'phyfun_slot_68', 'phyfun_slot_72', 'phyfun_slot_76', 'phyfun_slot_80', 'phyfun_slot_84', 'phyfun_slot_88', 'phyfun_slot_92', 'phyfun_slot_96', 'phyfun_slot_100', 'phyfun_slot_104', 'phyfun_slot_108', 'phyfun_slot_112', 'phyfun_slot_116', 'phyfun_slot_120', 'phyfun_slot_124', 'phyfun_slot_128', 'phyfun_slot_132', 'phyfun_slot_136', 'phyfun_slot_140', 'phyfun_slot_144', 'phyfun_slot_148', 'phyfun_slot_152', 'phyfun_slot_156', 'phyfun_slot_160', 'phyfun_slot_164', 'phyfun_slot_168', 'phyfun_slot_172', 'phyfun_slot_176', 'phyfun_slot_180', 'phyfun_slot_184', 'phyfun_slot_188', 'phyfun_slot_192', 'phyfun_slot_196', 'phyfun_slot_200', 'phyfun_slot_204', 'phyfun_slot_208', 'phyfun_slot_212', 'phyfun_slot_216', 'phyfun_slot_220', 'phyfun_slot_224', 'phyfun_slot_228', 'phyfun_slot_232', 'phyfun_slot_236', 'phyfun_slot_240', 'phyfun_slot_244', 'phyfun_slot_248', 'phyfun_slot_252', 'phyfun_slot_256', 'phyfun_slot_260', 'phyfun_slot_264', 'phyfun_slot_268', 'phyfun_slot_272', 'phyfun_slot_276', 'phyfun_slot_280', 'phyfun_slot_284', 'phyfun_slot_288', 'phyfun_slot_292', 'phyfun_slot_296', 'phyfun_slot_300', 'phyfun_slot_304', 'phyfun_slot_308', 'phyfun_slot_312', 'phyfun_slot_316', 'phyfun_slot_320', 'phyfun_slot_324', 'phyfun_slot_328', 'phyfun_slot_332', 'phyfun_slot_336', 'phyfun_slot_340', 'phyfun_slot_344', 'phyfun_slot_348', 'phyfun_slot_352', 'phyfun_slot_356', 'phyfun_slot_360', 'phyfun_slot_364', 'phyfun_slot_368', 'phyfun_slot_372', 'phyfun_slot_376', 'phyfun_slot_380', 'phyfun_slot_384', 'phyfun_slot_388', 'phyfun_slot_392', 'phyfun_slot_396', 'phyfun_slot_400', 'phyfun_slot_404', 'phyfun_slot_408', 'phyfun_slot_412', 'phyfun_slot_416', 'phyfun_slot_420', 'phyfun_slot_424', 'phyfun_slot_428', 'phyfun_slot_432', 'phyfun_slot_436', 'phyfun_slot_440', 'phyfun_slot_444', 'phyfun_slot_448', 'phyfun_slot_452', 'phyfun_slot_456', 'phyfun_slot_460', 'phyfun_slot_464', 'phyfun_slot_468', 'phyfun_slot_472', 'phyfun_slot_476', 'phyfun_slot_480', 'phyfun_slot_484', 'phyfun_slot_488', 'phyfun_slot_492', 'phyfun_slot_496', 'phyfun_slot_500', 'phyfun_slot_504', 'phyfun_slot_508', 'phyfun_slot_512', 'phyfun_slot_516', 'phyfun_slot_520', 'phyfun_slot_524', 'phyfun_slot_528', 'phyfun_slot_532', 'phyfun_slot_536', 'phyfun_slot_540', 'phyfun_slot_544', 'phyfun_slot_548', 'phyfun_slot_552', 'phyfun_slot_556']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    'phy_enter_critical': 0,
    'phy_exit_critical': 0,
    'phy_i2c_enter_critical': 0,
    'phy_i2c_exit_critical': 0,
    'phy_get_romfuncs': 0,
    'ets_delay_us': 1,
    'rom_phy_reg_init': 0,
    'rom_phy_bbpll_cal': 0,
    'phy_freq_module_resetn': 0,
    'phyfun_slot_8': 0,
    'phyfun_slot_472': 1,
    'phyfun_slot_552': 1,
    'phy_version_print': 0,
    'save_pbus_reg': 0,
    'rom1_tsens_temp_read': 0,
    'txtone_linear_pwr': 1,
    'rom2_wait_hw_freq_busy_new': 1,
    'bias_reg_set': 0,
    'get_rf_freq_init': 0,
    'phyfun_slot_84': 1,
    'phyfun_slot_80': 1,
    'btbb_wifi_bb_cfg2': 1,
    'phyfun_slot_468': 1,
    'rx_agc_reg_opt': 1,
    'phyfun_slot_380': 1,
    'phyfun_slot_496': 1,
    'phyfun_slot_484': 1,
}
def stub_asm(selected):
    lines = ['.section .wave44_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w44_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")

def _s32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x

def _s64(lo, hi):
    v = ((hi & 0xFFFFFFFF) << 32) | (lo & 0xFFFFFFFF)
    return v - 0x10000000000000000 if v >= 0x8000000000000000 else v

def _f32(bits):
    return struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]

def _f32_bits(val):
    try:
        return struct.unpack("<I", struct.pack("<f", float(val)))[0]
    except OverflowError:
        return 0x7F800000 if val >= 0 else 0xFF800000

def _f64(lo, hi):
    return struct.unpack("<d", struct.pack("<II", lo & 0xFFFFFFFF, hi & 0xFFFFFFFF))[0]

def _f64_bits(val):
    try:
        b = struct.pack("<d", float(val))
    except OverflowError:
        b = struct.pack("<d", float("inf") if val >= 0 else float("-inf"))
    return struct.unpack("<II", b)


# PAYLOAD_ARITY (shared with wave 43, see wave43_callbacks) gives the
# argument count of callees that take more than two registers.
# Per-target overrides of the above, used only by the named target.
TARGET_ARITY = {}


def handle(machine, callback, cpu, arena):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    if callback == "__addsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) + _f32(a1))); return
    if callback == "__subsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) - _f32(a1))); return
    if callback == "__mulsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) * _f32(a1))); return
    if callback == "__divsf3":
        d = _f32(a1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) / d if d != 0.0 else float("inf"))); return
    if callback == "__ltsf2":
        f0, f1 = _f32(a0), _f32(a1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, (-1 & 0xFFFFFFFF) if f0 < f1 else (0 if f0 == f1 else 1)); return
    if callback == "__nedf2":
        d0, d1 = _f64(a0, a1), _f64(a2, a3)
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0 if d0 == d1 else 1); return
    if callback == "__floatsisf":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_s32(a0))); return
    if callback == "__fixsfsi":
        f = _f32(a0)
        v = 0 if math.isnan(f) else (0x7FFFFFFF if f >= 2147483647.0 else (-0x80000000 if f <= -2147483648.0 else int(math.trunc(f))))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xFFFFFFFF); return
    if callback == "__extendsfdf2":
        lo, hi = _f64_bits(_f32(a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback == "__truncdfsf2":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f64(a0, a1))); return
    if callback == "__adddf3":
        lo, hi = _f64_bits(_f64(a0, a1) + _f64(a2, a3))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback == "__subdf3":
        lo, hi = _f64_bits(_f64(a0, a1) - _f64(a2, a3))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback == "__divdf3":
        d = _f64(a2, a3)
        lo, hi = _f64_bits(_f64(a0, a1) / d if d != 0.0 else float("inf"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback == "__floatsidf":
        lo, hi = _f64_bits(_s32(a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback == "__fixdfsi":
        f = _f64(a0, a1)
        v = 0 if math.isnan(f) else (0x7FFFFFFF if f >= 2147483647.0 else (-0x80000000 if f <= -2147483648.0 else int(math.trunc(f))))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xFFFFFFFF); return
    if callback == "__divdi3":
        num, den = _s64(a0, a1), _s64(a2, a3)
        q = int(num / den) if den != 0 else 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, q & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (q >> 32) & 0xFFFFFFFF); return
    if callback == "atan":
        lo, hi = _f64_bits(math.atan(_f64(a0, a1)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo); cpu.reg_write(rv.UC_RISCV_REG_A1, hi); return
    if callback in ("phy_printf", "sprintf"):
        record_print_call(machine, callback, cpu)
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0); return

    if callback == "phy_get_romfuncs":
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x2800); return
    if callback == "wr_rf_freq_mem":
        vals = struct.unpack("<III", cpu.mem_read(a1, 12)) if 0x400000 <= a1 <= 0x900000 else ()
        machine.band_calls.append((callback, a0, vals))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback])); return
    if callback == "rfpll_set_freq":
        if 0x400000 <= a3 <= 0x900000:
            cpu.mem_write(a3, bytes([(a0 & 0xff), ((a0 >> 8) ^ 0x5a) & 0xff, (a1 ^ 0x33) & 0xff, 0]))
        machine.band_calls.append((callback, a0, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback])); return
    if callback == "phyfun_slot_268":
        v = _u32(cpu, RET_MAP[callback])
        if 0x400000 <= a2 <= 0x900000:
            cpu.mem_write(a2, struct.pack("<II", v & 0xffffffff, ((v >> 1) ^ 0x15) & 0xffffffff))
        machine.band_calls.append((callback, a0, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v); return
    if callback == "phyfun_slot_256":
        # ROM rom_abs_temp (|a0|), as in wave43
        machine.band_calls.append((callback, a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, abs(_s32(a0)) & 0xFFFFFFFF); return
    if callback == "phyfun_slot_40":
        # ROM rom_get_data_sat clamp, as in wave43 (wave43_callbacks.slot40_clamp)
        machine.band_calls.append((callback, a0, a1, a2))
        cpu.reg_write(rv.UC_RISCV_REG_A0, slot40_clamp(a0, a1, a2)); return

    n = (TARGET_ARITY.get(getattr(machine, "name", None), {}).get(callback)
         or max(ARITY.get(callback, 2), PAYLOAD_ARITY.get(callback, 0)))
    regs = [a0, a1, a2, a3] + [cpu.reg_read(r) for r in (rv.UC_RISCV_REG_A4, rv.UC_RISCV_REG_A5,
                                                         rv.UC_RISCV_REG_A6, rv.UC_RISCV_REG_A7)]
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    regs = (regs + [_u32(cpu, sp + 4 * k) for k in range(max(0, n - 8))])[:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs, *pointed_bytes(callback, cpu)))
    if callback in RET_MAP:
        fill_pointer_args(callback, cpu, _u32(cpu, RET_MAP[callback]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))


def observe(machine, callback, arena, cpu, rv_mod):
    regs = [cpu.reg_read(r) for r in _HOOK_AREGS]
    snaps = phy_hooks.snapshots(cpu, arena, CALLBACKS, callback, regs)
    handle(machine, callback, cpu, arena)
    # Opt-in per-call returns, out-parameter writes and argument snapshots
    # (phy_hooks.py); a no-op unless the case wrote phy_hooks.HOOK_MAGIC.
    machine.band_calls.extend(snaps)
    phy_hooks.after_callback(cpu, arena, CALLBACKS, callback, regs)
    if callback == "phyfun_slot_40":
        # the ROM clamp wins over any hook RET/RUNS entry (wave43_callbacks.slot40_clamp)
        cpu.reg_write(rv.UC_RISCV_REG_A0, slot40_clamp(*regs[:3]))
    elif callback == "get_iq_value":
        # libphy get_iq_value(out, word, mode) stores the two signed fields of `word` through
        # `out`; the stub (and a hook OUT entry) wrote values unrelated to the word (phy-clamp)
        iq_value_model(cpu, *regs[:3])
    elif callback == "phyfun_slot_256":
        cpu.reg_write(rv.UC_RISCV_REG_A0, abs(_s32(regs[0])) & 0xFFFFFFFF)
    else:
        v = slot_result_model(cpu, callback, regs)   # wave43_callbacks: ROM result domains
        if v is not None:
            cpu.reg_write(rv.UC_RISCV_REG_A0, v)


_HOOK_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(8)]
