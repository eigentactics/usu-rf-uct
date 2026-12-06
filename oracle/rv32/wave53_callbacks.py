# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 53 callback stubs and data layout for libbttestmode.a (217 functions across 8 members)."""
try:
    from image_addrs import is_image_addr
except ModuleNotFoundError:  # loaded by path (runpy, build-wifi-archive.py): rv32-capacity not on sys.path
    import importlib.util as _ilu, pathlib as _ipl
    _ispec = _ilu.spec_from_file_location("image_addrs", _ipl.Path(__file__).resolve().with_name("image_addrs.py"))
    _imod = _ilu.module_from_spec(_ispec); _ispec.loader.exec_module(_imod)
    is_image_addr = _imod.is_image_addr
try:
    from gret import word as _gret_word  # distinct-return pass (gret.py); main pass: the default
except ModuleNotFoundError:  # loaded by path: rv32-capacity not on sys.path
    import importlib.util as _ilu, pathlib as _ipl
    _gspec = _ilu.spec_from_file_location("gret", _ipl.Path(__file__).resolve().with_name("gret.py"))
    _gmod = _ilu.module_from_spec(_gspec); _gspec.loader.exec_module(_gmod)
    _gret_word = _gmod.word
import struct
from unicorn import riscv_const as rv

import wave43_callbacks as w43

_UPPER_AREGS = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(4, 8)]

