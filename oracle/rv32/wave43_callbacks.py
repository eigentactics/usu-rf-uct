# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 43 callback stubs and soft-float/math handlers for libphy.a (12 at-zero members)."""
import math
import re
import struct
from unicorn import riscv_const as rv

import phy_hooks

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980
# Per-call return sequence for phyfun_slot_428 (the PLL status read used by
# ram2_rfpll_cap_correct): u32 next index, u32 count, then count u32 values.
# A zero count keeps the RET_MAP value.
STATUS_SEQ = 0x402C00
STATUS_SEQ_MAX = 16
# Fixture models for targets whose oracle needs a callee that reacts to its
# arguments.  They are opt-in by target name so every other wave-43 fixture
# keeps its constant RET_MAP returns.
#
# phyfun_slot_256 is ROM rom_abs_temp: it returns |a0| (a0 as signed 32-bit; word 64 of
# g_phyFuns_instance in the rev0, rev3 and rev101 ROMs, not overridden by phy_get_romfunc_addr).
# Every libphy call site passes one difference in a0 and compares the result with a threshold
# or a running minimum.  The model used to be opt-in (rx_chan_dc_sort, pbus_rx_dco_cal,
# phy_rx_gain_check) and every other target got a constant return the real callee cannot give
# for its argument; since the phy-clamp family audit it applies to every wave43 and wave44
# target, after the phy_hooks entries (observe), like slot 40 below.  Two arms that only a
# constant return had reached got in-domain hook cases (phy_rfcal_data_check_value 0x2be,
# pbus_rx_dco_cal_1step_new 0x164/0x190); evidence/c3-snowball-08/libphy/clamp/README.md.
STATUS_SEQ_TARGETS = {"ram2_rfpll_cap_correct"}
# phyfun_slot_40 is ROM rom_get_data_sat(v, hi, lo) in the default image (rev3 g_phyFuns_instance
# word 10; phy_get_romfunc_addr does not override it): hi when v > hi, else lo when v < lo, else v
# (signed). A constant return gave values the real callee cannot return for its inputs (review 84,
# ram2_rfpll_cap_correct; family audit phy-clamp: every libphy reader of the slot), so the clamp
# model applies to every wave43 and wave44 target, and it is applied after the phy_hooks entries
# (observe), so no RET_MAP value or hook RET entry can stand in for it.
# evidence/c3-snowball-08/libphy/clamp/README.md.


def iq_value_model(cpu, out, word, mode):
    """libphy.a phy_debug.o get_iq_value(out, word, mode): out[0] = I, the signed field at bit 6 of
    the halfword (6 bits when mode != 0, 5 bits when mode == 0), out[1] = Q, the signed 6-bit field
    at bit 0.  Applied after the stub and any phy_hooks entry (observe), when out is fixture RAM."""
    if not 0x400000 <= out <= 0x900000 - 2:
        return
    word &= 0xffff
    f = (word >> 6) & 0xff
    i = (f & 63) - (64 if f & 32 else 0) if mode else (f & 31) - (32 if f & 16 else 0)
    q = (word & 63) - (64 if word & 32 else 0)
    cpu.mem_write(out, bytes([i & 0xff, q & 0xff]))


def chan_cal_interp(cpu, table, chan):
    """ROM rom_set_chan_cal_interp(table, chan) (g_phyFuns slot 272): with c = (chan - 1) & 0xff
    and t0..t2 the signed bytes at table, t0 + (t1 - t0) * c / 5 for c <= 5, t1 + (t2 - t1) *
    (c - 5) / 5 for c <= 10, else t2 (C division), as a sign-extended byte."""
    if not 0x400000 <= table <= 0x900000 - 3:
        return None
    t0, t1, t2 = (b - 256 if b > 127 else b for b in bytes(cpu.mem_read(table, 3)))
    c = (chan - 1) & 0xff
    div = lambda n: int(n / 5)
    v = t2 if c > 10 else (t0 + div((t1 - t0) * c) if c <= 5 else t1 + div((t2 - t1) * (c - 5)))
    v &= 0xff
    return (v - 256 if v & 0x80 else v) & 0xFFFFFFFF


