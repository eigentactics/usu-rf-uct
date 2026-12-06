# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Apply the selected removals and retail comparison aliases to one pinned C3 Wi-Fi archive."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "leaf-campaign"))
from integration_targets import MEMBERS
from elftools.elf.elffile import ELFFile

storage = runpy.run_path(str(HERE / "rv32-capacity/scan_storage.py"))
SCAN_STORAGE = storage["SCAN_STORAGE"]
SCAN_IMPORTS = storage["SCAN_IMPORTS"]

remove_member = runpy.run_path(str(HERE / "remove-getter-bodies.py"))["remove_member"]

COMPARISONS = ("scan_check_hidden", "check_bss_queue", "wifi_copy_ap_record")


def comparison_args(name, section):
    return ["--weaken-symbol", name, "--add-symbol", f"{name}_retail={section}:0,global,function"]


def scan_aliases(obj, needed):
    with obj.open("rb") as stream:
        elf = ELFFile(stream)
        symbols = elf.get_section_by_name(".symtab")
        options = []
        for name, section, anchor, _ in SCAN_STORAGE:
            if name not in needed:
                continue
            found = symbols.get_symbol_by_name(anchor) or ()
            if len(found) != 1:
                raise ValueError(f"{obj.name}: expected one {anchor}")
            address = found[0]
            if address["st_value"] or elf.get_section(address["st_shndx"]).name != section:
                raise ValueError(f"{obj.name}: unexpected location for {anchor}")
            if name == "app_scan_params":
                existing, = symbols.get_symbol_by_name(name)
                if (existing["st_shndx"] != address["st_shndx"] or existing["st_value"] != 0
                        or existing["st_info"]["bind"] != "STB_GLOBAL" or existing["st_size"] != 16):
                    raise ValueError(f"{obj.name}: unexpected location for {name}")
            else:
                if symbols.get_symbol_by_name(name) or elf.get_section(address["st_shndx"]).data_size != 4:
                    raise ValueError(f"{obj.name}: conflicting storage for {name}")
                options.extend(["--add-symbol", f"{name}={section}:0,global,object"])
        return options


def global_data(obj):
    """Defined global data symbols (objects, plus untyped symbols in allocated non-code sections)."""
    with obj.open("rb") as stream:
        elf = ELFFile(stream)
        names = []
        for symbol in elf.get_section_by_name(".symtab").iter_symbols():
            index = symbol["st_shndx"]
            if symbol["st_info"]["bind"] != "STB_GLOBAL" or not isinstance(index, int) or not symbol.name:
                continue
            kind = symbol["st_info"]["type"]
            section = elf.get_section(index)
            if kind == "STT_OBJECT" or (kind == "STT_NOTYPE" and not section["sh_flags"] & 0x4):
                names.append(symbol.name)
        return names