CALLBACK_BASE = 0x2B000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['__start_toggle', '__toggle_service', 'ble_chan_trans', 'ble_chan_trans_to_normal', 'ble_get_mdata', 'ble_get_payload', 'ble_pll_track_refesh', 'ble_xtal_freq_cal', 'bt_dut_test', 'bt_pll_track_debug', 'bt_pll_track_start', 'bt_testmode_init', 'bt_version_print', 'cali_phase_match_p', 'cmd_polling_attach', 'cmd_polling_dettach', 'cmd_polling_handler', 'cmd_polling_start', 'cmd_polling_test', 'cmd_polling_test0', 'cmd_polling_test1', 'cmd_polling_test2', 'cmd_polling_test3', 'esp_ble_rx_func', 'esp_ble_tx_func', 'esp_get_lerx_result', 'fcc_le_v9_tx', 'fcc_le_v9_tx_hoope', 'fcc_le_v9_tx_syncw', 'interrupt_handler_set_wrapper', 'interrupt_off_wrapper', 'interrupt_on_wrapper', 'interrupt_set_wrapper', 'intr_matrix_route_wrap', 'le_master_test', 'pbus_debug_print', 'prbs9_gen', 'rf_rw_v9_bt_disable', 'rf_rw_v9_bt_enable', 'rf_rw_v9_bt_init', 'rf_rw_v9_le_disable', 'rf_rw_v9_le_enable', 'rf_rw_v9_le_init', 'run_bt_testmode_case', 'rw_bb_tx_refesh', 'rw_bch_gen', 'rw_ble_CS_init', 'rw_ble_adv_txptr_init', 'rw_ble_con_txptr_init', 'rw_ble_dtm_rxptr_init', 'rw_ble_dtm_txptr_init', 'rw_ble_init_rx_descryptor', 'rw_ble_pq_get_ScanA', 'rw_ble_pq_get_TMDA', 'rw_ble_rx_status_print', 'rw_ble_rxptr_init', 'rw_ble_scan_rxptr_init', 'rw_ble_scan_txptr_init', 'rw_ble_write_buf', 'rw_bt_v9_cs_set_freq', 'rw_bt_v9_cs_set_txdesc', 'rw_bt_v9_cs_set_txpwr', 'rw_bt_v9_em_clean', 'rw_bt_v9_error_print', 'rw_bt_v9_fill_FHS_buf', 'rw_bt_v9_fill_eir_buf', 'rw_bt_v9_frm_refresh', 'rw_bt_v9_frm_refresh_check_rx', 'rw_bt_v9_frm_refresh_only', 'rw_bt_v9_get_FHS_clkn', 'rw_bt_v9_get_clkn', 'rw_bt_v9_get_rxdone', 'rw_bt_v9_get_status_et', 'rw_bt_v9_init_rx_descryptor', 'rw_bt_v9_init_tx_descriptor', 'rw_bt_v9_init_tx_descriptor_dh1or2dh1_test', 'rw_bt_v9_init_tx_descriptor_dh3or3dh3_test', 'rw_bt_v9_init_tx_descriptor_dm1_test', 'rw_bt_v9_kick_start', 'rw_bt_v9_prep_cs', 'rw_bt_v9_prep_et', 'rw_bt_v9_rx', 'rw_bt_v9_rx_head_get', 'rw_bt_v9_rx_per_ulap', 'rw_bt_v9_rx_prbs9_status', 'rw_bt_v9_rx_refresh', 'rw_bt_v9_rx_rssi_get', 'rw_bt_v9_rx_status_print', 'rw_bt_v9_rx_status_print_', 'rw_bt_v9_rxstat_unpack', 'rw_bt_v9_set_currentrxdescptr', 'rw_bt_v9_set_etptr', 'rw_bt_v9_set_finestp_et', 'rw_bt_v9_set_rawstp_et', 'rw_bt_v9_set_rxundone', 'rw_bt_v9_set_status_et', 'rw_bt_v9_tx', 'rw_bt_v9_wait_4_kick_start', 'rw_byte_addr_inc', 'rw_cca_fifo_print', 'rw_evt_refresh', 'rw_evt_refresh_check_rx', 'rw_evtcntl_fsm_print', 'rw_evtcntladv_fsm_print', 'rw_evtschdl_fsm_print', 'rw_evtv9_cntl_fsm_print', 'rw_evtv9_coex_print', 'rw_evtv9_mgmt_fsm_print', 'rw_evtv9_pkt_fsm_print', 'rw_evtv9_schdl_fsm_print', 'rw_evtv9_tx_fsm_print', 'rw_fill_adv_buf', 'rw_fill_scanrsp_buf', 'rw_frmv9_cntl_fsm_print', 'rw_frmv9_mgmt_fsm_print', 'rw_frmv9_pktc_fsm_print', 'rw_frmv9_schdl_fsm_print', 'rw_init_tx_descriptor', 'rw_le_cs_set_freq', 'rw_le_cs_set_txdesc', 'rw_le_cs_set_txpwr', 'rw_le_error_print', 'rw_le_et_init', 'rw_le_et_on_mask', 'rw_le_init_cs', 'rw_le_init_rx_descryptor', 'rw_le_init_tx_descriptor', 'rw_le_pq_ET_init', 'rw_le_pq_adv_evt', 'rw_le_pq_adv_evt_refresh', 'rw_le_pq_conm_refresh', 'rw_le_pq_conmst_evt', 'rw_le_pq_cons_refresh', 'rw_le_pq_dtm_rxevt_refresh', 'rw_le_pq_dtm_txevt_refresh', 'rw_le_pq_get_payload', 'rw_le_pq_master_refresh', 'rw_le_pq_master_test', 'rw_le_pq_scan_evt', 'rw_le_pq_scan_evt_refresh', 'rw_le_pq_slave_test', 'rw_le_pq_testmode_rxevt', 'rw_le_pq_testmode_txevt', 'rw_le_pq_wait_idle', 'rw_le_rx_status_print', 'rw_le_rxdone', 'rw_le_rxstat_unpack', 'rw_le_rxundone', 'rw_le_set_current_rxdecriptor', 'rw_le_set_dbaddr', 'rw_le_txpwr_toggle_test', 'rw_le_v9_adv', 'rw_le_v9_adv_init', 'rw_le_v9_adv_polling', 'rw_le_v9_adv_polling_stop', 'rw_le_v9_adv_scan', 'rw_le_v9_adv_service', 'rw_le_v9_adv_service_polling', 'rw_le_v9_adv_service_stop', 'rw_le_v9_adv_test_init', 'rw_le_v9_advscan_init', 'rw_le_v9_cs_set_freq', 'rw_le_v9_cs_set_txdesc', 'rw_le_v9_cs_set_txpwr', 'rw_le_v9_em_clean', 'rw_le_v9_error_print', 'rw_le_v9_evt_refresh', 'rw_le_v9_evt_refresh_check_rx', 'rw_le_v9_evt_refresh_only', 'rw_le_v9_evt_refresh_scan', 'rw_le_v9_get_clkn', 'rw_le_v9_get_rxdone', 'rw_le_v9_get_status_et', 'rw_le_v9_init_rx_descryptor', 'rw_le_v9_init_tx_descriptor_old', 'rw_le_v9_kick_start', 'rw_le_v9_prep_cs', 'rw_le_v9_prep_et', 'rw_le_v9_rx_per_syncw_init', 'rw_le_v9_rx_per_syncw_polling', 'rw_le_v9_rx_per_syncw_polling_stop', 'rw_le_v9_rx_per_syncw_service_polling', 'rw_le_v9_rx_phyinfo', 'rw_le_v9_rx_status_print', 'rw_le_v9_rxstat_unpack_adv', 'rw_le_v9_set_currentrxdescptr', 'rw_le_v9_set_dbaddr', 'rw_le_v9_set_etptr', 'rw_le_v9_set_finestp_et', 'rw_le_v9_set_rawstp_et', 'rw_le_v9_set_rxundone', 'rw_le_v9_set_status_et', 'rw_le_v9_testmode_rx', 'rw_le_v9_testmode_rx_init', 'rw_le_v9_testmode_tx', 'rw_le_v9_testmode_tx_init', 'rw_le_v9_wait_4_kick_start', 'rw_pktcntl_fsm_print', 'rw_rx_st_fsm_print', 'rw_tx_itf_fsm_print', 'rw_v9_init_em_radio_table', 'rx_cal_print_data', 'sdt_feed', 'sw_cca_test', 't0_start_toggle', 't0_toggle_force_wifi_v2', 't0_toggle_service', 't1_start_toggle', 't1_toggle_refresh_rw_le_check_rx_v9', 't1_toggle_refresh_rw_v9', 't1_toggle_service', 'timer_stop', 'timer_tb', 'wdt_init', 'wifi_pti_toggle_service_polling', 'wifi_pti_toggle_start', 'wifi_pti_toggle_stop', 'GetStopCmd', 'bt_bb_tx_cca_set', 'bt_bb_v2_init_cmplx', 'bt_bb_v2_version', 'bt_track_pll_cap', 'coex_pti_v2', 'esprv_intc_int_disable', 'esprv_intc_int_enable', 'esprv_intc_int_set_priority', 'esprv_intc_int_set_type', 'ets_delay_us', 'force_coex_timer0_wifi_pti_v2', 'force_coex_timer0_wifi_v2', 'force_rx_gain', 'intr_handler_set', 'mac_write', 'phy_corr_pwr_sum', 'phy_printf', 'phy_set_freq', 'read_macaddr_from_otp', 'rom_phy_bbpll_cal', 'phyfun_slot_0', 'phyfun_slot_4', 'phyfun_slot_8', 'phyfun_slot_12', 'phyfun_slot_16', 'phyfun_slot_20', 'phyfun_slot_24', 'phyfun_slot_28', 'phyfun_slot_32', 'phyfun_slot_36', 'phyfun_slot_40', 'phyfun_slot_44', 'phyfun_slot_48', 'phyfun_slot_52', 'phyfun_slot_56', 'phyfun_slot_60', 'phyfun_slot_64', 'phyfun_slot_68', 'phyfun_slot_72', 'phyfun_slot_76', 'phyfun_slot_80', 'phyfun_slot_84', 'phyfun_slot_88', 'phyfun_slot_92', 'phyfun_slot_96', 'phyfun_slot_100', 'phyfun_slot_104', 'phyfun_slot_108', 'phyfun_slot_112', 'phyfun_slot_116', 'phyfun_slot_120', 'phyfun_slot_124', 'phyfun_slot_128', 'phyfun_slot_132', 'phyfun_slot_136', 'phyfun_slot_140', 'phyfun_slot_144', 'phyfun_slot_148', 'phyfun_slot_152', 'phyfun_slot_156', 'phyfun_slot_160', 'phyfun_slot_164', 'phyfun_slot_168', 'phyfun_slot_172', 'phyfun_slot_176', 'phyfun_slot_180', 'phyfun_slot_184', 'phyfun_slot_188', 'phyfun_slot_192', 'phyfun_slot_196', 'phyfun_slot_200', 'phyfun_slot_204', 'phyfun_slot_208', 'phyfun_slot_212', 'phyfun_slot_216', 'phyfun_slot_220', 'phyfun_slot_224', 'phyfun_slot_228', 'phyfun_slot_232', 'phyfun_slot_236', 'phyfun_slot_240', 'phyfun_slot_244', 'phyfun_slot_248', 'phyfun_slot_252', 'phyfun_slot_256', 'phyfun_slot_260', 'phyfun_slot_264', 'phyfun_slot_268', 'phyfun_slot_272', 'phyfun_slot_276', 'phyfun_slot_280', 'phyfun_slot_284', 'phyfun_slot_288', 'phyfun_slot_292', 'phyfun_slot_296', 'phyfun_slot_300', 'phyfun_slot_304', 'phyfun_slot_308', 'phyfun_slot_312', 'phyfun_slot_316', 'phyfun_slot_320', 'phyfun_slot_324', 'phyfun_slot_328', 'phyfun_slot_332', 'phyfun_slot_336', 'phyfun_slot_340', 'phyfun_slot_344', 'phyfun_slot_348', 'phyfun_slot_352', 'phyfun_slot_356', 'phyfun_slot_360', 'phyfun_slot_364', 'phyfun_slot_368', 'phyfun_slot_372', 'phyfun_slot_376', 'phyfun_slot_380', 'phyfun_slot_384', 'phyfun_slot_388', 'phyfun_slot_392', 'phyfun_slot_396', 'phyfun_slot_400', 'phyfun_slot_404', 'phyfun_slot_408', 'phyfun_slot_412', 'phyfun_slot_416', 'phyfun_slot_420', 'phyfun_slot_424', 'phyfun_slot_428', 'phyfun_slot_432', 'phyfun_slot_436', 'phyfun_slot_440', 'phyfun_slot_444', 'phyfun_slot_448', 'phyfun_slot_452', 'phyfun_slot_456', 'phyfun_slot_460', 'phyfun_slot_464', 'phyfun_slot_468', 'phyfun_slot_472', 'phyfun_slot_476', 'phyfun_slot_480', 'phyfun_slot_484', 'phyfun_slot_488', 'phyfun_slot_492', 'phyfun_slot_496', 'phyfun_slot_500', 'phyfun_slot_504', 'phyfun_slot_508', 'strcmp', '__divsf3', '__eqsf2', '__extendsfdf2', '__floatunsisf', '__gesf2', '__gtsf2', '__lesf2', '__ltsf2', '__fixsfsi', '__floatsisf', '__mulsf3', '__addsf3', '__subsf3']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'ADV_payload': (['.data.ADV_payload'], 5632, 24), 'Lastdata': (['.data.Lastdata'], 5656, 8), 'PRBS9': (['.bss.PRBS9'], 65536, 1028), 'SCAN_RSP_payload': (['.data.SCAN_RSP_payload'], 5664, 20), 'ST_TEST': (['.bss.ST_TEST'], 5684, 4), 'ScanA': (['.bss.ScanA'], 5688, 6), 'adv_end': (['.bss.adv_end'], 5696, 4), 'adv_payload': (['.data.adv_payload'], 5700, 24), 'adv_rsp_flag': (['.bss.adv_rsp_flag'], 5724, 4), 'arga': (['.bss.arga'], 5728, 8), 'argb': (['.bss.argb'], 5736, 8), 'ate_event_time': (['.bss.ate_event_time'], 5744, 4), 'ate_rxsuc_time': (['.bss.ate_rxsuc_time'], 5748, 4), 'ate_slave_time': (['.bss.ate_slave_time'], 5752, 4), 'bt_error_data_last_v9': (['.bss.bt_error_data_last_v9'], 5756, 4), 'bt_error_print_start_v9': (['.bss.bt_error_print_start_v9'], 5760, 4), 'bt_error_reset': (['.bss.bt_error_reset'], 5764, 4), 'bt_tx_num': (['.bss.bt_tx_num'], 5768, 4), 'cmd_queue': (['.bss.cmd_queue'], 66564, 512), 'coex_data_last_v9': (['.bss.coex_data_last_v9'], 5772, 4), 'coex_print_start_v9': (['.bss.coex_print_start_v9'], 5776, 4), 'cp_polling': (['.bss.cp_polling'], 5780, 4), 'crc_ep_polling': (['.bss.crc_ep_polling'], 5784, 4), 'div_adc_data': (['.data.div_adc_data'], 5788, 3), 'dreg_1p1_data': (['.data.dreg_1p1_data'], 5792, 3), 'eir_payload': (['.data.eir_payload'], 5796, 20), 'evt_refresh_ind': (['.bss.evt_refresh_ind'], 5816, 4), 'evt_refresh_ind_v9': (['.bss.evt_refresh_ind_v9'], 5820, 4), 'evtcntl_6_repeat': (['.bss.evtcntl_6_repeat'], 5824, 4), 'evtcntl_fsm_data_last': (['.bss.evtcntl_fsm_data_last'], 5828, 4), 'evtcntl_fsm_data_last_v9': (['.bss.evtcntl_fsm_data_last_v9'], 5832, 4), 'evtcntl_fsm_print_start': (['.bss.evtcntl_fsm_print_start'], 5836, 4), 'evtcntl_fsm_print_start_v9': (['.bss.evtcntl_fsm_print_start_v9'], 5840, 4), 'evtcntladv_fsm_data_last': (['.bss.evtcntladv_fsm_data_last'], 5844, 4), 'evtcntladv_fsm_print_start': (['.bss.evtcntladv_fsm_print_start'], 5848, 4), 'evtmgmt_fsm_data_last_v9': (['.bss.evtmgmt_fsm_data_last_v9'], 5852, 4), 'evtmgmt_fsm_print_start_v9': (['.bss.evtmgmt_fsm_print_start_v9'], 5856, 4), 'evtschdl_fsm_data_last': (['.bss.evtschdl_fsm_data_last'], 5860, 4), 'evtschdl_fsm_data_last_v9': (['.bss.evtschdl_fsm_data_last_v9'], 5864, 4), 'evtschdl_fsm_print_start': (['.bss.evtschdl_fsm_print_start'], 5868, 4), 'evtschdl_fsm_print_start_v9': (['.bss.evtschdl_fsm_print_start_v9'], 5872, 4), 'force_w_on': (['.bss.force_w_on'], 5876, 4), 'freq_hop_scan': (['.bss.freq_hop_scan'], 5880, 4), 'freq_rx_cal_en': (['.data.freq_rx_cal_en'], 5884, 1), 'freq_sweep': (['.bss.freq_sweep'], 5888, 4), 'freq_sweep_scan': (['.bss.freq_sweep_scan'], 5892, 4), 'frm_refresh_ind_v9': (['.bss.frm_refresh_ind_v9'], 5896, 4), 'frmcntl_fsm_data_last_v9': (['.bss.frmcntl_fsm_data_last_v9'], 5900, 4), 'frmcntl_fsm_print_start_v9': (['.bss.frmcntl_fsm_print_start_v9'], 5904, 4), 'frmmgmt_fsm_data_last_v9': (['.bss.frmmgmt_fsm_data_last_v9'], 5908, 4), 'frmmgmt_fsm_print_start_v9': (['.bss.frmmgmt_fsm_print_start_v9'], 5912, 4), 'frmschdl_fsm_data_last_v9': (['.bss.frmschdl_fsm_data_last_v9'], 5916, 4), 'frmschdl_fsm_print_start_v9': (['.bss.frmschdl_fsm_print_start_v9'], 5920, 4), 'hec_ep_polling': (['.bss.hec_ep_polling'], 5924, 4), 'le_error_data_last': (['.bss.le_error_data_last'], 5928, 4), 'le_error_data_last_v9': (['.bss.le_error_data_last_v9'], 5932, 4), 'le_error_print_start': (['.bss.le_error_print_start'], 5936, 4), 'le_error_print_start_v9': (['.bss.le_error_print_start_v9'], 5940, 4), 'len_ep_polling': (['.bss.len_ep_polling'], 5944, 4), 'lerx_result': (['.bss.lerx_result'], 5948, 16), 'lerx_valid': (['.bss.lerx_valid'], 5964, 1), 'mdata': (['.bss.mdata'], 5968, 8), 'mic_ep_polling': (['.bss.mic_ep_polling'], 5976, 4), 'ml1data': (['.bss.ml1data'], 5980, 8), 'mldata': (['.bss.mldata'], 5988, 8), 'my_samp': (['.bss.my_samp'], 5996, 8), 'nesn_ep_polling': (['.bss.nesn_ep_polling'], 6004, 4), 'pkt_fsm_data_last_v9': (['.bss.pkt_fsm_data_last_v9'], 6008, 4), 'pkt_fsm_print_start_v9': (['.bss.pkt_fsm_print_start_v9'], 6012, 4), 'pktc_fsm_data_last_v9': (['.bss.pktc_fsm_data_last_v9'], 6016, 4), 'pktc_fsm_print_start_v9': (['.bss.pktc_fsm_print_start_v9'], 6020, 4), 'pktcntl_fsm_data_last': (['.bss.pktcntl_fsm_data_last'], 6024, 4), 'pktcntl_fsm_print_start': (['.bss.pktcntl_fsm_print_start'], 6028, 4), 'priv_ep_polling': (['.bss.priv_ep_polling'], 6032, 4), 'rx_cal_flag': (['.bss.rx_cal_flag'], 6036, 3), 'rx_st_data_last_v9': (['.bss.rx_st_data_last_v9'], 6040, 4), 'rx_st_print_start_v9': (['.bss.rx_st_print_start_v9'], 6044, 4), 'scan_rsp_payload': (['.data.scan_rsp_payload'], 6048, 20), 'scana': (['.bss.scana'], 6068, 8), 'sdata': (['.bss.sdata'], 6076, 8), 'sn_ep_polling': (['.bss.sn_ep_polling'], 6084, 4), 't_force_wifi': (['.bss.t_force_wifi'], 6088, 4), 'time_ep_polling': (['.bss.time_ep_polling'], 6092, 4), 'timer0_wifi_pti_high': (['.data.timer0_wifi_pti_high'], 6096, 4), 'timer0_wifi_pti_low': (['.bss.timer0_wifi_pti_low'], 6100, 4), 'tmda': (['.bss.tmda'], 6104, 8), 'total_fullband_polling': (['.bss.total_fullband_polling'], 6112, 4), 'total_gain_polling': (['.bss.total_gain_polling'], 6116, 4), 'total_inband_polling': (['.bss.total_inband_polling'], 6120, 4), 'total_p_polling': (['.bss.total_p_polling'], 6124, 4), 'total_rssi_polling': (['.bss.total_rssi_polling'], 6128, 4), 'tx_fsm_data_last_v9': (['.bss.tx_fsm_data_last_v9'], 6132, 4), 'tx_fsm_print_start_v9': (['.bss.tx_fsm_print_start_v9'], 6136, 4), 'tx_itf_data_last_v9': (['.bss.tx_itf_data_last_v9'], 6140, 4), 'tx_itf_print_start_v9': (['.bss.tx_itf_print_start_v9'], 6144, 4), 'type_ep_polling': (['.bss.type_ep_polling'], 6148, 4), 'wifi_pti_toggle_polling_pti_period': (['.data.wifi_pti_toggle_polling_pti_period'], 6152, 4), 'xtal_dphase_data': (['.data.xtal_dphase_data'], 6156, 3), 'esp_rx_result': ([], 6160, 12), 'esp_rx_valid': ([], 6172, 1), 'g_phyFuns': ([], 6176, 4), 'phy_param': ([], 67076, 844), 'short_log_en': ([], 6180, 1)}