def slot_result_model(cpu, callback, regs):
    """ROM result domains of the g_phyFuns slots whose results drive libphy branches in the
    fixture cases (phy-clamp per-slot perturbation scan): the stub's value (RET_MAP or a hook
    entry) is mapped into what the ROM routine can return, leaving in-range values unchanged.
      428 i2c_read (rom_i2c_readReg, via rom1_chip_i2c_readReg to rom_chip_i2c_readReg_org):
          a register byte, 0..255;
      440 i2c_read_mask (rom_i2c_readReg_Mask): (byte >> lsb) & ((1 << (msb - lsb + 1)) - 1),
          zero-extended to 8 bits (a3 = msb, a4 = lsb);
      464 pbus_rd (rom_pbus_rd): a 9-bit field, 0..511;
      336 get_sar2_vol (rom_get_sar2_vol): the slot-332 result, rom1_read_sar2_code's halfword;
      272 set_chan_cal_interp: computed exactly (chan_cal_interp).
    Returns the new a0, or None to leave it."""
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    if callback == "phyfun_slot_428":
        return a0 & 0xff
    if callback == "phyfun_slot_440":
        msb, lsb = regs[3], regs[4]
        mask = ((1 << ((msb - lsb + 1) & 31)) - 1) & 0xFFFFFFFF
        return a0 & mask & (0xff >> (lsb & 31) if (lsb & 31) < 8 else 0)
    if callback == "phyfun_slot_464":
        return a0 & 0x1ff
    if callback == "phyfun_slot_336":
        return a0 & 0xffff
    if callback == "phyfun_slot_272":
        return chan_cal_interp(cpu, regs[0], regs[1])
    return None


def slot40_clamp(a0, a1, a2):
    """rom_get_data_sat(v, hi, lo) on the call's a0..a2, as an unsigned 32-bit a0."""
    v, hi, lo = _s32(a0), _s32(a1), _s32(a2)
    return (hi if v > hi else (lo if v < lo else v)) & 0xFFFFFFFF
# phy_ftm_delay_cal: per-call sequences at FTM_SEQ.  u32 power index, u32
# power count, then up to FTM_SEQ_MAX u32 values that phyfun_slot_268 (the
# tone measurement) stores as the third output word (the power retail
# compares with 48 and 41); at FTM_SEQ + 0x40, u32 phase index, u32 phase
# count, then up to FTM_SEQ_MAX binary32 returns of phy_delay_cal_phase.
# A zero count keeps the default behaviour.  The records are unchanged.
FTM_SEQ = 0x402D00
FTM_SEQ_MAX = 8
FTM_SEQ_TARGETS = {"phy_ftm_delay_cal"}
# Per-call return sequences (same STATUS_SEQ layout, up to the given count)
# for one named callee of one target.  rfcal_pwrctrl averages two
# get_power_db reads per attempt, up to ten attempts per target entry, so a
# constant return can never move its error through the convergence checks
# (error 0 after the first attempt, -1 after +1, the +/-2 and +/-24 limits).
# A zero count keeps the RET_MAP value, so the target's other cases and every
# other target are unchanged.
SEQ_CALLEE_TARGETS = {"rfcal_pwrctrl": ("get_power_db", 64)}
# phy_printf and sprintf calls record the format text and every argument it
# consumes (record_print_call below), for every wave-43 and wave-44 target.
# Retail libphy.a calls phy_printf from 32 bodies (and sprintf from
# get_phy_version_str), with up to 9 integer or %s conversions, so the
# variadic arguments run past a7 onto the stack.

