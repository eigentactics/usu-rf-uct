# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 52 callback stubs and data layout for librftest.a (218 functions across 7 members)."""
import struct
from unicorn import riscv_const as rv

import phy_hooks
import wave43_callbacks as w43

_UPPER_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(4, 8)]
_HOOK_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(8)]

CALLBACK_BASE = 0x2B000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['BackOffCountGet', 'CMDSTOP_GPIO', 'ConfAddrGet', 'DurAddrGet', 'ESP_TEST_GPIO', 'FillTxPacket', 'GetStopCmd', 'HT40LenAddrGet', 'HTsigAddrGet', 'Mem_WrByteEn_Test', 'Plcp0AddrGet', 'Plcp1AddrGet', 'RF_init_ram_sel', 'RF_init_sel', 'RealQGet', 'WifiRxStart', 'WifiTxStart', 'accumiq', 'ack_rate_tab', 'adctrig', 'ate_txframe_dut', 'auto_ack_test', 'beacon_print', 'ble_recorrect_open', 'bt_pbus_rx_dco_cal', 'bt_rx_force', 'bt_tx_tone', 'burn_in_test', 'burnin_rtc_init', 'burnin_test_func', 'cbw40m_en', 'cfr_set_reg', 'change_data_rate', 'check_noise_floor1', 'clk10m_enable', 'clk_pull_out', 'close_peri', 'cpu_reset', 'crypto_disable', 'crystal_test', 'dactrig', 'dc_iq_est_test', 'delay_ns', 'do_rx_poll', 'erase_flash', 'esp_chg_freqoff', 'esp_crc8', 'esp_en_reboot', 'esp_en_retest', 'esp_get_rx_result', 'esp_origin_mac', 'esp_phy_ble_rx', 'esp_phy_ble_tx', 'esp_phy_bt_tx_tone', 'esp_phy_cbw40m_en', 'esp_phy_get_rx_result', 'esp_phy_getstopcmd', 'esp_phy_rftest_config', 'esp_phy_rftest_init', 'esp_phy_short_gi_en', 'esp_phy_tx_contin_en', 'esp_phy_wifi_rx', 'esp_phy_wifi_tx', 'esp_phy_wifi_tx_tone', 'esp_rx_func', 'esp_set_bt_cali_data', 'esp_set_bt_correct', 'esp_set_wifi_cali_data', 'esp_set_wifi_index', 'esp_tx_func', 'esp_tx_func_org', 'esp_txrx_test', 'esp_wr_cal_data', 'esp_wr_efuse_data', 'fill_tx_frame', 'fill_txaddr', 'fill_txbeacon', 'fill_txdataframe', 'flash_init_param_print', 'flash_test_init', 'flash_test_run', 'force_ble_tx_gain', 'force_iq_set', 'force_rx_gain', 'force_tx_gain', 'force_txon_mode', 'force_txtone', 'freq_stable_test', 'gen_ate_data', 'get_iq_est_pwr', 'get_length_delay', 'get_macaddr', 'get_module_test_chan', 'get_rx_buffer', 'get_rx_buffer1', 'get_rx_freq_local', 'get_rx_tone_pwr', 'get_rxctrl_addr', 'get_tx_rate', 'get_tx_rate_pwr', 'idf_enable', 'init_param_chg', 'init_param_read', 'mac_buffer_get', 'mac_filter_enable', 'mac_init', 'mac_read', 'mac_write', 'mem_read_func', 'mem_write_func', 'module_test_cal_print', 'module_test_func_local', 'module_test_print', 'noise_init_check', 'open_pwr_domain', 'pa_pbus_set', 'pa_reg_opt', 'pad_gpio_set', 'phy_2480m_opt', 'phy_close_lna', 'phy_corr_get_pwr', 'phy_corr_pwr_sum', 'phy_enter_critical', 'phy_exit_critical', 'phy_init', 'phy_internal_ldo_debug', 'phy_sar2_en_test', 'phy_test_init', 'phy_timer_funs_test', 'phy_timer_intr_init', 'print_efuse_mac', 'ram_get_corr_power', 'read_efuse_byte', 'read_flash', 'read_flash_init_para', 'read_macaddr_from_otp', 'read_ram_init_para', 'remove_11b_4p8G_spur', 'remove_head_newline', 'rf_cal_data_clear', 'rf_cal_flash', 'rf_freq_debug', 'rf_version_print', 'rfpll_cal_time', 'rftest_en_usb', 'rftest_init', 'rftest_optimize', 'rftest_pll_track', 'rftest_set_chan', 'rtc_sar_read', 'run_para_array_clear', 'run_rftest_case', 'rx_2440m_opt', 'rx_ampdu_buffer_fresh', 'rx_ampdu_buffer_init', 'rx_ampdu_entry_fresh', 'rx_ampdu_entry_init', 'rx_ampdu_entrysd_fresh', 'rx_ampdu_entrysd_init', 'rx_buffer_ena', 'rx_buffer_init', 'rx_chan_noise', 'rx_chan_noise_all', 'rx_data_check', 'rx_gain_comp', 'rx_link_des', 'rx_pbus_set', 'rx_per_init', 'rxiq_get_pwr', 'sampledeal', 'set_chan_freq_sub', 'set_mac_filter', 'set_macrxfilter', 'set_pbus_mem_debug', 'set_spur_reg', 'set_tx_power', 'setmacaddr', 'settxframe_chipid', 'settxframe_rate', 'spi_flash_attach', 'spi_flash_op', 'sw_chan_test', 'test_delay_us', 'test_div_adc', 'test_mem_time', 'test_noise_floor', 'test_phy_vdd33', 'test_rf_cal_level', 'test_rtc_vdd33', 'test_tx_frame', 'test_txtone_pwr', 'timers_wdt_init', 'trig_tx_frame', 'tx_2400_opt', 'tx_a_frame', 'tx_a_frame_trig', 'tx_ack_init', 'tx_ack_start', 'tx_ack_test', 'tx_add_pocketnum', 'tx_chan_atten', 'tx_cont_cfg', 'tx_contin_en', 'tx_data_frame', 'tx_pbus_set', 'txdc_delta_max', 'txdc_stable_sub', 'txdc_stable_test', 'txon_set', 'txon_set.part.6', 'txpwr_backoff_test', 'uart1_sel', 'wifi_init', 'wifiscwout', 'wifitxout', 'wifitxout_func', 'write_flash', 'write_flash_init_para', 'RFChannelSel', 'UartGetCmdLn', 'adc1_atten3_vol_get_for_special_modult_test', 'adc1_channel_map', 'adc2_channel_map', 'adc_check_for_module_by_gpio_out0', 'ate_adc_for_module', 'ate_rxdc_remain_check', 'bb_init', 'bt_bb_target_set', 'bt_bb_tx_cca_set', 'bt_testmode_init', 'bt_track_pll_cap', 'bt_tx_pwctrl_init', 'bt_txiq_cal', 'bt_txpwr_freq', 'bt_version_print', 'chip726_phyrom_version_num', 'chip_v7_set_chan', 'chip_v7_set_chan_offset', 'cmd_parse', 'dig_gpio_hang_up', 'dig_gpio_in', 'dig_gpio_out', 'enable_rtc_time_int', 'esp_ble_rx_func', 'esp_ble_tx_func', 'esp_rom_spiflash_erase_sector', 'esp_rom_spiflash_write', 'ets_delay_us', 'freq_offset_get_pwr', 'get_dc_value', 'get_iq_value', 'get_power_db', 'get_rf_freq_init', 'get_tone_sar_dout', 'gpio_output_set', 'internal_vol_test', 'intr_enable', 'le_master_test', 'meas_tone_pwr_db', 'noise_check_loop', 'pbus_print', 'pbus_rx_dco_cal', 'phy_11p_set', 'phy_bt_power_track', 'phy_cal_print', 'phy_chan_pwr_backoff', 'phy_close_rf', 'phy_current_level_set', 'phy_disable_low_rate', 'phy_enable_low_rate', 'phy_freq_mem_backup', 'phy_ftm_delay_cal', 'phy_get_adc_rand', 'phy_get_cca_cnt', 'phy_get_most_tpw', 'phy_get_noise_floor', 'phy_get_rf_cal_version', 'phy_get_romfunc_addr', 'phy_get_rssi', 'phy_get_vdd33', 'phy_i2c_check', 'phy_printf', 'phy_rfcal_data_check', 'phy_rx_gain_check', 'phy_set_11b_param', 'phy_set_cca_cnt', 'phy_set_freq', 'phy_set_most_tpw', 'phy_set_rate', 'phy_track_temp_debug', 'phy_txtone_start', 'phy_version_print', 'phy_wakeup_init', 'pocket_sar_power', 'pwdet_code_cal', 'ram1_wifi_set_tx_gain', 'ram2_rfpll_cap_correct', 'ram2_rfpll_cap_track', 'rc_cal', 'read_cmd', 'read_hw_noisefloor', 'register_chipv7_phy', 'register_chipv7_phy_init_param', 'rf_cal_data_backup', 'rf_init', 'rfcal_pwrctrl', 'rfcal_track', 'rfrx_sat_cal_init', 'rom1_bt_set_tx_gain', 'rom1_tsens_temp_read', 'rom1_wifi_tx_dig_gain', 'rom2_pll_cap_mem_update', 'rom2_ulp_ext_code_set', 'rom_bt_tx_dig_gain', 'rom_set_tx_gain_mem', 'rtc_clk_cal', 'rtc_time_us_to_slowclk', 'rtc_wdt_feed', 'rtc_wdt_init', 'rtc_wdt_unlock', 'rw_le_pq_slave_test', 'rx_11b_opt', 'rxdc_cal_flag_test', 'set_chan_freq_sw_start', 'set_rf_freq_offset', 'set_rtc_wdt_stg_act', 'set_rtc_wdt_stg_hold_len', 'set_rx_gain_table', 'set_rx_sense', 'slp_cnt_wakeup', 'spi_flash_read', 'start_tx_tone', 'start_tx_tone_step', 'stop_tx_tone', 'strcmp', 'target_power_backoff', 'tx_cap_init', 'tx_pwctrl_background', 'tx_pwctrl_init', 'tx_pwr_backoff', 'txcal_debuge_mode', 'txcal_work_mode', 'txdc_cal_init', 'txdc_cal_v70', 'txiq_cal_init', 'txpwr_offset', 'phyfun_slot_0', 'phyfun_slot_4', 'phyfun_slot_8', 'phyfun_slot_12', 'phyfun_slot_16', 'phyfun_slot_20', 'phyfun_slot_24', 'phyfun_slot_28', 'phyfun_slot_32', 'phyfun_slot_36', 'phyfun_slot_40', 'phyfun_slot_44', 'phyfun_slot_48', 'phyfun_slot_52', 'phyfun_slot_56', 'phyfun_slot_60', 'phyfun_slot_64', 'phyfun_slot_68', 'phyfun_slot_72', 'phyfun_slot_76', 'phyfun_slot_80', 'phyfun_slot_84', 'phyfun_slot_88', 'phyfun_slot_92', 'phyfun_slot_96', 'phyfun_slot_100', 'phyfun_slot_104', 'phyfun_slot_108', 'phyfun_slot_112', 'phyfun_slot_116', 'phyfun_slot_120', 'phyfun_slot_124', 'phyfun_slot_128', 'phyfun_slot_132', 'phyfun_slot_136', 'phyfun_slot_140', 'phyfun_slot_144', 'phyfun_slot_148', 'phyfun_slot_152', 'phyfun_slot_156', 'phyfun_slot_160', 'phyfun_slot_164', 'phyfun_slot_168', 'phyfun_slot_172', 'phyfun_slot_176', 'phyfun_slot_180', 'phyfun_slot_184', 'phyfun_slot_188', 'phyfun_slot_192', 'phyfun_slot_196', 'phyfun_slot_200', 'phyfun_slot_204', 'phyfun_slot_208', 'phyfun_slot_212', 'phyfun_slot_216', 'phyfun_slot_220', 'phyfun_slot_224', 'phyfun_slot_228', 'phyfun_slot_232', 'phyfun_slot_236', 'phyfun_slot_240', 'phyfun_slot_244', 'phyfun_slot_248', 'phyfun_slot_252', 'phyfun_slot_256', 'phyfun_slot_260', 'phyfun_slot_264', 'phyfun_slot_268', 'phyfun_slot_272', 'phyfun_slot_276', 'phyfun_slot_280', 'phyfun_slot_284', 'phyfun_slot_288', 'phyfun_slot_292', 'phyfun_slot_296', 'phyfun_slot_300', 'phyfun_slot_304', 'phyfun_slot_308', 'phyfun_slot_312', 'phyfun_slot_316', 'phyfun_slot_320', 'phyfun_slot_324', 'phyfun_slot_328', 'phyfun_slot_332', 'phyfun_slot_336', 'phyfun_slot_340', 'phyfun_slot_344', 'phyfun_slot_348', 'phyfun_slot_352', 'phyfun_slot_356', 'phyfun_slot_360', 'phyfun_slot_364', 'phyfun_slot_368', 'phyfun_slot_372', 'phyfun_slot_376', 'phyfun_slot_380', 'phyfun_slot_384', 'phyfun_slot_388', 'phyfun_slot_392', 'phyfun_slot_396', 'phyfun_slot_400', 'phyfun_slot_404', 'phyfun_slot_408', 'phyfun_slot_412', 'phyfun_slot_416', 'phyfun_slot_420', 'phyfun_slot_424', 'phyfun_slot_428', 'phyfun_slot_432', 'phyfun_slot_436', 'phyfun_slot_440', 'phyfun_slot_444', 'phyfun_slot_448', 'phyfun_slot_452', 'phyfun_slot_456', 'phyfun_slot_460', 'phyfun_slot_464', 'phyfun_slot_468', 'phyfun_slot_472', 'phyfun_slot_476', 'phyfun_slot_480', 'phyfun_slot_484', 'phyfun_slot_488', 'phyfun_slot_492', 'phyfun_slot_496', 'phyfun_slot_500', 'phyfun_slot_504', 'phyfun_slot_508', '__divsf3', '__eqsf2', '__extendsfdf2', '__floatunsisf', '__gesf2', '__gtsf2', '__lesf2', '__ltsf2', '__fixsfsi', '__floatsisf', '__mulsf3', '__addsf3', '__subsf3']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'PSDU0_OFFSET': (['.bss.PSDU0_OFFSET'], 5632, 4), 'PSDU1_OFFSET': (['.bss.PSDU1_OFFSET'], 5636, 4), 'PSDU2_OFFSET': (['.bss.PSDU2_OFFSET'], 5640, 4), 'PSDU3_OFFSET': (['.bss.PSDU3_OFFSET'], 5644, 4), 'RX_ampdu_buff0_buf': (['.bss.RX_ampdu_buff0_buf'], 65536, 16384), 'RX_ampdu_buff0_start': (['.bss.RX_ampdu_buff0_start'], 5648, 4), 'RX_ampdu_entry0_buf': (['.bss.RX_ampdu_entry0_buf'], 81920, 1200), 'RX_ampdu_entry0_start': (['.bss.RX_ampdu_entry0_start'], 5652, 4), 'RX_ampdu_entrysd0_buf': (['.bss.RX_ampdu_entrysd0_buf'], 83120, 400), 'RX_ampdu_entrysd0_start': (['.bss.RX_ampdu_entrysd0_start'], 5656, 4), 'RX_aplenbk': (['.bss.RX_aplenbk'], 83520, 576), 'RX_aplenbk_start': (['.bss.RX_aplenbk_start'], 5660, 4), 'RX_aplkbk': (['.bss.RX_aplkbk'], 84096, 1776), 'RX_aplkbk_start': (['.bss.RX_aplkbk_start'], 5664, 4), 'RX_bufflk': (['.bss.RX_bufflk'], 85872, 768), 'RX_bufflk_start': (['.bss.RX_bufflk_start'], 5668, 4), 'TXBUF_START': (['.bss.TXBUF_START'], 5672, 4), 'ack_ap_addr0': (['.bss.ack_ap_addr0'], 5676, 4), 'ack_ap_addr1': (['.bss.ack_ap_addr1'], 5680, 4), 'ack_tx_length': (['.bss.ack_tx_length'], 5684, 4), 'ack_tx_rate': (['.bss.ack_tx_rate'], 5688, 4), 'adaptive_test_en': (['.bss.adaptive_test_en'], 5692, 1), 'adc_dump_delay': (['.bss.adc_dump_delay'], 5696, 4), 'ate_gi_bit': (['.data.ate_gi_bit'], 5700, 4), 'ate_length': (['.data.ate_length'], 5704, 4), 'ate_rate': (['.data.ate_rate'], 5708, 4), 'bt_correct_power_bk': (['.bss.bt_correct_power_bk'], 5712, 1), 'btpwr_track_en_bk': (['.bss.btpwr_track_en_bk'], 5716, 1), 'dig_reg_cal': (['.data.dig_reg_cal'], 5720, 2), 'dig_reg_default': (['.data.dig_reg_default'], 5724, 2), 'dut_rx_test_num': (['.data.dut_rx_test_num'], 5728, 2), 'esp_rx_result': (['.bss.esp_rx_result'], 5732, 12), 'esp_rx_valid': (['.bss.esp_rx_valid'], 5744, 1), 'fcc_mode_flag': (['.bss.fcc_mode_flag'], 5748, 1), 'fcc_mode_sel': (['.bss.fcc_mode_sel'], 5752, 1), 'flash_clk': (['.data.flash_clk'], 5756, 4), 'flash_clk_drv': (['.data.flash_clk_drv'], 5760, 4), 'flash_data_drv': (['.data.flash_data_drv'], 5764, 4), 'flash_mode_sel': (['.data.flash_mode_sel'], 5768, 4), 'flash_test_enable': (['.bss.flash_test_enable'], 5772, 1), 'ini_gpio_val': (['.bss.ini_gpio_val'], 5776, 88), 'init_param_default': (['.data.init_param_default'], 5864, 128), 'intr_time_lo': (['.bss.intr_time_lo'], 5992, 4), 'lr_enable': (['.bss.lr_enable'], 5996, 1), 'mac_filter_en': (['.bss.mac_filter_en'], 6000, 1), 'module_test_freq': (['.data.module_test_freq'], 6004, 2), 'phy_tx_pwr_correct_en': (['.data.phy_tx_pwr_correct_en'], 6008, 1), 'phy_tx_pwr_print_en': (['.bss.phy_tx_pwr_print_en'], 6012, 1), 'phy_tx_pwr_track_en': (['.data.phy_tx_pwr_track_en'], 6016, 1), 'rssi_min_max_print': (['.bss.rssi_min_max_print'], 6020, 1), 'rx_2440_opt_en': (['.data.rx_2440_opt_en'], 6024, 1), 'rx_2440_opt_time': (['.bss.rx_2440_opt_time'], 6028, 4), 'rx_2440_print_en': (['.bss.rx_2440_print_en'], 6032, 1), 'rx_ack_num': (['.bss.rx_ack_num'], 6036, 2), 'short_gi_enable': (['.bss.short_gi_enable'], 6040, 4), 'short_log_en': (['.bss.short_log_en'], 6044, 1), 'target_power_init_bkup': (['.bss.target_power_init_bkup'], 6048, 14), 'temp_init_flag': (['.bss.temp_init_flag'], 6064, 1), 'test_pocket_type': (['.data.test_pocket_type'], 6068, 1), 'test_pwr_backoff': (['.bss.test_pwr_backoff'], 6072, 4), 'test_sta_mac': (['.data.test_sta_mac'], 6076, 6), 'test_tx_rate': (['.data.test_tx_rate'], 6084, 4), 'track_temp_code': (['.bss.track_temp_code'], 6088, 2), 'tx_cbw40m_en': (['.bss.tx_cbw40m_en'], 6092, 1), 'tx_contin_fcc_en': (['.bss.tx_contin_fcc_en'], 6096, 1), 'tx_force_pwr_en': (['.data.tx_force_pwr_en'], 6100, 1), 'tx_frame_delay_us': (['.data.tx_frame_delay_us'], 6104, 4), 'tx_frame_enable': (['.bss.tx_frame_enable'], 6108, 1), 'tx_frame_time': (['.bss.tx_frame_time'], 6112, 4), 'tx_pa_bb_gain': (['.bss.tx_pa_bb_gain'], 6116, 4), 'tx_pocket_num': (['.bss.tx_pocket_num'], 6120, 4), 'tx_queue': (['.bss.tx_queue'], 6124, 4), 'tx_reg_opt': (['.data.tx_reg_opt'], 6128, 1), 'tx_temp_time': (['.bss.tx_temp_time'], 6132, 4), 'txbuffer': (['.bss.txbuffer'], 86640, 20480), 'txpwr_correct_en_bk': (['.bss.txpwr_correct_en_bk'], 6136, 1), 'txpwr_track_en_bk': (['.bss.txpwr_track_en_bk'], 6140, 1), 'txtone_enable': (['.bss.txtone_enable'], 6144, 1), 'wifi_cal_power_bkup': (['.bss.wifi_cal_power_bkup'], 6148, 1), 'wifi_correct_power_bk': (['.bss.wifi_correct_power_bk'], 6152, 1), 'wifi_pwctrl_atten_bkup': (['.bss.wifi_pwctrl_atten_bkup'], 6156, 3), 'chip7_phy_init_ctrl': ([], 6160, 4), 'freq_rx_cal_en': ([], 6164, 4), 'g_phyFuns': ([], 6168, 4), 'phy_param': ([], 107120, 844), 'wifi_ht20': ([], 6172, 4), 'wifi_ht40': ([], 6176, 4)}