ARITY = {'phy_printf': 0, 'ets_printf': 0, 'printf': 0, 'puts': 0, 'putchar': 0, 'GetStopCmd': 0, 'ets_delay_us': 1, 'bt_bb_v2_init_cmplx': 0, 'bt_bb_v2_version': 0, 'bt_track_pll_cap': 0, 'rom_phy_bbpll_cal': 0, '__toggle_service': 1, 'ble_chan_trans': 1, 'ble_chan_trans_to_normal': 1, 'ble_pll_track_refesh': 0, 'bt_pll_track_debug': 0, 'bt_pll_track_start': 0, 'bt_testmode_init': 0, 'bt_version_print': 0, 'cali_phase_match_p': 0, 'cmd_polling_handler': 0, 'cmd_polling_start': 1, 'cmd_polling_test': 0, 'cmd_polling_test0': 1, 'cmd_polling_test1': 0, 'cmd_polling_test2': 1, 'cmd_polling_test3': 0, 'esp_get_lerx_result': 1, 'interrupt_handler_set_wrapper': 0, 'interrupt_off_wrapper': 1, 'interrupt_on_wrapper': 1, 'pbus_debug_print': 0, 'prbs9_gen': 1, 'rf_rw_v9_bt_disable': 0, 'rf_rw_v9_bt_enable': 0, 'rf_rw_v9_bt_init': 0, 'rf_rw_v9_le_disable': 0, 'rf_rw_v9_le_enable': 0, 'rf_rw_v9_le_init': 0, 'rw_bb_tx_refesh': 0, 'rw_ble_dtm_rxptr_init': 0, 'rw_ble_rxptr_init': 0, 'rw_ble_scan_rxptr_init': 0, 'rw_bt_v9_error_print': 0, 'rw_bt_v9_fill_eir_buf': 1, 'rw_bt_v9_get_FHS_clkn': 1, 'rw_bt_v9_get_clkn': 0, 'rw_bt_v9_get_rxdone': 1, 'rw_bt_v9_get_status_et': 1, 'rw_bt_v9_init_tx_descriptor': 0, 'rw_bt_v9_kick_start': 1, 'rw_bt_v9_rx_refresh': 0, 'rw_bt_v9_rx_rssi_get': 1, 'rw_bt_v9_rx_status_print': 1, 'rw_bt_v9_rx_status_print_': 1, 'rw_bt_v9_set_currentrxdescptr': 1, 'rw_bt_v9_set_etptr': 1, 'rw_bt_v9_set_rxundone': 1, 'rw_bt_v9_wait_4_kick_start': 0, 'rw_cca_fifo_print': 0, 'rw_evt_refresh': 1, 'rw_evt_refresh_check_rx': 1, 'rw_evtcntl_fsm_print': 0, 'rw_evtcntladv_fsm_print': 0, 'rw_evtschdl_fsm_print': 0, 'rw_evtv9_cntl_fsm_print': 0, 'rw_evtv9_coex_print': 0, 'rw_evtv9_mgmt_fsm_print': 0, 'rw_evtv9_pkt_fsm_print': 0, 'rw_evtv9_schdl_fsm_print': 0, 'rw_evtv9_tx_fsm_print': 0, 'rw_fill_adv_buf': 1, 'rw_fill_scanrsp_buf': 1, 'rw_frmv9_cntl_fsm_print': 0, 'rw_frmv9_mgmt_fsm_print': 0, 'rw_frmv9_pktc_fsm_print': 0, 'rw_frmv9_schdl_fsm_print': 0, 'rw_le_cs_set_txpwr': 1, 'rw_le_error_print': 0, 'rw_le_et_init': 0, 'rw_le_et_on_mask': 1, 'rw_le_init_cs': 1, 'rw_le_pq_ET_init': 0, 'rw_le_pq_adv_evt': 0, 'rw_le_pq_scan_evt': 0, 'rw_le_pq_wait_idle': 1, 'rw_le_rx_status_print': 1, 'rw_le_rxdone': 1, 'rw_le_rxundone': 1, 'rw_le_set_current_rxdecriptor': 0, 'rw_le_txpwr_toggle_test': 0, 'rw_le_v9_adv': 0, 'rw_le_v9_adv_init': 1, 'rw_le_v9_adv_polling': 0, 'rw_le_v9_adv_polling_stop': 0, 'rw_le_v9_adv_scan': 0, 'rw_le_v9_adv_service': 0, 'rw_le_v9_adv_service_polling': 0, 'rw_le_v9_adv_service_stop': 0, 'rw_le_v9_adv_test_init': 1, 'rw_le_v9_advscan_init': 1, 'rw_le_v9_error_print': 0, 'rw_le_v9_get_clkn': 0, 'rw_le_v9_get_rxdone': 1, 'rw_le_v9_get_status_et': 1, 'rw_le_v9_kick_start': 1, 'rw_le_v9_rx_per_syncw_polling': 0, 'rw_le_v9_rx_per_syncw_polling_stop': 0, 'rw_le_v9_rx_per_syncw_service_polling': 0, 'rw_le_v9_rx_status_print': 1, 'rw_le_v9_set_currentrxdescptr': 1, 'rw_le_v9_set_etptr': 1, 'rw_le_v9_set_rxundone': 1, 'rw_le_v9_wait_4_kick_start': 0, 'rw_pktcntl_fsm_print': 0, 'rw_rx_st_fsm_print': 0, 'rw_tx_itf_fsm_print': 0, 'rw_v9_init_em_radio_table': 0, 'rx_cal_print_data': 0, 'sdt_feed': 0, 't0_start_toggle': 0, 't0_toggle_force_wifi_v2': 0, 't0_toggle_service': 0, 't1_start_toggle': 0, 't1_toggle_refresh_rw_le_check_rx_v9': 0, 't1_toggle_refresh_rw_v9': 0, 't1_toggle_service': 0, 'timer_stop': 0, 'timer_tb': 0, 'wifi_pti_toggle_service_polling': 0, 'wifi_pti_toggle_stop': 0}

