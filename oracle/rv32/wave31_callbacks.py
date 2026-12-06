# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 31+ (libcore.a & libpp.a)."""

import struct

CALLBACK_BASE = 0x2c000
STUB_STRIDE = 8

CALLBACKS = (
    # OSI indirect callbacks
    "osi_free",
    "osi_nvs_open",
    "osi_nvs_close",
    "osi_malloc_internal",
    # Direct calls in libcore.a(misc_nvs.o) & libpp.a Wave 32
    "misc_nvs_load",
    "misc_nvs_deinit",
    "osi_malloc",
    "free",
    "RC_GetDuration",
    # Wave 33: pp_timer.o
    "pm_coex_restart_timeout_process",
    "pm_keep_alive_timeout_process",
    "pm_beacon_monitor_tbtt_timeout_process",
    "pm_beacon_monitor_timeout_process",
    "pm_connectionless_wake_window_timeout_process",
    "pm_connectionless_wake_interval_timeout_process",
    "pm_disconnected_sleep_delay_timeout_process",
    "pm_sleep_delay_timeout_process",
    "pm_coex_slice_timeout_process",
    "pm_active_timeout_process",
    "pm_dream_timeout_process",
    "pm_tbtt_process",
    "pm_noise_check_process",
    "bcn_off_resample_cb",
    "timer_post_cb",
    "timer_handler_cb",
    # Wave 33: hal_mac_tx.o
    "hal_mac_fill_hwtxop",
    # Wave 33: pm_coex.o
    "pm_update_at_next_beacon",
    "hal_set_rx_beacon_pti",
    "pm_coex_schm_overall_period_get",
    "pm_coex_pwr_update",
    "pm_coex_recalculate_wifi_time_slice",
    "__umoddi3",
    "osi_lock",
    "osi_unlock",
    "osi_slot_120",
    "osi_slot_124",
    "osi_slot_228",
    "osi_slot_240",
    "osi_slot_264",
    "osi_slot_400",
    "osi_slot_408",
    "osi_slot_412",
    "osi_slot_424",
    "osi_slot_440",
    "osi_slot_444",
    "osi_slot_464",
    "osi_slot_468",
    "osi_slot_472",
    # Wave 33: esf_buf.o
    "config_is_cache_tx_buf_enabled",
    "esf_buf_alloc_dynamic_default_handler",
    "esf_buf_alloc_dynamic",
    "esf_buf_alloc_default_handler",
    "esf_buf_alloc",
    "esf_buf_recycle_default_handler",
    "esf_buf_recycle",
    "esf_buf_setup_static",
    "esf_buf_free_static",
    "esf_buf_setdown",
    "esf_buf_statis_dump",
    # Wave 33: pp_debug.o
    "dbg_lmac_rxtx_statis_dump",
    "dbg_lmac_hw_statis_dump",
    "dbg_lmac_diag_statis_dump",
    "dbg_lmac_ps_statis_dump",
    "wifi_gpio_debug_cb",
    "__floatundisf",
    "__mulsf3",
    "__divsf3",
    "__extendsfdf2",
    # Wave 34: hal_mac.o
    "hal_set_tx_pti",
    "mac_tx_set_plcp0",
    "mac_tx_set_plcp1",
    "mac_tx_set_plcp2",
    "mac_tx_set_duration",
    "mac_tx_set_htsig",
    "mac_tx_set_txop_q",
    "mac_tx_set_pti",
    "phy_disable_low_rate",
    "phy_enable_low_rate",
    "hal_set_rx_active_pti",
    "hal_set_rx_ack_pti",
    "hal_set_wifi_default_pti",
    "hal_mac_set_bssid",
    "hal_mac_rx_set_policy",
    "mac_txrx_init",
    "mac_rxbuf_init",
    "mac_last_rxbuf_init",
    "hal_mac_rate_autoack_init",
    "hal_mac_disable_low_rate",
    "hal_crypto_init",
    "hal_attenna_init",
    "hal_timer_update_by_rtc",
    "hal_coex_pti_init",
    "hal_disable_sta_tsf",
    "wDev_reset_bcnSendTick",
    "pm_get_tx_blocks_retention_mask",
    "ets_delay_us",
    "osi_slot_328",
    # Wave 35: hal_tsf.o
    "hal_get_sta_tsf",
    "hal_get_time_to_sta_next_tbtt",
    "tsf_hal_get_counter_value",
    "tsf_hal_set_counter_value",
    # Wave 36: pm_beacon_offset.o + soft-float
    "__addsf3",
    "__subsf3",
    "__adddf3",
    "__subdf3",
    "__muldf3",
    "__truncdfsf2",
    "__floatsisf",
    "__floatunsisf",
    "__floatsidf",
    "__floatunsidf",
    "__fixunssfsi",
    "__eqsf2",
    "__nesf2",
    "__ltsf2",
    "__lesf2",
    "__gtsf2",
    "__gesf2",
    "wifi_event_post",
    "pm_on_sample_beacon",
    "pp_timer_process",
    "osi_slot_172",
    "osi_slot_224",
    "osi_slot_232",
    "osi_slot_236",
    "osi_slot_352",
    "pm_beacon_offset_get_average",
    "pm_beacon_offset_get_expect",
    "pm_beacon_offset_get_params",
    "pm_beacon_offset_reset",
    "pm_beacon_offset_get_rx_beacon_success_rate",
    "pm_beacon_offset_funcs_init",
    "pm_beacon_offset_resample_timeout",
    "pm_beacon_offset_sample_start",
    "pm_beacon_offset_sample",
    "pm_beacon_offset_is_sampling",
    "pm_beacon_offset_is_enabled",
    "pm_beacon_offset_configure",
    "pm_beacon_offset_resample_timeout_process",
    "pm_beacon_offset_set_rx_beacon_standard",
    "pm_beacon_offset_add_total_counter",
    "pm_beacon_offset_add_loss_counter",
    "pm_beacon_offset_check",
    "pm_beacon_offset_init",
    "pm_beacon_offset_deinit",
    "empty_func_p_void_r_void",
    "empty_func_p_u32_r_void",
    "empty_func_p_void_r_bool",
    "empty_func_p_pconfg_r_void",
    "empty_func_p_u8_r_void",
    "empty_func_p_void_r_float",
    "empty_func_p_ptsf_u32_r_void",
    "empty_func_p_u8_u8_pu16_pfloat_r_void",
    "empty_func_p_u8_u8_float_float_pparams_r_void",
    "empty_func_p_pvoid_r_void",
    # Wave 37: if_hwctrl.o
    'bb_intr_handl',
    'esp_wifi_internal_on_coex_schm_phase',
    'esp_wifi_internal_on_coex_start',
    'hal_agreement_add_rx_ba',
    'hal_agreement_clr_rx_ba',
    'hal_agreement_del_rx_ba',
    'hal_crypto_get_key_entry',
    'hal_crypto_is_key_valid',
    'hal_deinit',
    'hal_init',
    'hal_is_sta_tsf_active',
    'hal_mac_deinit',
    'hal_mac_init',
    'hal_mac_set_addr',
    'hal_mac_set_csi',
    'hal_mac_set_rxq_policy',
    'hal_random',
    'hal_rx_disable_bssid_check',
    'hal_rx_enable_bssid_check',
    'hal_set_sta_light_sleep_wake_ahead_time',
    'hal_set_sta_tsf',
    'ic_deinit',
    'ic_disable_crypto',
    'ic_disable_sniffer',
    'ic_enable_sniffer',
    'ic_get_key',
    'lmacInit',
    'lmacIsIdle',
    'lmacSetAcParam',
    'lmac_stop_hw_txq',
    'osi_slot_12',
    'osi_slot_16',
    'osi_slot_20',
    'osi_slot_24',
    'osi_slot_456',
    'osi_slot_460',
    'osi_slot_8',
    'phy_chan_dump_cfg',
    'phy_chan_filt_set',
    'pm_attach',
    'pm_beacon_monitor_configure',
    'pm_deattach',
    'pm_enable_sta_disconnected_power_management',
    'pm_force_scan_unlock',
    'pm_get_keep_alive_time',
    'pm_is_open',
    'pm_register_pm_tx_null_cb',
    'pm_scale_listen_interval',
    'pm_set_keep_alive_time',
    'pm_set_sleep_min_active_time',
    'pm_set_sleep_wait_broadcast_data_time',
    'pm_update_light_sleep_default_params',
    'pm_update_modem_sleep_default_params',
    'pm_update_tsf_tick_interval',
    'ppClearAlldataTxq_ifx',
    'ppGetTaskHdl',
    'ppRecycleRxPkt',
    'ppRegisterPromisRxCallback',
    'ppRegisterRxCallback',
    'ppRegisterTxCallback',
    'ppRegisterTxDoneUserActionCallback',
    'ppSetBarRate',
    'ppSetInterface',
    'ppTxPkt',
    'ppTxqEmpty',
    'pp_attach',
    'pp_create_task',
    'pp_deattach',
    'pp_delete_task',
    'pp_post',
    'pp_register_config_cb',
    'pp_register_michael_mic_failure_cb',
    'pp_register_net80211_tx_cb',
    'pp_register_timer_cb',
    'pp_stop_sw_txq',
    'pp_timer_register_post_cb',
    'rcUpdateAMPDUParam',
    'rcUpdatePhyMode',
    'rc_disable_trc',
    'rc_disable_trc_by_interface',
    'rc_enable_trc',
    'rc_get_G6M_sched',
    'rc_get_default_sched',
    'rc_get_fix_rate',
    'rc_get_trc',
    'rc_get_trc_by_index',
    'rc_set_fix_rate',
    'trc_deinit',
    'trc_get_80211_tx_rate',
    'trc_get_80211_tx_rate_config',
    'trc_get_espnow_rate',
    'trc_init',
    'trc_onAmpduOp',
    'trc_set_80211_tx_rate',
    'trc_set_80211_tx_rate_config',
    'trc_set_per_pkt_rate',
    'trc_update_def_rate',
    'trc_update_ifx_phy_mode',
    'wDev_Crypto_Disable',
    'wDev_Get_Next_BcnOffset',
    'wDev_Get_Next_TBTT',
    'wDev_Insert_KeyEntry',
    'wDev_ProcessFiq',
    'wDev_Reset_TBTT',
    'wDev_Rxbuf_Deinit',
    'wDev_Rxbuf_Init',
    'wDev_SetCurChannel',
    'wDev_Set_Beacon_Int',
    'wDev_remove_KeyEntry',
    'wDev_remove_KeyEntry_all_cnx',
    'wdev_ftm_set_callbacks',
    'wdev_get_promis_ctrl_filter',
    'wdev_get_promis_filter',
    'wdev_is_mgmt_hwdecr_enabled',
    'wdev_set_csi_rx_cb',
    'wdev_set_promis',
    'wdev_set_promis_ctrl_filter',
    'wdev_set_promis_filter',
    'wifi_nvs_set_sta_listen_interval',
    'wifi_set_rx_policy',
    # Wave 38: trc.o external + internal callbacks
    '__ctzsi2',
    'wifi_assert',
    'wl_is_ap_no_lr',
    'osi_slot_372',
    'TRC_AMPDU_PER_DOWN_THRESHOLD',
    'TRC_AMPDU_PER_UP_THRESHOLD',
    'TRC_PER_IS_GOOD',
    'rc11BRate2SchedIdx',
    'rc11GRate2SchedIdx',
    'rc11NRate2SchedIdx',
    'rcLoRaRate2SchedIdx',
    'rcAmpduLowerRate',
    'rcBuildIndex',
    'rcClearCurAMPDUSched',
    'rcClearCurSched',
    'rcGet11BHighestRateIdx',
    'rcGet11GHighestRateIdx',
    'rcGet11NHighestRateIdx',
    'rcGetDefaultHigestRateIdx',
    'rcGetHighestRateIdx',
    'rcLowerSched',
    'rcSetTxAmpduLimit',
    'rcTxUpdatePer',
    'rcUpSched',
    'rcUpdateAckSnr',
    'rcUpdateRate',
    'rc_set_per_conn_fix_rate',
    'rssi_margin',
    'rx11NRate2AMPDULimit',
    'trcAmpduSetState',
    'trcResumeAmpdu',
    'trcStopAmpdu',
    'trc_calc_duration',
)