ARITY = {
    "le_master_test": 5,  # the C definition takes five; retail run_rftest_case sets a4 (arity sweep (verifier-audit-02/arity))
    "phy_printf": 0,
    "ets_printf": 0,
    "printf": 0,
    "puts": 0,
    "putchar": 0,
    "phy_enter_critical": 0,
    "phy_exit_critical": 0,
    "spi_flash_op": 0,
    "spi_flash_attach": 0,
    "GetStopCmd": 0,
    "esp_phy_getstopcmd": 0,
    "bb_init": 0,
    "bt_version_print": 0,
    "bt_testmode_init": 0,
    "bt_tx_pwctrl_init": 0,
    "bt_txiq_cal": 0,
    "bt_track_pll_cap": 0,
    "enable_rtc_time_int": 1,  # retail phy_timer_intr_init sets a0 (arity sweep (verifier-audit-02/arity))
    "ets_delay_us": 1,
    "flash_test_run": 1,
    "read_cmd": 1,
    "check_noise_floor1": 0,
    "tx_a_frame": 1,
    # Callees whose upper argument registers are dead (the pinned bodies never read them;
    # case_search.py cases showed retail and C leaving different values there):
    # sampledeal(x) reads a0 only; get_rx_freq_local overwrites a0 with get_rxctrl_addr(),
    # which takes no arguments; tx_data_frame keeps a0 and calls Plcp0AddrGet(10), which
    # reads a0 only; rom1_tsens_temp_read -> phy_get_tsens_value -> tsens_temp_read1 sets
    # a0..a2 before any use; g_phyFuns[4] is called with no argument set up (adctrig
    # +0x2aa); g_phyFuns[64] is the one-argument magnitude helper (bt_pbus_rx_dco_cal).
    "sampledeal": 1,
    "get_rx_freq_local": 0,
    "tx_data_frame": 1,
    "rom1_tsens_temp_read": 0,
    "phyfun_slot_16": 0,
    "phyfun_slot_256": 1,
    "target_power_backoff": 1,  # stores a0, then sets a1 itself (li a1,0) before its calls
    # ram2_rfpll_cap_track(uint32_t) (catalog.py): both librftest sites (test_tx_frame
    # +0x1ba, phy_timer_funs_test +0x14) set a0 only, so a1 was whatever the caller left
    # there and differed between retail and a correct C (rftest3).
    "ram2_rfpll_cap_track": 1,
    # dig_gpio_in(pin): ESP_TEST_GPIO +0xf6 sets a0 only (mv a0,s0); run_rftest_case +0x23d4
    # passes zext.b(W(0)) in a0 and keeps W(0) in a1 only to save it at 24(sp) (rftest3).
    "dig_gpio_in": 1,
}