CALLBACKS = ['__adddf3', '__addsf3', '__divdf3', '__divdi3', '__divsf3', '__extendsfdf2', '__fixdfsi', '__fixsfsi', '__floatsidf', '__floatsisf', '__ltsf2', '__mulsf3', '__nedf2', '__subdf3', '__subsf3', '__truncdfsf2', 'atan', 'bt_chan_pwr_interp', 'bt_track_pll_cap', 'bt_tx_gain_init', 'bt_tx_pwctrl_init', 'bt_txdc_cal', 'bt_txiq_cal', 'bt_txpwr_freq', 'chan14_mic_cfg', 'chip726_phyrom_version_num', 'chip7_phy_init_ctrl', 'chip_v7_set_chan', 'chip_v7_set_chan_ana', 'chip_v7_set_chan_misc', 'chip_v7_set_chan_offset', 'coex_pti_print', 'correct_rfpll_offset', 'ets_delay_us', 'force_txrx_off', 'gen_rx_gain_table', 'get_bias_ref_code', 'get_dc_value', 'get_fm_sar_dout', 'get_iq_value', 'get_phy_version_str', 'get_pll_ref_code', 'get_power_atten', 'get_power_db', 'get_rc_dout', 'get_rfcal_rxiq_data', 'get_rfrx_sat', 'get_sar_sig_ref', 'get_temp_init', 'get_tone_sar_dout', 'get_txcap_data', 'mac_debug', 'meas_tone_pwr_db', 'pa_i2c_track', 'pbus_print', 'pbus_rx_dco_cal', 'pbus_rx_dco_cal_1step_new', 'phy_11p_set', 'phy_cal_print', 'phy_check_rx_sat', 'phy_delay_cal_phase', 'phy_enter_critical', 'phy_exit_critical', 'phy_force_rx_gain_trig', 'phy_freq_correct', 'phy_ftm_delay_cal', 'phy_get_rf_cal_version', 'phy_get_sig_phase', 'phy_get_tsens_value', 'phy_get_txpwr_param', 'phy_get_vdd33', 'phy_i2c_check', 'phy_param_track', 'phy_param_track_tot', 'phy_printf', 'phy_reg_check', 'phy_rx_gain_check', 'phy_rx_table_init', 'phy_set_freq', 'phy_set_pwdet_power', 'phy_set_tsens_power', 'phy_tx_gain_print', 'phy_version_print', 'pll_cap_print', 'pocket_sar_power', 'pwdet_code_cal', 'pwdet_ref_code', 'pwdet_tone_start', 'ram1_bt_track_pll_cap', 'ram1_wifi_set_tx_gain', 'ram2_rfpll_cap_correct', 'ram2_rfpll_cap_track', 'ram_iq_est_enable', 'ram_pbus_force_mode', 'ram_pkdet_vol_start', 'ram_pll_vol_cal', 'ram_tx_pwctrl_background', 'rc_cal', 'read_hw_noisefloor', 'restart_cal', 'rfcal_pwrctrl', 'rfcal_rxiq', 'rfcal_track', 'rfcal_txcap', 'rfcal_txiq', 'rfpll_cap_init_cal', 'rfpll_set_freq', 'rfrx_sat_cal_init', 'rfrx_sat_check', 'rfrx_sat_rst', 'rfrx_sat_rst.part.1', 'rom1_bt_get_tx_gain_new', 'rom1_bt_set_tx_gain', 'rom1_get_chan_target_power', 'rom1_get_rate_fcc_index', 'rom1_read_sar2_code', 'rom1_tsens_temp_read', 'rom1_txpwr_cal_track', 'rom1_wifi_get_tx_gain', 'rom1_wifi_tx_dig_gain', 'rom2_get_tx_gain_value1', 'rom2_pll_cap_mem_update', 'rom2_read_pll_cap', 'rom2_temp_to_power1', 'rom2_tsens_read_init1', 'rom2_ulp_code_track', 'rom2_ulp_ext_code_set', 'rom2_wait_hw_freq_busy_new', 'rom2_write_pll_cap', 'rom_bt_track_tx_power', 'rom_bt_tx_dig_gain', 'rom_index_to_txbbgain', 'rom_noise_check_loop', 'rom_pbus_xpd_tx_on', 'rom_phy_bbpll_cal', 'rom_phy_param_addr', 'rom_phy_reg_init', 'rom_set_chan_reg', 'rom_set_tx_gain_mem', 'rom_tsens_code_read', 'rom_txbbgain_to_index', 'rom_wifi_track_tx_power', 'rx_blocking_set', 'rx_chan_dc_sort', 'rx_table_track', 'rxdc_est_min_new', 'rxiq_cover_mg_mp', 'rxiq_get_mis', 'rxiq_set_reg', 'save_pbus_reg', 'set_chan_freq_sw_start', 'set_chanfreq', 'set_channel_rfpll_freq', 'set_pbus_mem', 'set_rf_freq_offset', 'set_rfpll_freq', 'set_rx_gain_cal_dc', 'set_rx_gain_cal_iq', 'set_rx_gain_param', 'set_rx_gain_table', 'sprintf', 'start_tx_tone_step', 'stop_tx_tone', 'target_power_backoff', 'tsens_dac_cal1', 'tsens_dac_to_index', 'tsens_temp_read1', 'tx_cap_init', 'tx_ict_stg0_cal', 'tx_pwctrl_init', 'tx_pwctrl_init_cal', 'txcal_debuge_mode', 'txcal_gain_check', 'txcal_work_mode', 'txdc_cal_init', 'txdc_cal_v70', 'txiq_cal_init', 'txiq_cover', 'txiq_get_mis_pwr', 'txiq_set_reg', 'txpwr_offset', 'txtone_linear_pwr', 'wait_freq_set_busy', 'wait_rfpll_cal_end', 'wr_rx_gain_mem', 'write_rfpll_sdm', 'phyfun_slot_0', 'phyfun_slot_4', 'phyfun_slot_8', 'phyfun_slot_12', 'phyfun_slot_16', 'phyfun_slot_20', 'phyfun_slot_24', 'phyfun_slot_28', 'phyfun_slot_32', 'phyfun_slot_36', 'phyfun_slot_40', 'phyfun_slot_44', 'phyfun_slot_48', 'phyfun_slot_52', 'phyfun_slot_56', 'phyfun_slot_60', 'phyfun_slot_64', 'phyfun_slot_68', 'phyfun_slot_72', 'phyfun_slot_76', 'phyfun_slot_80', 'phyfun_slot_84', 'phyfun_slot_88', 'phyfun_slot_92', 'phyfun_slot_96', 'phyfun_slot_100', 'phyfun_slot_104', 'phyfun_slot_108', 'phyfun_slot_112', 'phyfun_slot_116', 'phyfun_slot_120', 'phyfun_slot_124', 'phyfun_slot_128', 'phyfun_slot_132', 'phyfun_slot_136', 'phyfun_slot_140', 'phyfun_slot_144', 'phyfun_slot_148', 'phyfun_slot_152', 'phyfun_slot_156', 'phyfun_slot_160', 'phyfun_slot_164', 'phyfun_slot_168', 'phyfun_slot_172', 'phyfun_slot_176', 'phyfun_slot_180', 'phyfun_slot_184', 'phyfun_slot_188', 'phyfun_slot_192', 'phyfun_slot_196', 'phyfun_slot_200', 'phyfun_slot_204', 'phyfun_slot_208', 'phyfun_slot_212', 'phyfun_slot_216', 'phyfun_slot_220', 'phyfun_slot_224', 'phyfun_slot_228', 'phyfun_slot_232', 'phyfun_slot_236', 'phyfun_slot_240', 'phyfun_slot_244', 'phyfun_slot_248', 'phyfun_slot_252', 'phyfun_slot_256', 'phyfun_slot_260', 'phyfun_slot_264', 'phyfun_slot_268', 'phyfun_slot_272', 'phyfun_slot_276', 'phyfun_slot_280', 'phyfun_slot_284', 'phyfun_slot_288', 'phyfun_slot_292', 'phyfun_slot_296', 'phyfun_slot_300', 'phyfun_slot_304', 'phyfun_slot_308', 'phyfun_slot_312', 'phyfun_slot_316', 'phyfun_slot_320', 'phyfun_slot_324', 'phyfun_slot_328', 'phyfun_slot_332', 'phyfun_slot_336', 'phyfun_slot_340', 'phyfun_slot_344', 'phyfun_slot_348', 'phyfun_slot_352', 'phyfun_slot_356', 'phyfun_slot_360', 'phyfun_slot_364', 'phyfun_slot_368', 'phyfun_slot_372', 'phyfun_slot_376', 'phyfun_slot_380', 'phyfun_slot_384', 'phyfun_slot_388', 'phyfun_slot_392', 'phyfun_slot_396', 'phyfun_slot_400', 'phyfun_slot_404', 'phyfun_slot_408', 'phyfun_slot_412', 'phyfun_slot_416', 'phyfun_slot_420', 'phyfun_slot_424', 'phyfun_slot_428', 'phyfun_slot_432', 'phyfun_slot_436', 'phyfun_slot_440', 'phyfun_slot_444', 'phyfun_slot_448', 'phyfun_slot_452', 'phyfun_slot_456', 'phyfun_slot_460', 'phyfun_slot_464', 'phyfun_slot_468', 'phyfun_slot_472', 'phyfun_slot_476', 'phyfun_slot_480', 'phyfun_slot_484', 'phyfun_slot_488', 'phyfun_slot_492', 'phyfun_slot_496', 'phyfun_slot_500', 'phyfun_slot_504', 'phyfun_slot_508', 'phyfun_slot_512', 'phyfun_slot_516', 'phyfun_slot_520', 'phyfun_slot_524', 'phyfun_slot_528', 'phyfun_slot_532', 'phyfun_slot_536', 'phyfun_slot_540', 'phyfun_slot_544', 'phyfun_slot_548', 'phyfun_slot_552', 'phyfun_slot_556']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    'phyfun_slot_8': 0,
    'phyfun_slot_256': 1,
    'phyfun_slot_472': 1,
    'phyfun_slot_552': 1,
    'rom2_wait_hw_freq_busy_new': 1,
    'phy_version_print': 0,
    'save_pbus_reg': 0,
    'txtone_linear_pwr': 1,
    'rom1_tsens_temp_read': 0,
    'phy_enter_critical': 0,
    'phy_exit_critical': 0,
    'phy_get_rf_cal_version': 0,
    'read_hw_noisefloor': 0,
    'rom_phy_bbpll_cal': 0,
    'rom_phy_reg_init': 0,
    'wait_freq_set_busy': 0,
    'stop_tx_tone': 0,
    'coex_pti_print': 0,
    'ets_delay_us': 1,
    'force_txrx_off': 1,
    'phy_11p_set': 1,
    'phy_freq_correct': 1,
    'rom_set_chan_reg': 2,
    'set_chan_freq_sw_start': 2,
    'rom2_pll_cap_mem_update': 1,
    'chan14_mic_cfg': 1,
    'chip7_phy_init_ctrl': 1,
    'get_txcap_data': 2,
    'rom_bt_tx_dig_gain': 2,
    'rxiq_set_reg': 2,
    'txiq_set_reg': 2,
    'start_tx_tone_step': 3,
}