RET_SLOT_BASE = 0x400980
RET_MAP = {name: RET_SLOT_BASE + 4 * i for i, name in enumerate(CALLBACKS)}
ADDR_MAP = {name: CALLBACK_BASE + STUB_STRIDE * i for i, name in enumerate(CALLBACKS)}

ARITY = {
    "lmacSetAcParam": 5,  # arity-crossarchive-01: ic_set_ac_param forwards a4
    "osi_free": 1,
    "osi_nvs_open": 3,
    "osi_nvs_close": 1,
    "osi_malloc_internal": 1,
    "misc_nvs_load": 1,
    "misc_nvs_deinit": 0,
    "osi_malloc": 1,
    "free": 1,
    "RC_GetDuration": 2,
    "rcUpdatePhyMode": 5,
    "pm_coex_restart_timeout_process": 1,
    "pm_keep_alive_timeout_process": 1,
    "pm_beacon_monitor_tbtt_timeout_process": 1,
    "pm_beacon_monitor_timeout_process": 1,
    "pm_connectionless_wake_window_timeout_process": 1,
    "pm_connectionless_wake_interval_timeout_process": 1,
    "pm_disconnected_sleep_delay_timeout_process": 1,
    "pm_sleep_delay_timeout_process": 1,
    "pm_coex_slice_timeout_process": 1,
    "pm_active_timeout_process": 1,
    "pm_dream_timeout_process": 1,
    "pm_tbtt_process": 1,
    "pm_noise_check_process": 1,
    "bcn_off_resample_cb": 1,
    "timer_post_cb": 3,
    "timer_handler_cb": 1,
    "hal_mac_fill_hwtxop": 3,
    "pm_update_at_next_beacon": 0,
    "hal_set_rx_beacon_pti": 2,
    "pm_coex_schm_overall_period_get": 0,
    "pm_coex_pwr_update": 0,
    "pm_coex_recalculate_wifi_time_slice": 3,
    "osi_lock": 1,
    "osi_unlock": 1,
    "osi_slot_120": 0,
    "osi_slot_124": 0,
    "osi_slot_228": 1,
    "osi_slot_240": 3,
    "osi_slot_264": 0,
    "osi_slot_400": 0,
    "osi_slot_408": 3,
    "osi_slot_412": 1,
    "osi_slot_424": 2,
    "osi_slot_440": 0,
    "osi_slot_444": 0,
    "osi_slot_464": 1,
    "osi_slot_468": 0,
    "osi_slot_472": 1,
    "config_is_cache_tx_buf_enabled": 0,
    "esf_buf_alloc_dynamic_default_handler": 1,
    "esf_buf_alloc_dynamic": 3,
    "esf_buf_alloc_default_handler": 1,
    "esf_buf_alloc": 3,
    "esf_buf_recycle_default_handler": 1,
    "esf_buf_recycle": 1,
    "esf_buf_setup_static": 3,
    "esf_buf_free_static": 1,
    "esf_buf_setdown": 0,
    "esf_buf_statis_dump": 0,
    "dbg_lmac_rxtx_statis_dump": 0,
    "dbg_lmac_hw_statis_dump": 0,
    "dbg_lmac_diag_statis_dump": 0,
    "dbg_lmac_ps_statis_dump": 0,
    "wifi_gpio_debug_cb": 2,
    "hal_set_tx_pti": 4,
    "mac_tx_set_plcp0": 1,
    "mac_tx_set_plcp1": 1,
    "mac_tx_set_plcp2": 1,
    "mac_tx_set_duration": 1,
    "mac_tx_set_htsig": 2,
    "mac_tx_set_txop_q": 1,
    "mac_tx_set_pti": 1,
    "phy_disable_low_rate": 0,
    "phy_enable_low_rate": 0,
    "hal_set_rx_active_pti": 1,
    "hal_set_rx_ack_pti": 1,
    "hal_set_wifi_default_pti": 1,
    "hal_mac_set_bssid": 2,
    "hal_mac_rx_set_policy": 4,
    "mac_txrx_init": 0,
    "mac_rxbuf_init": 0,
    "mac_last_rxbuf_init": 0,
    "hal_mac_rate_autoack_init": 0,
    "hal_mac_disable_low_rate": 0,
    "hal_crypto_init": 0,
    "hal_attenna_init": 0,
    "hal_timer_update_by_rtc": 2,
    "hal_coex_pti_init": 0,
    "hal_disable_sta_tsf": 0,
    "wDev_reset_bcnSendTick": 0,
    "pm_get_tx_blocks_retention_mask": 0,
    "ets_delay_us": 1,
    "osi_slot_328": 0,
    "hal_get_sta_tsf": 2,
    "hal_get_time_to_sta_next_tbtt": 0,
    "tsf_hal_get_counter_value": 3,
    "tsf_hal_set_counter_value": 3,
    "wifi_event_post": 3,
    "pm_on_sample_beacon": 1,
    "pp_timer_process": 2,
    "osi_slot_172": 1,
    "osi_slot_224": 3,
    "osi_slot_232": 1,
    "osi_slot_236": 3,
    "osi_slot_352": 2,
    "pm_beacon_offset_get_average": 4,
    "pm_beacon_offset_get_expect": 4,
    "pm_beacon_offset_get_params": 1,
    "pm_beacon_offset_reset": 0,
    "pm_beacon_offset_get_rx_beacon_success_rate": 0,
    "pm_beacon_offset_funcs_init": 0,
    "pm_beacon_offset_resample_timeout": 1,
    'ic_enable_sniffer': 0,
    'ic_disable_sniffer': 0,
    'ic_deinit': 0,
    'pm_deattach': 0,
    'wDev_Rxbuf_Deinit': 0,
    'pp_deattach': 0,
    'trc_deinit': 0,
    'hal_init': 0,
    'hal_deinit': 0,
    'pm_attach': 0,
    'pm_force_scan_unlock': 0,
    'pm_is_open': 0,
    'pm_scale_listen_interval': 0,
    'pp_stop_sw_txq': 0,
    'hal_mac_deinit': 0,
    'lmacInit': 0,
    'trc_init': 1,
    'pp_attach': 1,
    'wDev_Rxbuf_Init': 1,
    'pm_enable_sta_disconnected_power_management': 1,
    'wifi_set_rx_policy': 1,
    'wdev_set_promis': 1,
    'rc_disable_trc_by_interface': 1,
    'hal_mac_init': 1,
    'wifi_nvs_set_sta_listen_interval': 1,
    'hal_mac_set_addr': 2,
    'phy_chan_filt_set': 2,
    'ic_disable_crypto': 2,
    'hal_set_sta_tsf': 2,
    'hal_set_sta_light_sleep_wake_ahead_time': 1,
    'rc_get_trc': 1,
    'rc_get_trc_by_index': 2,
    'trc_onAmpduOp': 3,
    'rc_disable_trc': 3,
    'ppTxPkt': 2,
    'ppRegisterPromisRxCallback': 1,
    'pp_register_config_cb': 1,
    'pm_register_pm_tx_null_cb': 1,
    'pp_register_net80211_tx_cb': 1,
    'pp_register_timer_cb': 1,
    'wDev_SetCurChannel': 1,
    'hal_mac_set_rxq_policy': 2,
    'hal_mac_rx_set_policy': 3,
    'hal_crypto_is_key_valid': 1,
    'osi_slot_8': 4,
    'osi_slot_12': 2,
    'osi_slot_16': 3,
    'osi_slot_20': 1,
    'osi_slot_24': 1,
    'osi_slot_456': 2,
    'osi_slot_460': 1,
    'osi_slot_372': 1,
    'wl_is_ap_no_lr': 0,
    'TRC_AMPDU_PER_DOWN_THRESHOLD': 1,
    'TRC_AMPDU_PER_UP_THRESHOLD': 1,
    'TRC_PER_IS_GOOD': 2,
    'rc11BRate2SchedIdx': 1,
    'rc11GRate2SchedIdx': 1,
    'rc11NRate2SchedIdx': 1,
    'rcLoRaRate2SchedIdx': 1,
    'rcAmpduLowerRate': 2,
    'rcBuildIndex': 2,
    'rcClearCurAMPDUSched': 1,
    'rcClearCurSched': 1,
    'rcGet11BHighestRateIdx': 1,
    'rcGet11GHighestRateIdx': 1,
    'rcGet11NHighestRateIdx': 1,
    'rcGetDefaultHigestRateIdx': 1,
    'rcGetHighestRateIdx': 3,
    'rcLowerSched': 2,
    'rcSetTxAmpduLimit': 2,
    'rcTxUpdatePer': 2,
    'rcUpSched': 1,
    'rcUpdateAckSnr': 2,
    'rcUpdateRate': 1,
    'rc_set_per_conn_fix_rate': 1,
    'rssi_margin': 2,
    'rx11NRate2AMPDULimit': 1,
    'trcAmpduSetState': 2,
    'trcResumeAmpdu': 1,
    'trcStopAmpdu': 1,
    'trc_calc_duration': 2,
}