# Argument registers recorded per call beyond the default 2 (phy-fix2, 2026-11-29).
# phy_call_arity.py --family wave52 --archive librftest.a lists the a-registers live at each
# retail call site; for a named callee the count is capped by its recovered prototype
# (catalog.py), a g_phyFuns slot keeps the live count, and a callee with more than eight
# parameters whose sites fill a0..a7 records its stack arguments too.  Each value is the
# maximum over librftest's call sites.  A g_phyFuns slot is listed only when
# wave43_callbacks.PAYLOAD_ARITY has it (hand-checked against the ROM prototypes; the
# linear scan over-counts at some librftest sites: slot 460, pbus_force_test, takes 3), and
# then with that count, or is slot 268 (dc_iq_est(mode, n, out): three, the out pointer
# recorded as "SP").  fill_tx_frame takes 17 (eight registers and nine stack words: both
# retail callers, FillTxPacket and fill_txdataframe, store sp+0..32 before the call, and
# its body reads them; catalog.py's prototype lists only the eight registers), and
# FillTxPacket takes 12 (eight registers; its body loads sp+0..12 at entry, 64..76 after
# its 64-byte frame).  adctrig takes 9 (rftest3: its body reads a6, a7 and the stack word
# at 0(sp) as the second tone value, the dwell and the dump delay; get_rx_buffer1 passes
# li a6,0; li a7,0; sw zero,0(sp)).  ARITY above
# still wins (registers proven dead).
# Until this table the fixture compared only a0/a1 of these calls, so a wrong third..
# twelfth argument (a frame length, a rate, a gain, a tone attenuation) was never seen.
PAYLOAD_ARITY = {
    'FillTxPacket': 12, 'WifiTxStart': 6, 'adc2_channel_map': 6,
    'adc_check_for_module_by_gpio_out0': 4, 'adctrig': 9, 'ate_txframe_dut': 5,
    'bt_bb_tx_cca_set': 10, 'bt_tx_tone': 3, 'cmd_parse': 4, 'dc_iq_est_test': 4,
    'dig_gpio_out': 3, 'esp_rom_spiflash_erase_sector': 3, 'esp_rom_spiflash_write': 3,
    'esp_txrx_test': 8, 'fill_tx_frame': 17, 'fill_txbeacon': 5, 'fill_txdataframe': 7,
    'flash_test_init': 4, 'force_ble_tx_gain': 4, 'force_iq_set': 4, 'force_rx_gain': 3,
    'force_tx_gain': 4, 'freq_offset_get_pwr': 6, 'get_iq_value': 3, 'gpio_output_set': 4,
    'le_master_test': 4, 'meas_tone_pwr_db': 3, 'pbus_rx_dco_cal': 5, 'phy_rfcal_data_check': 4,
    'phy_txtone_start': 3, 'phyfun_slot_268': 3, 'phyfun_slot_28': 3, 'phyfun_slot_428': 3,
    'phyfun_slot_436': 4, 'phyfun_slot_440': 5, 'phyfun_slot_444': 6, 'phyfun_slot_460': 3,
    'register_chipv7_phy': 3, 'remove_11b_4p8G_spur': 3,
    'rf_freq_debug': 7, 'rfcal_pwrctrl': 8, 'rfrx_sat_cal_init': 4, 'rom_set_tx_gain_mem': 6,
    'rtc_time_us_to_slowclk': 3, 'rw_le_pq_slave_test': 4, 'set_chan_freq_sw_start': 3,
    'set_pbus_mem_debug': 8, 'spi_flash_read': 3, 'start_tx_tone': 6, 'start_tx_tone_step': 6,
    'test_tx_frame': 6, 'test_txtone_pwr': 4, 'timers_wdt_init': 3, 'tx_ack_init': 6,
    'tx_ack_start': 5, 'tx_ack_test': 8, 'tx_pwr_backoff': 4, 'txdc_cal_init': 4,
}