# Argument counts of callees that take more than the default two registers,
# so default-path records carry the payload passed in a2..a7 (and, past
# eight, on the stack).  Derived from retail libphy.a by
# oracle/rv32/phy_call_arity.py: g_phyFuns slots from the
# registers live at every call site in the archive (a consistent count over
# all sites; 436/440/444/428 match esp_rom_regi2c.h i2c_write, i2c_read_mask,
# i2c_write_mask and i2c_read), named callees from their recovered
# prototype where a call site sets every parameter.  A record takes
# the larger of this and ARITY.  One table serves both families: a count is a
# property of the callee.  rom1_wifi_get_tx_gain takes 13 (five on the stack).
PAYLOAD_ARITY = {
    'phyfun_slot_28': 3, 'phyfun_slot_40': 3, 'phyfun_slot_44': 3,
    'phyfun_slot_96': 7, 'phyfun_slot_208': 4, 'phyfun_slot_296': 4,
    'phyfun_slot_396': 4, 'phyfun_slot_420': 8, 'phyfun_slot_428': 3,
    'phyfun_slot_436': 4, 'phyfun_slot_440': 5, 'phyfun_slot_444': 6,
    'phyfun_slot_460': 3,
    'ant_btrx_cfg': 3, 'ant_wifirx_cfg': 3, 'bias_reg_set': 1,
    'correct_rfpll_offset': 3, 'freq_get_i2c_data': 9, 'freq_i2c_write_set': 9,
    'get_iq_value': 3, 'pbus_rx_dco_cal': 5, 'phy_rfcal_data_check': 4,
    'phy_rfcal_data_check_value': 3, 'rom1_get_chan_target_power': 7,
    'rom_phy_bbpll_cal': 1, 'set_rfpll_freq': 4, 'start_tx_tone_step': 6,
    'txdc_cal_init': 4,
    'gen_rx_gain_table': 7, 'get_power_atten': 5, 'get_rfcal_rxiq_data': 3,
    'get_sar_sig_ref': 3, 'pbus_rx_dco_cal_1step_new': 6, 'phy_11p_set': 2,
    'phy_delay_cal_phase': 3, 'phy_exit_critical': 1, 'phy_freq_correct': 2,
    'rfcal_pwrctrl': 8, 'rfcal_rxiq': 5, 'rfcal_txcap': 4, 'rfcal_txiq': 6,
    'rom1_bt_get_tx_gain_new': 8, 'rom1_txpwr_cal_track': 3,
    'rom1_wifi_get_tx_gain': 13, 'rom2_get_tx_gain_value1': 8,
    'rom2_temp_to_power1': 3, 'rom_set_tx_gain_mem': 6, 'rxdc_est_min_new': 3,
    'rxiq_cover_mg_mp': 4, 'rxiq_get_mis': 3, 'set_chan_freq_sw_start': 3,
    'set_channel_rfpll_freq': 3, 'set_rx_gain_cal_dc': 8, 'set_rx_gain_cal_iq': 4,
    'set_rf_freq_offset': 3, 'set_rx_gain_param': 6, 'stop_tx_tone': 1, 'tx_pwctrl_init_cal': 4,
    'txiq_cover': 3, 'txiq_get_mis_pwr': 5, 'wr_rx_gain_mem': 8,
}