def stub_asm(selected):
    lines = ['.section .wave31_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".balign 8")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f".Lstub_{name}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def _f32(bits):
    return struct.unpack("<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]


def _f32_bits(val):
    return struct.unpack("<I", struct.pack("<f", val))[0]


def _f64(lo, hi):
    return struct.unpack("<d", struct.pack("<II", lo & 0xFFFFFFFF, hi & 0xFFFFFFFF))[0]


def _f64_pair(val):
    return struct.unpack("<II", struct.pack("<d", float(val)))


def _s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v >= 0x80000000 else v


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    if machine.name == "hal_init" and callback == "osi_slot_424" and _u32(cpu, arena + 0x894) == 0x50544921:
        # Opt-in (word "PTI!" at arena+0x894): _coex_pti_get (+0x1a8) stores a
        # distinct byte per id, as the coexist adapter does, and returns 0.
        machine.band_calls.append((callback, a0, "SP" if 0x700000 <= a1 <= 0x900000 else a1))
        cpu.mem_write(a1, bytes([(0x30 + a0) & 0xFF]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "hal_mac_rx_set_policy" and machine.name == "hal_init":
        machine.band_calls.append((callback, a0, a1, a2, a3))
        return
    if callback == "hal_mac_set_bssid" and machine.name == "hal_mac_rx_set_policy":
        # The broadcast BSSID is a stack array: record its six bytes, not its address.
        machine.band_calls.append((callback, a0, bytes(cpu.mem_read(a1, 6))))
        return
    if callback == "__addsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) + _f32(a1)))
        return
    if callback == "__ctzsi2":
        v = a0 & 0xFFFFFFFF
        cpu.reg_write(rv.UC_RISCV_REG_A0, 32 if v == 0 else (v & -v).bit_length() - 1)
        return
    if callback == "trc_calc_duration":
        machine.band_calls.append(("trc_calc_duration", a0, a1))
        ret = _u32(cpu, RET_MAP[callback])
        val = ret if ret else ((a0 - a1) & 0xFFFFFFFF if a0 >= a1 else (0xFFFFFFFF - a1 + a0) & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A0, val)
        return
    if callback == "wifi_assert":
        machine.band_calls.append(("wifi_assert", a0, a3))
        return
    if callback == "osi_slot_372":
        machine.band_calls.append(("osi_slot_372", a0))
        raw = _u32(cpu, RET_MAP[callback])
        ptr = raw & ~1
        if ptr:
            sz = (a0 + 15) & ~15
            cpu.mem_write(ptr, b"\x00" * a0)
            nxt = 0 if (raw & 1) else (ptr + sz)
            cpu.mem_write(RET_MAP[callback], nxt.to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ptr)
        return
    if callback == "__subsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) - _f32(a1)))
        return
    if callback == "__adddf3":
        lo, hi = _f64_pair(_f64(a0, a1) + _f64(a2, a3))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return
    if callback == "__subdf3":
        lo, hi = _f64_pair(_f64(a0, a1) - _f64(a2, a3))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return
    if callback == "__muldf3":
        lo, hi = _f64_pair(_f64(a0, a1) * _f64(a2, a3))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return
    if callback == "__truncdfsf2":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f64(a0, a1)))
        return
    if callback == "__floatsisf":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(float(_s32(a0))))
        return
    if callback == "__floatunsisf":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(float(a0 & 0xFFFFFFFF)))
        return
    if callback == "__floatsidf":
        lo, hi = _f64_pair(float(_s32(a0)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return
    if callback == "__floatunsidf":
        lo, hi = _f64_pair(float(a0 & 0xFFFFFFFF))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return
    if callback == "__fixunssfsi":
        v = _f32(a0)
        cpu.reg_write(rv.UC_RISCV_REG_A0, (int(v) if v >= 0.0 else 0) & 0xFFFFFFFF)
        return
    if callback in ("__eqsf2", "__nesf2"):
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0 if _f32(a0) == _f32(a1) else 1)
        return
    if callback in ("__ltsf2", "__lesf2"):
        x, y = _f32(a0), _f32(a1)
        r = 0xFFFFFFFF if x < y else (0 if x == y else 1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, r)
        return
    if callback in ("__gtsf2", "__gesf2"):
        x, y = _f32(a0), _f32(a1)
        r = 1 if x > y else (0 if x == y else 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A0, r)
        return
    if callback == "hal_crypto_get_key_entry":
        machine.band_calls.append(("hal_crypto_get_key_entry", a0, a1, a2))
        if a3:
            cpu.mem_write(a3, bytes([0x11, 0x22, 0x33, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "hal_crypto_is_key_valid":
        machine.band_calls.append(("hal_crypto_is_key_valid", a0))
        target = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1 if (target and a0 == target) else 0)
        return
    if callback == "ic_get_key":
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
        a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
        machine.band_calls.append(("ic_get_key", a4, a5, a6))
        cfg = _u32(cpu, RET_MAP[callback])
        if a0:
            cpu.mem_write(a0, bytes([cfg & 0xFF]))
        if a1:
            cpu.mem_write(a1, ((cfg >> 8) & 0xFF).to_bytes(4, "little"))
        if a2:
            cpu.mem_write(a2, ((cfg >> 16) & 0xFF).to_bytes(4, "little"))
        if a3:
            cpu.mem_write(a3, bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "wifi_event_post":
        payload = bytes(cpu.mem_read(a1, min(a2, 64))) if (a1 and a2) else b""
        machine.band_calls.append(("wifi_event_post", a0, payload, a2))
        return
    if callback == "pm_beacon_offset_get_average":
        machine.band_calls.append(("pm_beacon_offset_get_average", a0, a1))
        cfg = _u32(cpu, RET_MAP[callback])
        if a2 and cfg & 0x10000:
            # Accumulate like the real body (it adds bin weights to *count
            # instead of storing), so the caller's initial count is observable.
            old = int.from_bytes(cpu.mem_read(a2, 2), "little")
            cpu.mem_write(a2, ((old + cfg) & 0xFFFF).to_bytes(2, "little"))
        elif a2:
            cpu.mem_write(a2, (cfg & 0xFFFF).to_bytes(2, "little"))
        if a3:
            cpu.mem_write(a3, _f32_bits(5.0).to_bytes(4, "little"))
        return
    if callback == "pm_beacon_offset_get_expect":
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        machine.band_calls.append(("pm_beacon_offset_get_expect", a0, a1))
        cfg = _u32(cpu, RET_MAP[callback])
        if a4:
            # Write deterministic params so caller exercises == 0, <= best, > best
            if cfg == 0:
                val = 0
            elif cfg == 3:
                # Best (lowest nonzero) score at first_bin 2, so the winner's
                # first_bin is nonzero (modes 1/2 always end on (0, 1)).
                val = 0 if a0 == 0 else _f32_bits(1.0 + abs(a0 - 2))
            elif (a0 + a1) % 3 == 0:
                val = 0
            elif (a0 + a1) % 2 == 0:
                val = _f32_bits(2.5)
            else:
                val = _f32_bits(1.25)
            cpu.mem_write(a4 + 4, _f32_bits(0.85 if cfg == 1 else 0.95).to_bytes(4, "little"))
            cpu.mem_write(a4 + 16, bytes([a0 & 0xFF, a1 & 0xFF]))
            cpu.mem_write(a4 + 28, val.to_bytes(4, "little"))
        return

    if callback == "__umoddi3":
        num = (a0 & 0xFFFFFFFF) | ((a1 & 0xFFFFFFFF) << 32)
        den = (a2 & 0xFFFFFFFF) | ((a3 & 0xFFFFFFFF) << 32)
        if den == 0:
            # x % 0: what the real rev3 ROM __umoddi3 returns (rom-real-01 finding 1).
            import rom_image
            lo, hi, _ = rom_image.call("__umoddi3", (a0, a1, a2, a3))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
            return
        rem = num % den
        cpu.reg_write(rv.UC_RISCV_REG_A0, rem & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (rem >> 32) & 0xFFFFFFFF)
        return

    if callback == "__floatundisf":
        val = float((a0 & 0xFFFFFFFF) | ((a1 & 0xFFFFFFFF) << 32))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(val))
        return

    if callback == "__mulsf3":
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) * _f32(a1)))
        return

    if callback == "__divsf3":
        d = _f32(a1)
        if d == 0.0:
            # x / +-0: the real rev3 ROM __divsf3 (signed infinity, NaN for 0/0;
            # rom-real-01 finding 1).
            import rom_image
            cpu.reg_write(rv.UC_RISCV_REG_A0, rom_image.call("__divsf3", (a0, a1))[0])
            return
        cpu.reg_write(rv.UC_RISCV_REG_A0, _f32_bits(_f32(a0) / d))
        return

    if callback == "__extendsfdf2":
        lo, hi = struct.unpack("<II", struct.pack("<d", float(_f32(a0))))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return

    if callback == "hal_get_sta_tsf":
        machine.band_calls.append(("hal_get_sta_tsf",))
        if a0:
            cpu.mem_write(a0, _u32(cpu, RET_MAP[callback]).to_bytes(4, "little"))
        if a1:
            cpu.mem_write(a1, (0).to_bytes(4, "little"))
        return

    if callback == "hal_get_time_to_sta_next_tbtt":
        machine.band_calls.append(("hal_get_time_to_sta_next_tbtt",))
        v = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (v >> 16) & 0xFFFF)
        return

    if callback == "tsf_hal_get_counter_value" and machine.name == "tsf_hal_get_time" and a0 > 3:
        # tsf_hal_get_time only (pp-round4): retail tsf_hal_get_counter_value returns at once
        # for a counter above 3 (bltu 3, a0) and stores neither word, so the caller's
        # zero-initialised words are what it returns; it returns -1. Other targets keep the
        # stub below.
        machine.band_calls.append(("tsf_hal_get_counter_value", a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0xFFFFFFFF)
        return
    if callback == "tsf_hal_get_counter_value":
        machine.band_calls.append(("tsf_hal_get_counter_value", a0))
        if a1:
            cpu.mem_write(a1, (0x12345678).to_bytes(4, "little"))
        if a2:
            cpu.mem_write(a2, (0x9abcdef0).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return

    if callback == "esf_buf_setup_static":
        machine.band_calls.append(("esf_buf_setup_static", a0, a1, a2))
        cfg = _u32(cpu, RET_MAP[callback])
        rc = 257 if (cfg and (cfg == 257 or a0 == cfg)) else 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, rc)
        return

    if callback == "osi_slot_424":
        machine.band_calls.append(("osi_slot_424", a0))
        if a1:
            cpu.mem_write(a1, bytes([0x05 if a0 else 0x03]))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
        return

    if callback == "osi_nvs_open":
        ns = bytes(cpu.mem_read(a0, 16)).split(b"\x00", 1)[0] if a0 else b""
        machine.band_calls.append(("osi_nvs_open", ns, a1, a2))
        rc = _u32(cpu, RET_MAP[callback])
        if rc == 0 and a2:
            cpu.mem_write(a2, (0x12345678).to_bytes(4, "little"))
        cpu.reg_write(rv.UC_RISCV_REG_A0, rc)
        return

    n = ARITY.get(callback, 4)
    args = (a0, a1, a2, a3)[:n] if n <= 4 else (a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4))[:n]
    machine.band_calls.append((callback, *args))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