# Arities recovered from the retail bodies where the generated table took the
# catalog's "void" declaration: t0/t1_start_toggle forward a0 to __start_toggle
# (a1 = 0/1); interrupt_handler_set_wrapper tail-calls intr_handler_set with
# a0..a2 (source, handler, arg). Recording them lets a dropped or wrong
# argument (wifi_pti_toggle_start's mutant: s0 not loaded from a2) be seen.
ARITY.update({'t0_start_toggle': 1, 't1_start_toggle': 1, 'interrupt_handler_set_wrapper': 3})


# Argument words recorded per call beyond ARITY / the default 2 (bttestmode, 2026-11-29).
# Until this table the fixture compared only a0/a1 of every call, so a wrong third..
# forty-third argument (an event-table or control-structure field, a channel, a
# descriptor address, a sync word) was never seen.  Derived from the pinned archive:
#  - phy_call_arity.py --family wave53 --archive libbttestmode.a lists the a-registers
#    live at each retail call site (written since the previous call and not read before
#    it); each register count here is the maximum over libbttestmode's call sites.
#  - A callee whose retail body loads incoming stack words (lw at an offset at or above
#    its frame size from sp) takes eight registers plus that many stack words:
#    rw_le_v9_prep_cs 8+35, rw_bt_v9_prep_cs 8+36, rw_le_v9_prep_et / rw_bt_v9_prep_et
#    8+10, rw_le_v9_init_tx_descriptor_old 8+5, rw_init_tx_descriptor 8+4,
#    rw_bt_v9_rxstat_unpack 8+4, rw_le_v9_rxstat_unpack_adv 8+3, rw_le_pq_master_test
#    8+2, rw_le_pq_testmode_txevt 8+1.
#  - External callees: bt_bb_tx_cca_set takes 10 (wave52_callbacks.PAYLOAD_ARITY,
#    hand-checked in librftest); phyfun_slot_440/444 take 5/6 (wave43's table).
# ARITY still wins where it is smaller (GetStopCmd, rom_phy_bbpll_cal: kept at 0 as in
# wave43/wave52).
PAYLOAD_ARITY = {
    'ble_get_payload': 3, 'ble_xtal_freq_cal': 3, 'bt_bb_tx_cca_set': 10,
    'bt_bb_v2_init_cmplx': 1, 'bt_dut_test': 3, 'cmd_polling_attach': 4,
    'cmd_polling_dettach': 3, 'esp_ble_rx_func': 3, 'fcc_le_v9_tx': 7,
    'fcc_le_v9_tx_hoope': 6, 'fcc_le_v9_tx_syncw': 8, 'force_rx_gain': 3,
    'interrupt_set_wrapper': 4, 'phyfun_slot_440': 5, 'phyfun_slot_444': 6, 'rw_bch_gen': 3,
    'rw_ble_CS_init': 8, 'rw_ble_adv_txptr_init': 6, 'rw_ble_con_txptr_init': 5,
    'rw_ble_dtm_txptr_init': 3, 'rw_ble_init_rx_descryptor': 6, 'rw_ble_pq_get_ScanA': 3,
    'rw_ble_write_buf': 3, 'rw_bt_v9_init_rx_descryptor': 4, 'rw_bt_v9_prep_cs': 44,
    'rw_bt_v9_prep_et': 18, 'rw_bt_v9_rx_per_ulap': 4, 'rw_bt_v9_rx_prbs9_status': 3,
    'rw_bt_v9_rxstat_unpack': 12, 'rw_init_tx_descriptor': 12, 'rw_le_pq_adv_evt_refresh': 3,
    'rw_le_pq_conm_refresh': 3, 'rw_le_pq_conmst_evt': 4, 'rw_le_pq_cons_refresh': 3,
    'rw_le_pq_dtm_rxevt_refresh': 4, 'rw_le_pq_dtm_txevt_refresh': 3,
    'rw_le_pq_master_refresh': 6, 'rw_le_pq_master_test': 10, 'rw_le_pq_scan_evt_refresh': 3,
    'rw_le_pq_testmode_rxevt': 8, 'rw_le_pq_testmode_txevt': 9, 'rw_le_v9_adv_polling': 1,
    'rw_le_v9_adv_service': 1, 'rw_le_v9_init_rx_descryptor': 4,
    'rw_le_v9_init_tx_descriptor_old': 13, 'rw_le_v9_prep_cs': 43, 'rw_le_v9_prep_et': 18,
    'rw_le_v9_rx_per_syncw_polling': 3, 'rw_le_v9_rx_phyinfo': 6, 'rw_le_v9_rx_status_print': 2,
    'rw_le_v9_rxstat_unpack_adv': 11, 'rw_le_v9_testmode_rx_init': 3, 'rw_le_v9_testmode_tx': 7,
    'rx_cal_print_data': 6, 'timer_tb': 1, 'wifi_pti_toggle_start': 3,
}


