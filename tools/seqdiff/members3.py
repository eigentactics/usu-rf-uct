# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Round-3 members of the sequence harness: the rest of Claude's lane.

Every other libpp member, the remaining libphy calibration and RF-state members, the
rest of libcoexist, and libnet80211's TX-side crypto members. Each is a FamilyMember
(its own writable sections persist, every other arena byte is a per-call input, the
family's MMIO is seeded once) with a lifecycle grammar written from how its callers
use it: an init or enable call, the member's running operations, then the teardown,
repeated so that a second init after a teardown is exercised. The grammars list legal
orders only; none of them encodes a known bug. See README.md, "Round 3".
"""
from members import FamilyMember


def life(init, ops, fini=(), repeat=3, hi=10, init_lo=1, fini_lo=1):
    """One scenario: lo..1 calls drawn from init, 1..hi from ops, then the teardown."""
    phases = []
    if init:
        phases.append((tuple(init), init_lo, 1 if init_lo <= 1 else init_lo))
    phases.append((tuple(ops), 1, hi))
    if fini:
        phases.append((tuple(fini), fini_lo, 1))
    return (tuple(phases), repeat)


def api(*names):
    return dict.fromkeys(names, 6)


# ---------------------------------------------------------------- libpp (wave31)

class HalAmpdu(FamilyMember):
    """libpp.a(hal_ampdu.o): RX block-ack agreement slots in the MAC."""
    archive, member, family = "libpp.a", "hal_ampdu.o", "wave31"
    representative = "hal_agreement_add_rx_ba"
    # An ADDBA response installs the agreement; sleep stores and restores the BA
    # sessions around the MAC power-down; DELBA or disconnect removes them.
    grammar = {"ba": life(("hal_agreement_add_rx_ba",),
                          ("hal_agreement_add_rx_ba", "hal_ba_session_store", "hal_ba_session_restore",
                           "hal_ba_session_restore_by_hw_index"), ("hal_agreement_del_rx_ba", "hal_agreement_clr_rx_ba"),
                          hi=6)}


class HalCoex(FamilyMember):
    """libpp.a(hal_coex.o): per-frame-class PTI programming."""
    archive, member, family = "libpp.a", "hal_coex.o", "wave31"
    representative = "hal_coex_pti_init"
    grammar = {"pti": life(("hal_coex_pti_init",),
                           ("hal_set_wifi_default_pti", "hal_set_tx_pti", "hal_set_rx_ack_pti", "hal_set_rx_active_pti",
                            "hal_set_rx_beacon_pti", "hal_set_rx_beacon_time", "hal_clear_rx_beacon_pti"), hi=8)}


class HalCrypto(FamilyMember):
    """libpp.a(hal_crypto.o): the hardware key table."""
    archive, member, family = "libpp.a", "hal_crypto.o", "wave31"
    representative = "hal_crypto_init"
    weights = api("hal_crypto_init", "hal_crypto_enable", "hal_crypto_disable", "hal_crypto_set_key_entry",
                  "hal_crypto_clr_key_entry")
    grammar = {"keys": life(("hal_crypto_init",),
                            ("hal_crypto_enable", "hal_crypto_set_key_entry", "hal_crypto_get_key_entry",
                             "hal_crypto_is_key_valid", "hal_crypto_get_using_key_idx", "hal_crypto_mgmt_rx_enabled",
                             "hal_crypto_clr_key_entry"), ("hal_crypto_disable",))}


class HalMacRx(FamilyMember):
    """libpp.a(hal_mac_rx.o): RX descriptor reload and end-of-frame state."""
    archive, member, family = "libpp.a", "hal_mac_rx.o", "wave31"
    representative = "hal_mac_rx_set_dscr_reload"
    grammar = {"rx": life(("hal_mac_rx_set_dscr_reload",),
                          ("hal_mac_rx_is_dscr_reload", "hal_mac_rx_get_last_dscr", "hal_mac_rx_get_end_info",
                           "hal_mac_rx_get_end_state", "hal_mac_rx_set_dscr_reload"), hi=6)}


class HalMacTx(FamilyMember):
    """libpp.a(hal_mac_tx.o): TX queue, PLCP and TXOP programming."""
    archive, member, family = "libpp.a", "hal_mac_tx.o", "wave31"
    representative = "hal_mac_fill_hwtxop"
    grammar = {"tx": life(("hal_attenna_init", "hal_mac_rate_autoack_init"),
                          ("mac_tx_set_plcp1", "mac_tx_set_plcp2", "mac_tx_set_htsig", "mac_tx_set_txop_q",
                           "hal_mac_fill_hwtxop", "hal_mac_tx_is_cbw40", "hal_mac_get_txq_state",
                           "hal_mac_get_txq_pmd", "hal_mac_clr_txq_state"), hi=10)}


class HalPwr(FamilyMember):
    """libpp.a(hal_pwr.o): MAC modem-state, beacon-filter and LP-clock registers."""
    archive, member, family = "libpp.a", "hal_pwr.o", "wave31"
    representative = "pwr_hal_set_beacon_filter_enable"
    _SET = tuple(n for n in (
        "pwr_hal_set_beacon_filter_abort_enable", "pwr_hal_set_beacon_filter_abort_length",
        "pwr_hal_set_beacon_filter_broadcast_wakeup_enable", "pwr_hal_set_beacon_filter_force_dump_enable",
        "pwr_hal_set_beacon_filter_force_dump_limit", "pwr_hal_set_beacon_filter_force_sync_enable",
        "pwr_hal_set_beacon_filter_force_sync_limit", "pwr_hal_set_beacon_filter_frame_crc_state",
        "pwr_hal_set_beacon_filter_soc_wakeup_and_intr_enable", "pwr_hal_set_beacon_filter_unicast_wakeup_enable",
        "pwr_hal_set_lpclk_cycle_time", "pwr_hal_set_lpclk_sync_enable", "pwr_hal_set_mac_beacon_memory_tag_enable",
        "pwr_hal_set_mac_beacon_memory_tag_start_offset", "pwr_hal_set_mac_modem_beacon_miss_intr_enable",
        "pwr_hal_set_mac_modem_beacon_miss_limit", "pwr_hal_set_mac_modem_beacon_miss_limit_exceeded_wakeup_enable",
        "pwr_hal_set_mac_modem_beacon_miss_timeout", "pwr_hal_set_mac_modem_state_sleep_limit",
        "pwr_hal_set_mac_modem_state_sleep_limit_exceeded_wakeup_enable",
        "pwr_hal_set_mac_modem_state_wakeup_protect_enable", "pwr_hal_set_mac_modem_state_wakeup_protect_early_time",
        "pwr_hal_set_mac_modem_tbtt_auto_period_enable", "pwr_hal_set_mac_modem_tbtt_auto_period_interval",
        "pwr_hal_set_modem_state_interface", "pwr_hal_set_modem_state_rxend_exit_code"))
    _RUN = ("pwr_hal_get_intr_status", "pwr_hal_get_intr_raw_signal", "pwr_hal_clear_intr_status",
            "pwr_hal_get_mac_modem_beacon_miss_limit_exceeded_status", "pwr_hal_get_mac_modem_rx_beacon_location_state",
            "pwr_hal_get_mac_modem_rx_beacon_valid_state", "pwr_hal_get_mac_modem_state_sleep_limit_exceeded_status",
            "pwr_hal_get_tbtt_target", "pwr_hal_clear_mac_modem_beacon_miss_intr_filter",
            "pwr_hal_clear_mac_modem_rx_beacon_info", "pwr_hal_clear_mac_modem_rx_beacon_miss_counter",
            "pwr_hal_clear_mac_modem_rx_beacon_sleep_counter", "pwr_hal_clear_mac_modem_state_wakeup_protect_signal",
            "pwr_hal_reset_mac_beacon_memory_tag_start_offset")
    _OFF = ("pwr_hal_set_beacon_filter_disable", "pwr_hal_set_beacon_filter_abort_disable",
            "pwr_hal_set_beacon_filter_broadcast_wakeup_disable", "pwr_hal_set_beacon_filter_force_dump_disable",
            "pwr_hal_set_beacon_filter_force_sync_disable", "pwr_hal_set_beacon_filter_soc_wakeup_and_intr_disable",
            "pwr_hal_set_beacon_filter_unicast_wakeup_disable", "pwr_hal_set_lpclk_sync_disable",
            "pwr_hal_set_mac_beacon_memory_tag_disable", "pwr_hal_set_mac_modem_beacon_miss_intr_disable",
            "pwr_hal_set_mac_modem_beacon_miss_limit_exceeded_wakeup_disable",
            "pwr_hal_set_mac_modem_state_sleep_limit_exceeded_wakeup_disable",
            "pwr_hal_set_mac_modem_state_wakeup_protect_disable", "pwr_hal_set_mac_modem_tbtt_auto_period_disable")
    # The modem-sleep configuration that pm.o applies on connect, the beacon-filter
    # interrupt handling while asleep, and the disable calls on disconnect.
    grammar = {"modem_sleep": ((
        (("pwr_hal_set_beacon_filter_enable",), 1, 1),
        (_SET, 1, 8),
        (_RUN, 1, 8),
        (_OFF, 1, 3),
    ), 3)}


class HalTsf(FamilyMember):
    """libpp.a(hal_tsf.o): TSF, TBTT and TSF-timer registers."""
    archive, member, family = "libpp.a", "hal_tsf.o", "wave31"
    representative = "hal_set_sta_tsf"
    _OPS = ("hal_set_sta_tsf", "hal_set_sta_tbtt", "hal_set_sta_tbtt_interval", "hal_set_sta_tbtt_ahead_time",
            "hal_set_sta_light_sleep_wake_ahead_time", "hal_set_sta_tsf_wakeup", "hal_get_sta_tsf",
            "hal_get_sta_next_tbtt", "hal_get_time_to_sta_next_tbtt", "hal_is_sta_tsf_active", "hal_tsf_get_tbttstart",
            "hal_tsf_timer_set_target", "hal_tsf_timer_get_target", "hal_enable_tsf_timer", "hal_disable_tsf_timer",
            "hal_enable_tsf_timer_wakeup", "hal_disable_tsf_timer_wakeup", "hal_timer_update_by_rtc",
            "hal_pwr_interrupt_get_event", "hal_pwr_interrupt_clr_event", "hal_tsf_clear_soc_wakeup_request",
            "tsf_hal_get_time", "tsf_hal_set_time", "tsf_hal_get_counter_value", "tsf_hal_set_counter_value",
            "tsf_hal_set_tbtt_interval", "tsf_hal_get_tbtt_interval", "tsf_hal_set_tbtt_start_time",
            "tsf_hal_set_tbtt_early_time", "tsf_hal_set_timer_target", "tsf_hal_get_timer_target",
            "tsf_hal_set_tsf_time_deviation", "tsf_hal_map_tbtt_target_to_rx_frame",
            "tsf_hal_unmap_tbtt_target_to_rx_frame", "tsf_hal_is_tsf_enabled", "tsf_hal_get_mac_modem_rf_power_state",
            "tsf_hal_clear_mac_modem_rf_power_state", "tsf_hal_clear_soc_wakeup_request",
            "tsf_hal_select_rx_start_default_tsf", "tsf_hal_set_modem_close_rf_delay_cycles",
            "tsf_hal_set_modem_wakeup_early_time", "tsf_hal_set_tbtt_rf_ctrl_wait_cycles",
            "tsf_hal_set_timer_rf_ctrl_wait_cycles")
    _EN = tuple("tsf_hal_set_%s_enable" % k for k in (
        "tbtt", "tbtt_intr", "tbtt_modem_wakeup", "tbtt_rf_ctrl", "tbtt_soc_wakeup", "timer", "timer_intr",
        "timer_modem_wakeup", "timer_rf_ctrl", "timer_soc_wakeup", "tsf", "tsf_time_deviation_sync",
        "rx_beacon_abort_tsf_time_deviation_sync", "rx_beacon_fail_tsf_time_deviation_sync",
        "rx_beacon_success_tsf_time_deviation_sync", "rx_control_timestamp_use_tsf"))
    _DIS = tuple(n.replace("_enable", "_disable") for n in _EN)
    grammar = {
        "station": ((
            (("hal_enable_sta_tsf",), 1, 1),
            (("hal_enable_sta_tbtt",), 0, 1),
            (_OPS + _EN, 1, 12),
            (("hal_disable_sta_tbtt",), 0, 1),
            (("hal_disable_sta_tsf", "hal_disable_softap_tsf"), 1, 1),
        ), 3),
        "registers": ((
            (_EN, 1, 4),
            (_OPS, 1, 8),
            (_DIS, 1, 4),
        ), 3),
    }


class IfHwctrl(FamilyMember):
    """libpp.a(if_hwctrl.o): the ic_* interface net80211 drives pp/lmac through."""
    archive, member, family = "libpp.a", "if_hwctrl.o", "wave31"
    representative = "ic_init"
    _REG = ("ic_register_config_cb", "ic_register_csi_rx_cb", "ic_register_ftm_callbacks",
            "ic_register_michael_mic_failure_cb", "ic_register_net80211_tx_cb", "ic_register_pm_tx_null_cb",
            "ic_register_pp_tx_done_cb", "ic_register_promis_rx_cb", "ic_register_rx_cb", "ic_register_timer_cb",
            "ic_register_timer_post_cb", "ic_register_tx_cb", "ic_set_interrupt_handler")
    _CFG = ("ic_set_interface", "ic_set_vif", "ic_set_mac", "ic_set_bssid", "ic_set_current_channel",
            "ic_set_beacon_int", "ic_set_ac_param", "ic_set_rx_policy", "ic_set_rx_policy_ubssid_check",
            "ic_enable_rx", "ic_set_trc", "ic_update_trc_params", "ic_set_keep_alive_time",
            "ic_set_sleep_min_active_time", "ic_set_sleep_wait_broadcast_data_time", "ic_update_listen_interval",
            "ic_update_modem_sleep_default_params", "ic_update_light_sleep_default_params",
            "ic_update_light_sleep_wake_ahead_time", "ic_update_tsf_tick_interval", "ic_set_fix_rate",
            "ic_set_80211_tx_rate", "ic_set_80211_tx_rate_config", "ic_set_bar_rate", "esp_mesh_set_6m_rate")
    _RUN = ("ic_tx_pkt", "ic_pp_post", "ic_ebuf_alloc", "ic_ebuf_recycle_rx", "ic_ebuf_recycle_tx",
            "esp_wifi_internal_free_rx_buffer", "ic_set_key", "ic_get_key", "ic_obtain_key", "ic_del_key",
            "ic_del_key_all", "ic_del_ptk_and_gtk_alg", "ic_get_ptk_alg", "ic_add_rx_ba", "ic_del_rx_ba",
            "ic_reset_rx_ba", "ic_ampdu_op", "ic_get_trc", "ic_trc_set_per_pkt_rate", "ic_trc_update_def_rate",
            "ic_trc_update_ifx_phy_mode", "ic_get_rssi", "ic_get_next_tbtt", "ic_get_next_bcnoffset",
            "ic_reset_tbtt", "ic_update_sta_tsf", "ic_is_sta_tsf_active", "ic_beacon_monitor_configure",
            "ic_beacon_offset_configure", "ic_beacon_offset_set_rx_beacon_standard", "ic_txq_empty",
            "ic_tx_is_idle", "ic_get_default_sched", "ic_get_G6M_sched", "ic_get_fix_rate", "ic_get_espnow_rate",
            "ic_get_80211_tx_rate", "ic_get_80211_tx_rate_config", "ic_get_keep_alive_time", "ic_get_addr",
            "ic_get_pp_hdl", "ic_get_random", "ic_interface_enabled", "ic_is_pure_sta", "ic_is_mgmt_hwdecr_enabled",
            "ic_set_promis_filter", "ic_get_promis_filter", "ic_set_promis_ctrl_filter", "ic_get_promis_ctrl_filter",
            "ic_enable_sniffer", "ic_disable_sniffer", "ic_csi_set_config", "ic_set_csi", "ic_bb_check_noise_init",
            "ic_rx_enable_bssid_check", "ic_rx_disable_bssid_check", "bb_intr_handl")
    _STOP = ("ic_clear_data_ifx_tx_queue", "ic_stop_sw_txq", "ic_stop_hw_txq", "ic_disable_rx",
             "ic_disable_crypto")
    weights = api("ic_init", "ic_deinit", "ic_mac_init", "ic_mac_deinit", "ic_set_interface", "ic_set_vif",
                  "ic_enable_rx", "ic_disable_rx", "ic_tx_pkt", "ic_set_key", "ic_del_key", "ic_add_rx_ba",
                  "ic_ampdu_op", "ic_set_trc", "ic_set_current_channel", "ic_create_wifi_task",
                  "ic_delete_wifi_task")
    # esp_wifi_init -> ic_init (pp, lmac, the task), callbacks registered; start ->
    # ic_mac_init and the interface configured; traffic, keys and BA while running;
    # stop -> queues cleared, RX off, ic_mac_deinit; deinit -> ic_deinit.
    grammar = {"wifi": ((
        (("ic_init",), 1, 1),
        (("ic_create_wifi_task",), 0, 1),
        (_REG, 1, 4),
        (("ic_mac_init",), 1, 1),
        (_CFG, 1, 6),
        (_RUN, 1, 10),
        (_STOP, 1, 3),
        (("ic_mac_deinit",), 1, 1),
        (("ic_clear_interrupt_handler", "ic_delete_wifi_task"), 0, 1),
        (("ic_deinit",), 0, 1),
    ), 2)}


class PmBeaconOffset(FamilyMember):
    """libpp.a(pm_beacon_offset.o): beacon-arrival offset sampling."""
    archive, member, family = "libpp.a", "pm_beacon_offset.o", "wave31"
    representative = "pm_beacon_offset_init"
    weights = api("pm_beacon_offset_funcs_init", "pm_beacon_offset_init", "pm_beacon_offset_configure",
                  "pm_beacon_offset_sample_start", "pm_beacon_offset_sample", "pm_beacon_offset_check",
                  "pm_beacon_offset_resample_timeout_process", "pm_beacon_offset_reset", "pm_beacon_offset_deinit",
                  "pm_funcs_init", "pm_funcs_deinit")
    # The table is installed (real or empty functions); on connect the sampler is
    # configured and initialised, beacons are sampled and counted, the resample timer
    # fires; on disconnect it is reset and deinitialised, and the table removed.
    grammar = {"sampling": ((
        (("pm_funcs_init", "pm_beacon_offset_funcs_init", "pm_beacon_offset_funcs_empty_init"), 1, 1),
        (("pm_beacon_offset_configure", "pm_beacon_offset_set_rx_beacon_standard"), 0, 2),
        (("pm_beacon_offset_init",), 1, 1),
        (("pm_beacon_offset_sample_start", "pm_beacon_offset_sample", "pm_beacon_offset_add_loss_counter",
          "pm_beacon_offset_add_total_counter", "pm_beacon_offset_check", "pm_beacon_offset_get_average",
          "pm_beacon_offset_get_expect", "pm_beacon_offset_get_params", "pm_beacon_offset_get_rx_beacon_success_rate",
          "pm_beacon_offset_is_enabled", "pm_beacon_offset_is_sampling", "pm_beacon_offset_resample_timeout",
          "pm_beacon_offset_resample_timeout_process"), 1, 12),
        (("pm_beacon_offset_reset",), 0, 1),
        (("pm_beacon_offset_deinit",), 1, 1),
        (("pm_funcs_deinit",), 0, 1),
    ), 3)}


class PmCoex(FamilyMember):
    """libpp.a(pm_coex.o): power save under coexistence (time slices, reconnect)."""
    archive, member, family = "libpp.a", "pm_coex.o", "wave31"
    representative = "pm_coex_pwr_configure"
    grammar = {"coex": life(("pm_coex_pwr_configure", "pm_coex_set_reconnect_policy"),
                            ("pm_coex_pwr_update", "pm_coex_customized_wifi_time_slice",
                             "pm_coex_recalculate_wifi_time_slice", "pm_coex_update_wifi_time_slice_state",
                             "pm_coex_update_rx_beacon_pti", "pm_coex_reconnect_policy", "pm_coex_schm_overall_period_get",
                             "pm_get_null_max_tx_time", "pm_coex_set_reconnect_policy"), hi=10)}


class PpDebug(FamilyMember):
    """libpp.a(pp_debug.o): lmac statistics and GPIO debug events."""
    archive, member, family = "libpp.a", "pp_debug.o", "wave31"
    # The lmac/pm counters and s_wifi_gpio_debug_cb are production data in
    # pp_debug_data.c; starting from the image (callback NULL) instead of the arena
    # fill stops wifi_gpio_debug jumping through a fill pattern (0x40012340).
    initial_state_from_image = True
    extra_sources = ("targets/esp32c3/baseline/main/rate_helpers/pp_debug_data.c",)
    extra_symbols = "auto"
    representative = "dbg_lmac_init"
    grammar = {"stats": life(("dbg_lmac_init", "wifi_set_gpio_debug_cb"),
                             ("dbg_lmac_statis_dump", "dbg_lmac_hw_statis_dump", "dbg_lmac_diag_statis_dump",
                              "dbg_lmac_rxtx_statis_dump", "dbg_lmac_ps_statis_dump", "dbg_lmac_ps_statis_reset",
                              "dbg_his_lmac_eb_show", "dbg_his_lmac_event_show", "dbg_his_lmac_int_show",
                              "dbg_his_lmac_rx_show", "dbg_his_lmac_tx_show", "dbg_ebuf_loc_show", "dbg_perf_path_set",
                              "dbg_perf_path_show", "dbg_perf_throughput_cal", "wifi_gpio_debug",
                              "wifi_gpio_debug_max_event_get", "wifi_set_gpio_debug_cb"), hi=10)}


class PpTimer(FamilyMember):
    """libpp.a(pp_timer.o): pp's timer callbacks and their post/process path."""
    archive, member, family = "libpp.a", "pp_timer.o", "wave31"
    representative = "pp_timer_process"
    # pp_timer_process dispatches through g_pp_timer_info, the member's .data table of
    # its fourteen local handlers. Per-body cases fill it with the arena pattern (retail
    # jumped to 0xdeadbeee), and the candidate had no table at all (it is production data
    # in pp_timer_data.c, not a ledger body), so the handlers were not even linked. Both
    # images now start from their own linked table.
    extra_sources = ("targets/esp32c3/baseline/main/rate_helpers/pp_timer_data.c",)
    extra_symbols = "auto"
    initial_state_from_image = True
    grammar = {"timers": life(("pp_timer_register_post_cb",),
                              ("pp_timer_active", "pp_timer_beacon_monitor", "pp_timer_beacon_monitor_tbtt",
                               "pp_timer_coex_restart", "pp_timer_coex_slice", "pp_timer_connectionless_wake_interval",
                               "pp_timer_connectionless_wake_window", "pp_timer_disconnected_sleep_delay",
                               "pp_timer_dream", "pp_timer_keep_alive", "pp_timer_noise_check", "pp_timer_resample",
                               "pp_timer_sleep_delay", "pp_timer_tbtt", "pp_timer_process", "pp_timer_do_process"),
                              hi=12)}


# ------------------------------------------------------------ libcoexist (wave45)

class CoexApi(FamilyMember):
    """libcoexist.a(coexist_api.o): the public coexistence API."""
    archive, member, family = "libcoexist.a", "coexist_api.o", "wave45"
    representative = "coex_init"
    # coex_pre_init logs libcoexist_reversion_git, a .data pointer to the version
    # string; the retail section carries a relocation, so retail_data.o cannot supply
    # it. The graded data transcription is the production definition.
    extra_sources = ("targets/esp32c3/gen/data/libcoexist_coexist_api.c",)
    extra_symbols = "auto"
    weights = api("coex_pre_init", "coex_init", "coex_deinit", "coex_enable", "coex_disable", "coex_wifi_request",
                  "coex_wifi_release", "coex_bt_request", "coex_bt_release", "esp_coex_adapter_register",
                  "esp_coex_status_bit_set", "esp_coex_status_bit_clear")
    grammar = {"api": ((
        (("esp_coex_adapter_register",), 0, 1),
        (("coex_pre_init",), 0, 1),
        (("coex_init",), 1, 1),
        (("coex_register_start_cb", "coex_wifi_register_update_lpclk_callback", "coex_preference_set"), 0, 2),
        (("coex_enable",), 1, 1),
        (("coex_wifi_request", "coex_wifi_release", "coex_bt_request", "coex_bt_release", "coex_pti_get",
          "coex_pti_set", "coex_status_get", "coex_event_duration_get", "coex_is_running",
          "esp_coex_status_bit_set", "esp_coex_status_bit_clear", "coex_update_lpclk_interval",
          "phy_acquire_grant_protect", "phy_release_grant_protect", "coex_version_get", "coex_version_get_value",
          "esp_coex_adapter_funcs_md5_check", "esp_coex_i154_funcs_md5_check"), 1, 12),
        (("coex_disable",), 1, 1),
        (("coex_deinit",), 0, 1),
    ), 3)}


class CoexDbg(FamilyMember):
    """libcoexist.a(coexist_dbg.o): coexistence debug output and GPIO matrix."""
    archive, member, family = "libcoexist.a", "coexist_dbg.o", "wave45"
    representative = "coex_gpio_debug_matrix_init"
    grammar = {"debug": life(("coex_gpio_debug_matrix_init", "coex_set_gpio_debug_cb"),
                             ("coex_gpio_debug_matrix_config", "coex_dbg_set_log_level", "coex_dbg_output",
                              "coex_gpio_debug_max_event_get", "coex_set_gpio_debug_cb"), hi=8)}


class CoexHw(FamilyMember):
    """libcoexist.a(coexist_hw.o): the coexistence hardware timer and debug matrix."""
    archive, member, family = "libcoexist.a", "coexist_hw.o", "wave45"
    representative = "coex_hw_timer_set"
    grammar = {"timer": life(("coex_hw_debug_matrix_init", "coex_hw_timer_set"),
                             ("coex_hw_timer_set", "coex_hw_timer_enable", "coex_hw_timer_force", "coex_hw_timer_unforce",
                              "coex_hw_debug_matrix_config"), ("coex_hw_timer_disable",), hi=8)}


class CoexParam(FamilyMember):
    """libcoexist.a(coexist_param.o): the ROM OS-function table and data."""
    archive, member, family = "libcoexist.a", "coexist_param.o", "wave45"
    representative = "coex_rom_osi_funcs_init"
    grammar = {"rom": life(("coex_rom_osi_funcs_init",), ("coex_rom_data_init",), ("coex_rom_osi_funcs_deinit",), hi=2)}


class ExternalCoex(FamilyMember):
    """libcoexist.a(external_coex.o): external (wired) coexistence."""
    archive, member, family = "libcoexist.a", "external_coex.o", "wave45"
    representative = "esp_coex_external_set"
    grammar = {"wired": life(("esp_coex_external_set_wire_type",),
                             ("esp_coex_external_set", "esp_coex_external_get_wire_type", "ic_set_extern_coex",
                              "esp_coex_external_set_wire_type"), ("esp_coex_external_stop", "ic_stop_extern_coex"),
                             hi=5)}


class HalExternalCoex(FamilyMember):
    """libcoexist.a(hal_external_coexist.o): external-coexistence registers."""
    archive, member, family = "libcoexist.a", "hal_external_coexist.o", "wave45"
    representative = "hal_enable_extern_coex"
    grammar = {"wired": life(("hal_set_extern_coex_gpio", "hal_enable_extern_coex"),
                             ("hal_set_extern_pti", "hal_clr_extern_pti", "hal_coex_set_wait_time",
                              "hal_enable_extern_coex"), ("hal_disable_extern_coex",), hi=6)}


# -------------------------------------------------------- libphy (wave43/wave44)

class _Phy(FamilyMember):
    archive = "libphy.a"

    def setup_callbacks(self, module):
        # g_phyFuns slot 256 is ROM abs(): wave43 returns |a0| only while the graded
        # (outer) body is in ABS_MODEL_TARGETS and a constant otherwise, so that
        # per-body exemption tables stay put. In a sequence the same real callee
        # (pbus_rx_dco_cal, rx_chan_dc_sort, ...) runs under many outer entries:
        # under set_rx_gain_cal_iq it saw the constant, every |a| < |b| test tied,
        # and retail and C broke the tie differently (pbus_force_test 0/0x21 vs
        # 0x100/0x100). Use the ROM semantics for every entry of the member.
        if hasattr(module, "ABS_MODEL_TARGETS"):
            module.ABS_MODEL_TARGETS = set(module.ABS_MODEL_TARGETS) | set(self.entries())


def phy(member, family, representative, init, ops, fini=(), hi=8, doc=""):
    cls = type("Phy_" + member[:-2], (_Phy,), {
        "__doc__": f"libphy.a({member}){': ' + doc if doc else ''}", "member": member, "family": family,
        "representative": representative, "grammar": {"rf": life(init, ops, fini, hi=hi, init_lo=0 if not init else 1)}})
    return cls()


class PhyRxCal(_Phy):
    """libphy.a(phy_rx_cal.o): RX DC/IQ calibration and saturation tracking."""
    member, family, representative = "phy_rx_cal.o", "wave43", "rfcal_rxiq"
    grammar = {"rf": life(("rfrx_sat_rst", "pbus_rx_dco_cal"),
                          ("get_rfcal_rxiq_data", "get_rfrx_sat", "pbus_rx_dco_cal", "pbus_rx_dco_cal_1step_new",
                           "phy_check_rx_sat", "phy_force_rx_gain_trig", "phy_rx_gain_check", "ram_iq_est_enable",
                           "rfcal_rxiq", "rfrx_sat_check", "rfrx_sat_rst", "rom_noise_check_loop", "rx_chan_dc_sort",
                           "rxdc_est_min_new", "rxiq_cover_mg_mp", "rxiq_get_mis", "set_rx_gain_cal_dc",
                           "set_rx_gain_cal_iq"), hi=8)}

    def step_writes(self, entry, memory):
        # pbus_rx_dco_cal reads the RX BB gain with g_phyFuns->pbus_rd(1, 2) (slot
        # 0x1d0, stub phyfun_slot_464) and indexes dco_gain_coarse, a 6-byte retail
        # .rodata table (.rodata.dco_gain_coarse.4710), with (gain >> 6) & 0xff
        # (+0x4c: srli a0,a0,6; then lbu from .LANCHOR0 + index at +0x1d6/+0x242).
        # Per-body cases of its callers (set_rx_gain_cal_iq, phy_rx_gain_check,
        # rfrx_sat_check) stub pbus_rx_dco_cal, so their pbus_rd return is free; with
        # the real callee an index >= 6 reads past the table, into whatever the linker
        # placed next (retail: a nonzero step and pbus_force_test 0/0x21; C: zero and
        # 0x100/0x100). The fine-gain field only holds an index the gain table wrote
        # (0..5), so keep the case's other bits and fold that field into range.
        import struct
        import wave43_callbacks as w43
        off = w43.RET_MAP["phyfun_slot_464"] - 0x400000
        value = struct.unpack_from("<I", memory, off)[0]
        fine = (value >> 6) & 0xff
        if fine < 6:
            return ()
        return ((off, struct.pack("<I", (value & ~(0xff << 6)) | ((fine % 6) << 6))),)


class PhyTsens(_Phy):
    """libphy.a(phy_tsens.o): temperature sensor."""
    member, family, representative = "phy_tsens.o", "wave43", "phy_get_tsens_value"
    grammar = {"rf": life(("rom2_tsens_read_init1", "get_temp_init"),
                          ("phy_get_tsens_value", "phy_set_tsens_power", "rom1_tsens_temp_read", "rom2_temp_to_power1",
                           "rom_tsens_code_read", "tsens_dac_cal1", "tsens_dac_to_index", "tsens_temp_read1"))}

    def step_writes(self, entry, memory):
        # tsens_temp_read1 reads the SAR ADC TSENS DAC field back through g_phyFuns
        # slot 0x1ac (i2c_read, stub phyfun_slot_428) and maps it with the real
        # tsens_dac_to_index: 5, 7, 15, 11, 10 -> 0..4, anything else -> 5. Index 5
        # is one past phy_tsens_attribute (retail .rodata, 0x1e bytes = 5 entries of
        # 6), which tsens_dac_cal1 then reads (lh a5,2(a1); lh a5,4(a1) at +0x16/+0x1e
        # with a1 = table + 6*5). What follows the table is linker placement: retail
        # read zeros and returned; the C's copy is followed by other rodata and it
        # wrote the DAC. The field only ever holds a code that phy wrote from that
        # table (rom2_tsens_read_init1, tsens_dac_cal1), so a draw of any other code
        # is outside the hardware domain: keep the case's value when it is a table
        # code, else use 15 (index 2, offset 0).
        import struct
        import wave43_callbacks as w43
        off = w43.RET_MAP["phyfun_slot_428"] - 0x400000
        value = struct.unpack_from("<I", memory, off)[0]
        if value & 15 in (5, 7, 15, 11, 10):
            return ()
        return ((off, struct.pack("<I", (value & ~15) | 15)),)


PHY = {
    "phy_analog_cal": phy("phy_analog_cal.o", "wave43", "rc_cal", ("rfrx_sat_cal_init", "rc_cal"),
                          ("get_rc_dout", "rc_cal", "phy_delay_cal_phase", "phy_get_sig_phase", "phy_ftm_delay_cal"),
                          doc="RC and delay calibration"),
    "phy_api": phy("phy_api.o", "wave44", "phy_init_param_set", ("phy_init_param_set", "phy_wakeup_init"),
                   ("phy_param_set", "phy_change_channel", "RFChannelSel", "ant_rx_cfg", "ant_tx_cfg",
                    "noise_check_loop", "phy_bbpll_en_usb", "phy_bt_power_track", "phy_current_level_set",
                    "phy_eco_version_sel", "phy_force_rx_gain", "phy_get_cca_cnt", "phy_set_cca_cnt",
                    "phy_get_noise_floor", "phy_get_rf_cal_version", "phy_get_rfdata_num", "phy_get_rssi",
                    "phy_get_rx_gain", "phy_rx_band_set", "phy_rx_rifs_en", "phy_set_11b_param",
                    "phy_track_temp_debug", "phy_wait_freq_hw_hop_done", "phy_xpd_tsens", "tx_pwctrl_background"),
                   ("phy_close_rf",), hi=10, doc="the PHY API"),
    "phy_basic": phy("phy_basic.o", "wave44", "rom_set_chan_reg", ("rom1_i2c_master_reset",),
                     ("rom_set_chan_reg", "chan14_mic_cfg", "chan14_mic_enable", "set_adc_rand"),
                     doc="channel registers and ADC dither"),
    "phy_debug": phy("phy_debug.o", "wave43", "phy_version_print", (),
                     ("get_bias_ref_code", "get_dc_value", "get_iq_value", "get_phy_version_str", "mac_debug",
                      "pbus_print", "phy_cal_print", "phy_get_vdd33", "phy_i2c_check", "phy_reg_check",
                      "phy_tx_gain_print", "phy_version_print", "pll_cap_print"), doc="debug dumps"),
    "phy_feature": phy("phy_feature.o", "wave44", "phy_init_flag", ("phy_init_flag", "ant_dft_cfg"),
                       ("ant_btrx_cfg", "ant_bttx_cfg", "ant_wifirx_cfg", "ant_wifitx_cfg", "esp_tx_state_out",
                        "get_max_power", "phy_11p_set", "phy_chan_dump_cfg", "phy_chan_filt_set", "phy_chan_pwr_backoff",
                        "phy_dig_ldo_cal", "phy_dig_reg_backup", "rom_phy_dig_reg_backup", "phy_disable_low_rate",
                        "phy_enable_low_rate", "phy_freq_mem_backup", "phy_get_adc_rand", "phy_get_cca",
                        "phy_get_most_tpw", "phy_set_most_tpw", "phy_get_tx_rate", "phy_set_rate", "phy_set_rate_xiaomi",
                        "phy_rx11blr_cfg", "phy_set_wifi_mode_only", "phy_txpwr_backoff", "phy_txtone_start",
                        "phy_txtone_stop", "set_rx_sense"), hi=10, doc="feature switches and backups"),
    "phy_hw_freq": phy("phy_hw_freq.o", "wave44", "set_chan_freq_hw_init",
                       ("set_chan_freq_hw_init", "get_rf_freq_init", "phy_freq_module_resetn"),
                       ("rom1_phy_en_hw_set_freq", "freq_get_i2c_data", "freq_i2c_data_write", "freq_i2c_write_set",
                        "get_rf_freq_cap", "rom2_pll_cap_mem_update", "set_chan_freq_sw_start", "wait_freq_set_busy",
                        "wr_rf_freq_mem", "write_freq_mem_all"), ("ram1_phy_dis_hw_set_freq",),
                       doc="hardware frequency hopping memory"),
    "phy_i2c": phy("phy_i2c.o", "wave44", "rom1_phy_i2c_init1", ("rom1_phy_i2c_init1", "phy_i2c_init2"),
                   ("bias_dreg_i2c_set", "bias_reg_set", "i2c_bbpll_set", "phy_get_i2c_data", "phy_i2c_bbtop_wakeup",
                    "phy_i2c_enter_critical", "phy_i2c_exit_critical", "rom1_chip_i2c_readReg",
                    "rom1_chip_i2c_writeReg", "rom1_get_i2c_hostid", "rom_i2c_sar2_init_code", "rom_set_txcap_reg"),
                   doc="the analog I2C bus"),
    "phy_pbus": phy("phy_pbus.o", "wave43", "set_pbus_mem", ("save_pbus_reg",),
                    ("set_pbus_mem", "ram_pbus_force_mode", "rom_pbus_xpd_tx_on", "txcal_debuge_mode",
                     "txcal_work_mode"), doc="the PBUS register mirror"),
    "phy_pwdet": phy("phy_pwdet.o", "wave43", "get_power_db", ("phy_set_pwdet_power",),
                     ("get_fm_sar_dout", "get_power_db", "get_sar_sig_ref", "get_tone_sar_dout", "meas_tone_pwr_db",
                      "pwdet_tone_start", "ram_pkdet_vol_start", "rom1_read_sar2_code", "txtone_linear_pwr"),
                     doc="power detector"),
    "phy_reg": phy("phy_reg.o", "wave44", "rom_bb_reg_init", ("rom_bb_reg_init", "rom_agc_reg_init", "rom_phy_ant_init"),
                   ("btbb_wifi_bb_cfg2", "force_txrx_off", "phy_close_pa", "phy_fft_scale_force", "phy_freq_correct",
                    "phy_get_fetx_delay", "phy_rx_sense_set", "phy_wifi_enable_set", "ram1_fe_i2c_reg_renew",
                    "ram1_set_pbus_reg", "ram_check_noise_floor", "read_hw_noisefloor", "rom1_disable_wifi_agc",
                    "rom1_enable_wifi_agc", "rom1_set_noise_floor", "rom1_tx_paon_set", "rom_bt_filter_reg",
                    "rom_bt_tx_dig_gain", "rom_open_i2c_xpd", "rom_phy_bbpll_cal", "rom_phy_freq_mem_backup",
                    "rom_phy_xpd_tsens", "rom_set_tx_dig_gain", "rom_wifi_agc_sat_gain", "rom_write_txrate_power_offset",
                    "rx_11b_opt", "rx_agc_reg_opt", "rxiq_set_reg", "start_tx_tone", "start_tx_tone_step",
                    "stop_tx_tone", "tx_state_set", "txiq_set_reg", "wifi_rifs_mode_en"), hi=10,
                   doc="baseband and AGC registers"),
    "phy_rfpll": phy("phy_rfpll.o", "wave43", "rfpll_cap_init_cal", ("rfpll_cap_init_cal", "ram_pll_vol_cal"),
                     ("chip_v7_set_chan", "chip_v7_set_chan_ana", "chip_v7_set_chan_misc", "chip_v7_set_chan_offset",
                      "correct_rfpll_offset", "get_pll_ref_code", "phy_set_freq", "ram2_rfpll_cap_correct", "restart_cal",
                      "rfpll_set_freq", "rom2_read_pll_cap", "rom2_write_pll_cap", "set_chanfreq",
                      "set_channel_rfpll_freq", "set_rf_freq_offset", "set_rfpll_freq", "wait_rfpll_cal_end",
                      "write_rfpll_sdm"), hi=10, doc="RF PLL calibration and channel set"),
    "phy_rom": phy("phy_rom.o", "wave43", "rom_phy_param_addr", (),
                   ("chip726_phyrom_version_num", "rom_phy_param_addr"), hi=4, doc="ROM parameters"),
    "phy_rx_cal": PhyRxCal(),
    "phy_rx_gain": phy("phy_rx_gain.o", "wave43", "phy_rx_table_init", ("phy_rx_table_init", "gen_rx_gain_table"),
                       ("rx_blocking_set", "rx_table_track", "set_rx_gain_param", "set_rx_gain_table", "wr_rx_gain_mem"),
                       doc="RX gain table"),
    "phy_track": phy("phy_track.o", "wave43", "phy_param_track", (),
                     ("bt_track_pll_cap", "pa_i2c_track", "phy_param_track", "phy_param_track_tot", "pocket_sar_power",
                      "ram1_bt_track_pll_cap", "ram2_rfpll_cap_track", "ram_tx_pwctrl_background", "rfcal_track",
                      "rom1_txpwr_cal_track", "rom2_ulp_code_track", "rom2_ulp_ext_code_set",
                      "rom2_wait_hw_freq_busy_new", "rom_bt_track_tx_power", "rom_wifi_track_tx_power", "txpwr_offset"),
                     hi=10, doc="periodic RF state tracking"),
    "phy_tsens": PhyTsens(),
    "phy_tx_gain": phy("phy_tx_gain.o", "wave43", "ram1_wifi_set_tx_gain", ("bt_tx_gain_init", "phy_get_txpwr_param"),
                       ("bt_chan_pwr_interp", "ram1_wifi_set_tx_gain", "rom1_bt_get_tx_gain_new", "rom1_bt_set_tx_gain",
                        "rom1_get_chan_target_power", "rom1_get_rate_fcc_index", "rom1_wifi_get_tx_gain",
                        "rom1_wifi_tx_dig_gain", "rom2_get_tx_gain_value1", "rom_index_to_txbbgain", "rom_set_tx_gain_mem",
                        "rom_txbbgain_to_index", "target_power_backoff", "txcal_gain_check"), hi=10,
                       doc="TX gain tables and target power"),
}


# ------------------------------------------- libnet80211 TX side (wave5/6/7/17)

class CryptoCore(FamilyMember):
    """libnet80211.a(ieee80211_crypto.o): cipher attach, key install, encap (TX) and decap."""
    archive, member, family = "libnet80211.a", "ieee80211_crypto.o", "wave17"
    representative = "ieee80211_crypto_attach"

    def world_writes(self):
        # wpa_crypto_funcs (.bss, +0x37c0) is this member's own section, so auto_state
        # persists it from the initial case; but no member entry writes it: wifi init
        # (wpa_crypto_funcs_init, outside the member) installs the supplicant's crypto
        # table. Every wave17 case that calls through it writes the same osi_base
        # (case_families/wave17.py: osi table, osi_free/osi_zalloc, the CMAC slot +24
        # and GMAC slot +36), but a step's case writes only inputs, so the BIP/CMAC/GMAC
        # entries fetched from the pattern whenever the initial case was another
        # entry's (747 skips in 300 sequences). It is init-time world here.
        from struct import pack
        import wave17_callbacks as w17
        osi, wpa = 0x1c00, 0x37c0
        return ((0x840, pack("<I", 0x400000 + osi)),
                (osi + 176, pack("<I", w17.cb_addr("osi_free_cb"))),
                (osi + 372, pack("<I", w17.cb_addr("osi_zalloc_cb"))),
                (wpa + 24, pack("<I", w17.cb_addr("wpa_cmac_cb"))),
                (wpa + 36, pack("<I", w17.cb_addr("wpa_gmac_cb"))))
    grammar = {"keys": life(("ieee80211_crypto_attach",),
                            ("ieee80211_crypto_setkey", "ieee80211_crypto_available", "ieee80211_crypto_encap",
                             "ieee80211_crypto_decap", "ieee80211_get_cipher_mic_len", "ieee80211_crypto_bip_encrypt",
                             "ieee80211_crypto_bip_encrypt_with_key", "ieee80211_crypto_bip_verify_with_key",
                             "ieee80211_crypto_aes_128_cmac_decrypt", "ieee80211_crypto_gmac_decrypt"), hi=10)}


class _Cipher(FamilyMember):
    """A per-cipher member. Its .data descriptor (cipher id, header and MIC lengths,
    encap, decap) is production data outside the function ledger. Retail encap reads
    its own descriptor through a section-relative relocation (tkip_encap: lui a5,0x10;
    addi a5,a5,356 -> the member's .data.tkip, header_len 8), while the candidate
    resolved `tkip` to layout.ld's per-body stand-in PROVIDE(tkip = ARENA+0x3f30), which
    a sequence step fills with the case pattern: every encap then wrote its IV through
    a junk header length (candidate_fault at step 0 in ccmp/tkip/wep). The candidate
    now links the graded data transcription, so both images read the real descriptor.
    gcmp and sms4 keep encap/decap file-local (reached only through the descriptor);
    they are globalized so a sequence can call them, as Sta does for its locals."""
    archive = "libnet80211.a"
    extra_symbols = "auto"
    local_entries = ()

    def prepare(self, obj, tool):
        if self.local_entries:
            import subprocess
            subprocess.run([tool("objcopy"), *["--globalize-symbol=" + n for n in self.local_entries], obj],
                           check=True)


def cipher(member, family, entries, doc, data, local=()):
    cls = type("Cipher_" + member[:-2], (_Cipher,), {
        "__doc__": f"libnet80211.a({member}): {doc}. " + _Cipher.__doc__, "member": member,
        "family": family, "representative": entries[0], "extra_sources": (data,), "local_entries": local,
        "grammar": {"frames": life((), entries, hi=8)}})
    return cls()


class Power(FamilyMember):
    """libnet80211.a(ieee80211_power.o): SoftAP power-save queues (frames held for TX)."""
    archive, member, family = "libnet80211.a", "ieee80211_power.o", "wave7"
    representative = "ieee80211_psq_init"
    # The PS queues are initialised with the node; a station dozes (frames are queued
    # and the TIM set), wakes (queued frames are sent one at a time, their TX
    # callback runs), and the queues are cleaned up when it leaves.
    grammar = {"psq": ((
        (("ieee80211_gpsq_init", "ieee80211_psq_init"), 1, 2),
        (("ieee80211_node_pwrsave", "ieee80211_pwrsave"), 1, 2),
        (("ieee80211_is_bufferable_mmpdu", "ieee80211_psq_is_buff_pkt", "ieee80211_pwrsave", "ieee80211_set_tim",
          "ieee80211_psq_take_head", "ieee80211_psq_take_tail", "ieee80211_psq_find_max_bss",
          "ieee80211_psq_send_one_pkt", "ieee80211_psq_drop_one_pkt", "ieee80211_pwrsave_txcb", "pwrsave_flushq"),
         1, 10),
        (("ieee80211_pwrsave_node_cleanup", "ieee80211_psq_cleanup"), 1, 1),
    ), 3)}

    # Node and frame world for the queue walkers (wave7 case addresses: ni = +0x1800,
    # eb1 = +0x2000, cb1 = +0x2300, in1 = +0x2380, hdr1 = +0x2400, stailq = +0x2600).
    # Per-body grading stubs ieee80211_psq_take_head and pwrsave_flushq, so the
    # send_one_pkt, drop_one_pkt, node_pwrsave and node_cleanup cases leave the node's
    # queue head/tail (ni+280/+284, count +288) as the arena pattern. The real
    # siblings then chase it: take_head loads head->next (retail +0x36: lw a4,40(a0))
    # and flushq the frame's cb (+0x50: lw a3,44(s1)), so every draw faulted. Those
    # four entries now see a one-frame queue that is consistent the way flushq's own
    # cases build it (eb+4 inner, inner+4 802.11 header, eb+40 next, eb+44 cb with
    # flags at +0 and the enqueue time at +24). ieee80211_psq_is_buff_pkt calls the
    # real ieee80211_psq_find_max_bss, which walks the SoftAP node tables at
    # vap+240/+520 for g_wifi_nvs's max-connection byte (+1014; retail +0xc: lbu
    # a6,1014(a5)); its cases leave both as the pattern, so it sees no associated
    # nodes and the default limit of 10 (find_max_bss's own cases write the same).
    # The BSS node (vap+236 -> +0x1400), which node_pwrsave, node_cleanup and
    # is_buff_pkt also flush or dequeue, gets an empty queue (head = tail = 0).
    QUEUE_USERS = ("ieee80211_psq_send_one_pkt", "ieee80211_psq_drop_one_pkt", "ieee80211_node_pwrsave",
                   "ieee80211_pwrsave_node_cleanup")

    def world_writes(self):
        from struct import pack
        ic, vap, nvs = 0x20, 0x1000, 0x900
        ni, eb1, cb1, in1, hdr1, stq = 0x1800, 0x2000, 0x2300, 0x2380, 0x2400, 0x2600
        others = frozenset(self.entries()) - frozenset(self.QUEUE_USERS)
        notbuff = frozenset(self.entries()) - {"ieee80211_psq_is_buff_pkt"}
        queue = (
            (ni + 280, pack("<III", 0x400000 + eb1, 0x400000 + eb1, 1)),
            (eb1 + 4, pack("<I", 0x400000 + in1)),
            (eb1 + 40, pack("<II", 0, 0x400000 + cb1)),
            (cb1, pack("<I", 0)), (cb1 + 24, pack("<I", 0)),
            (in1 + 4, pack("<I", 0x400000 + hdr1)),
            (hdr1, bytes([0x08, 0x02] + [0] * 14)),
            (ic + 424, pack("<I", 0x400000 + stq)), (stq, pack("<I", 0)),
        )
        tables = ((vap + 240, bytes(40)), (vap + 520, bytes(48)), (nvs + 1014, bytes([10])))
        bss = ((0x1400 + 280, bytes(12)),)
        return (tuple((off, data, others) for off, data in queue)
                + tuple((off, data, notbuff) for off, data in tables)
                + tuple((off, data, others & notbuff) for off, data in bss))


class Ets(FamilyMember):
    """libnet80211.a(ieee80211_ets.o): management and beacon frame allocation for TX."""
    archive, member, family = "libnet80211.a", "ieee80211_ets.o", "wave5"
    representative = "ieee80211_getmgtframe"
    grammar = {"alloc": life((), ("ieee80211_getmgtframe", "ieee80211_getbcnframe"), hi=6)}


NET80211_TX = {
    "crypto": CryptoCore(),
    "ccmp": cipher("ieee80211_crypto_ccmp.o", "wave6", ("ccmp_encap", "ccmp_decap", "ieee80211_ccmp_encrypt",
                                                        "ieee80211_ccmp_decrypt", "ieee80211_decrypt_espnow_pkt"),
                   "CCMP encap/decap", "targets/esp32c3/gen/data/libnet80211_ieee80211_crypto_ccmp.c"),
    "gcmp": cipher("ieee80211_crypto_gcmp.o", "wave6", ("gcmp_encap", "gcmp_decap"), "GCMP encap/decap",
                   "targets/esp32c3/baseline/main/rate_helpers/ieee80211_crypto_cipher_data.c", ("gcmp_encap", "gcmp_decap")),
    "sms4": cipher("ieee80211_crypto_sms4.o", "wave6", ("sms4_encap", "sms4_decap"), "SMS4 (WAPI) encap/decap",
                   "targets/esp32c3/baseline/main/rate_helpers/ieee80211_crypto_cipher_data.c", ("sms4_encap", "sms4_decap")),
    "tkip": cipher("ieee80211_crypto_tkip.o", "wave5", ("tkip_encap", "tkip_decap"), "TKIP encap/decap",
                   "targets/esp32c3/gen/data/libnet80211_ieee80211_crypto_tkip.c"),
    "wep": cipher("ieee80211_crypto_wep.o", "wave5", ("wep_encap", "wep_decap"), "WEP encap/decap",
                   "targets/esp32c3/gen/data/libnet80211_ieee80211_crypto_wep.c"),
    "power": Power(), "ets": Ets(),
}


# ---------------------------------------------------------- libbtdm_app (wave55)

# libbtdm_app.a(modules_funcs.o) r_modules_funcs_ro: the co_list slots (byte offsets).
# Production code reaches every co_list body through r_modules_funcs_p; the fixture
# table points at stubs, so the members below point these slots at the real bodies.
BTDM_MOD_CO_LIST = {
    0x1c: "r_co_list_extract", 0x20: "r_co_list_extract_after", 0x24: "r_co_list_extract_sublist",
    0x28: "r_co_list_find", 0x2c: "r_co_list_init", 0x30: "r_co_list_insert_after",
    0x34: "r_co_list_insert_before", 0x38: "r_co_list_merge", 0x3c: "r_co_list_pool_init",
    0x40: "r_co_list_pop_front", 0x44: "r_co_list_push_back", 0x48: "r_co_list_push_back_sublist",
    0x4c: "r_co_list_push_front", 0x50: "r_co_list_size",
}
SEQ_TAG = 0x3f00          # arena scratch (an input range): magic, argument count, arguments
SEQ_MAGIC = 0x53514446


class _ListModel:
    """co_list lists in fixture memory (header {first, last}, node {next, ...}), read
    from the live retail machine, with the edits that put a drawn call inside its
    legal domain. Every edit is recorded and written to both copies."""

    def __init__(self, cpu, base, size, headers, nodes):
        from members import ARENA
        self.lo = ARENA + base
        self.mem = bytearray(cpu.mem_read(self.lo, size))
        self.headers, self.nodes = headers, nodes
        self.writes = {}

    def get(self, addr):
        return int.from_bytes(self.mem[addr - self.lo:addr - self.lo + 4], "little")

    def set(self, addr, value):
        self.mem[addr - self.lo:addr - self.lo + 4] = value.to_bytes(4, "little")
        self.writes[addr] = value

    def walk(self, h):
        out, a = [], self.get(h)
        while a:
            if a not in self.nodes or len(out) > len(self.nodes):
                return None          # not a list this model built: leave it alone
            out.append(a)
            a = self.get(a)
        return out

    def where(self, e):
        for h in self.headers:
            got = self.walk(h) or []
            if e in got:
                i = got.index(e)
                return h, (got[i - 1] if i else 0)
        return None

    def detach(self, e):
        hit = self.where(e)
        if hit is None:
            return
        h, prev = hit
        nxt = self.get(e)
        self.set(prev if prev else h, nxt)
        if self.get(h + 4) == e:
            self.set(h + 4, prev)

    def push_back(self, h, e):
        if self.get(h) == 0:
            self.set(h, e)
        else:
            self.set(self.get(h + 4), e)
        self.set(h + 4, e)
        self.set(e, 0)

    def insert_after(self, h, ref, e):
        if not ref:
            first = self.get(h)
            self.set(e, first)
            if not first:
                self.set(h + 4, e)
            self.set(h, e)
            return
        self.set(e, self.get(ref))
        self.set(ref, e)
        if self.get(h + 4) == ref:
            self.set(h + 4, e)

    def contains(self, h, e):
        return e in (self.walk(h) or [])


class CoList(FamilyMember):
    """libbtdm_app.a(co_list.o): the controller's singly linked lists (wave55).

    The member has no data of its own: its state is the caller's lists. The fixture
    owns a list world in the arena (four headers and sixteen 8-byte nodes) that
    persists across calls, and every entry's cases name those headers and nodes.
    The per-body cases (random buffers at arena+0x2800) are replaced by these cases;
    per-body grading already covers them, including the NULL-argument asserts.

    A drawn call is put inside its legal domain from the live list state before it
    runs (step_writes): a node being pushed or inserted is first unlinked from the
    list it is on, extract_after/extract_sublist get a predecessor and node that are
    really adjacent/ordered in the list, merge gets a non-empty source. The edits are
    computed from the retail copy (both copies are equal before every step, or the
    run has already stopped) and written to both. Lists stay acyclic, so find/size
    always terminate. insert_after/insert_before reach push_back/push_front through
    r_modules_funcs_p, whose co_list slots point at the real bodies in each image."""
    archive, member, family = "libbtdm_app.a", "co_list.o", "wave55"
    representative = "r_co_list_push_back"
    initial = "r_co_list_init"
    BASE, NL, NN, NODE = 0x3200, 4, 16, 8
    CASES = 160              # sampled argument combinations per entry (fixed seed)

    @property
    def world_ranges(self):
        return ((0x420000, 0x6400),)          # the function tables and ENV_BUF

    @property
    def state_ranges(self):
        out = [(self.BASE + 8 * i, self.BASE + 8 * i + 8, f"L{i}") for i in range(self.NL)]
        out += [(self._node_off(j), self._node_off(j) + self.NODE, f"E{j}") for j in range(self.NN)]
        return tuple(out)

    def _node_off(self, j):
        return self.BASE + 0x40 + self.NODE * j

    def _addrs(self):
        from members import ARENA
        return ([ARENA + self.BASE + 8 * i for i in range(self.NL)],
                [ARENA + self._node_off(j) for j in range(self.NN)])

    def world_fill(self, machine, memory):
        import wave55_callbacks as w
        cpu = machine.cpu
        seed = bytes(memory[0x890:0x894])
        cpu.mem_write(0x410000, bytes(0x10000))
        cpu.mem_write(0x420000, bytes(0x30000))
        cpu.mem_write(0x3fcb0000, bytes(0x50000))
        cpu.mem_write(0x60000000, seed * (0x44000 // 4))
        word = lambda n: w.ADDR_MAP[n].to_bytes(4, "little")
        cpu.mem_write(w.IP_TBL, b"".join(word(f"ip_slot_{i * 4}") if f"ip_slot_{i * 4}" in w.ADDR_MAP
                                         else word(f"ip_slot_{(i % 512) * 4}") for i in range(1024)))
        cpu.mem_write(w.MOD_TBL, b"".join(word(f"mod_slot_{(i % 512) * 4}") for i in range(1024)))
        cpu.mem_write(w.OSI_TBL, b"".join(word(f"osi_slot_{(i % 256) * 4}") for i in range(1024)))
        cpu.mem_write(w.PLF_TBL, b"".join(word(f"plf_slot_{(i % 256) * 4}") for i in range(1024)))
        cpu.mem_write(w.COEX_TBL, b"".join(word(f"coex_slot_{i * 4}") for i in range(32)))
        self.env_fill(machine)
        for off, name in BTDM_MOD_CO_LIST.items():
            addr = machine.image.functions.get(name)
            if addr is not None:
                cpu.mem_write(w.MOD_TBL + off, addr.to_bytes(4, "little"))
        self._live = machine

    def env_fill(self, machine):
        import wave55_callbacks as w
        machine.cpu.mem_write(w.ENV_BUF, bytes(0x1400))   # verify.py's r_co_list_* fill

    def world_memory(self, memory):
        """The case's arena with the fixture's initial list world (empty lists; each
        node's second word is a tag that no body writes)."""
        mem = bytearray(memory)
        for i in range(self.NL):
            mem[self.BASE + 8 * i:self.BASE + 8 * i + 8] = bytes(8)
        for j in range(self.NN):
            o = self._node_off(j)
            mem[o:o + 8] = bytes(4) + (0xE1E70000 | j).to_bytes(4, "little")
        return mem

    def tagged(self, mem, args):
        out = bytearray(mem)
        words = (SEQ_MAGIC, len(args), *args)
        out[SEQ_TAG:SEQ_TAG + 4 * len(words)] = b"".join((v & 0xffffffff).to_bytes(4, "little") for v in words)
        return bytes(out)

    def combos(self):
        """{entry: [argument tuples]} over the list world (hidden trailing arguments
        are read only by step_writes)."""
        H, E = self._addrs()
        n = E
        z = [0] + n
        pairs = lambda: [(h, e) for h in H for e in n]
        return {
            "r_co_list_init": [(h,) for h in H],
            "r_co_list_pool_init": [(h, n[a], self.NODE, c) for h in H for a in (0, 4, 8, 12)
                                    for c in (1, 2, 4) if a + c <= self.NN],
            "r_co_list_push_back": pairs(),
            "r_co_list_push_front": pairs(),
            "r_co_list_pop_front": [(h,) for h in H],
            "r_co_list_size": [(h,) for h in H],
            "r_co_list_find": [(h, e) for h in H for e in z],
            "r_co_list_extract": pairs(),
            "r_co_list_insert_after": [(h, r, e) for h in H for r in z for e in n if r != e],
            "r_co_list_insert_before": [(h, r, e) for h in H for r in z for e in n if r != e],
            "r_co_list_extract_after": [(h, p, e) for h in H for p in z for e in n if p != e],
            "r_co_list_extract_sublist": [(h, r, e) for h in H for r in z for e in n if r != e],
            "r_co_list_push_back_sublist": [(h, f, l) for h in H for f in n for l in n],
            "r_co_list_merge": [(a, b, e) for a in H for b in H for e in n if a != b],
        }

    VISIBLE = {"r_co_list_merge": 2}   # merge's third word names the node the fixture may move

    def material(self, material):
        import random
        rng = random.Random(55)
        out = {}
        for name, combos in self.combos().items():
            if name not in material:
                continue
            base = self.world_memory(material[name][0][1])
            if len(combos) > self.CASES:
                combos = rng.sample(combos, self.CASES)
            k = self.VISIBLE.get(name)
            out[name] = [(c[:k] if k else c, self.tagged(base, c)) for c in combos]
        return out

    def step_writes(self, entry, memory):
        live = getattr(self, "_live", None)
        if live is None or int.from_bytes(memory[SEQ_TAG:SEQ_TAG + 4], "little") != SEQ_MAGIC:
            return ()
        count = int.from_bytes(memory[SEQ_TAG + 4:SEQ_TAG + 8], "little")
        args = [int.from_bytes(memory[SEQ_TAG + 8 + 4 * i:SEQ_TAG + 12 + 4 * i], "little") for i in range(count)]
        H, E = self._addrs()
        m = _ListModel(live.cpu, self.BASE, 0x40 + self.NODE * self.NN, H, set(E))
        if any(m.walk(h) is None for h in H):
            return ()
        self.legalize(m, entry, args)
        from members import ARENA
        return tuple((addr - ARENA, v.to_bytes(4, "little")) for addr, v in sorted(m.writes.items()))

    def legalize(self, m, entry, args):
        name = entry.replace("r_co_list_", "")
        if name in ("push_back", "push_front", "insert_after"):
            m.detach(args[-1])
        elif name == "insert_before":
            h, ref, e = args
            m.detach(e)
            if ref and not m.contains(h, ref):
                m.detach(ref)
                m.push_back(h, ref)
        elif name == "pool_init":
            h, first, size, count = args
            for k in range(count):
                m.detach(first + size * k)
        elif name == "push_back_sublist":
            h, f, l = args
            m.detach(f)
            m.detach(l)
            if f != l:
                m.set(f, l)
        elif name == "extract_after":
            h, prev, e = args
            if prev and not m.contains(h, prev):
                m.detach(prev)
                m.push_back(h, prev)
            if (m.get(prev) if prev else m.get(h)) != e:
                m.detach(e)
                m.insert_after(h, prev, e)
        elif name == "extract_sublist":
            h, ref, last = args
            if ref and not m.contains(h, ref):
                m.detach(ref)
                m.push_back(h, ref)
            got = m.walk(h)
            after = got[got.index(ref) + 1:] if ref else got
            if last not in after:
                m.detach(last)
                m.insert_after(h, ref, last)
        elif name == "merge":
            a, b, e = args
            if m.get(b) == 0:
                m.detach(e)
                m.push_back(b, e)

    # Adding calls are drawn more often so lists grow several nodes deep (the
    # extracting calls and pop drain them), which find/extract/insert need.
    _GROW = ("r_co_list_push_back", "r_co_list_push_front", "r_co_list_insert_after",
             "r_co_list_insert_before", "r_co_list_push_back_sublist", "r_co_list_pool_init")
    weights = dict.fromkeys(_GROW, 4)
    grammar = {
        # Lists are set up (init, or a pool carved into a free list), then the
        # controller's traffic: take from one list, put on another, scan, splice.
        "lists": life(("r_co_list_init", "r_co_list_pool_init"),
                      _GROW[:5] * 3 + ("r_co_list_pop_front", "r_co_list_extract", "r_co_list_extract_after",
                                       "r_co_list_extract_sublist", "r_co_list_merge", "r_co_list_find",
                                       "r_co_list_size"), repeat=3, hi=20, init_lo=2),
    }


class BleUtilBuf(CoList):
    """libbtdm_app.a(ble_util_buf.o) linked with co_list.o: the controller's EM buffer
    pools (wave55).

    r_ble_util_buf_init(0) lays out the 444-byte environment (the EM offset of every
    node), init(1)/(2) carve the four pools into free lists with co_list_pool_init:
    LLCP TX (+0, 20 nodes at +32), data RX (+8, rx_buf_nb nodes at +192), ACL TX
    (+16, 12 nodes at +264) and advertising TX (+24, 10 nodes at +360). Alloc pops a
    node and returns its EM offset; free maps the offset back to its node and pushes
    it. Every list operation goes through r_modules_funcs_p, whose co_list slots point
    at the real co_list bodies of each image (C co_list in the candidate), so the
    pools persist across calls. co_list's own entries are linked but not drawn here
    (the co_list member drives them).

    World: p_ble_util_buf_env points at the environment in the arena (state); the
    platform config that plf slot 56 returns (byte 16, the number of ACL TX buffers
    in EM, is 6 of 12, so both ACL free branches run); ip slot 188 (EM offset to
    address) is the pure function 0x3fc80000 + offset, so rx_free(offset, address)
    can name the pool buffer it frees. Every other stub returns the case's return
    slot, as in per-body grading. A free is put in its legal domain first: the node
    of the freed offset is unlinked from its free list (it was allocated), so a
    double free never makes a cycle."""
    member = "ble_util_buf.o"
    linked_with = ("co_list.o",)
    representative = "r_ble_util_buf_init"
    initial = "r_ble_util_buf_env_init"
    exclude = tuple(BTDM_MOD_CO_LIST.values())
    ENV, CFG, ENV_SIZE = 0x3000, 0x3300, 0x1bc
    EM_ADDR = 0x3fc80000
    ACL_IN_EM = 6
    POOLS = {   # name: (list offset, first node offset, nodes, EM offset of node i)
        "llcp": (0, 32, 20, lambda i: 0x1c00 + 27 * i),
        "rx": (8, 192, 9, lambda i: 0x7805 + 0x400 * i),
        "acl": (16, 264, 12, lambda i: 0x9c00 + 0x400 * i),
        "adv": (24, 360, 10, lambda i: 0x2400 + 0x800 * i),
    }
    FREE = {"r_ble_util_buf_llcp_tx_free": "llcp", "r_ble_util_buf_rx_free": "rx",
            "r_ble_util_buf_rx_free_in_isr": "rx", "r_ble_util_buf_acl_tx_free": "acl",
            "r_ble_util_buf_acl_tx_free_in_isr": "acl", "r_ble_util_buf_adv_tx_free": "adv"}
    weights = api("r_ble_util_buf_init", "r_ble_util_buf_rx_alloc", "r_ble_util_buf_rx_free",
                  "r_ble_util_buf_acl_tx_alloc", "r_ble_util_buf_acl_tx_free", "r_ble_util_buf_adv_tx_alloc",
                  "r_ble_util_buf_adv_tx_free", "r_ble_util_buf_llcp_tx_alloc", "r_ble_util_buf_llcp_tx_free")
    state_ranges = ((ENV, ENV + ENV_SIZE, "ble_util_buf_env"),)

    def env_fill(self, machine):
        import wave55_callbacks as w
        # verify.py's default wave55 fill (the bodies here do not read ENV_BUF).
        machine.cpu.mem_write(w.ENV_BUF, (w.ENV_BUF + 0x400).to_bytes(4, "little") * 0x100)
        machine.cpu.mem_write(w.ENV_BUF + 0x400, bytes([0, 1, 0, 0] * 0x400))

    def setup_callbacks(self, module):
        orig = module.observe
        if getattr(orig, "_ble_util_buf", False):
            return
        member = type(self)

        def observe(machine, callback, arena, cpu, rv_mod):
            a0 = cpu.reg_read(rv_mod.UC_RISCV_REG_A0)
            orig(machine, callback, arena, cpu, rv_mod)
            if not isinstance(getattr(machine, "cfg", None), member):
                return
            from members import ARENA
            if callback == "plf_slot_56":
                cpu.reg_write(rv_mod.UC_RISCV_REG_A0, ARENA + member.CFG)
            elif callback == "ip_slot_188":
                cpu.reg_write(rv_mod.UC_RISCV_REG_A0, member.EM_ADDR + (a0 & 0xffff))
            elif callback == "plf_slot_156":
                # (EM offset, length) check before an ACL/advertising TX buffer is
                # handed out: a pure function of the length, so both outcomes occur.
                length = cpu.reg_read(rv_mod.UC_RISCV_REG_A1)   # the family handler leaves a1
                cpu.reg_write(rv_mod.UC_RISCV_REG_A0, int(length > 255))
        observe._ble_util_buf = True
        module.observe = observe

    def world_writes(self):
        import wave55_callbacks as w
        from members import ARENA
        cfg = bytearray(32)
        cfg[16] = self.ACL_IN_EM
        return ((w.LAYOUT["p_ble_util_buf_env"][1], (ARENA + self.ENV).to_bytes(4, "little")),
                (self.CFG, bytes(cfg)))

    def world_memory(self, memory):
        mem = bytearray(memory)
        mem[self.ENV:self.ENV + self.ENV_SIZE] = bytes(self.ENV_SIZE)
        return mem

    def combos(self):
        P = self.POOLS
        off = lambda pool: [P[pool][3](i) for i in range(P[pool][2])]
        none = [()]
        return {
            "r_ble_util_buf_env_init": none, "r_ble_util_buf_env_deinit": none,
            "r_ble_util_buf_init": [(0,), (1,), (2,), (3,)],
            "r_ble_util_buf_get_rx_buf_nb": none, "r_ble_util_buf_get_rx_buf_size": none,
            "r_ble_util_buf_set_rx_buf_nb": [(n,) for n in range(1, 10)],
            "r_ble_util_buf_set_rx_buf_size": [(n,) for n in (27, 100, 251, 272)],
            "r_ble_util_buf_llcp_tx_alloc": none,
            "r_ble_util_buf_llcp_tx_free": [(o,) for o in off("llcp")],
            "r_ble_util_buf_rx_alloc": none, "r_ble_util_buf_rx_alloc_in_isr": none,
            "r_ble_util_buf_rx_free": [(o, self.EM_ADDR + o) for o in off("rx")]
                                      + [(o, 0) for o in off("rx")[:3]] + [(off("rx")[0], 0x3fca1000)],
            "r_ble_util_buf_rx_free_in_isr": [(o,) for o in off("rx")],
            "r_ble_util_buf_acl_tx_alloc": [(n,) for n in (27, 251, 256, 300)],
            "r_ble_util_buf_acl_tx_elt_get": [(o,) for o in off("acl")],
            "r_ble_util_buf_acl_tx_free": [(o,) for o in off("acl")],
            "r_ble_util_buf_acl_tx_free_in_isr": [(o,) for o in off("acl")],
            "r_ble_util_buf_adv_tx_alloc": [(n,) for n in (31, 254, 1652, 1700)],
            "r_ble_util_buf_adv_tx_free": [(o,) for o in off("adv")],
            "r_ble_util_buf_adv_tx_free_in_isr": [(o,) for o in off("adv")],
            "r_ble_util_data_rx_buf_reset": none, "ble_util_buf_reset": none,
        }

    VISIBLE = {}

    def material(self, material):
        # Each argument tuple once per return-slot variant of the entry's first
        # generic cases (stubs other than the modelled ones return that slot).
        out = {}
        for name, combos in self.combos().items():
            if name not in material:
                continue
            bases = [self.world_memory(m) for _, m in material[name][:4]]
            out[name] = [(c, self.tagged(b, c)) for c in combos for b in bases]
        return out

    def step_writes(self, entry, memory):
        live = getattr(self, "_live", None)
        pool = self.FREE.get(entry)
        if live is None or pool is None or int.from_bytes(memory[SEQ_TAG:SEQ_TAG + 4], "little") != SEQ_MAGIC:
            return ()
        offset = int.from_bytes(memory[SEQ_TAG + 8:SEQ_TAG + 12], "little")
        address = int.from_bytes(memory[SEQ_TAG + 12:SEQ_TAG + 16], "little")
        if entry == "r_ble_util_buf_rx_free" and address != self.EM_ADDR + offset:
            return ()            # a heap buffer: freed to the OS, no list operation
        from members import ARENA
        env = ARENA + self.ENV
        headers = [env + P[0] for P in self.POOLS.values()]
        nodes = {env + P[1] + 8 * i for P in self.POOLS.values() for i in range(P[2])}
        lst, first, count, em = self.POOLS[pool]
        index = next((i for i in range(count) if em(i) == offset), None)
        if index is None:
            return ()
        m = _ListModel(live.cpu, self.ENV, self.ENV_SIZE, headers, nodes)
        if any(m.walk(h) is None for h in headers):
            return ()
        m.detach(env + first + 8 * index)
        return tuple((addr - ARENA, v.to_bytes(4, "little")) for addr, v in sorted(m.writes.items()))

    _TRAFFIC = ("r_ble_util_buf_rx_alloc", "r_ble_util_buf_rx_alloc_in_isr", "r_ble_util_buf_rx_free",
                "r_ble_util_buf_rx_free_in_isr", "r_ble_util_buf_acl_tx_alloc", "r_ble_util_buf_acl_tx_elt_get",
                "r_ble_util_buf_acl_tx_free", "r_ble_util_buf_acl_tx_free_in_isr", "r_ble_util_buf_adv_tx_alloc",
                "r_ble_util_buf_adv_tx_free", "r_ble_util_buf_adv_tx_free_in_isr", "r_ble_util_buf_llcp_tx_alloc",
                "r_ble_util_buf_llcp_tx_free", "r_ble_util_buf_get_rx_buf_nb", "r_ble_util_buf_get_rx_buf_size")
    grammar = {
        # Controller init: allocate the environment, lay out the EM offsets, size the
        # RX pool, carve the pools; then alloc/free traffic; the RX pool is reset (as
        # on a data-length change); controller deinit resets EM mappings and frees.
        "pools": ((
            (("r_ble_util_buf_env_init",), 1, 1),
            (("r_ble_util_buf_init[a0=0]",), 1, 1),
            (("r_ble_util_buf_set_rx_buf_nb", "r_ble_util_buf_set_rx_buf_size"), 0, 2),
            (("r_ble_util_buf_init[a0=1]", "r_ble_util_buf_init[a0=2]"), 1, 1),
            (_TRAFFIC, 4, 24),
            (("r_ble_util_data_rx_buf_reset",), 0, 1),
            (_TRAFFIC, 0, 10),
            (("ble_util_buf_reset",), 0, 1),
            (("r_ble_util_buf_env_deinit",), 1, 1),
        ), 2),
    }


ROUND3 = {
    "hal_ampdu": HalAmpdu(), "hal_coex": HalCoex(), "hal_crypto": HalCrypto(), "hal_mac_rx": HalMacRx(),
    "hal_mac_tx": HalMacTx(), "hal_pwr": HalPwr(), "hal_tsf": HalTsf(), "if_hwctrl": IfHwctrl(),
    "pm_beacon_offset": PmBeaconOffset(), "pm_coex": PmCoex(), "pp_debug": PpDebug(), "pp_timer": PpTimer(),
    "coex_api": CoexApi(), "coex_dbg": CoexDbg(), "coex_hw": CoexHw(), "coex_param": CoexParam(),
    "external_coex": ExternalCoex(), "hal_ext_coex": HalExternalCoex(),
    **PHY, **NET80211_TX,
    "co_list": CoList(), "ble_util_buf": BleUtilBuf(),
}