def main():
    manifest = json.loads((HERE / "replacements.json").read_bytes())
    entries = {name: (e["member"], e["section"]) for name, e in manifest["entries"].items()}
    # Permit new rate packets to link for the first time before coverage is reviewed.
    w54_cb = runpy.run_path(str(HERE / "rv32-capacity/wave54_callbacks.py"))
    w55_cb = runpy.run_path(str(HERE / "rv32-capacity/wave55_callbacks.py"))
    w56_cb = runpy.run_path(str(HERE / "rv32-capacity/wave56_callbacks.py"))
    w57_cb = runpy.run_path(str(HERE / "rv32-capacity/wave57_callbacks.py"))
    w58_cb = runpy.run_path(str(HERE / "rv32-capacity/wave58_callbacks.py"))
    w54_cat = runpy.run_path(str(HERE / "rv32-capacity/catalog.py"))["TARGETS"]
    for sym, sec in {**w54_cb["SECTION_MAP"], **w55_cb["SECTION_MAP"], **w56_cb["SECTION_MAP"], **w57_cb["SECTION_MAP"], **w58_cb["SECTION_MAP"]}.items():
        entries[sym] = (w54_cat[sym][0], sec)
    for sym, info in w54_cat.items():
        if info[3] in ("wave56", "wave57", "wave58"):
            entries.setdefault(sym, (info[0], ".text." + sym))
    for symbol, member in MEMBERS.items():
        entries.setdefault(symbol, (member, ".text." + symbol))
    for symbol, section in (
        ("wifi_rf_phy_disable", ".wifislprxiram.64"),
        ("wifi_rf_phy_enable", ".wifislprxiram.62"),
        ("wifi_ant_update", ".wifirxiram.134"),
    ):
        entries[symbol] = ("ieee80211_ioctl.o", section)
    for symbol, member, section in (
        ("hal_mac_rx_get_end_state", "hal_mac_rx.o", ".iram1.2"),
        ("hal_mac_rx_get_last_dscr", "hal_mac_rx.o", ".wifirxiram.3"),
        ("hal_mac_rx_is_dscr_reload", "hal_mac_rx.o", ".wifirxiram.4"),
        ("hal_mac_rx_set_dscr_reload", "hal_mac_rx.o", ".wifirxiram.5"),
        ("hal_mac_rx_get_end_info", "hal_mac_rx.o", ".iram1.6"),
        ("hal_clear_rx_beacon_pti", "hal_coex.o", ".wifirxiram.2"),
        ("hal_set_tx_pti", "hal_coex.o", ".wifiextrairam.3"),
        ("pp_timer_tbtt", "pp_timer.o", ".wifislpiram.2"),
        ("pp_timer_do_process", "pp_timer.o", ".wifislpiram.3"),
        ("hal_mac_tx_is_cbw40", "hal_mac_tx.o", ".wifi0iram.2"),
        ("pm_coex_schm_overall_period_get", "pm_coex.o", ".wifislprxiram.4"),
        ("pm_get_null_max_tx_time", "pm_coex.o", ".iram1.2"),
        ("pm_coex_pwr_update", "pm_coex.o", ".wifislprxiram.5"),
        ("esf_buf_alloc_dynamic", "esf_buf.o", ".wifiextrairam.4"),
        ("esf_buf_alloc", "esf_buf.o", ".wifislprxiram.6"),
        ("esf_buf_recycle", "esf_buf.o", ".wifirxiram.8"),
        ("wifi_gpio_debug", "pp_debug.o", ".iram1.3"),
        ("wifi_set_gpio_debug_cb", "pp_debug.o", ".iram1.4"),
        ("mac_tx_set_pti", "hal_mac.o", ".wifiextrairam.2"),
        ("hal_mac_tx_config_timeout", "hal_mac.o", ".wifi0iram.3"),
        ("hal_mac_tx_config_edca", "hal_mac.o", ".wifi0iram.4"),
        ("hal_mac_txq_enable", "hal_mac.o", ".wifi0iram.5"),
        ("hal_mac_txq_disable", "hal_mac.o", ".wifiextrairam.6"),
        ("hal_mac_tx_get_blockack", "hal_mac.o", ".wifi0iram.7"),
        ("hal_random", "hal_mac.o", ".wifi0iram.8"),
        ("hal_mac_is_low_rate_enabled", "hal_mac.o", ".wifi0iram.9"),
        ("hal_mac_rx_read_rxdscrlast", "hal_mac.o", ".wifislpiram.10"),
        ("hal_mac_rx_read_rxdscrnext", "hal_mac.o", ".wifislprxiram.11"),
        ("hal_mac_rx_set_base", "hal_mac.o", ".wifislprxiram.12"),
        ("hal_mac_is_dma_enable", "hal_mac.o", ".iram1.13"),
        ("hal_mac_interrupt_get_event", "hal_mac.o", ".iram1.14"),
        ("hal_mac_interrupt_clr_event", "hal_mac.o", ".iram1.15"),
        ("hal_mac_interrupt_clr_watchdog", "hal_mac.o", ".iram1.16"),
        ("hal_get_tsf_time", "hal_mac.o", ".iram1.17"),
        ("hal_mac_init", "hal_mac.o", ".wifislprxiram.18"),
        ("hal_mac_deinit", "hal_mac.o", ".wifi0iram.19"),
        ("hal_pwr_interrupt_get_event", "hal_tsf.o", ".iram1.2"),
        ("hal_pwr_interrupt_clr_event", "hal_tsf.o", ".iram1.3"),
        ("hal_get_sta_tsf", "hal_tsf.o", ".wifislpiram.4"),
        ("hal_tsf_timer_set_target", "hal_tsf.o", ".iram1.5"),
        ("hal_enable_tsf_timer", "hal_tsf.o", ".iram1.6"),
        ("hal_set_sta_light_sleep_wake_ahead_time", "hal_tsf.o", ".wifislpiram.7"),
        ("hal_get_time_to_sta_next_tbtt", "hal_tsf.o", ".wifislpiram.8"),
        ("hal_is_sta_tsf_active", "hal_tsf.o", ".wifislpiram.9"),
        ("tsf_hal_set_tsf_enable", "hal_tsf.o", ".wifislpiram.10"),
        ("tsf_hal_set_tsf_disable", "hal_tsf.o", ".wifislpiram.11"),
        ("tsf_hal_is_tsf_enabled", "hal_tsf.o", ".wifislpiram.12"),
        ("tsf_hal_set_modem_wakeup_early_time", "hal_tsf.o", ".wifislpiram.13"),
        ("tsf_hal_get_counter_value", "hal_tsf.o", ".wifislpiram.14"),
        ("tsf_hal_set_counter_value", "hal_tsf.o", ".wifislpiram.15"),
        ("tsf_hal_get_time", "hal_tsf.o", ".wifislpiram.16"),
        ("tsf_hal_set_time", "hal_tsf.o", ".wifislpiram.17"),
        ("tsf_hal_set_tbtt_enable", "hal_tsf.o", ".wifislpiram.18"),
        ("tsf_hal_set_tbtt_disable", "hal_tsf.o", ".wifislpiram.19"),
        ("tsf_hal_set_tbtt_intr_enable", "hal_tsf.o", ".wifislpiram.20"),
        ("tsf_hal_set_tbtt_intr_disable", "hal_tsf.o", ".wifislpiram.21"),
        ("tsf_hal_set_tbtt_soc_wakeup_enable", "hal_tsf.o", ".wifislpiram.22"),
        ("tsf_hal_set_tbtt_soc_wakeup_disable", "hal_tsf.o", ".wifislpiram.23"),
        ("tsf_hal_set_tbtt_modem_wakeup_enable", "hal_tsf.o", ".wifislpiram.24"),
        ("tsf_hal_set_tbtt_modem_wakeup_disable", "hal_tsf.o", ".wifislpiram.25"),
        ("tsf_hal_set_tbtt_rf_ctrl_enable", "hal_tsf.o", ".wifislpiram.26"),
        ("tsf_hal_set_tbtt_start_time", "hal_tsf.o", ".wifislpiram.27"),
        ("tsf_hal_set_tbtt_early_time", "hal_tsf.o", ".wifislpiram.28"),
        ("tsf_hal_set_tbtt_interval", "hal_tsf.o", ".wifislpiram.29"),
        ("tsf_hal_get_tbtt_interval", "hal_tsf.o", ".wifislpiram.30"),
        ("tsf_hal_set_timer_enable", "hal_tsf.o", ".wifislpiram.31"),
        ("tsf_hal_set_timer_disable", "hal_tsf.o", ".wifislpiram.32"),
        ("tsf_hal_set_timer_target", "hal_tsf.o", ".wifislpiram.33"),
        ("tsf_hal_get_timer_target", "hal_tsf.o", ".wifislpiram.34"),
        ("tsf_hal_set_timer_intr_enable", "hal_tsf.o", ".wifislpiram.35"),
        ("tsf_hal_set_timer_intr_disable", "hal_tsf.o", ".wifislpiram.36"),
        ("tsf_hal_set_timer_soc_wakeup_enable", "hal_tsf.o", ".wifislpiram.37"),
        ("tsf_hal_set_timer_soc_wakeup_disable", "hal_tsf.o", ".wifislpiram.38"),
        ("pwr_hal_get_intr_status", "hal_pwr.o", ".iram1.2"),
        ("pwr_hal_clear_intr_status", "hal_pwr.o", ".iram1.3"),
        ("pwr_hal_get_intr_raw_signal", "hal_pwr.o", ".iram1.4"),
        ("pwr_hal_set_beacon_filter_broadcast_wakeup_enable", "hal_pwr.o", ".wifiextrairam.5"),
        ("pwr_hal_set_beacon_filter_broadcast_wakeup_disable", "hal_pwr.o", ".wifiextrairam.6"),
        ("pm_beacon_offset_get_average", "pm_beacon_offset.o", ".wifislpiram.2"),
        ("pm_beacon_offset_get_expect", "pm_beacon_offset.o", ".wifislpiram.3"),
        ("pm_beacon_offset_is_sampling", "pm_beacon_offset.o", ".wifislpiram.11"),
        ("pm_beacon_offset_is_enabled", "pm_beacon_offset.o", ".wifislpiram.12"),
        ("pm_beacon_offset_get_params", "pm_beacon_offset.o", ".wifislpiram.4"),
        ("pm_beacon_offset_sample", "pm_beacon_offset.o", ".wifislpiram.9"),
        ("pm_beacon_offset_reset", "pm_beacon_offset.o", ".wifislprxiram.10"),
        ("pm_beacon_offset_sample_start", "pm_beacon_offset.o", ".wifislprxiram.6"),
        ("ic_interface_enabled", "if_hwctrl.o", ".wifislprxiram.2"),
        ("ic_mac_init", "if_hwctrl.o", ".wifislprxiram.11"),
        ("ic_mac_deinit", "if_hwctrl.o", ".wifislprxiram.12"),
        ("ic_update_light_sleep_wake_ahead_time", "if_hwctrl.o", ".wifislpiram.13"),
        ("rcUpdateTxDone", "trc.o", ".wifi0iram.7"),
        ("rcUpdateRxDone", "trc.o", ".wifirxiram.8"),
        ("rcUpdateTxDoneAmpdu2", "trc.o", ".wifi0iram.9"),
        ("rcGetSched", "trc.o", ".wifi0iram.10"),
        ("rcGetRate", "trc.o", ".wifiextrairam.11"),
        ("trc_onPPTxDone", "trc.o", ".wifiextrairam.14"),
        ("trc_isTxAmpduOperational", "trc.o", ".wifi0iram.15"),
        ("trc_tid_isTxAmpduOperational", "trc.o", ".wifi0iram.16"),
        ("rc_get_trc", "trc.o", ".wifirxiram.20"),
        ("lmacProcessLongFrameSuccess", "lmac.o", ".wifi0iram.2"),
        ("lmacProcessShortFrameSuccess", "lmac.o", ".wifi0iram.3"),
        ("lmacSetTxFrame", "lmac.o", ".wifiextrairam.4"),
        ("GetAccess", "lmac.o", ".wifi0iram.7"),
        ("lmacProcessCollisions", "lmac.o", ".iram1.12"),
        ("lmacProcessAllTxTimeout", "lmac.o", ".iram1.13"),
        ("lmacPostTxComplete", "lmac.o", ".iram1.14"),
        ("lmacProcessRxSucData", "lmac.o", ".iram1.15"),
        ("lmacMSDUAged", "lmac.o", ".wifi0iram.18"),
        ("dbg_cnt_lmac_drop", "lmac.o", ".text.lmacDebugTxDrop"),
        ("lmacAdjustTimestamp", "lmac.o", ".wifi0iram.22"),
        ("lmacTxDone", "lmac.o", ".wifi0iram.25"),
        ("lmacDiscardAgedMSDU", "lmac.o", ".wifi0iram.8"),
        ("lmacTxFrame", "lmac.o", ".wifi0iram.23"),
        ("lmacDiscardFrameExchangeSequence", "lmac.o", ".wifiextrairam.10"),
        ("lmacRecycleMPDU", "lmac.o", ".wifi0iram.9"),
        ("lmacEndFrameExchangeSequence", "lmac.o", ".wifi0iram.11"),
        ("lmacProcessTBSuccess", "lmac.o", ".wifi0iram.5"),
        ("lmacProcessTxSuccess", "lmac.o", ".wifiextrairam.6"),
        ("lmacProcessTxComplete", "lmac.o", ".wifiextrairam.16"),
        ("is_lmac_idle", "lmac.o", ".wifi0iram.28"),
        ("wdev_csi_len_align", "wdev.o", ".wifislpiram.14"),
        ("wdev_bank_store", "wdev.o", ".wifi0iram.3"),
        ("wdev_mac_reg_store", "wdev.o", ".wifi0iram.6"),
        ("wdev_bank_load", "wdev.o", ".wifi0iram.4"),
        ("wdev_mac_reg_load", "wdev.o", ".wifi0iram.5"),
        ("wdev_mac_special_reg_load", "wdev.o", ".wifi0iram.7"),
        ("wdev_mac_special_reg_store", "wdev.o", ".wifi0iram.8"),
        ("wdev_mac_wakeup", "wdev.o", ".wifi0iram.11"),
        ("wdev_is_data_in_rxlist", "wdev.o", ".iram1.12"),
        ("wdev_mac_sleep", "wdev.o", ".wifi0iram.13"),
        ("wDevCheckBlockError", "wdev.o", ".wifislprxiram.45"),
        ("wDev_GetNoiseFloor", "wdev.o", ".wifiorslpiram.21"),
        ("wDev_record_ftm_data", "wdev.o", ".wifislprxiram.22"),
        ("wdev_process_tbtt", "wdev.o", ".iram1.33"),
        ("wdev_process_tsf_timer", "wdev.o", ".iram1.34"),
        ("wdev_process_beacon_filter", "wdev.o", ".iram1.35"),
        ("wDev_ProcessFiq", "wdev.o", ".iram1.36"),
        ("wdev_record_rx_linked_list", "wdev.o", ".iram1.38"),
        ("wdev_dump_rx_linked_list", "wdev.o", ".iram1.39"),
        ("wDev_AppendRxBlocks", "wdev.o", ".wifislprxiram.43"),
        ("wDev_DiscardFrame", "wdev.o", ".wifislpiram.20"),
        ("wDev_IndicateFrame", "wdev.o", ".wifislprxiram.17"),
        ("wDev_IndicateAmpdu", "wdev.o", ".wifirxiram.19"),
        ("wDev_ProcessRxSucData", "wdev.o", ".wifislprxiram.23"),
        ("wdevProcessRxSucDataAll", "wdev.o", ".wifislprxiram.24"),
        ("pp_delete_task_manually", "pp.o", ".text.pp_delete_task_manually"),
        ("pp_hdrsize", "pp.o", ".wifislpiram.4"),
        ("ppProcessRxPktHdr", "pp.o", ".wifirxiram.5"),
        ("pp_process_hmac_waiting_txq", "pp.o", ".wifi0iram.6"),
        ("ppTxProtoProc", "pp.o", ".wifi0iram.10"),
        ("ppRecycleRxPkt", "pp.o", ".wifiextrairam.15"),
        ("pp_coex_tx_release", "pp.o", ".wifiextrairam.17"),
        ("ppProcTxCallback", "pp.o", ".wifi0iram.18"),
        ("pp_coex_tx_request", "pp.o", ".wifi0iram.21"),
        ("ppRxProtoProc", "pp.o", ".wifislprxiram.23"),
        ("ppRxFragmentProc", "pp.o", ".wifirxiram.25"),
        ("is_fragmented_pkt", "pp.o", ".wifirxiram.28"),
        ("ppPauseTxAMPDU", "pp.o", ".wifiextrairam.32"),
        ("ppResumeTxAMPDU", "pp.o", ".wifi0iram.33"),
        ("ppCalSubFrameLength", "pp.o", ".wifi0iram.34"),
        ("ppEmptyDelimiterLength", "pp.o", ".wifi0iram.35"),
        ("ppAdd2AMPDUTail", "pp.o", ".wifiextrairam.36"),
        ("ppSubFromAMPDU", "pp.o", ".wifi0iram.37"),
        ("ppTxqUpdateBitmap", "pp.o", ".wifiextrairam.43"),
        ("ppEnqueueTxDone", "pp.o", ".wifiextrairam.47"),
        ("ppDequeueTxDone_Locked", "pp.o", ".wifiextrairam.49"),
        ("ppProcTxDone", "pp.o", ".wifiextrairam.19"),
        ("ppEnqueueRxq", "pp.o", ".wifislprxiram.50"),
        ("ppDequeueRxq_Locked", "pp.o", ".wifislprxiram.51"),
        ("ppRxPkt", "pp.o", ".wifislprxiram.29"),
        ("ppTask", "pp.o", ".wifi0iram.8"),
        ("ppGetTxframe", "pp.o", ".wifiextrairam.59"),
        ("ppSearchTxQueue", "pp.o", ".wifi0iram.62"),
        ("pp_post", "pp.o", ".iram1.66"),
        ("ppMapWaitTxq", "pp.o", ".wifiextrairam.63"),
        ("ppProcessWaitingQueue", "pp.o", ".wifiextrairam.64"),
        ("ppSelectNextQueue", "pp.o", ".wifiextrairam.61"),
        ("ppSearchTxframe", "pp.o", ".wifi0iram.60"),
        ("ppMapTxQueue", "pp.o", ".wifi0iram.65"),
        ("ppProcTxSecFrame", "pp.o", ".wifi0iram.68"),
        ("ppCalFrameTimes", "pp.o", ".wifi0iram.70"),
        ("ppTxPkt", "pp.o", ".wifi0iram.11"),
        ("ppAssembleAMPDU", "pp.o", ".wifiextrairam.38"),
        ("ppCalTxAMPDULength", "pp.o", ".wifi0iram.41"),
        ("ppAMPDU2Normal", "pp.o", ".wifiextrairam.40"),
        ("ppProcessTxQ", "pp.o", ".wifi0iram.22"),
        ("ppResortTxAMPDU", "pp.o", ".wifi0iram.44"),
        ("ppDirectRecycleAmpdu", "pp.o", ".wifiextrairam.71"),
        ("ppRecycleAmpdu", "pp.o", ".wifiextrairam.72"),
        ("ppRegressAmpdu", "pp.o", ".wifiextrairam.73"),
        ("ppProcessLifeTime", "pp.o", ".wifi0iram.74"),
        ("pm_beacon_miss_exceeded_wakeup_disabled", "pm.o", ".wifislprxiram.24"),
        ("pm_beacon_monitor_tbtt_allowed", "pm.o", ".wifislprxiram.25"),
        ("pm_beacon_monitor_tbtt_start", "pm.o", ".wifislprxiram.26"),
        ("pm_beacon_monitor_tbtt_stop", "pm.o", ".wifislprxiram.27"),
        ("pm_beacon_monitor_tbtt_timeout_process", "pm.o", ".wifislprxiram.41"),
        ("pm_beacon_monitor_timeout_process", "pm.o", ".wifislprxiram.40"),
        ("pm_check_state", "pm.o", ".wifislprxiram.34"),
        ("pm_clear_wakeup_signal", "pm.o", ".iram1.64"),
        ("pm_connectionless_wake_interval_timeout_process", "pm.o", ".wifislpiram.42"),
        ("pm_connectionless_wake_window_timeout_process", "pm.o", ".wifislpiram.43"),
        ("pm_disable_beacon_monitor_timer", "pm.o", ".wifislprxiram.29"),
        ("pm_disable_dream_timer", "pm.o", ".wifislpiram.18"),
        ("pm_disable_sleep_delay_timer", "pm.o", ".wifislprxiram.20"),
        ("pm_dream", "pm.o", ".wifislprxiram.30"),
        ("pm_enable_active_timer", "pm.o", ".wifirxiram.17"),
        ("pm_enable_beacon_monitor_timer", "pm.o", ".wifislprxiram.28"),
        ("pm_enable_dream_timer", "pm.o", ".wifislpiram.19"),
        ("pm_get_connectionless_status", "pm.o", ".wifislpiram.4"),
        ("pm_get_tbtt_count", "pm.o", ".wifislprxiram.22"),
        ("pm_handle_tbtt_interval", "pm.o", ".wifislpiram.36"),
        ("pm_hmac_rx_data_process", "pm.o", ".wifirxiram.49"),
        ("pm_is_waked", "pm.o", ".wifislprxiram.2"),
        ("pm_local_tsf_process", "pm.o", ".wifislpiram.35"),
        ("pm_on_beacon_rx", "pm.o", ".wifislprxiram.55"),
        ("pm_on_data_rx", "pm.o", ".wifirxiram.56"),
        ("pm_on_data_tx", "pm.o", ".wifiextrairam.57"),
        ("pm_on_tbtt", "pm.o", ".wifislprxiram.52"),
        ("pm_on_tsf_timer", "pm.o", ".wifislprxiram.53"),
        ("pm_parse_beacon", "pm.o", ".wifislprxiram.12"),
        ("pm_parse_beacon_trace", "pm.o", ".iram1.7"),
        ("pm_process_tim", "pm.o", ".wifislprxiram.39"),
        ("pm_rx_beacon_process", "pm.o", ".wifislprxiram.46"),
        ("pm_rx_data_process", "pm.o", ".wifirxiram.48"),
        ("pm_save_tbtt_info", "pm.o", ".wifislprxiram.23"),
        ("pm_scale_listen_interval", "pm.o", ".wifislprxiram.5"),
        ("pm_set_beacon_duration", "pm.o", ".wifislprxiram.65"),
        ("pm_sleep", "pm.o", ".wifislprxiram.31"),
        ("pm_sleep_for", "pm.o", ".wifislprxiram.3"),
        ("pm_tbtt_process", "pm.o", ".wifislprxiram.45"),
        ("pm_tx_data_process", "pm.o", ".wifiextrairam.47"),
        ("pm_update_by_connectionless_status", "pm.o", ".wifislpiram.21"),
        ("pm_update_next_tbtt", "pm.o", ".wifislpiram.38"),
        ("rom1_wifi_tx_dig_gain", "phy_tx_gain.o", ".iram1"),
        ("bias_dreg_i2c_set", "phy_i2c.o", ".iram1"),
        ("btbb_wifi_bb_cfg2", "phy_reg.o", ".iram1"),
        ("phy_close_rf", "phy_api.o", ".iram1"),
        ("phy_dig_reg_backup", "phy_feature.o", ".iram1"),
        ("phy_freq_mem_backup", "phy_feature.o", ".iram1"),
        ("phy_freq_module_resetn", "phy_hw_freq.o", ".iram1"),
        ("phy_i2c_bbtop_wakeup", "phy_i2c.o", ".iram1"),
        ("phy_i2c_enter_critical", "phy_i2c.o", ".iram1"),
        ("phy_i2c_exit_critical", "phy_i2c.o", ".iram1"),
        ("phy_wakeup_init", "phy_api.o", ".iram1"),
        ("phy_wifi_enable_set", "phy_reg.o", ".iram1"),
        ("phy_xpd_tsens", "phy_api.o", ".iram1"),
        ("ram1_fe_i2c_reg_renew", "phy_reg.o", ".iram1"),
        ("ram1_phy_close_rf", "phy_init.o", ".iram1"),
        ("ram1_phy_dis_hw_set_freq", "phy_hw_freq.o", ".iram1"),
        ("ram1_phy_wakeup_init", "phy_init.o", ".iram1"),
        ("ram1_set_pbus_reg", "phy_reg.o", ".iram1"),
        ("rom1_chip_i2c_readReg", "phy_i2c.o", ".iram1"),
        ("rom1_chip_i2c_writeReg", "phy_i2c.o", ".iram1"),
        ("rom1_disable_wifi_agc", "phy_reg.o", ".iram1"),
        ("rom1_enable_wifi_agc", "phy_reg.o", ".iram1"),
        ("rom1_get_i2c_hostid", "phy_i2c.o", ".iram1"),
        ("rom1_i2c_master_reset", "phy_basic.o", ".iram1"),
        ("rom1_phy_en_hw_set_freq", "phy_hw_freq.o", ".iram1"),
        ("rom1_phy_i2c_init1", "phy_i2c.o", ".iram1"),
        ("rom1_tx_paon_set", "phy_reg.o", ".iram1"),
        ("rom_agc_reg_init", "phy_reg.o", ".iram1"),
        ("rom_bb_reg_init", "phy_reg.o", ".iram1"),
        ("rom_bt_filter_reg", "phy_reg.o", ".iram1"),
        ("rom_bt_tx_dig_gain", "phy_reg.o", ".iram1"),
        ("rom_open_i2c_xpd", "phy_reg.o", ".iram1"),
        ("rom_phy_ant_init", "phy_reg.o", ".iram1"),
        ("rom_phy_bbpll_cal", "phy_reg.o", ".iram1"),
        ("rom_phy_dig_reg_backup", "phy_feature.o", ".iram1"),
        ("rom_phy_freq_mem_backup", "phy_reg.o", ".iram1"),
        ("rom_phy_reg_init", "phy_init.o", ".iram1"),
        ("rom_phy_xpd_rf", "phy_init.o", ".iram1"),
        ("rom_set_chan_reg", "phy_basic.o", ".iram1"),
        ("rom_set_tx_dig_gain", "phy_reg.o", ".iram1"),
        ("rom_set_txcap_reg", "phy_i2c.o", ".iram1"),
        ("rom_wifi_agc_sat_gain", "phy_reg.o", ".iram1"),
        ("rom_write_txrate_power_offset", "phy_reg.o", ".iram1"),
        ("rx_11b_opt", "phy_reg.o", ".iram1"),
        ("rx_agc_reg_opt", "phy_reg.o", ".iram1"),
        ("wait_freq_set_busy", "phy_hw_freq.o", ".iram1"),
        ("coex_bt_release", "coexist_api.o", ".iram1.11"),
        ("coex_bt_request", "coexist_api.o", ".iram1.10"),
        ("coex_core_pti_get", "coexist_core.o", ".coexiram.3"),
        ("coex_core_release", "coexist_core.o", ".iram1.6"),
        ("coex_core_request", "coexist_core.o", ".iram1.5"),
        ("coex_core_status_get", "coexist_core.o", ".coexiram.9"),
        ("coex_core_timer_idx_get", "coexist_core.o", ".iram1.4"),
        ("coex_dbg_output", "coexist_dbg.o", ".iram1.3"),
        ("coex_hw_timer_disable", "coexist_hw.o", ".coexiram.3"),
        ("coex_hw_timer_enable", "coexist_hw.o", ".coexiram.2"),
        ("coex_hw_timer_set", "coexist_hw.o", ".coexiram.1"),
        ("coex_schm_curr_phase_idx_get", "coexist_scheme.o", ".coexiram.4"),
        ("coex_schm_interval_set", "coexist_scheme.o", ".coexiram.5"),
        ("coex_schm_lock", "coexist_scheme.o", ".coexiram.1"),
        ("coex_schm_status_bitmap_get", "coexist_scheme.o", ".coexiram.3"),
        ("coex_schm_unlock", "coexist_scheme.o", ".coexiram.2"),
        ("coex_status_get", "coexist_api.o", ".coexiram.12"),
        ("coex_wifi_release", "coexist_api.o", ".coexiram.9"),
    ):
        entries[symbol] = (member, section)
    if len(sys.argv) > 1 and Path(sys.argv[1]).name == "libbtdm_app_flash.a":
        w59_cb = runpy.run_path(str(HERE / "rv32-capacity/wave59_callbacks.py"))
        for sym, (mem, sec) in w59_cb["META"].items():
            entries[sym] = (mem, sec)
    if len(sys.argv) > 1 and Path(sys.argv[1]).name == "libble_mesh.a":
        w60_cb = runpy.run_path(str(HERE / "rv32-capacity/wave60_callbacks.py"))
        for sym, (mem, sec) in w60_cb["W60_LINK_META"]["meta"].items():
            entries[sym] = (mem, sec)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("functions", nargs="*", help="whole global bodies to remove")
    parser.add_argument("--getter", action="store_true", help="remove the manifest's getter pilot bodies")
    parser.add_argument("--compare", action="append", default=[], choices=COMPARISONS)
    parser.add_argument("--keep-member", action="append", default=[],
                        help="leave this member's retail code intact (hybrid bisection builds)")
    parser.add_argument("--keep-function", action="append", default=[],
                        help="leave this function's retail body in place (hybrid bisection builds)")
    parser.add_argument("--weaken-kept-data", action="store_true",
                        help="hybrid builds: weaken the global data of kept members and of the members of kept "
                             "functions, so the C definitions stay the single copy of that state")
    parser.add_argument("--drop-member", action="append", default=[],
                        help="delete this member from the output: its data is defined in C (data_verify.py)")
    parser.add_argument("--ar", required=True)
    parser.add_argument("--objcopy", required=True)
    args = parser.parse_intermixed_args()
    retire = set(args.functions)
    if args.getter:
        retire.update(manifest["getter_pilot_retire"])
    retained = set(args.compare)
    kept = set(args.keep_member)
    retire = {name for name in retire if (name not in entries or entries[name][0] not in kept)
              and name not in args.keep_function}
    retained = {name for name in retained if entries[name][0] not in kept}
    args.compare = [name for name in args.compare if entries[name][0] not in kept]
    invalid = (retire & retained) | (retire - entries.keys())
    if invalid:
        parser.error("conflicting or unknown removal: " + ", ".join(sorted(invalid)))
    dropped = [m for m in dict.fromkeys(args.drop_member) if m not in kept]
    if args.archive.resolve() == args.output.resolve() or not (retire or args.compare or kept or args.keep_function
                                                               or dropped):
        parser.error("supply a distinct output archive and at least one edit")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() not in {
        line.split()[0] for line in (HERE / "c3-radio-archives.sha256").read_text().splitlines() if line.strip()
    }:
        parser.error("input differs from the pinned retail archive")

    removals = defaultdict(dict)
    aliases = defaultdict(list)
    for name in sorted(retire):
        member, section = entries[name]
        removals[member][name] = section
    if args.archive.name == "libble_mesh.a":
        for _m in ("agg_srv.c.o", "lcd_srv.c.o", "sar_srv.c.o", "srpl_srv.c.o"):
            removals.setdefault(_m, {})
    for name in dict.fromkeys(args.compare):
        member, section = entries[name]
        aliases[member].extend(comparison_args(name, section))

    scan_imports = {name for function in retire for name in SCAN_IMPORTS.get(function, ())}
    weaken = set()
    if args.weaken_kept_data:
        weaken = kept | {entries[name][0] for name in args.keep_function if name in entries}
        for member in weaken:
            aliases.setdefault(member, [])
    with tempfile.TemporaryDirectory(dir=args.output.parent) as stage:
        stage = Path(stage)
        members = []
        for member in sorted(removals.keys() | aliases.keys()):
            obj = stage / member
            if member in removals:
                remove_member(args.archive, obj, member, removals[member], args.ar, args.objcopy)
            else:
                obj.write_bytes(subprocess.check_output([args.ar, "p", args.archive, member]))
            options = aliases[member]
            if member in weaken:
                options.extend(arg for name in global_data(obj) for arg in ("--weaken-symbol", name))
            if member == "ieee80211_scan.o" and scan_imports:
                options.extend(scan_aliases(obj, scan_imports))
            if options:
                subprocess.run([args.objcopy, *options, obj], check=True)
            members.append(obj)
        archive = stage / args.archive.name
        shutil.copyfile(args.archive, archive)
        if members:
            subprocess.run([args.ar, "rs", archive, *members], check=True)
        if dropped:
            listed = set(subprocess.check_output([args.ar, "t", archive], text=True).split())
            missing = [m for m in dropped if m not in listed]
            if missing:
                parser.error("no such member to drop: " + ", ".join(missing))
            subprocess.run([args.ar, "d", archive, *dropped], check=True)
            subprocess.run([args.ar, "s", archive], check=True)
        archive.replace(args.output)


if __name__ == "__main__":
    main()