import json as _json
from pathlib import Path as _Path
LIVE_ARGS = _json.loads((_Path(__file__).resolve().parent / "btdm_live_args.json").read_text())


def stub_asm(selected):
    lines = ['.section .wave53_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f'w53_skip_{i}:')
        lines.append('    nop')
        lines.append('    ret')
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), 'little')


def observe(machine, callback, arena, cpu, rv_mod):
    if callback in ('phy_printf', 'ets_printf', 'printf', 'puts', 'putchar', 'wifi_log'):
        # Console output is what a test-mode command produces (the bench tool reads the
        # counts it prints), so it is compared as wave43/wave52 compare it: the format
        # text and the arguments it consumes, %s by content (bttestmode; it used to be
        # the callback name only).
        if callback in ('phy_printf', 'ets_printf', 'printf'):
            w43.record_print_call(machine, 'phy_printf', cpu)
            machine.band_calls[-1] = (callback, *machine.band_calls[-1][1:])
        elif callback == 'puts':
            machine.band_calls.append((callback, w43._cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A0))))
        elif callback == 'putchar':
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
        f0 = struct.unpack('<f', struct.pack('<I', a0 & 0xffffffff))[0]
        f1 = struct.unpack('<f', struct.pack('<I', a1 & 0xffffffff))[0]
        if callback == '__floatunsisf':
            res = struct.unpack('<I', struct.pack('<f', float(a0 & 0xffffffff)))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == '__floatsisf':
            s0 = a0 - 0x100000000 if (a0 & 0x80000000) else a0
            res = struct.unpack('<I', struct.pack('<f', float(s0)))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == '__fixsfsi':
            val = int(f0) if abs(f0) < 2e9 else 0
            cpu.reg_write(rv.UC_RISCV_REG_A0, val & 0xffffffff)
        elif callback == '__divsf3':
            val = (f0 / f1) if f1 != 0.0 else 0.0
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack('<I', struct.pack('<f', val))[0])
        elif callback == '__mulsf3':
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack('<I', struct.pack('<f', f0 * f1))[0])
        elif callback == '__addsf3':
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack('<I', struct.pack('<f', f0 + f1))[0])
        elif callback == '__subsf3':
            cpu.reg_write(rv.UC_RISCV_REG_A0, struct.unpack('<I', struct.pack('<f', f0 - f1))[0])
        elif callback == '__extendsfdf2':
            lo, hi = struct.unpack('<II', struct.pack('<d', float(f0)))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        else:
            c = -1 if f0 < f1 else (1 if f0 > f1 else 0)
            cpu.reg_write(rv.UC_RISCV_REG_A0, c & 0xffffffff)
        return
    if callback in ('GetStopCmd', 'esp_phy_getstopcmd'):
        # From the third poll on, a poll returns the stop answer (0 if the case's base
        # word is nonzero, else 1), so no case polls forever.  A hand case may give the
        # host's commands for a longer run as a ret_by_cb list (bttestmode2): while the
        # list lasts its k-th entry answers the k-th poll, and the stop rule above takes
        # over after it, so every case still ends.
        seq = (getattr(machine, "ret_by_cb", None) or {}).get(callback)
        polls = sum(1 for c in machine.band_calls if c[0] == callback)
        if polls >= 2 and not (isinstance(seq, list) and polls < len(seq)):
            base = _u32(cpu, RET_MAP[callback])
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0 if base else 1)
            return
    if callback not in ARITY and callback not in PAYLOAD_ARITY and callback in LIVE_ARGS:
        # A callee with its body in libbtdm_app that takes fewer than two argument
        # registers (btdm_live_args.py): do not compare a dead a1.
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in LIVE_ARGS[callback]]
    else:
        n = PAYLOAD_ARITY.get(callback, ARITY.get(callback, 2))
        regs = [a0, a1, a2, a3] + [cpu.reg_read(r) for r in _UPPER_AREGS]
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        regs = (regs + [_u32(cpu, sp + 4 * k) for k in range(max(0, n - 8))])[:n]
    if callback == 'strcmp':
        # run_bt_testmode_case's command names: compare the literal by content (it was
        # only "RODATA", so a dispatcher testing its names in another order, or matching
        # one name for another, was not seen).  bttestmode, 2026-11-29.
        regs = [w43._cstr(cpu, r) if 0x10000 <= r < 0x2B000 else r for r in regs]
    regs = ['SP' if isinstance(r, int) and 0x700000 <= r <= 0x900000 else ('RODATA' if is_image_addr(machine, r, 0x10000, 0x2B000) else r) for r in regs]  # the whole image (code + rodata): layouts differ
    machine.band_calls.append((callback, *regs))
    fills = getattr(machine, "fill_by_cb", None)
    if fills and callback in fills:
        # Opt-in out-parameter writes (bttm_cases/): the k-th call of `callback` stores
        # each {argument index: value} word through that pointer argument, as the RX
        # status unpackers and PHY-info readers fill their callers' locals.
        seq = fills[callback]
        k = sum(1 for c in machine.band_calls if c[0] == callback) - 1
        sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
        for idx, value in (seq[k] if k < len(seq) else seq[-1]).items():
            idx = int(idx)
            ptr = cpu.reg_read(rv.UC_RISCV_REG_A0 + idx) if idx < 8 else _u32(cpu, sp + 4 * (idx - 8))
            # A word, or (size, value) for a narrower store: rw_le_pq_master_refresh
            # stores its first/last RSSI outputs with sb (bt_rw_le_pq.o +0xa6, +0xaa).
            size, value = value if isinstance(value, tuple) else (4, value)
            cpu.mem_write(ptr, (value & ((1 << (8 * size)) - 1)).to_bytes(size, 'little'))
    ret_map = getattr(machine, "ret_by_cb", None)
    if ret_map and callback in ret_map:
        # Searched or hand cases may give one callee a per-call result sequence, e.g.
        # strcmp results that select one test-mode command (as wave52 does).
        v = ret_map[callback]
        if isinstance(v, list):
            k = sum(1 for c in machine.band_calls if c[0] == callback) - 1
            v = v[k] if k < len(v) else v[-1]
        cpu.reg_write(rv.UC_RISCV_REG_A0, v & 0xffffffff)
    elif callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _gret_word(machine, callback, cpu, _u32(cpu, RET_MAP[callback])))