def stub_asm(selected):
    lines = ['.section .wave52_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w52_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv_mod):
    # Opt-in per-call hooks (phy_hooks.py: argument snapshots, out-parameter writes and
    # per-call returns), as wave43/wave44 have them; a no-op unless the case wrote
    # phy_hooks.HOOK_MAGIC at arena + 0x3400 (free in this layout: the argument buffers
    # end at arena + 0x3100).
    regs = [cpu.reg_read(r) for r in _HOOK_AREGS]
    snaps = phy_hooks.snapshots(cpu, arena, CALLBACKS, callback, regs)
    _observe(machine, callback, arena, cpu, rv_mod)
    machine.band_calls.extend(snaps)
    phy_hooks.after_callback(cpu, arena, CALLBACKS, callback, regs)


def _observe(machine, callback, arena, cpu, rv_mod):
    if callback in ("phy_printf", "ets_printf", "printf", "puts", "putchar", "wifi_log"):
        # Console output is what an RF test command produces (the host tool parses it), so it
        # is compared as wave43 does: the format text and the arguments it consumes (%s by
        # content), puts by its string, putchar by its byte (phy-fix2; it used to be the
        # callback name only).
        if callback in ("phy_printf", "ets_printf", "printf"):
            w43.record_print_call(machine, "phy_printf", cpu)
            machine.band_calls[-1] = (callback, *machine.band_calls[-1][1:])
        elif callback == "puts":
            machine.band_calls.append((callback, w43._cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A0))))
        elif callback == "putchar":
            machine.band_calls.append((callback, cpu.reg_read(rv.UC_RISCV_REG_A0) & 0xff))
        else:
            machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if callback in ('__divsf3', '__eqsf2', '__extendsfdf2', '__floatunsisf', '__gesf2', '__gtsf2', '__lesf2', '__ltsf2', '__fixsfsi', '__floatsisf', '__mulsf3', '__addsf3', '__subsf3'):
        f0 = struct.unpack("<f", struct.pack("<I", a0 & 0xffffffff))[0]
        f1 = struct.unpack("<f", struct.pack("<I", a1 & 0xffffffff))[0]
        if callback == "__floatunsisf":
            res = struct.unpack("<I", struct.pack("<f", float(a0 & 0xffffffff)))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == "__floatsisf":
            s0 = a0 - 0x100000000 if (a0 & 0x80000000) else a0
            res = struct.unpack("<I", struct.pack("<f", float(s0)))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == "__fixsfsi":
            val = int(f0) if abs(f0) < 2e9 else 0
            cpu.reg_write(rv.UC_RISCV_REG_A0, val & 0xffffffff)
        elif callback == "__divsf3":
            val = (f0 / f1) if f1 != 0.0 else 0.0
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack("<I", struct.pack("<f", val))[0])
        elif callback == "__mulsf3":
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack("<I", struct.pack("<f", f0 * f1))[0])
        elif callback == "__addsf3":
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack("<I", struct.pack("<f", f0 + f1))[0])
        elif callback == "__subsf3":
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack("<I", struct.pack("<f", f0 - f1))[0])
        elif callback == "__extendsfdf2":
            lo, hi = struct.unpack("<II", struct.pack("<d", float(f0)))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        else:
            c = -1 if f0 < f1 else (1 if f0 > f1 else 0)
            cpu.reg_write(rv.UC_RISCV_REG_A0, c & 0xffffffff)
        return
    if callback in ("GetStopCmd", "esp_phy_getstopcmd", "UartGetCmdLn"):
        if sum(1 for c in machine.band_calls if c[0] == callback) >= 2:
            base = _u32(cpu, RET_MAP[callback])
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0 if base else 1)
            return
    if callback in ("mac_buffer_get", "get_rxctrl_addr", "phyfun_slot_260", "fill_txaddr", "fill_txdataframe") or callback.endswith("AddrGet"):
        if callback.endswith("AddrGet"):
            # The queue/rate code selects the register (phy-fix2: it was not recorded, so a
            # body asking for the wrong queue's registers matched retail).
            machine.band_calls.append((callback, a0))
        elif callback == "phyfun_slot_260":
            # g_phyFuns[65], the correlator start (rftest3): every librftest caller passes
            # (mode, mask/length) in a0/a1 (rxiq_get_pwr's 1 << n, get_iq_est_pwr's 0x1fff,
            # phy_corr_pwr_sum's 4095), and the call was not recorded at all.
            machine.band_calls.append((callback, *["SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r)
                                                   for r in (a0, a1)]))
        elif callback == "fill_txdataframe":
            # Its arguments (frame type, length, header words, out pointers) were not
            # recorded either (phy-fix2); PAYLOAD_ARITY gives the count.
            n = PAYLOAD_ARITY[callback]
            regs = [a0, a1, a2, a3] + [cpu.reg_read(r) for r in _UPPER_AREGS]
            regs = ["SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r)
                    for r in regs[:n]]
            machine.band_calls.append((callback, *regs))
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x2f80)
        return
    if callback == "phyfun_slot_288":
        n = ARITY.get(callback, 2)
        regs = [a0, a1, a2, a3][:n]
        regs = ["SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r) for r in regs]
        machine.band_calls.append((callback, *regs))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]) % 6)
        return
    if callback in ("burnin_test_func", "flash_test_run", "test_tx_frame", "read_hw_noisefloor"):
        if sum(1 for c in machine.band_calls if c[0] == callback) >= 2:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
            return
    n = ARITY[callback] if callback in ARITY else max(2, PAYLOAD_ARITY.get(callback, 0))
    regs = [a0, a1, a2, a3] + [cpu.reg_read(r) for r in _UPPER_AREGS]
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    regs = (regs + [_u32(cpu, sp + 4 * k) for k in range(max(0, n - 8))])[:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r) for r in regs]
    if callback == "strcmp" and regs[1] == "RODATA":
        # The command literal a dispatcher compares against (string-audit-claude): the
        # stub's result is scripted per call, so a body comparing the wrong literal took
        # retail's path; run_rftest_case compared "%s,0x%x,0x%x,%d,%d\n" where retail
        # compares "set_ble_tx_gain".
        regs[1] = ("RODATA", w43._cstr(cpu, a1))
    machine.band_calls.append((callback, *regs))
    ret_map = getattr(machine, "ret_by_cb", None)
    if ret_map and callback in ret_map:
        # Searched cases (case_search.py) may give one callee a per-call result sequence,
        # e.g. strcmp results consistent with one command string.
        v = ret_map[callback]
        if isinstance(v, list):
            k = sum(1 for c in machine.band_calls if c[0] == callback) - 1
            v = v[k] if k < len(v) else v[-1]
        cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xffffffff)
    elif callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