# Pointer arguments whose pointed-to bytes a default-path call record carries
# (callee -> ((argument index, length), ...)).  A stack pointer is otherwise
# recorded as "SP", so a body that passes the wrong buffer, or fills one
# wrongly, matches retail.  Derived from the retail disassembly
# (phy_call_arity.py gives the live argument registers; each length is the
# element count the call site passes):
#   - phyfun_slot_420 (g_phyFuns[105]): its only caller, rom1_phy_i2c_init1
#     (phy_i2c.o, call @0x188 in the body), passes six 10-byte stack arrays
#     in a0..a5 (sp+8, 20, 32, 44, 56, 68: four constant tables and copies of
#     phy_param bytes 189..198 and 199..208), count 10 in a6 and 0 in a7.
#   - freq_i2c_write_set: its only caller, freq_i2c_data_write (phy_hw_freq.o
#     @0x38), passes eight 10-byte stack arrays in a0..a6 and the first stack
#     word (argument 8), with count 10 in a7; freq_i2c_write_set reads
#     `count` bytes from each.
# Each listed callee has a single caller in libphy.a, so only that caller's
# retail observations change.
POINTER_ARGS = {
    'phyfun_slot_420': tuple((k, 10) for k in range(6)),
    'freq_i2c_write_set': tuple((k, 10) for k in (0, 1, 2, 3, 4, 5, 6, 8)),
}
# Callee stubs that write a deterministic pattern through their output
# pointers (callee -> ((argument index, length), ...)), so that a later
# POINTER_ARGS record shows which buffer reached which argument.
# freq_get_i2c_data's only caller, freq_i2c_data_write (@0x1a), passes the
# same eight 10-byte arrays it then hands to freq_i2c_write_set; retail
# freq_get_i2c_data fills `count` bytes of each.  Without the fill those
# arrays are uninitialised stack.  Byte j of argument k is
# (0x10 * (k + 1) + j) ^ (the low byte of the stub's return word).
POINTER_FILL = {
    'freq_get_i2c_data': tuple((k, 10) for k in (0, 1, 2, 3, 4, 5, 6, 8)),
}


def sar_sig_ref_model(cpu, a0, a1, a2, word):
    """get_sar_sig_ref(code, *ref, *sig) as the retail callee computes it (libphy stub audit,
    evidence/c3-snowball-08/libphy-stubs). It is void and writes both int16 outputs on every path:
    with t = phy_param halfword 218 and u = halfword 220, *ref = (u16)(code + 40) - t, or 0 when
    (u16)(code + 40) < t; *sig = u - t, or 0 when u < t. The case chooses t and u through the
    stub's otherwise unused result word (t = low half, u = high half), so every output pair is one
    the callee produces. Before this model the stub left both outputs as uninitialised stack (the
    harness fills it with the case index), which decided the callers' branch on *sig."""
    t, u = word & 0xFFFF, word >> 16
    r = (a0 + 40) & 0xFFFF
    ref = r - t if r >= t else 0
    sig = u - t if u >= t else 0
    for p, v in ((a1, ref), (a2, sig)):
        if 0x400000 <= p <= 0x900000 - 2:
            cpu.mem_write(p, v.to_bytes(2, "little"))
    cpu.reg_write(rv.UC_RISCV_REG_A0, ref)  # retail leaves a0 = the *ref value (unsigned)


def arg_word(cpu, k):
    """Integer argument k at a call (a0..a7, then the caller's stack words)."""
    if k < 8:
        return cpu.reg_read(_AREGS[k])
    return _u32(cpu, cpu.reg_read(rv.UC_RISCV_REG_SP) + 4 * (k - 8))


def fill_pointer_args(callback, cpu, ret):
    for k, length in POINTER_FILL.get(callback, ()):
        p = arg_word(cpu, k)
        if 0x400000 <= p <= 0x900000 - length:
            cpu.mem_write(p, bytes(((0x10 * (k + 1) + j) ^ ret) & 0xff for j in range(length)))


def pointed_bytes(callback, cpu):
    """The POINTER_ARGS payload of a call: the bytes behind each listed argument."""
    out = []
    for k, length in POINTER_ARGS.get(callback, ()):
        try:
            out.append(bytes(cpu.mem_read(arg_word(cpu, k), length)))
        except Exception:
            out.append("<unmapped>")
    return out


# Peripheral (MMIO) fill for the wave43/wave44 libphy fixtures.
#
# verify.py used to fill the PHY register windows (0x60006000.. for wave43,
# 0x60000000.. for wave44, and 0x600C0000..) with the case's MMIO seed
# (ARENA+0x890) repeated in every word.  Every register then reads the same
# value, so a body that reads a neighbouring register (addr +/- 4), a
# neighbouring byte or a neighbouring field of the same word cannot be told
# from retail.  The fill is now address-dependent: the word at address A
# holds seed ^ mmio_hash(A), so registers, bytes and fields differ from their
# neighbours on every case while the per-case seed still varies the values.
# Retail stays the oracle, so this only adds observations.
#
# A few fixtures choose their seeds so that one register's field lands on a
# value retail compares against (a ready count, a channel readback, a power or
# noise window).  MMIO_SEED_REGS keeps the plain seed in those registers only,
# so those branch outcomes stay reached; every other register is still
# address-dependent.  The first four entries were found by a branch that became one-way under the
# hashed fill (regress "both outcomes of retail branch" failure).
MMIO_SEED_REGS = {
    # ((reg >> 12) & 0x7f) == 49 over 100 samples: seed 0x00031000.
    "get_rfrx_sat": (0x6001c08c,),
    # raw = reg & 1023 inside [621, 683] (seed 0xaaaaaaaa -> 682), branch 0xb0.
    "rom_noise_check_loop": (0x6001c050,),
    # Tone power FE+0x164 >> 7 against 16384 and 131072, branch 0x304.
    "set_rx_gain_cal_iq": (0x60006164,),
    # PLL readback ((reg >> 17) & 0x7f) == channel ends the retry loop, branch 0xaa.
    "set_chan_freq_sw_start": (0x6000e170,),
    # Entries below keep kills that the seeds' values give and the hashed
    # fill lost (strict sweep, base vs hashed):
    # ((reg >> 12) & 0x7f) <= 69 sample count, mutants '<='->'<' and 69->68.
    "phy_check_rx_sat": (0x6001c08c,),
    # Noise reg & 0x3ff - 1024 against the [-392, -352] clamp, 1024->1023.
    "ram_check_noise_floor": (0x6001c050,),
    # PLL cap readback (RTC_I2C+0xc0): bit 15 of cap + adjustment picks the
    # sign extension (0x100 mutants).
    "rom2_pll_cap_mem_update": (0x6000e0c0,),
}
# UNIFORM_MMIO_TARGETS keeps the old repeated-seed fill for a whole target
# whose fixture relies on every register holding the seed; each entry says why.
UNIFORM_MMIO_TARGETS = {
    # The hashed fill kills two new bit-0 mask mutants on the 0x6001c02c pulse
    # writes but loses two others (0x00800000->0x800001, 0x32000000->0x32000001)
    # that only the uniform seeds reach, also with the SYSCON_WIFI_BB_CFG gate
    # and the pulse register overlaid; kept uniform so no kill is lost.
    "ram_pbus_force_mode": "uniform seeds reach both pulse set-mask kills",
}
# Cases whose seed is all-zeros or all-ones keep the uniform fill: every
# register then reads 0 (or ~0), which is what makes a wrong set (|=) or clear
# (&= ~) mask bit observable on any register, and the hashed cases cannot
# guarantee that for a given register.
UNIFORM_SEEDS = (b"\x00\x00\x00\x00", b"\xff\xff\xff\xff")


def mmio_hash(address):
    """A 32-bit integer mix of the word address (lowbias32)."""
    x = address & 0xffffffff
    x ^= x >> 16
    x = (x * 0x7feb352d) & 0xffffffff
    x ^= x >> 15
    x = (x * 0x846ca68b) & 0xffffffff
    x ^= x >> 16
    return x


_MMIO_PATTERN = {}


def mmio_fill(name, base, size, seed):
    """The bytes verify.py writes at [base, base + size) for a case with MMIO seed `seed` (4 bytes)."""
    if name in UNIFORM_MMIO_TARGETS or seed in UNIFORM_SEEDS:
        return seed * (size // 4)
    key = (base, size)
    if key not in _MMIO_PATTERN:
        pattern = b"".join(mmio_hash(base + 4 * i).to_bytes(4, "little") for i in range(size // 4))
        _MMIO_PATTERN[key] = int.from_bytes(pattern, "little")
    value = _MMIO_PATTERN[key] ^ int.from_bytes(seed * (size // 4), "little")
    data = value.to_bytes(size, "little")
    regs = [r - base for r in MMIO_SEED_REGS.get(name, ()) if base <= r < base + size]
    if regs:
        data = bytearray(data)
        for offset in regs:
            data[offset:offset + 4] = seed
        data = bytes(data)
    return data


def stub_asm(selected):
    lines = ['.section .wave43_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w43_skip_{i}:")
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


def _cstr(cpu, addr, limit=256):
    out = bytearray()
    for k in range(limit):
        try:
            ch = bytes(cpu.mem_read(addr + k, 1))[0]
        except Exception:
            return bytes(out) + b"<fault>"
        if ch == 0:
            break
        out.append(ch)
    return bytes(out)


_CONV = re.compile(rb"%[-+ #0]*(\*|\d+)?(?:\.(\*|\d*))?(hh|h|ll|l|j|z|t|L)?([a-zA-Z%])")
_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(8)]


def print_args(cpu, fmt, first):
    """The variadic arguments that format text `fmt` consumes, starting at
    register a`first` and continuing on the stack (RV32 ilp32 varargs; a
    64-bit argument takes an even register pair or an 8-aligned stack slot).
    %s arguments are recorded as the string they point to, so C and retail
    literals at different addresses compare by content."""
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    slot = [first]

    def word():
        k = slot[0]; slot[0] += 1
        if k < 8:
            return cpu.reg_read(_AREGS[k])
        return _u32(cpu, sp + 4 * (k - 8))

    out = []
    for m in _CONV.finditer(fmt):
        width, prec, length, conv = m.groups()
        if conv == b"%":
            continue
        if width == b"*":
            out.append(word())
        if prec == b"*":
            out.append(word())
        if length in (b"ll", b"j") or conv in b"eEfFgGaA":
            slot[0] += slot[0] & 1
            lo = word(); hi = word()
            out.append(lo | (hi << 32))
        elif conv == b"s":
            out.append(_cstr(cpu, word()))
        else:
            out.append(word())
    return out


def record_print_call(machine, callback, cpu):
    """Record phy_printf(fmt, ...) or sprintf(dst, fmt, ...) with its format
    text and the arguments it consumes."""
    if callback == "sprintf":
        dst = cpu.reg_read(rv.UC_RISCV_REG_A0)
        fmt = _cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A1))
        dst = "SP" if 0x700000 <= dst <= 0x900000 else dst
        machine.band_calls.append((callback, dst, fmt, *print_args(cpu, fmt, 2)))
    else:
        fmt = _cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A0))
        machine.band_calls.append((callback, fmt, *print_args(cpu, fmt, 1)))


def _seq_next(cpu, base):
    count = _u32(cpu, base + 4)
    if not 0 < count <= FTM_SEQ_MAX:
        return None
    index = _u32(cpu, base)
    cpu.mem_write(base, struct.pack("<I", index + 1))
    return _u32(cpu, base + 8 + 4 * min(index, count - 1))


def _ftm_seq(cpu, callback, a2):
    """FTM_SEQ_TARGETS: the third measurement word and the phase returns."""
    if callback == "phyfun_slot_268" and 0x400000 <= a2 <= 0x900000:
        v = _seq_next(cpu, FTM_SEQ)
        if v is not None:
            cpu.mem_write(a2 + 8, struct.pack("<I", v))
    elif callback == "phy_delay_cal_phase":
        v = _seq_next(cpu, FTM_SEQ + 0x40)
        if v is not None:
            cpu.mem_write(RET_MAP[callback], struct.pack("<I", v))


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

    if getattr(machine, "name", None) in FTM_SEQ_TARGETS:
        _ftm_seq(cpu, callback, a2)

    if callback == "phyfun_slot_268":
        v = _u32(cpu, RET_MAP[callback])
        if 0x400000 <= a2 <= 0x900000:
            cpu.mem_write(a2, struct.pack("<II", v & 0xffffffff, ((v >> 1) ^ 0x15) & 0xffffffff))
        machine.band_calls.append((callback, a0, a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v); return

    target = getattr(machine, "name", None)
    if callback == "phyfun_slot_40":
        machine.band_calls.append((callback, a0, a1, a2))
        cpu.reg_write(rv.UC_RISCV_REG_A0, slot40_clamp(a0, a1, a2)); return

    if callback == "phyfun_slot_256":
        machine.band_calls.append((callback, a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, abs(_s32(a0)) & 0xFFFFFFFF); return

    if callback == "phyfun_slot_428" and target in STATUS_SEQ_TARGETS:
        count = _u32(cpu, STATUS_SEQ + 4)
        if 0 < count <= STATUS_SEQ_MAX:
            index = _u32(cpu, STATUS_SEQ)
            v = _u32(cpu, STATUS_SEQ + 8 + 4 * min(index, count - 1))
            cpu.mem_write(STATUS_SEQ, struct.pack("<I", index + 1))
            machine.band_calls.append((callback, a0, a1, a2))
            cpu.reg_write(rv.UC_RISCV_REG_A0, v); return

    seq_value = None
    seq_callee = SEQ_CALLEE_TARGETS.get(target)
    if seq_callee and callback == seq_callee[0]:
        count = _u32(cpu, STATUS_SEQ + 4)
        if 0 < count <= seq_callee[1]:
            index = _u32(cpu, STATUS_SEQ)
            seq_value = _u32(cpu, STATUS_SEQ + 8 + 4 * min(index, count - 1))
            cpu.mem_write(STATUS_SEQ, struct.pack("<I", index + 1))

    n = max(ARITY.get(callback, 2), PAYLOAD_ARITY.get(callback, 0))
    regs = [a0, a1, a2, a3] + [cpu.reg_read(r) for r in (rv.UC_RISCV_REG_A4, rv.UC_RISCV_REG_A5,
                                                         rv.UC_RISCV_REG_A6, rv.UC_RISCV_REG_A7)]
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    regs = (regs + [_u32(cpu, sp + 4 * k) for k in range(max(0, n - 8))])[:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs, *pointed_bytes(callback, cpu)))
    if callback in RET_MAP:
        fill_pointer_args(callback, cpu, _u32(cpu, RET_MAP[callback]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]) if seq_value is None else seq_value)
    if callback == "get_sar_sig_ref":
        sar_sig_ref_model(cpu, a0, a1, a2, _u32(cpu, RET_MAP[callback]))


def observe(machine, callback, arena, cpu, rv_mod):
    regs = [cpu.reg_read(r) for r in _HOOK_AREGS]
    snaps = phy_hooks.snapshots(cpu, arena, CALLBACKS, callback, regs)
    handle(machine, callback, cpu, arena)
    # Opt-in per-call returns, out-parameter writes and argument snapshots
    # (phy_hooks.py); a no-op unless the case wrote phy_hooks.HOOK_MAGIC.
    machine.band_calls.extend(snaps)
    phy_hooks.after_callback(cpu, arena, CALLBACKS, callback, regs)
    if callback == "phyfun_slot_40":
        # the ROM clamp wins over any hook RET/RUNS entry (slot40_clamp above)
        cpu.reg_write(rv.UC_RISCV_REG_A0, slot40_clamp(*regs[:3]))
    elif callback == "get_iq_value":
        # libphy get_iq_value(out, word, mode) stores the two signed fields of `word` through
        # `out`; the stub (and a hook OUT entry) wrote values unrelated to the word (phy-clamp)
        iq_value_model(cpu, *regs[:3])
    elif callback == "phyfun_slot_256":
        # ROM abs, likewise
        cpu.reg_write(rv.UC_RISCV_REG_A0, abs(_s32(regs[0])) & 0xFFFFFFFF)
    else:
        v = slot_result_model(cpu, callback, regs)
        if v is not None:
            cpu.reg_write(rv.UC_RISCV_REG_A0, v)


_HOOK_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(8)]
