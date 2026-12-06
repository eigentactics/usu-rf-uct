# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Leave undefined references to the pilot functions and remove their original sections."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from elftools.elf.elffile import ELFFile


def remove_member(archive, output, member, sections, ar, objcopy):
    image = bytearray(subprocess.check_output([ar, "p", archive, member]))
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / member
        path.write_bytes(image)
        with path.open("rb") as stream:
            elf = ELFFile(stream)
            if elf.elfclass != 32 or not elf.little_endian or elf["e_machine"] != "EM_RISCV":
                raise ValueError("expected a little-endian RV32 archive member")
            symbols = elf.get_section_by_name(".symtab")
            remove = []
            removed_sections = set()
            for name, section_name in sections.items():
                (index, symbol), = [(i, s) for i, s in enumerate(symbols.iter_symbols()) if s.name == name]
                section = elf.get_section(symbol["st_shndx"])
                whole_ok = (symbol["st_value"] == 0 and symbol["st_size"] == section.data_size)
                shared_iram1 = (section.name == ".iram1" and symbol["st_size"] <= section.data_size)
                if (symbol["st_info"]["bind"] not in ("STB_GLOBAL", "STB_WEAK") or
                        symbol["st_info"]["type"] != "STT_FUNC" or
                        not (whole_ok or shared_iram1) or
                        section.name != section_name):
                    raise ValueError(f"{name} must occupy a whole global/weak function section")
                # Other sections in this member call these symbols. Preserve their
                # symbol-table indices so their relocations resolve to C at final link.
                entry = symbol.entry.copy()
                entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                start = symbols["sh_offset"] + index * symbols["sh_entsize"]
                image[start:start + symbols["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                if section.name not in removed_sections:
                    removed_sections.add(section.name)
                    remove.extend(["--remove-section", section.name])
                if section.name.startswith(".text."):
                    jt = ".rodata." + section.name[6:]
                    if elf.get_section_by_name(jt) is not None and jt not in removed_sections:
                        removed_sections.add(jt)
                        remove.extend(["--remove-section", jt])
            if member == "esf_buf.o" and ".wifislprxiram.6" in sections.values() and ".wifirxiram.8" in sections.values():
                if elf.get_section_by_name(".rodata") is not None:
                    remove.extend(["--remove-section", ".rodata"])
            if member == "pm_beacon_offset.o" and "pm_beacon_offset_init" in sections:
                if elf.get_section_by_name(".text.pm_beacon_offset_resample_timeout") is not None:
                    remove.extend(["--remove-section", ".text.pm_beacon_offset_resample_timeout"])
            if member == "trc.o" and "rcAttach" in sections:
                for local_sec in (
                    ".text.rc11BRate2SchedIdx",
                    ".text.rc11GRate2SchedIdx",
                    ".text.rc11NRate2SchedIdx",
                    ".rodata.rc11NRate2SchedIdx",
                    ".text.rcBuildIndex",
                    ".text.trcResumeAmpdu.constprop.0",
                    ".text.trcStopAmpdu.constprop.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "phy_rx_cal.o" and "rfrx_sat_rst" in sections:
                if elf.get_section_by_name(".text.rfrx_sat_rst.part.1") is not None:
                    remove.extend(["--remove-section", ".text.rfrx_sat_rst.part.1"])
            if member == "coexist_core.o" and "coex_core_init" in sections:
                for local_sec in (".text.coex_core_lock", ".text.coex_core_unlock.isra.0"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "coexist_scheme.o" and "coex_schm_init" in sections:
                for local_sec in (
                    ".text.coex_schm_status_change",
                    ".text.coex_schm_is_loop_allowed",
                    ".text.coex_schm_change_phase",
                    ".text.coex_schm_timeout_process",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi_sms4_algo.o" and "wapi_sm_wpi_encrypt" in sections:
                for local_sec in (
                    ".text.sms4_crypt",
                    ".text.sms4_key_expansion",
                    ".text.wapi_sm_wpi_crypt.part.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi_glue.o" and "wapi_neg_complete" in sections:
                for local_sec in (
                    ".text.wapi_put_be32",
                    ".text.wapi_selector_to_bitfield",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "espnow.o" and "esp_now_init" in sections:
                if elf.get_section_by_name(".text.wifi_sta_restore_default_mac_wrapper") is not None:
                    remove.extend(["--remove-section", ".text.wifi_sta_restore_default_mac_wrapper"])
            if member == "sc_airkiss.o" and "KISS_Deal_with" in sections:
                for local_sec in (".text.KISS_Deal_with_ht20", ".text.KISS_Get_sequ_data"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "sc_esptouch.o" and "TOUCH_Deal_with" in sections:
                if elf.get_section_by_name(".text.TOUCH_Find_sync_ht20_end.constprop.0") is not None:
                    remove.extend(["--remove-section", ".text.TOUCH_Find_sync_ht20_end.constprop.0"])
            if member == "sc_esptouch_v2.o" and "sc_decode_data" in sections:
                if elf.get_section_by_name(".text.sc_decode_data.part.0") is not None:
                    remove.extend(["--remove-section", ".text.sc_decode_data.part.0"])
            if member == "mesh_parent.o" and "mesh_nwk_task_main" in sections:
                for local_sec in (
                    ".text.mesh_nwk_find_conflict_roots.part.0",
                    ".text.esp_mesh_set_ie.constprop.0.isra.0",
                    ".text.esp_mesh_clear_parent.part.0",
                    ".text.esp_mesh_clear_parent.constprop.0.isra.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "mesh_quick.o" and "ieee80211_vnd_mesh_quick_get" in sections:
                for local_sec in (
                    ".text.is_zero_addr",
                    ".text.is_esp_mesh_ssid",
                    ".text.is_esp_mesh_roots_announce",
                    ".text.is_esp_mesh_roots_yield",
                    ".text.is_esp_mesh_roots_fixed",
                    ".text.is_esp_mesh_roots_gone",
                    ".text._wifi_vnd_ext_mesh_roots_free.part.0",
                    ".text._mesh_roots_process_fixed.part.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "manatick.o" and "mt_init" in sections:
                for local_sec in (
                    ".text.mt_clear_lmk",
                    ".text.mt_copy_peer",
                    ".text.mt_get_key_idx.constprop.0",
                    ".text.mt_get_lmk",
                    ".text.mt_recv_cb",
                    ".text.mt_send_cb",
                    ".text.mt_set_lmk",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi.o" and "wapi_sm_init" in sections:
                for local_sec in (
                    ".text.wapi_check_addid",
                    ".text.wapi_check_mic",
                    ".text.wapi_check_uskid.constprop.0.isra.0",
                    ".text.wapi_derive_base_key",
                    ".text.wapi_get_bssid",
                    ".text.wapi_mk_mic.constprop.0.isra.0",
                    ".text.wapi_parse_wapi_ie",
                    ".text.wapi_set_ap_wapi_ie",
                    ".text.wapi_set_assoc_wapi_ie",
                    ".text.wapi_set_bssid",
                    ".text.wapi_set_key",
                    ".text.wapi_sm_ether_send",
                    ".text.wapi_sm_notify_assoc",
                    ".text.wapi_sm_rx_pkt",
                    ".text.wapi_unicast_1_3",
                    ".text.wapi_validate_pdu",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "lmac.o" and "lmacInit" in sections:
                for local_sec in (".text.offchan_in_progress", ".rodata"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "pp.o" and "pp_attach" in sections:
                for local_sec in (".text.pp_delete_task_manually", ".rodata"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "pm.o" and "pm_start" in sections:
                for local_sec in (
                    ".rodata.pm_tx_null_data_done_process.str1.4",
                    ".rodata.str1.4",
                    ".rodata_wlog_debug.33",
                    ".rodata_wlog_debug.44",
                    ".rodata_wlog_debug.50",
                    ".rodata_wlog_debug.51",
                    ".rodata_wlog_debug.66",
                    ".rodata_wlog_error.32",
                    ".rodata_wlog_error.37",
                    ".rodata_wlog_info.10",
                    ".rodata_wlog_info.11",
                    ".rodata_wlog_info.13",
                    ".rodata_wlog_info.14",
                    ".rodata_wlog_info.15",
                    ".rodata_wlog_info.16",
                    ".rodata_wlog_info.54",
                    ".rodata_wlog_info.58",
                    ".rodata_wlog_info.59",
                    ".rodata_wlog_info.6",
                    ".rodata_wlog_info.60",
                    ".rodata_wlog_info.61",
                    ".rodata_wlog_info.62",
                    ".rodata_wlog_info.63",
                    ".rodata_wlog_info.9",
                    ".text.hal_clear_sta_tsf_active_state",
                    ".text.hal_pm_unblock_txq",
                    ".text.pm_active_timeout",
                    ".text.pm_beacon_monitor_tbtt_timeout",
                    ".text.pm_beacon_monitor_timeout",
                    ".text.pm_coex_restart_timeout",
                    ".text.pm_coex_slice_wifi_timeout",
                    ".text.pm_connectionless_wake_interval_timeout",
                    ".text.pm_connectionless_wake_window_timeout",
                    ".text.pm_disable_active_timer",
                    ".text.pm_disconnected_sleep_delay_timeout",
                    ".text.pm_dream_timeout",
                    ".text.pm_illegal_beacon_logger",
                    ".text.pm_incr_coex_active_cnt",
                    ".text.pm_keep_alive_timeout",
                    ".text.pm_set_state",
                    ".text.pm_sleep_delay_timeout",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "phy_rx_cal.o" and "rfrx_sat_rst" in sections:
                if elf.get_section_by_name(".text.rfrx_sat_rst.part.1") is not None:
                    remove.extend(["--remove-section", ".text.rfrx_sat_rst.part.1"])
            if member == "coexist_core.o" and "coex_core_init" in sections:
                for local_sec in (".text.coex_core_lock", ".text.coex_core_unlock.isra.0"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "coexist_scheme.o" and "coex_schm_init" in sections:
                for local_sec in (
                    ".text.coex_schm_status_change",
                    ".text.coex_schm_is_loop_allowed",
                    ".text.coex_schm_change_phase",
                    ".text.coex_schm_timeout_process",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi_sms4_algo.o" and "wapi_sm_wpi_encrypt" in sections:
                for local_sec in (
                    ".text.sms4_crypt",
                    ".text.sms4_key_expansion",
                    ".text.wapi_sm_wpi_crypt.part.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi_glue.o" and "wapi_neg_complete" in sections:
                for local_sec in (
                    ".text.wapi_put_be32",
                    ".text.wapi_selector_to_bitfield",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "espnow.o" and "esp_now_init" in sections:
                if elf.get_section_by_name(".text.wifi_sta_restore_default_mac_wrapper") is not None:
                    remove.extend(["--remove-section", ".text.wifi_sta_restore_default_mac_wrapper"])
            if member == "sc_airkiss.o" and "KISS_Deal_with" in sections:
                for local_sec in (".text.KISS_Deal_with_ht20", ".text.KISS_Get_sequ_data"):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "sc_esptouch.o" and "TOUCH_Deal_with" in sections:
                if elf.get_section_by_name(".text.TOUCH_Find_sync_ht20_end.constprop.0") is not None:
                    remove.extend(["--remove-section", ".text.TOUCH_Find_sync_ht20_end.constprop.0"])
            if member == "sc_esptouch_v2.o" and "sc_decode_data" in sections:
                if elf.get_section_by_name(".text.sc_decode_data.part.0") is not None:
                    remove.extend(["--remove-section", ".text.sc_decode_data.part.0"])
            if member == "mesh_parent.o" and "mesh_nwk_task_main" in sections:
                for local_sec in (
                    ".text.mesh_nwk_find_conflict_roots.part.0",
                    ".text.esp_mesh_set_ie.constprop.0.isra.0",
                    ".text.esp_mesh_clear_parent.part.0",
                    ".text.esp_mesh_clear_parent.constprop.0.isra.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "mesh_quick.o" and "ieee80211_vnd_mesh_quick_get" in sections:
                for local_sec in (
                    ".text.is_zero_addr",
                    ".text.is_esp_mesh_ssid",
                    ".text.is_esp_mesh_roots_announce",
                    ".text.is_esp_mesh_roots_yield",
                    ".text.is_esp_mesh_roots_fixed",
                    ".text.is_esp_mesh_roots_gone",
                    ".text._wifi_vnd_ext_mesh_roots_free.part.0",
                    ".text._mesh_roots_process_fixed.part.0",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "manatick.o" and "mt_init" in sections:
                for local_sec in (
                    ".text.mt_clear_lmk",
                    ".text.mt_copy_peer",
                    ".text.mt_get_key_idx.constprop.0",
                    ".text.mt_get_lmk",
                    ".text.mt_recv_cb",
                    ".text.mt_send_cb",
                    ".text.mt_set_lmk",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wapi.o" and "wapi_sm_init" in sections:
                for local_sec in (
                    ".text.wapi_check_addid",
                    ".text.wapi_check_mic",
                    ".text.wapi_check_uskid.constprop.0.isra.0",
                    ".text.wapi_derive_base_key",
                    ".text.wapi_get_bssid",
                    ".text.wapi_mk_mic.constprop.0.isra.0",
                    ".text.wapi_parse_wapi_ie",
                    ".text.wapi_set_ap_wapi_ie",
                    ".text.wapi_set_assoc_wapi_ie",
                    ".text.wapi_set_bssid",
                    ".text.wapi_set_key",
                    ".text.wapi_sm_ether_send",
                    ".text.wapi_sm_notify_assoc",
                    ".text.wapi_sm_rx_pkt",
                    ".text.wapi_unicast_1_3",
                    ".text.wapi_validate_pdu",
                ):
                    if elf.get_section_by_name(local_sec) is not None:
                        remove.extend(["--remove-section", local_sec])
            if member == "wifi.o" and "txon_set" in sections:
                if elf.get_section_by_name(".text.txon_set.part.6") is not None:
                    remove.extend(["--remove-section", ".text.txon_set.part.6"])
            w56_glob = {'lld_con.o': [['lld_con_fake_rx', 'lld_con_fake_rx']], 'llm.o': [['llm_csa', 'llm_csa'], ['le_default_evt_mask', 'le_default_evt_mask']], 'rwip_driver.o': [['enc_in_buf.0', 'w56_rwip_enc_in_buf']], 'rf_txpwr.o': [['cs_bt_pwr_tbl_idx2dbm_fpga', 'cs_bt_pwr_tbl_idx2dbm_fpga'], ['cs_bt_pwr_tbl_idx2dbm_chip', 'cs_bt_pwr_tbl_idx2dbm_chip'], ['cs_bt_pwr_tbl_idx2lvl_fpga', 'cs_bt_pwr_tbl_idx2lvl_fpga'], ['cs_bt_pwr_tbl_lvl2idx_fpga', 'cs_bt_pwr_tbl_lvl2idx_fpga'], ['cs_rf_pwr_tbl_chip', 'cs_rf_pwr_tbl_chip'], ['cs_rf_pwr_tbl_fpga', 'cs_rf_pwr_tbl_fpga']], 'sdk_config.o': [['sdk_cfg_mask', 'sdk_cfg_mask'], ['sdk_cfg_opts', 'sdk_cfg_opts'], ['sdk_cfg_opts_ext', 'sdk_cfg_opts_ext'], ['s_rw_use_irq_fifo', 's_rw_use_irq_fifo']], 'sch_prog.o': [['kick_delay', 'kick_delay']], 'rf_coexist.o': [['s_coex_dynamic_pti_en', 's_coex_dynamic_pti_en']], 'flash.o': [['flash_env', 'flash_env']], 'rwip.o': [['rwip_rst_state', 'rwip_rst_state']], 'hl_itf.o': [['s_hli_null_funcs', 's_hli_null_funcs']], 'sdk_config_hl.o': [['sdk_cfg_hl_d_opts', 'sdk_cfg_hl_d_opts']], 'lld.o': [['aux_chan_idx', 'aux_chan_idx'], ['fixed_chan_idx', 'fixed_chan_idx'], ['lld_pkt_record_en', 'lld_pkt_record_en'], ['first_boot.0', 'w56_lld_first_boot']], 'lld_scan.o': [['lld_scan_evt_end_reason', 'lld_scan_evt_end_reason'], ['scan_anchor_point', 'scan_anchor_point'], ['scan_skip_count', 'scan_skip_count'], ['scan_chan_tab', 'scan_chan_tab']]}
            if Path(archive).name != "libbtdm_app_flash.a" and member in w56_glob:
                for orig_s, c_s in w56_glob[member]:
                    if orig_s != c_s:
                        remove.extend(["--redefine-sym", f"{orig_s}={c_s}"])
                    remove.extend(["--globalize-symbol", c_s])
            w56_lfns = {'lld.o': [['lld_rpa_res', '.text.lld_rpa_res'], ['lld_peer_rpa_res', '.text.lld_peer_rpa_res']], 'lld_scan.o': [['lld_scan_sched_optimize', '.iram1.2']]}
            if member in w56_lfns:
                for _lfn, lsec in w56_lfns[member]:
                    if elf.get_section_by_name(lsec) is not None and lsec not in removed_sections:
                        removed_sections.add(lsec)
                        remove.extend(["--remove-section", lsec])
            w57_glob = {'arch_main.o': [['bb_agc_mem_addr', 'bb_agc_mem_addr'], ['bb_mem_addr', 'bb_mem_addr'], ['counter.0', 'w57_arch_main_counter_0'], ['lc_mem_addr', 'lc_mem_addr'], ['s_btdm_state', 's_btdm_state'], ['CSWTCH.532', 'w57_arch_main_CSWTCH_532']], 'intc.o': [['bt_bb_intr_handle', 'bt_bb_intr_handle'], ['rwble_intr_handle', 'rwble_intr_handle']], 'llc_llcp.o': [['llcp_pdu_handler', 'llcp_pdu_handler']], 'llc_task.o': [['llc_msg_handler_tab', 'llc_msg_handler_tab']], 'llm_hci.o': [['llm_hci_command_handler_tab_ro', 'llm_hci_command_handler_tab_ro']], 'llm_scan.o': [['llm_sync_cancel_cc_act_id', 'llm_sync_cancel_cc_act_id']], 'llm_task.o': [['llm_msg_handler_tab', 'llm_msg_handler_tab']], 'misc.o': [['misc_msg_handler_tab', 'misc_msg_handler_tab']], 'nvds.o': [['nvds_env', 'nvds_env'], ['nvds_temp_buf', 'nvds_temp_buf'], ['nvds_magic_number', 'nvds_magic_number']], 'rf_coexist_hook.o': [['coex_hook_act_id_map', 'coex_hook_act_id_map'], ['s_ble_st_group_map', 's_ble_st_group_map'], ['bt_rf_coex_hooks', 'bt_rf_coex_hooks'], ['coex_hook_wifi_sleep_flag', 'coex_hook_wifi_sleep_flag'], ['CSWTCH.25', 'w57_rf_coexist_hook_CSWTCH_25'], ['coex_hook_st_group_tab', 'coex_hook_st_group_tab'], ['coex_hook_st_group_to_coex_schm_st_tab', 'coex_hook_st_group_to_coex_schm_st_tab']], 'vshci_task.o': [['ble_ext_funcs_list', 'ble_ext_funcs_list']]}
            if Path(archive).name != "libbtdm_app_flash.a" and member in w57_glob:
                for orig_s, c_s in w57_glob[member]:
                    if orig_s != c_s:
                        remove.extend(["--redefine-sym", f"{orig_s}={c_s}"])
                    remove.extend(["--globalize-symbol", c_s])
            w57_lfns = {'arch_main.o': [['btdm_funcs_table_destroy', '.text.btdm_funcs_table_destroy'], ['btdm_controller_deinit_internal', '.text.btdm_controller_deinit_internal'], ['btdm_rw_run', '.iram1.8']], 'hci_msg.o': [['hci_vendor_ble_ext_cmd_upk', '.text.hci_vendor_ble_ext_cmd_upk'], ['hci_vendor_ble_ext_cmd_cmp_evt_pk', '.text.hci_vendor_ble_ext_cmd_cmp_evt_pk'], ['hci_host_nb_cmp_pkts_cmd_pkupk', '.text.hci_host_nb_cmp_pkts_cmd_pkupk'], ['hci_le_set_ext_scan_param_cmd_upk', '.text.hci_le_set_ext_scan_param_cmd_upk'], ['hci_le_ext_create_con_cmd_upk', '.text.hci_le_ext_create_con_cmd_upk'], ['hci_le_set_ext_adv_en_cmd_upk', '.text.hci_le_set_ext_adv_en_cmd_upk'], ['hci_le_adv_report_evt_pkupk', '.text.hci_le_adv_report_evt_pkupk'], ['hci_le_dir_adv_report_evt_pkupk', '.text.hci_le_dir_adv_report_evt_pkupk'], ['hci_le_ext_adv_report_evt_pkupk', '.text.hci_le_ext_adv_report_evt_pkupk']], 'intc.o': [['bt_bb_isr_wrapper', '.iram1.5']], 'llc_llcp.o': [['ll_reject_ind_handler', '.text.ll_reject_ind_handler'], ['ll_reject_ext_ind_handler', '.text.ll_reject_ext_ind_handler'], ['ll_unknown_rsp_handler', '.text.ll_unknown_rsp_handler']], 'llc_task.o': [['llc_loc_llcp_rsp_to_handler', '.text.llc_loc_llcp_rsp_to_handler'], ['llc_rem_llcp_rsp_to_handler', '.text.llc_rem_llcp_rsp_to_handler']], 'lld_debug_snap.o': [['snap_elapsed_ms', '.text.snap_elapsed_ms']], 'llm_hci.o': [['llm_is_non_con_legacy_act_ongoing_check', '.text.llm_is_non_con_legacy_act_ongoing_check'], ['hci_rd_local_ver_info_cmd_handler', '.text.hci_rd_local_ver_info_cmd_handler'], ['hci_set_evt_mask_cmd_handler', '.text.hci_set_evt_mask_cmd_handler'], ['hci_set_evt_mask_page_2_cmd_handler', '.text.hci_set_evt_mask_page_2_cmd_handler'], ['hci_set_ctrl_to_host_flow_ctrl_cmd_handler', '.text.hci_set_ctrl_to_host_flow_ctrl_cmd_handler'], ['hci_host_buf_size_cmd_handler', '.text.hci_host_buf_size_cmd_handler'], ['hci_host_nb_cmp_pkts_cmd_handler', '.text.hci_host_nb_cmp_pkts_cmd_handler'], ['hci_le_rd_buff_size_cmd_handler', '.text.hci_le_rd_buff_size_cmd_handler'], ['hci_le_rd_wl_size_cmd_handler', '.text.hci_le_rd_wl_size_cmd_handler'], ['hci_le_rd_rslv_list_size_cmd_handler', '.text.hci_le_rd_rslv_list_size_cmd_handler'], ['hci_le_add_dev_to_rslv_list_cmd_handler', '.text.hci_le_add_dev_to_rslv_list_cmd_handler'], ['hci_le_set_rslv_priv_addr_to_cmd_handler', '.text.hci_le_set_rslv_priv_addr_to_cmd_handler'], ['hci_le_set_addr_resol_en_cmd_handler', '.text.hci_le_set_addr_resol_en_cmd_handler'], ['hci_le_rd_peer_rslv_addr_cmd_handler', '.text.hci_le_rd_peer_rslv_addr_cmd_handler'], ['hci_le_rd_loc_rslv_addr_cmd_handler', '.text.hci_le_rd_loc_rslv_addr_cmd_handler'], ['hci_le_rand_cmd_handler', '.text.hci_le_rand_cmd_handler'], ['hci_le_rd_tx_pwr_cmd_handler', '.text.hci_le_rd_tx_pwr_cmd_handler'], ['hci_le_rd_rf_path_comp_cmd_handler', '.text.hci_le_rd_rf_path_comp_cmd_handler'], ['hci_le_wr_rf_path_comp_cmd_handler', '.text.hci_le_wr_rf_path_comp_cmd_handler'], ['hci_le_set_priv_mode_cmd_handler', '.text.hci_le_set_priv_mode_cmd_handler'], ['hci_le_rd_suggted_dft_data_len_cmd_handler', '.text.hci_le_rd_suggted_dft_data_len_cmd_handler'], ['hci_le_wr_suggted_dft_data_len_cmd_handler', '.text.hci_le_wr_suggted_dft_data_len_cmd_handler'], ['hci_le_rd_max_data_len_cmd_handler', '.text.hci_le_rd_max_data_len_cmd_handler'], ['hci_le_set_dft_phy_cmd_handler', '.text.hci_le_set_dft_phy_cmd_handler'], ['hci_le_rd_supp_states_cmd_handler', '.text.hci_le_rd_supp_states_cmd_handler'], ['hci_le_set_host_ch_class_cmd_handler', '.text.hci_le_set_host_ch_class_cmd_handler'], ['hci_le_set_rand_addr_cmd_handler', '.text.hci_le_set_rand_addr_cmd_handler'], ['hci_le_rd_local_supp_feats_cmd_handler', '.text.hci_le_rd_local_supp_feats_cmd_handler'], ['hci_le_set_evt_mask_cmd_handler', '.text.hci_le_set_evt_mask_cmd_handler'], ['hci_rd_bd_addr_cmd_handler', '.text.hci_rd_bd_addr_cmd_handler'], ['hci_le_clear_rslv_list_cmd_handler', '.text.hci_le_clear_rslv_list_cmd_handler'], ['hci_le_rmv_dev_from_rslv_list_cmd_handler', '.text.hci_le_rmv_dev_from_rslv_list_cmd_handler'], ['hci_le_add_dev_to_wlst_cmd_handler', '.text.hci_le_add_dev_to_wlst_cmd_handler'], ['hci_le_rmv_dev_from_wlst_cmd_handler', '.text.hci_le_rmv_dev_from_wlst_cmd_handler'], ['hci_le_clear_wlst_cmd_handler', '.text.hci_le_clear_wlst_cmd_handler'], ['hci_rd_local_supp_feats_cmd_handler', '.text.hci_rd_local_supp_feats_cmd_handler'], ['hci_rd_local_supp_cmds_cmd_handler', '.text.hci_rd_local_supp_cmds_cmd_handler'], ['hci_reset_cmd_handler', '.text.hci_reset_cmd_handler']], 'llm_scan.o': [['llm_hash_function_blob', '.text.llm_hash_function_blob']], 'llm_task.o': [['llm_ch_map_to_handler', '.text.llm_ch_map_to_handler'], ['llm_new_host_class_to_handler', '.text.llm_new_host_class_to_handler'], ['llm_rpa_renew_to_handler', '.text.llm_rpa_renew_to_handler'], ['llm_dh_key_gen_ind_handler', '.text.llm_dh_key_gen_ind_handler'], ['llm_pub_key_gen_ind_handler', '.text.llm_pub_key_gen_ind_handler'], ['llm_encrypt_ind_handler', '.text.llm_encrypt_ind_handler']], 'misc.o': [['misc_free_em_buf_handler', '.text.misc_free_em_buf_handler']], 'nvds.o': [['nvds_null_read', '.text.nvds_null_read'], ['nvds_null_erase', '.text.nvds_null_erase'], ['nvds_null_write', '.text.nvds_null_write']], 'rf_coexist_hook.o': [['coex_hook_check_coex_schm_st', '.text.coex_hook_check_coex_schm_st'], ['coex_hook_calc_aux_adv_dur', '.text.coex_hook_calc_aux_adv_dur'], ['coex_hook_check_wifi_sleep', '.text.coex_hook_check_wifi_sleep'], ['bt_rf_coex_hook_st_param_set', '.text.bt_rf_coex_hook_st_param_set'], ['bt_rf_coex_hook_st_set', '.text.bt_rf_coex_hook_st_set']], 'vshci_task.o': [['ble_cmd_handler_register', '.text.ble_cmd_handler_register'], ['hci_vs_ble_qa_enable_ch_assess_cmd_handler', '.text.hci_vs_ble_qa_enable_ch_assess_cmd_handler'], ['hci_vendor_ble_csa_select_cmd_handler', '.text.hci_vendor_ble_csa_select_cmd_handler'], ['hci_vs_ble_qa_dis_adv_delay_cmd_handler', '.text.hci_vs_ble_qa_dis_adv_delay_cmd_handler'], ['hci_vs_ble_qa_switch_coded_phy_cmd_handler', '.text.hci_vs_ble_qa_switch_coded_phy_cmd_handler'], ['hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler', '.text.hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler'], ['hci_vs_ble_qa_scan_forever_cmd_handler', '.text.hci_vs_ble_qa_scan_forever_cmd_handler'], ['hci_vs_ble_qa_enable_cca_cmd_handler', '.text.hci_vs_ble_qa_enable_cca_cmd_handler'], ['hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler', '.text.hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler'], ['esp_ble_internal_test_reset', '.text.esp_ble_internal_test_reset'], ['hci_vs_ble_qa_reset_vs_hci_params_cmd_handler', '.text.hci_vs_ble_qa_reset_vs_hci_params_cmd_handler'], ['hci_vs_ble_qa_set_bb_agc_gain_cmd_handler', '.text.hci_vs_ble_qa_set_bb_agc_gain_cmd_handler'], ['hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler', '.text.hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler'], ['hci_vs_ble_qa_get_scan_backoff_upperlimit_cmd_handler', '.text.hci_vs_ble_qa_get_scan_backoff_upperlimit_cmd_handler'], ['hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler', '.text.hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler'], ['hci_vs_ble_qa_set_adv_aux_offset_cmd_handler', '.text.hci_vs_ble_qa_set_adv_aux_offset_cmd_handler'], ['hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler', '.text.hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler'], ['hci_vs_ble_qa_get_ctrl_status_cmd_handler', '.text.hci_vs_ble_qa_get_ctrl_status_cmd_handler'], ['hci_vs_ble_qa_set_scan_chan_cmd_handler', '.text.hci_vs_ble_qa_set_scan_chan_cmd_handler'], ['hci_vs_ble_qa_set_adv_aa_cmd_handler', '.text.hci_vs_ble_qa_set_adv_aa_cmd_handler'], ['hci_vs_ble_qa_set_scan_aa_cmd_handler', '.text.hci_vs_ble_qa_set_scan_aa_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_range_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_range_cmd_handler'], ['hci_vs_ble_qa_get_max_txpwr_cmd_handler', '.text.hci_vs_ble_qa_get_max_txpwr_cmd_handler'], ['hci_vs_ble_qa_clear_rand_addr_cmd_handler', '.text.hci_vs_ble_qa_clear_rand_addr_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler'], ['hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler', '.text.hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler'], ['hci_vs_ble_qa_get_scan_rxed_cnt_cmd_handler', '.text.hci_vs_ble_qa_get_scan_rxed_cnt_cmd_handler'], ['hci_vs_ble_qa_get_adv_txed_cnt_cmd_handler', '.text.hci_vs_ble_qa_get_adv_txed_cnt_cmd_handler'], ['hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler', '.text.hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler'], ['hci_vs_ble_qa_test_en_cmd_handler', '.text.hci_vs_ble_qa_test_en_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_cmd_handler'], ['hci_vs_ble_qa_set_txpwr_lvl_cmd_handler', '.text.hci_vs_ble_qa_set_txpwr_lvl_cmd_handler']]}
            if member in w57_lfns:
                lfn_names = {lfn for lfn, _ in w57_lfns[member]}
                for i, s in enumerate(symbols.iter_symbols()):
                    if s.name in lfn_names and s["st_shndx"] != "SHN_UNDEF":
                        entry = s.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        start = symbols["sh_offset"] + i * symbols["sh_entsize"]
                        image[start:start + symbols["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        remove.extend(["--globalize-symbol", s.name])
                for _lfn, lsec in w57_lfns[member]:
                    if elf.get_section_by_name(lsec) is not None and lsec not in removed_sections:
                        removed_sections.add(lsec)
                        remove.extend(["--remove-section", lsec])
                    if lsec.startswith(".text."):
                        jt = ".rodata." + lsec[6:]
                        if elf.get_section_by_name(jt) is not None and jt not in removed_sections:
                            removed_sections.add(jt)
                            remove.extend(["--remove-section", jt])
            w57_dotted = {'lld_debug_snap.o': [['snap_dump_txdesc.part.0', '.text.snap_dump_txdesc.part.0'], ['snap_list_cnt.isra.0', '.text.snap_list_cnt.isra.0']], 'llm_hci.o': [['hci_le_rx_test_cmd_handler.part.0', '.text.hci_le_rx_test_cmd_handler.part.0'], ['hci_le_enh_tx_test_cmd_handler.part.0', '.text.hci_le_rx_test_cmd_handler.part.0'], ['hci_le_enh_rx_test_cmd_handler.part.0', '.text.hci_le_rx_test_cmd_handler.part.0'], ['hci_le_tx_test_cmd_handler.part.0', '.text.hci_le_rx_test_cmd_handler.part.0']]}
            if member in w57_dotted:
                for _dfn, dsec in w57_dotted[member]:
                    if elf.get_section_by_name(dsec) is not None and dsec not in removed_sections:
                        removed_sections.add(dsec)
                        remove.extend(["--remove-section", dsec])
            w58_glob = {'esp_openthread_border_router.c.obj': [['s_nat64_initialized', 's_nat64_initialized'], ['s_meshcop_instance_name', 's_meshcop_instance_name'], ['s_backbone_netif', 's_backbone_netif'], ['s_second_netif', 's_second_netif']], 'esp_openthread_discovery.cpp.obj': [['_ZL15s_mdns_event_fd', '_ZL15s_mdns_event_fd'], ['_ZL25s_completed_searches_tail', '_ZL25s_completed_searches_tail'], ['_ZL25s_completed_searches_head', '_ZL25s_completed_searches_head'], ['_ZL17s_pending_queries', '_ZL17s_pending_queries']], 'esp_openthread_dns_upstream_resolver.cpp.obj': [['_ZL3TAG', '_ZL3TAG'], ['_ZL10g_resolver', '_ZL10g_resolver']], 'esp_openthread_infra_if.cpp.obj': [['_ZL7s_netif', '_ZL7s_netif'], ['_ZL9s_raw_pcb', '_ZL9s_raw_pcb'], ['_ZL14s_dhcp6_pd_pcb', '_ZL14s_dhcp6_pd_pcb']], 'esp_openthread_infra_if_second.c.obj': [['s_ra_txCount', 's_ra_txCount'], ['s_ra_moment_last', 's_ra_moment_last'], ['s_netif', 's_netif'], ['s_raw_pcb', 's_raw_pcb'], ['s_netif_ra_enabled', 's_netif_ra_enabled'], ['s_netif_prefix', 's_netif_prefix']], 'esp_openthread_meshcop_mdns.c.obj': [['s_service_published', 's_service_published'], ['s_e_service_published', 's_e_service_published']], 'esp_openthread_multicast_cache.c.obj': [['s_mf_cache_list', 's_mf_cache_list']], 'esp_openthread_multicast_router.c.obj': [['s_icmp_send_pcb', 's_icmp_send_pcb'], ['s_netif_listener_lists', 's_netif_listener_lists'], ['s_udp_send_pcb', 's_udp_send_pcb'], ['s_multicast_forwarding_enabled', 's_multicast_forwarding_enabled'], ['s_multicast_router_initialized', 's_multicast_router_initialized']], 'esp_openthread_route_table.c.obj': [['s_route_entries', 's_route_entries']], 'nat64_netif.cpp.obj': [['_ZL18s_backbone_raw_pcb', '_ZL18s_backbone_raw_pcb'], ['_ZL23s_backbone_icmp_raw_pcb', '_ZL23s_backbone_icmp_raw_pcb'], ['_ZL13s_nat64_netif', '_ZL13s_nat64_netif'], ['_ZL25s_nat64_netif_initialized', '_ZL25s_nat64_netif_initialized']]}
            if member in w58_glob:
                for orig_s, c_s in w58_glob[member]:
                    if orig_s != c_s:
                        remove.extend(["--redefine-sym", f"{orig_s}={c_s}"])
                    remove.extend(["--globalize-symbol", c_s])
            w58_lfns = {'esp_openthread_border_router.c.obj': [['esp_openthread_border_router_state_callback', '.text.esp_openthread_border_router_state_callback'], ['multicast_probe_task', '.text.multicast_probe_task'], ['esp_openthread_border_ephemeralkey_callback', '.text.esp_openthread_border_ephemeralkey_callback']], 'esp_openthread_discovery.cpp.obj': [['_ZL28handle_discovery_unsubscribePvPKc', '.text._ZL28handle_discovery_unsubscribePvPKc'], ['_ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t', '.text._ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t'], ['_ZL29get_openthread_netif_ip6_addrv', '.text._ZL29get_openthread_netif_ip6_addrv'], ['_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s', '.text._ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s'], ['_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s', '.text._ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s'], ['_ZL30mdns_query_results_free_lockedP13mdns_result_s', '.text._ZL30mdns_query_results_free_lockedP13mdns_result_s'], ['_ZL30handle_mdns_query_notificationP18mdns_search_once_s', '.text._ZL30handle_mdns_query_notificationP18mdns_search_once_s'], ['_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s', '.text._ZL22append_to_query_resultP15pending_query_tP13mdns_result_s'], ['_ZL31free_addresses_in_pending_queryP15pending_query_t', '.text._ZL31free_addresses_in_pending_queryP15pending_query_t'], ['_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t', '.text._ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t'], ['_ZL26handle_discovery_subscribePvPKc', '.text._ZL26handle_discovery_subscribePvPKc']], 'esp_openthread_dns_upstream_resolver.cpp.obj': [['_ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t', '.text._ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t'], ['_ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t', '.text._ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t']], 'esp_openthread_infra_if.cpp.obj': [['_ZL16infra_if_do_initPv', '.text._ZL16infra_if_do_initPv'], ['_ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr', '.text._ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr'], ['_ZL20netif_status_handlerP5netif', '.text._ZL20netif_status_handlerP5netif'], ['_ZL25handle_netif_receive_taskPv', '.text._ZL25handle_netif_receive_taskPv'], ['_ZL18infra_if_do_deinitPv', '.text._ZL18infra_if_do_deinitPv'], ['_ZL24infra_if_is_self_addressPv', '.text._ZL24infra_if_is_self_addressPv'], ['_ZL20dhcp6_pd_listen_taskPv', '.text._ZL20dhcp6_pd_listen_taskPv'], ['_ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt', '.text._ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt'], ['_ZL18dhcp6_pd_send_taskPv', '.text._ZL18dhcp6_pd_send_taskPv'], ['_ZL23handle_netif_state_taskPv', '.text._ZL23handle_netif_state_taskPv']], 'esp_openthread_infra_if_second.c.obj': [['append_rio_to_ra', '.text.append_rio_to_ra'], ['second_netif_do_init', '.text.second_netif_do_init'], ['icmp6_recv_second_handler', '.text.icmp6_recv_second_handler'], ['second_netif_status_handler', '.text.second_netif_status_handler'], ['second_netif_do_deinit', '.text.second_netif_do_deinit'], ['br_second_netif_callback', '.text.br_second_netif_callback'], ['notify_lwip_send_ra', '.text.notify_lwip_send_ra'], ['generate_random_time', '.text.generate_random_time'], ['second_netif_ra_send', '.text.second_netif_ra_send']], 'esp_openthread_meshcop_mdns.c.obj': [['update_meshcop_mdns', '.text.update_meshcop_mdns']], 'esp_openthread_multicast_adapter.c.obj': [['remove_multicast_listener_task', '.text.remove_multicast_listener_task'], ['add_multicast_listener_task', '.text.add_multicast_listener_task']], 'esp_openthread_multicast_cache.c.obj': [['update_mcast_filter_cache_list', '.text.update_mcast_filter_cache_list']], 'esp_openthread_multicast_router.c.obj': [['send_mldv2_joinleave_netif', '.text.send_mldv2_joinleave_netif'], ['leave_multicast_group_on_backbone_netif', '.text.leave_multicast_group_on_backbone_netif'], ['free_multicast_listener', '.text.free_multicast_listener'], ['free_all_netif_listener_list', '.text.free_all_netif_listener_list'], ['lwip_do_multicast_deinit', '.text.lwip_do_multicast_deinit'], ['multicast_router_init_on_lwip_task', '.text.multicast_router_init_on_lwip_task'], ['find_or_create_netif_listener_list', '.text.find_or_create_netif_listener_list']], 'esp_openthread_nd6.c.obj': [['nd6_append_option', '.text.nd6_append_option'], ['infra_if_raw_send_task', '.text.infra_if_raw_send_task']], 'esp_openthread_route_table.c.obj': [['route_table_remove_all_routes', '.text.route_table_remove_all_routes'], ['route_timeout_handler', '.text.route_timeout_handler'], ['is_better_route', '.text.is_better_route']], 'esp_openthread_srp_server.c.obj': [['convert_to_ot_srp_error_code', '.text.convert_to_ot_srp_error_code'], ['free_subtype_list', '.text.free_subtype_list'], ['handle_host_update', '.text.handle_host_update'], ['handle_service_update', '.text.handle_service_update']], 'nat64_netif.cpp.obj': [['_ZL18nat64_rebind_netifPv', '.text._ZL18nat64_rebind_netifPv'], ['_ZL19nat64_netif_do_initPv', '.text._ZL19nat64_netif_do_initPv'], ['_ZL19netif_init_internalP5netif', '.text._ZL19netif_init_internalP5netif'], ['_ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '.text._ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr'], ['_ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '.text._ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr'], ['_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr', '.text._ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr'], ['_ZL20turn_off_nat64_netifPv', '.text._ZL20turn_off_nat64_netifPv']]}
            if member in w58_lfns:
                lfn_names = {lfn for lfn, _ in w58_lfns[member]}
                for i, s in enumerate(symbols.iter_symbols()):
                    if s.name in lfn_names and s["st_shndx"] != "SHN_UNDEF":
                        entry = s.entry.copy()
                        entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                        start = symbols["sh_offset"] + i * symbols["sh_entsize"]
                        image[start:start + symbols["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                        remove.extend(["--globalize-symbol", s.name])
                for _lfn, lsec in w58_lfns[member]:
                    if elf.get_section_by_name(lsec) is not None and lsec not in removed_sections:
                        removed_sections.add(lsec)
                        remove.extend(["--remove-section", lsec])
                    if lsec.startswith(".text."):
                        jt = ".rodata." + lsec[6:]
                        if elf.get_section_by_name(jt) is not None and jt not in removed_sections:
                            removed_sections.add(jt)
                            remove.extend(["--remove-section", jt])
            w58_dotted = {'esp_openthread_ip6_input_hook.c.obj': [['handle_mld_input.part.0', '.text.handle_mld_input.part.0']], 'esp_openthread_srp_server.c.obj': [['split_hostname.constprop.0', '.text.split_hostname.constprop.0']]}
            if member in w58_dotted:
                for _dfn, dsec in w58_dotted[member]:
                    if elf.get_section_by_name(dsec) is not None and dsec not in removed_sections:
                        removed_sections.add(dsec)
                        remove.extend(["--remove-section", dsec])
            if Path(archive).name == "libbtdm_app_flash.a":
                w59_anchors = {'aes_ccm.o': [['.LC0', 'w59_aes_ccm_LC0']], 'aes_k2.o': [['.LC0', 'w59_aes_k2_LC0']], 'aes_k3.o': [['.LANCHOR0', 'w59_aes_k3_LANCHOR0']], 'aes_k4.o': [['.LANCHOR0', 'w59_aes_k4_LANCHOR0']], 'arch_main.o': [['.LANCHOR5', 'w59_arch_main_LANCHOR5'], ['.LANCHOR4', 'w59_arch_main_LANCHOR4'], ['.LANCHOR7', 'w59_arch_main_LANCHOR7'], ['.LANCHOR3', 'w59_arch_main_LANCHOR3'], ['.LANCHOR0', 'w59_arch_main_LANCHOR0'], ['.LANCHOR2', 'w59_arch_main_LANCHOR2'], ['.LANCHOR6', 'w59_arch_main_LANCHOR6'], ['.LANCHOR1', 'w59_arch_main_LANCHOR1'], ['.LC0', 'w59_arch_main_LC0'], ['.LC1', 'w59_arch_main_LC1'], ['.LC2', 'w59_arch_main_LC2'], ['.LC3', 'w59_arch_main_LC3'], ['.LC4', 'w59_arch_main_LC4'], ['.LC5', 'w59_arch_main_LC5'], ['.LC6', 'w59_arch_main_LC6'], ['.LC7', 'w59_arch_main_LC7'], ['.LC8', 'w59_arch_main_LC8'], ['.LC9', 'w59_arch_main_LC9'], ['.LC10', 'w59_arch_main_LC10'], ['.LC11', 'w59_arch_main_LC11'], ['.LC12', 'w59_arch_main_LC12'], ['.LC13', 'w59_arch_main_LC13'], ['.LC14', 'w59_arch_main_LC14'], ['.LC15', 'w59_arch_main_LC15'], ['.LC16', 'w59_arch_main_LC16'], ['.LC17', 'w59_arch_main_LC17'], ['.LC18', 'w59_arch_main_LC18'], ['.LC19', 'w59_arch_main_LC19'], ['.LC20', 'w59_arch_main_LC20'], ['.LC21', 'w59_arch_main_LC21'], ['.LC22', 'w59_arch_main_LC22'], ['.LC23', 'w59_arch_main_LC23'], ['.LC24', 'w59_arch_main_LC24'], ['.LC25', 'w59_arch_main_LC25'], ['.LC26', 'w59_arch_main_LC26'], ['.LC27', 'w59_arch_main_LC27'], ['.LC28', 'w59_arch_main_LC28'], ['.LC29', 'w59_arch_main_LC29'], ['.LC30', 'w59_arch_main_LC30']], 'ble_log.o': [['.LANCHOR2', 'w59_ble_log_LANCHOR2'], ['.LANCHOR0', 'w59_ble_log_LANCHOR0'], ['.LANCHOR1', 'w59_ble_log_LANCHOR1']], 'ble_log_async_output.o': [['.LANCHOR0', 'w59_ble_log_async_output_LANCHOR0'], ['.LC0', 'w59_ble_log_async_output_LC0'], ['.LC1', 'w59_ble_log_async_output_LC1']], 'ble_util_buf.o': [['.LC0', 'w59_ble_util_buf_LC0']], 'bt_rw_v9.o': [['.LC0', 'w59_bt_rw_v9_LC0'], ['.LC1', 'w59_bt_rw_v9_LC1'], ['.LC2', 'w59_bt_rw_v9_LC2'], ['.LC3', 'w59_bt_rw_v9_LC3'], ['.LC4', 'w59_bt_rw_v9_LC4'], ['.LC5', 'w59_bt_rw_v9_LC5']], 'co_list.o': [['.LC0', 'w59_co_list_LC0']], 'co_utils.o': [['.LC0', 'w59_co_utils_LC0']], 'coex_schm.o': [['.LANCHOR0', 'w59_coex_schm_LANCHOR0'], ['.LC0', 'w59_coex_schm_LC0']], 'ecc_p256.o': [['.LC0', 'w59_ecc_p256_LC0']], 'eif.o': [['.LC0', 'w59_eif_LC0'], ['.LC1', 'w59_eif_LC1'], ['.LC2', 'w59_eif_LC2']], 'emi.o': [['.LC0', 'w59_emi_LC0'], ['.LC1', 'w59_emi_LC1'], ['.LC2', 'w59_emi_LC2'], ['.LC3', 'w59_emi_LC3'], ['.LC4', 'w59_emi_LC4'], ['.LC5', 'w59_emi_LC5'], ['.LC6', 'w59_emi_LC6'], ['.LC7', 'w59_emi_LC7'], ['.LC8', 'w59_emi_LC8'], ['.LC9', 'w59_emi_LC9'], ['.LC10', 'w59_emi_LC10'], ['.LC11', 'w59_emi_LC11'], ['.LC13', 'w59_emi_LC13'], ['.LC12', 'w59_emi_LC12'], ['.LC14', 'w59_emi_LC14'], ['.LC15', 'w59_emi_LC15'], ['.LC16', 'w59_emi_LC16'], ['.LC17', 'w59_emi_LC17'], ['.LC18', 'w59_emi_LC18'], ['.LC19', 'w59_emi_LC19']], 'flash.o': [['.LANCHOR0', 'w59_flash_LANCHOR0'], ['.LANCHOR1', 'w59_flash_LANCHOR1']], 'h4tl.o': [['.LANCHOR0', 'w59_h4tl_LANCHOR0'], ['.LANCHOR1', 'w59_h4tl_LANCHOR1'], ['.LC0', 'w59_h4tl_LC0']], 'hci.o': [['.LANCHOR0', 'w59_hci_LANCHOR0'], ['.LANCHOR1', 'w59_hci_LANCHOR1'], ['.LC0', 'w59_hci_LC0']], 'hci_msg.o': [['.LANCHOR0', 'w59_hci_msg_LANCHOR0'], ['.LANCHOR1', 'w59_hci_msg_LANCHOR1'], ['.LANCHOR2', 'w59_hci_msg_LANCHOR2'], ['.LANCHOR4', 'w59_hci_msg_LANCHOR4'], ['.LANCHOR3', 'w59_hci_msg_LANCHOR3'], ['.LC0', 'w59_hci_msg_LC0'], ['.LC1', 'w59_hci_msg_LC1'], ['.LC2', 'w59_hci_msg_LC2'], ['.LC3', 'w59_hci_msg_LC3'], ['.LC4', 'w59_hci_msg_LC4'], ['.LC5', 'w59_hci_msg_LC5'], ['.LC6', 'w59_hci_msg_LC6'], ['.LC26', 'w59_hci_msg_LC26'], ['.LC42', 'w59_hci_msg_LC42'], ['.LC22', 'w59_hci_msg_LC22'], ['.LC56', 'w59_hci_msg_LC56'], ['.LC44', 'w59_hci_msg_LC44'], ['.LC19', 'w59_hci_msg_LC19'], ['.LC60', 'w59_hci_msg_LC60'], ['.LC61', 'w59_hci_msg_LC61'], ['.LC27', 'w59_hci_msg_LC27'], ['.LC33', 'w59_hci_msg_LC33'], ['.LC24', 'w59_hci_msg_LC24'], ['.LC25', 'w59_hci_msg_LC25'], ['.LC28', 'w59_hci_msg_LC28'], ['.LC29', 'w59_hci_msg_LC29'], ['.LC30', 'w59_hci_msg_LC30'], ['.LC31', 'w59_hci_msg_LC31'], ['.LC32', 'w59_hci_msg_LC32'], ['.LC34', 'w59_hci_msg_LC34'], ['.LC35', 'w59_hci_msg_LC35'], ['.LC36', 'w59_hci_msg_LC36'], ['.LC37', 'w59_hci_msg_LC37'], ['.LC38', 'w59_hci_msg_LC38'], ['.LC39', 'w59_hci_msg_LC39'], ['.LC40', 'w59_hci_msg_LC40'], ['.LC41', 'w59_hci_msg_LC41'], ['.LC43', 'w59_hci_msg_LC43'], ['.LC45', 'w59_hci_msg_LC45'], ['.LC46', 'w59_hci_msg_LC46'], ['.LC47', 'w59_hci_msg_LC47'], ['.LC48', 'w59_hci_msg_LC48'], ['.LC49', 'w59_hci_msg_LC49'], ['.LC50', 'w59_hci_msg_LC50'], ['.LC51', 'w59_hci_msg_LC51'], ['.LC52', 'w59_hci_msg_LC52'], ['.LC53', 'w59_hci_msg_LC53'], ['.LC54', 'w59_hci_msg_LC54'], ['.LC55', 'w59_hci_msg_LC55'], ['.LC57', 'w59_hci_msg_LC57'], ['.LC58', 'w59_hci_msg_LC58'], ['.LC59', 'w59_hci_msg_LC59'], ['.LC23', 'w59_hci_msg_LC23'], ['.LC8', 'w59_hci_msg_LC8'], ['.LC9', 'w59_hci_msg_LC9'], ['.LC10', 'w59_hci_msg_LC10'], ['.LC11', 'w59_hci_msg_LC11'], ['.LC12', 'w59_hci_msg_LC12'], ['.LC13', 'w59_hci_msg_LC13'], ['.LC14', 'w59_hci_msg_LC14'], ['.LC15', 'w59_hci_msg_LC15'], ['.LC16', 'w59_hci_msg_LC16'], ['.LC17', 'w59_hci_msg_LC17'], ['.LC18', 'w59_hci_msg_LC18'], ['.LC20', 'w59_hci_msg_LC20'], ['.LC21', 'w59_hci_msg_LC21'], ['.LC7', 'w59_hci_msg_LC7']], 'hci_tl.o': [['.LC0', 'w59_hci_tl_LC0'], ['.LC1', 'w59_hci_tl_LC1'], ['.LC2', 'w59_hci_tl_LC2'], ['.LC3', 'w59_hci_tl_LC3']], 'hl_itf.o': [['.LANCHOR0', 'w59_hl_itf_LANCHOR0'], ['.LC0', 'w59_hl_itf_LC0'], ['.LC1', 'w59_hl_itf_LC1'], ['.LC2', 'w59_hl_itf_LC2']], 'intc.o': [['.LANCHOR1', 'w59_intc_LANCHOR1'], ['.LANCHOR0', 'w59_intc_LANCHOR0'], ['.LC0', 'w59_intc_LC0']], 'ke_event.o': [['.LC0', 'w59_ke_event_LC0']], 'ke_mem.o': [['.LC0', 'w59_ke_mem_LC0']], 'ke_msg.o': [['.LC0', 'w59_ke_msg_LC0']], 'ke_task.o': [['.LC0', 'w59_ke_task_LC0']], 'ke_timer.o': [['.LC0', 'w59_ke_timer_LC0']], 'llc.o': [['.LC0', 'w59_llc_LC0']], 'llc_chmap_upd.o': [['.LC0', 'w59_llc_chmap_upd_LC0'], ['.LC1', 'w59_llc_chmap_upd_LC1']], 'llc_con_upd.o': [['.LC0', 'w59_llc_con_upd_LC0'], ['.LC1', 'w59_llc_con_upd_LC1']], 'llc_disconnect.o': [['.LC0', 'w59_llc_disconnect_LC0']], 'llc_dl_upd.o': [['.LC0', 'w59_llc_dl_upd_LC0']], 'llc_encrypt.o': [['.LC0', 'w59_llc_encrypt_LC0']], 'llc_feat_exch.o': [['.LC0', 'w59_llc_feat_exch_LC0']], 'llc_hci.o': [['.LANCHOR0', 'w59_llc_hci_LANCHOR0'], ['.LANCHOR1', 'w59_llc_hci_LANCHOR1'], ['.LANCHOR2', 'w59_llc_hci_LANCHOR2'], ['.LC0', 'w59_llc_hci_LC0']], 'llc_le_ping.o': [['.LC0', 'w59_llc_le_ping_LC0']], 'llc_llcp.o': [['.LANCHOR0', 'w59_llc_llcp_LANCHOR0'], ['.LANCHOR1', 'w59_llc_llcp_LANCHOR1'], ['.LC0', 'w59_llc_llcp_LC0'], ['.LC1', 'w59_llc_llcp_LC1'], ['.LC2', 'w59_llc_llcp_LC2'], ['.LC3', 'w59_llc_llcp_LC3'], ['.LC4', 'w59_llc_llcp_LC4'], ['.LC5', 'w59_llc_llcp_LC5'], ['.LC6', 'w59_llc_llcp_LC6'], ['.LC7', 'w59_llc_llcp_LC7'], ['.LC8', 'w59_llc_llcp_LC8'], ['.LC9', 'w59_llc_llcp_LC9'], ['.LC10', 'w59_llc_llcp_LC10'], ['.LC11', 'w59_llc_llcp_LC11'], ['.LC12', 'w59_llc_llcp_LC12']], 'llc_phy_upd.o': [['.LC0', 'w59_llc_phy_upd_LC0'], ['.LC1', 'w59_llc_phy_upd_LC1']], 'llc_task.o': [['.LANCHOR0', 'w59_llc_task_LANCHOR0']], 'llc_ver_exch.o': [['.LC0', 'w59_llc_ver_exch_LC0']], 'lld.o': [['.LANCHOR7', 'w59_lld_LANCHOR7'], ['.LANCHOR5', 'w59_lld_LANCHOR5'], ['.LANCHOR4', 'w59_lld_LANCHOR4'], ['.LANCHOR2', 'w59_lld_LANCHOR2'], ['.LANCHOR1', 'w59_lld_LANCHOR1'], ['.LANCHOR0', 'w59_lld_LANCHOR0'], ['.LANCHOR3', 'w59_lld_LANCHOR3'], ['.LANCHOR6', 'w59_lld_LANCHOR6'], ['.LC0', 'w59_lld_LC0'], ['.LC1', 'w59_lld_LC1'], ['.LC3', 'w59_lld_LC3'], ['.LC4', 'w59_lld_LC4'], ['.LC5', 'w59_lld_LC5'], ['.LC6', 'w59_lld_LC6']], 'lld_adv.o': [['.LANCHOR2', 'w59_lld_adv_LANCHOR2'], ['.LANCHOR3', 'w59_lld_adv_LANCHOR3'], ['.LANCHOR0', 'w59_lld_adv_LANCHOR0'], ['.LANCHOR1', 'w59_lld_adv_LANCHOR1'], ['.LC0', 'w59_lld_adv_LC0'], ['.LC1', 'w59_lld_adv_LC1'], ['.LC2', 'w59_lld_adv_LC2'], ['.LC3', 'w59_lld_adv_LC3'], ['.LC4', 'w59_lld_adv_LC4'], ['.LC5', 'w59_lld_adv_LC5'], ['.LC6', 'w59_lld_adv_LC6'], ['.LC7', 'w59_lld_adv_LC7']], 'lld_cca.o': [['.LANCHOR0', 'w59_lld_cca_LANCHOR0'], ['.LANCHOR1', 'w59_lld_cca_LANCHOR1'], ['.LANCHOR2', 'w59_lld_cca_LANCHOR2'], ['.LC0', 'w59_lld_cca_LC0']], 'lld_con.o': [['.LANCHOR1', 'w59_lld_con_LANCHOR1'], ['.LANCHOR2', 'w59_lld_con_LANCHOR2'], ['.LANCHOR0', 'w59_lld_con_LANCHOR0'], ['.LANCHOR3', 'w59_lld_con_LANCHOR3'], ['.LANCHOR4', 'w59_lld_con_LANCHOR4'], ['.LC0', 'w59_lld_con_LC0'], ['.LC1', 'w59_lld_con_LC1'], ['.LC2', 'w59_lld_con_LC2']], 'lld_debug_snap.o': [['.LANCHOR0', 'w59_lld_debug_snap_LANCHOR0'], ['.LANCHOR9', 'w59_lld_debug_snap_LANCHOR9'], ['.LANCHOR10', 'w59_lld_debug_snap_LANCHOR10'], ['.LANCHOR11', 'w59_lld_debug_snap_LANCHOR11'], ['.LANCHOR12', 'w59_lld_debug_snap_LANCHOR12'], ['.LANCHOR13', 'w59_lld_debug_snap_LANCHOR13'], ['.LANCHOR14', 'w59_lld_debug_snap_LANCHOR14'], ['.LANCHOR15', 'w59_lld_debug_snap_LANCHOR15'], ['.LANCHOR16', 'w59_lld_debug_snap_LANCHOR16'], ['.LANCHOR17', 'w59_lld_debug_snap_LANCHOR17'], ['.LANCHOR18', 'w59_lld_debug_snap_LANCHOR18'], ['.LANCHOR1', 'w59_lld_debug_snap_LANCHOR1'], ['.LANCHOR19', 'w59_lld_debug_snap_LANCHOR19'], ['.LANCHOR20', 'w59_lld_debug_snap_LANCHOR20'], ['.LANCHOR21', 'w59_lld_debug_snap_LANCHOR21'], ['.LANCHOR22', 'w59_lld_debug_snap_LANCHOR22'], ['.LANCHOR23', 'w59_lld_debug_snap_LANCHOR23'], ['.LANCHOR24', 'w59_lld_debug_snap_LANCHOR24'], ['.LANCHOR25', 'w59_lld_debug_snap_LANCHOR25'], ['.LANCHOR26', 'w59_lld_debug_snap_LANCHOR26'], ['.LANCHOR27', 'w59_lld_debug_snap_LANCHOR27'], ['.LANCHOR28', 'w59_lld_debug_snap_LANCHOR28'], ['.LANCHOR2', 'w59_lld_debug_snap_LANCHOR2'], ['.LANCHOR29', 'w59_lld_debug_snap_LANCHOR29'], ['.LANCHOR30', 'w59_lld_debug_snap_LANCHOR30'], ['.LANCHOR3', 'w59_lld_debug_snap_LANCHOR3'], ['.LANCHOR4', 'w59_lld_debug_snap_LANCHOR4'], ['.LANCHOR5', 'w59_lld_debug_snap_LANCHOR5'], ['.LANCHOR6', 'w59_lld_debug_snap_LANCHOR6'], ['.LANCHOR7', 'w59_lld_debug_snap_LANCHOR7'], ['.LANCHOR8', 'w59_lld_debug_snap_LANCHOR8'], ['.LC0', 'w59_lld_debug_snap_LC0']], 'lld_init.o': [['.LANCHOR2', 'w59_lld_init_LANCHOR2'], ['.LANCHOR1', 'w59_lld_init_LANCHOR1'], ['.LANCHOR0', 'w59_lld_init_LANCHOR0'], ['.LC0', 'w59_lld_init_LC0'], ['.LC2', 'w59_lld_init_LC2'], ['.LC1', 'w59_lld_init_LC1']], 'lld_per_adv.o': [['.LANCHOR0', 'w59_lld_per_adv_LANCHOR0'], ['.LC0', 'w59_lld_per_adv_LC0'], ['.LC1', 'w59_lld_per_adv_LC1'], ['.LC2', 'w59_lld_per_adv_LC2']], 'lld_scan.o': [['.LANCHOR2', 'w59_lld_scan_LANCHOR2'], ['.LANCHOR0', 'w59_lld_scan_LANCHOR0'], ['.LANCHOR3', 'w59_lld_scan_LANCHOR3'], ['.LANCHOR1', 'w59_lld_scan_LANCHOR1'], ['.LC0', 'w59_lld_scan_LC0'], ['.LC1', 'w59_lld_scan_LC1'], ['.LC2', 'w59_lld_scan_LC2']], 'lld_sync.o': [['.LC0', 'w59_lld_sync_LC0'], ['.LC1', 'w59_lld_sync_LC1']], 'lld_test.o': [['.LC0', 'w59_lld_test_LC0']], 'llm.o': [['.LANCHOR3', 'w59_llm_LANCHOR3'], ['.LANCHOR0', 'w59_llm_LANCHOR0'], ['.LANCHOR2', 'w59_llm_LANCHOR2'], ['.LANCHOR1', 'w59_llm_LANCHOR1'], ['.LC0', 'w59_llm_LC0']], 'llm_adv.o': [['.LC0', 'w59_llm_adv_LC0']], 'llm_hci.o': [['.LANCHOR1', 'w59_llm_hci_LANCHOR1'], ['.LANCHOR2', 'w59_llm_hci_LANCHOR2'], ['.LANCHOR0', 'w59_llm_hci_LANCHOR0'], ['.LC0', 'w59_llm_hci_LC0']], 'llm_init.o': [['.LC0', 'w59_llm_init_LC0']], 'llm_scan.o': [['.LANCHOR0', 'w59_llm_scan_LANCHOR0'], ['.LC0', 'w59_llm_scan_LC0'], ['.LC1', 'w59_llm_scan_LC1']], 'llm_task.o': [['.LANCHOR0', 'w59_llm_task_LANCHOR0'], ['.LC0', 'w59_llm_task_LC0']], 'misc.o': [['.LANCHOR0', 'w59_misc_LANCHOR0'], ['.LANCHOR1', 'w59_misc_LANCHOR1'], ['.LC0', 'w59_misc_LC0']], 'nvds.o': [['.LANCHOR0', 'w59_nvds_LANCHOR0'], ['.LANCHOR2', 'w59_nvds_LANCHOR2'], ['.LANCHOR1', 'w59_nvds_LANCHOR1'], ['.LC0', 'w59_nvds_LC0'], ['.LC1', 'w59_nvds_LC1']], 'osi.o': [['.LC0', 'w59_osi_LC0'], ['.LC1', 'w59_osi_LC1'], ['.LC2', 'w59_osi_LC2']], 'rf_coexist.o': [['.LANCHOR0', 'w59_rf_coexist_LANCHOR0'], ['.LANCHOR1', 'w59_rf_coexist_LANCHOR1']], 'rf_coexist_hook.o': [['.LANCHOR2', 'w59_rf_coexist_hook_LANCHOR2'], ['.LANCHOR0', 'w59_rf_coexist_hook_LANCHOR0'], ['.LANCHOR6', 'w59_rf_coexist_hook_LANCHOR6'], ['.LANCHOR3', 'w59_rf_coexist_hook_LANCHOR3'], ['.LANCHOR4', 'w59_rf_coexist_hook_LANCHOR4'], ['.LANCHOR5', 'w59_rf_coexist_hook_LANCHOR5'], ['.LANCHOR1', 'w59_rf_coexist_hook_LANCHOR1'], ['.LC1', 'w59_rf_coexist_hook_LC1'], ['.LC2', 'w59_rf_coexist_hook_LC2'], ['.LC0', 'w59_rf_coexist_hook_LC0'], ['.LC3', 'w59_rf_coexist_hook_LC3']], 'rf_espressif.o': [['.LANCHOR0', 'w59_rf_espressif_LANCHOR0'], ['.LC0', 'w59_rf_espressif_LC0'], ['.LC1', 'w59_rf_espressif_LC1']], 'rf_txpwr.o': [['.LANCHOR0', 'w59_rf_txpwr_LANCHOR0'], ['.LANCHOR2', 'w59_rf_txpwr_LANCHOR2'], ['.LANCHOR1', 'w59_rf_txpwr_LANCHOR1'], ['.LANCHOR3', 'w59_rf_txpwr_LANCHOR3'], ['.LANCHOR4', 'w59_rf_txpwr_LANCHOR4'], ['.LC0', 'w59_rf_txpwr_LC0']], 'rf_util.o': [['.LANCHOR0', 'w59_rf_util_LANCHOR0']], 'rwble.o': [['.LANCHOR0', 'w59_rwble_LANCHOR0'], ['.LANCHOR1', 'w59_rwble_LANCHOR1'], ['.LANCHOR2', 'w59_rwble_LANCHOR2'], ['.LANCHOR3', 'w59_rwble_LANCHOR3'], ['.LANCHOR4', 'w59_rwble_LANCHOR4'], ['.LANCHOR5', 'w59_rwble_LANCHOR5'], ['.LANCHOR6', 'w59_rwble_LANCHOR6'], ['.LC0', 'w59_rwble_LC0']], 'rwip.o': [['.LANCHOR1', 'w59_rwip_LANCHOR1'], ['.LANCHOR0', 'w59_rwip_LANCHOR0'], ['.LC0', 'w59_rwip_LC0']], 'rwip_driver.o': [['.LANCHOR0', 'w59_rwip_driver_LANCHOR0'], ['.LC0', 'w59_rwip_driver_LC0']], 'sch_alarm.o': [['.LC0', 'w59_sch_alarm_LC0']], 'sch_arb.o': [['.LC0', 'w59_sch_arb_LC0']], 'sch_plan.o': [['.LC0', 'w59_sch_plan_LC0']], 'sch_prog.o': [['.LANCHOR0', 'w59_sch_prog_LANCHOR0'], ['.LANCHOR1', 'w59_sch_prog_LANCHOR1'], ['.LANCHOR2', 'w59_sch_prog_LANCHOR2'], ['.LANCHOR3', 'w59_sch_prog_LANCHOR3'], ['.LC0', 'w59_sch_prog_LC0'], ['.LC1', 'w59_sch_prog_LC1']], 'sch_slice.o': [['.LC0', 'w59_sch_slice_LC0']], 'sdk_config.o': [['.LANCHOR2', 'w59_sdk_config_LANCHOR2'], ['.LANCHOR4', 'w59_sdk_config_LANCHOR4'], ['.LANCHOR3', 'w59_sdk_config_LANCHOR3'], ['.LANCHOR1', 'w59_sdk_config_LANCHOR1'], ['.LANCHOR0', 'w59_sdk_config_LANCHOR0']], 'sdk_config_hl.o': [['.LANCHOR0', 'w59_sdk_config_hl_LANCHOR0']], 'task.o': [['.LANCHOR0', 'w59_task_LANCHOR0'], ['.LC0', 'w59_task_LC0'], ['.LC1', 'w59_task_LC1']], 'vhci.o': [['.LC0', 'w59_vhci_LC0'], ['.LC1', 'w59_vhci_LC1'], ['.LC2', 'w59_vhci_LC2'], ['.LC3', 'w59_vhci_LC3']], 'vshci_task.o': [['.LANCHOR0', 'w59_vshci_task_LANCHOR0'], ['.LANCHOR2', 'w59_vshci_task_LANCHOR2'], ['.LANCHOR1', 'w59_vshci_task_LANCHOR1']]}
                if member in w59_anchors:
                    for orig_s, c_s in w59_anchors[member]:
                        remove.extend(["--redefine-sym", f"{orig_s}={c_s}", "--globalize-symbol", c_s])
                w59_glob = {'arch_main.o': [['bb_agc_mem_addr', 'bb_agc_mem_addr'], ['bb_mem_addr', 'bb_mem_addr'], ['counter.0', 'w57_arch_main_counter_0'], ['lc_mem_addr', 'lc_mem_addr'], ['s_btdm_state', 's_btdm_state'], ['CSWTCH.304', 'w59_arch_main_CSWTCH_304'], ['CSWTCH.532', 'w57_arch_main_CSWTCH_532']], 'ble_log.o': [['str.0', 'w59_ble_log_str_0'], ['hex.1', 'w59_ble_log_hex_1']], 'flash.o': [['flash_env', 'flash_env']], 'hci.o': [['hci_def_evt_msk', 'hci_def_evt_msk'], ['hci_le_def_evt_msk', 'hci_le_def_evt_msk']], 'hl_itf.o': [['s_hli_null_funcs', 's_hli_null_funcs']], 'intc.o': [['bt_bb_intr_handle', 'bt_bb_intr_handle'], ['rwble_intr_handle', 'rwble_intr_handle']], 'llc_hci.o': [['llc_hci_command_handler_tab', 'llc_hci_command_handler_tab']], 'llc_llcp.o': [['llcp_pdu_handler', 'llcp_pdu_handler']], 'llc_task.o': [['llc_msg_handler_tab', 'llc_msg_handler_tab']], 'lld.o': [['aux_chan_idx', 'aux_chan_idx'], ['fixed_chan_idx', 'fixed_chan_idx'], ['lld_pkt_record_en', 'lld_pkt_record_en'], ['first_boot.0', 'w56_lld_first_boot']], 'lld_con.o': [['lld_con_fake_rx', 'lld_con_fake_rx'], ['__c.1', 'w59_lld_con___c_1'], ['__c.0', 'w59_lld_con___c_0']], 'lld_debug_snap.o': [['__c.30', 'w59_lld_debug_snap___c_30'], ['__c.21', 'w59_lld_debug_snap___c_21'], ['__c.20', 'w59_lld_debug_snap___c_20'], ['__c.19', 'w59_lld_debug_snap___c_19'], ['__c.18', 'w59_lld_debug_snap___c_18'], ['__c.17', 'w59_lld_debug_snap___c_17'], ['__c.16', 'w59_lld_debug_snap___c_16'], ['__c.15', 'w59_lld_debug_snap___c_15'], ['__c.14', 'w59_lld_debug_snap___c_14'], ['__c.13', 'w59_lld_debug_snap___c_13'], ['__c.12', 'w59_lld_debug_snap___c_12'], ['__c.29', 'w59_lld_debug_snap___c_29'], ['__c.11', 'w59_lld_debug_snap___c_11'], ['__c.10', 'w59_lld_debug_snap___c_10'], ['__c.9', 'w59_lld_debug_snap___c_9'], ['__c.8', 'w59_lld_debug_snap___c_8'], ['__c.7', 'w59_lld_debug_snap___c_7'], ['__c.6', 'w59_lld_debug_snap___c_6'], ['__c.5', 'w59_lld_debug_snap___c_5'], ['__c.4', 'w59_lld_debug_snap___c_4'], ['__c.3', 'w59_lld_debug_snap___c_3'], ['__c.2', 'w59_lld_debug_snap___c_2'], ['__c.28', 'w59_lld_debug_snap___c_28'], ['__c.1', 'w59_lld_debug_snap___c_1'], ['__c.0', 'w59_lld_debug_snap___c_0'], ['__c.27', 'w59_lld_debug_snap___c_27'], ['__c.26', 'w59_lld_debug_snap___c_26'], ['__c.25', 'w59_lld_debug_snap___c_25'], ['__c.24', 'w59_lld_debug_snap___c_24'], ['__c.23', 'w59_lld_debug_snap___c_23'], ['__c.22', 'w59_lld_debug_snap___c_22']], 'lld_init.o': [['init_rx_aux_data', 'init_rx_aux_data']], 'lld_scan.o': [['lld_scan_evt_end_reason', 'lld_scan_evt_end_reason'], ['scan_anchor_point', 'scan_anchor_point'], ['scan_skip_count', 'scan_skip_count'], ['scan_chan_tab', 'scan_chan_tab']], 'llm.o': [['llm_csa', 'llm_csa'], ['le_default_evt_mask', 'le_default_evt_mask']], 'llm_hci.o': [['llm_hci_command_handler_tab_ro', 'llm_hci_command_handler_tab_ro']], 'llm_scan.o': [['llm_sync_cancel_cc_act_id', 'llm_sync_cancel_cc_act_id']], 'llm_task.o': [['llm_msg_handler_tab', 'llm_msg_handler_tab']], 'misc.o': [['misc_msg_handler_tab', 'misc_msg_handler_tab']], 'nvds.o': [['nvds_env', 'nvds_env'], ['nvds_temp_buf', 'nvds_temp_buf'], ['nvds_magic_number', 'nvds_magic_number']], 'rf_coexist.o': [['s_coex_dynamic_pti_en', 's_coex_dynamic_pti_en'], ['bt_rf_coex_cfg_rom', 'bt_rf_coex_cfg_rom'], ['legacy_adv_dynamic_pti_param_rom', 'legacy_adv_dynamic_pti_param_rom'], ['conn_dynamic_pti_param_rom', 'conn_dynamic_pti_param_rom'], ['ext_adv_dynamic_pti_param_rom', 'ext_adv_dynamic_pti_param_rom'], ['per_adv_dynamic_pti_param_rom', 'per_adv_dynamic_pti_param_rom'], ['ext_scan_dynamic_param_rom', 'ext_scan_dynamic_param_rom'], ['sync_scan_dynamic_param_rom', 'sync_scan_dynamic_param_rom'], ['conn_phy_coded_max_data_time_param_rom', 'conn_phy_coded_max_data_time_param_rom']], 'rf_coexist_hook.o': [['coex_hook_act_id_map', 'coex_hook_act_id_map'], ['s_ble_st_group_map', 's_ble_st_group_map'], ['bt_rf_coex_hooks', 'bt_rf_coex_hooks'], ['coex_hook_wifi_sleep_flag', 'coex_hook_wifi_sleep_flag'], ['CSWTCH.22', 'w59_rf_coexist_hook_CSWTCH_22'], ['coex_hook_st_group_tab', 'coex_hook_st_group_tab'], ['coex_hook_st_group_to_coex_schm_st_tab', 'coex_hook_st_group_to_coex_schm_st_tab'], ['CSWTCH.25', 'w57_rf_coexist_hook_CSWTCH_25']], 'rf_espressif.o': [['__func__.0', 'w59_rf_espressif___func___0']], 'rf_txpwr.o': [['cs_bt_pwr_tbl_idx2dbm_fpga', 'cs_bt_pwr_tbl_idx2dbm_fpga'], ['cs_bt_pwr_tbl_idx2dbm_chip', 'cs_bt_pwr_tbl_idx2dbm_chip'], ['cs_bt_pwr_tbl_idx2lvl_fpga', 'cs_bt_pwr_tbl_idx2lvl_fpga'], ['cs_bt_pwr_tbl_lvl2idx_fpga', 'cs_bt_pwr_tbl_lvl2idx_fpga'], ['cs_rf_pwr_tbl_chip', 'cs_rf_pwr_tbl_chip'], ['cs_rf_pwr_tbl_fpga', 'cs_rf_pwr_tbl_fpga']], 'rf_util.o': [['CSWTCH.1', 'w59_rf_util_CSWTCH_1']], 'rwble.o': [['__c.5', 'w59_rwble___c_5'], ['__c.4', 'w59_rwble___c_4'], ['__c.3', 'w59_rwble___c_3'], ['__c.2', 'w59_rwble___c_2'], ['__c.1', 'w59_rwble___c_1'], ['__c.0', 'w59_rwble___c_0']], 'rwip.o': [['rwip_rst_state', 'rwip_rst_state']], 'rwip_driver.o': [['enc_in_buf.0', 'w56_rwip_enc_in_buf']], 'sch_prog.o': [['kick_delay', 'kick_delay'], ['__c.1', 'w59_sch_prog___c_1'], ['__c.0', 'w59_sch_prog___c_0']], 'sdk_config.o': [['sdk_cfg_mask', 'sdk_cfg_mask'], ['sdk_cfg_opts', 'sdk_cfg_opts'], ['sdk_cfg_opts_ext', 'sdk_cfg_opts_ext'], ['s_rw_use_irq_fifo', 's_rw_use_irq_fifo']], 'sdk_config_hl.o': [['sdk_cfg_hl_d_opts', 'sdk_cfg_hl_d_opts']], 'vshci_task.o': [['vshci_msg_handler_tab', 'vshci_msg_handler_tab'], ['ble_ext_funcs_list', 'ble_ext_funcs_list']]}
                if member in w59_glob:
                    sym_names = {s.name for s in symbols.iter_symbols() if s.name}
                    for orig_s, c_s in w59_glob[member]:
                        if orig_s in sym_names:
                            if orig_s != c_s:
                                remove.extend(["--redefine-sym", f"{orig_s}={c_s}"])
                            remove.extend(["--globalize-symbol", c_s])
                w59_lfns = {'arch_main.o': [['btdm_controller_deinit_internal', '.text.btdm_controller_deinit_internal'], ['btdm_rw_run', '.text.btdm_rw_run']], 'ble_log_async_output.o': [['ble_log_async_length_get', '.text.ble_log_async_length_get'], ['ble_log_async_addr_copy', '.text.ble_log_async_addr_copy'], ['ble_log_async_timestamp_get', '.text.ble_log_async_timestamp_get'], ['ble_log_async_flush', '.text.ble_log_async_flush'], ['ble_log_async_task_func', '.text.ble_log_async_task_func']], 'hci_msg.o': [['hci_vendor_ble_ext_cmd_cmp_evt_pk', '.text.hci_vendor_ble_ext_cmd_cmp_evt_pk'], ['hci_vendor_ble_ext_cmd_upk', '.text.hci_vendor_ble_ext_cmd_upk'], ['hci_host_nb_cmp_pkts_cmd_pkupk', '.text.hci_host_nb_cmp_pkts_cmd_pkupk'], ['hci_le_ext_create_con_cmd_upk', '.text.hci_le_ext_create_con_cmd_upk'], ['hci_le_set_ext_scan_param_cmd_upk', '.text.hci_le_set_ext_scan_param_cmd_upk'], ['hci_le_set_ext_adv_en_cmd_upk', '.text.hci_le_set_ext_adv_en_cmd_upk'], ['hci_le_ext_adv_report_evt_pkupk', '.text.hci_le_ext_adv_report_evt_pkupk'], ['hci_le_dir_adv_report_evt_pkupk', '.text.hci_le_dir_adv_report_evt_pkupk'], ['hci_le_adv_report_evt_pkupk', '.text.hci_le_adv_report_evt_pkupk']], 'intc.o': [['bt_bb_isr_wrapper', '.text.bt_bb_isr_wrapper']], 'llc_llcp.o': [['ll_reject_ext_ind_handler', '.text.ll_reject_ext_ind_handler'], ['ll_reject_ind_handler', '.text.ll_reject_ind_handler'], ['ll_unknown_rsp_handler', '.text.ll_unknown_rsp_handler']], 'llc_task.o': [['llc_loc_llcp_rsp_to_handler', '.text.llc_loc_llcp_rsp_to_handler'], ['llc_rem_llcp_rsp_to_handler', '.text.llc_rem_llcp_rsp_to_handler']], 'lld.o': [['lld_rpa_res', '.text.lld_rpa_res'], ['lld_peer_rpa_res', '.text.lld_peer_rpa_res']], 'lld_debug_snap.o': [['snap_elapsed_ms', '.text.snap_elapsed_ms']], 'lld_scan.o': [['lld_scan_sched_optimize', '.text.lld_scan_sched_optimize']], 'llm_hci.o': [['llm_is_non_con_legacy_act_ongoing_check', '.text.llm_is_non_con_legacy_act_ongoing_check'], ['hci_le_set_dft_phy_cmd_handler', '.text.hci_le_set_dft_phy_cmd_handler'], ['hci_le_wr_suggted_dft_data_len_cmd_handler', '.text.hci_le_wr_suggted_dft_data_len_cmd_handler'], ['hci_le_rd_max_data_len_cmd_handler', '.text.hci_le_rd_max_data_len_cmd_handler'], ['hci_le_rd_suggted_dft_data_len_cmd_handler', '.text.hci_le_rd_suggted_dft_data_len_cmd_handler'], ['hci_le_wr_rf_path_comp_cmd_handler', '.text.hci_le_wr_rf_path_comp_cmd_handler'], ['hci_le_rd_rf_path_comp_cmd_handler', '.text.hci_le_rd_rf_path_comp_cmd_handler'], ['hci_le_rd_tx_pwr_cmd_handler', '.text.hci_le_rd_tx_pwr_cmd_handler'], ['hci_le_rand_cmd_handler', '.text.hci_le_rand_cmd_handler'], ['hci_le_rd_rslv_list_size_cmd_handler', '.text.hci_le_rd_rslv_list_size_cmd_handler'], ['hci_le_rd_wl_size_cmd_handler', '.text.hci_le_rd_wl_size_cmd_handler'], ['hci_le_rd_buff_size_cmd_handler', '.text.hci_le_rd_buff_size_cmd_handler'], ['hci_rd_local_ver_info_cmd_handler', '.text.hci_rd_local_ver_info_cmd_handler'], ['hci_le_rd_supp_states_cmd_handler', '.text.hci_le_rd_supp_states_cmd_handler'], ['hci_rd_bd_addr_cmd_handler', '.text.hci_rd_bd_addr_cmd_handler'], ['hci_le_rd_loc_rslv_addr_cmd_handler', '.text.hci_le_rd_loc_rslv_addr_cmd_handler'], ['hci_le_rd_peer_rslv_addr_cmd_handler', '.text.hci_le_rd_peer_rslv_addr_cmd_handler'], ['hci_le_set_rslv_priv_addr_to_cmd_handler', '.text.hci_le_set_rslv_priv_addr_to_cmd_handler'], ['hci_le_set_host_ch_class_cmd_handler', '.text.hci_le_set_host_ch_class_cmd_handler'], ['hci_le_set_rand_addr_cmd_handler', '.text.hci_le_set_rand_addr_cmd_handler'], ['hci_le_rd_local_supp_feats_cmd_handler', '.text.hci_le_rd_local_supp_feats_cmd_handler'], ['hci_le_set_evt_mask_cmd_handler', '.text.hci_le_set_evt_mask_cmd_handler'], ['hci_set_evt_mask_page_2_cmd_handler', '.text.hci_set_evt_mask_page_2_cmd_handler'], ['hci_set_evt_mask_cmd_handler', '.text.hci_set_evt_mask_cmd_handler'], ['hci_host_buf_size_cmd_handler', '.text.hci_host_buf_size_cmd_handler'], ['hci_set_ctrl_to_host_flow_ctrl_cmd_handler', '.text.hci_set_ctrl_to_host_flow_ctrl_cmd_handler'], ['hci_rd_local_supp_feats_cmd_handler', '.text.hci_rd_local_supp_feats_cmd_handler'], ['hci_rd_local_supp_cmds_cmd_handler', '.text.hci_rd_local_supp_cmds_cmd_handler'], ['hci_reset_cmd_handler', '.text.hci_reset_cmd_handler'], ['hci_host_nb_cmp_pkts_cmd_handler', '.text.hci_host_nb_cmp_pkts_cmd_handler'], ['hci_le_rmv_dev_from_wlst_cmd_handler', '.text.hci_le_rmv_dev_from_wlst_cmd_handler'], ['hci_le_add_dev_to_wlst_cmd_handler', '.text.hci_le_add_dev_to_wlst_cmd_handler'], ['hci_le_clear_wlst_cmd_handler', '.text.hci_le_clear_wlst_cmd_handler'], ['hci_le_set_priv_mode_cmd_handler', '.text.hci_le_set_priv_mode_cmd_handler'], ['hci_le_set_addr_resol_en_cmd_handler', '.text.hci_le_set_addr_resol_en_cmd_handler'], ['hci_le_clear_rslv_list_cmd_handler', '.text.hci_le_clear_rslv_list_cmd_handler'], ['hci_le_rmv_dev_from_rslv_list_cmd_handler', '.text.hci_le_rmv_dev_from_rslv_list_cmd_handler'], ['hci_le_add_dev_to_rslv_list_cmd_handler', '.text.hci_le_add_dev_to_rslv_list_cmd_handler']], 'llm_scan.o': [['llm_hash_function_blob', '.text.llm_hash_function_blob']], 'llm_task.o': [['llm_new_host_class_to_handler', '.text.llm_new_host_class_to_handler'], ['llm_dh_key_gen_ind_handler', '.text.llm_dh_key_gen_ind_handler'], ['llm_pub_key_gen_ind_handler', '.text.llm_pub_key_gen_ind_handler'], ['llm_encrypt_ind_handler', '.text.llm_encrypt_ind_handler'], ['llm_rpa_renew_to_handler', '.text.llm_rpa_renew_to_handler'], ['llm_ch_map_to_handler', '.text.llm_ch_map_to_handler']], 'misc.o': [['misc_free_em_buf_handler', '.text.misc_free_em_buf_handler']], 'nvds.o': [['nvds_null_read', '.text.nvds_null_read'], ['nvds_null_erase', '.text.nvds_null_erase'], ['nvds_null_write', '.text.nvds_null_write']], 'rf_coexist_hook.o': [['coex_hook_check_coex_schm_st', '.text.coex_hook_check_coex_schm_st'], ['coex_hook_calc_aux_adv_dur', '.text.coex_hook_calc_aux_adv_dur'], ['coex_hook_check_wifi_sleep', '.text.coex_hook_check_wifi_sleep'], ['bt_rf_coex_hook_st_param_set', '.text.bt_rf_coex_hook_st_param_set'], ['bt_rf_coex_hook_st_set', '.text.bt_rf_coex_hook_st_set']], 'vshci_task.o': [['ble_cmd_handler_register', '.text.ble_cmd_handler_register'], ['hci_vs_ble_qa_enable_ch_assess_cmd_handler', '.text.hci_vs_ble_qa_enable_ch_assess_cmd_handler'], ['hci_vendor_ble_csa_select_cmd_handler', '.text.hci_vendor_ble_csa_select_cmd_handler'], ['hci_vs_ble_qa_dis_adv_delay_cmd_handler', '.text.hci_vs_ble_qa_dis_adv_delay_cmd_handler'], ['hci_vs_ble_qa_switch_coded_phy_cmd_handler', '.text.hci_vs_ble_qa_switch_coded_phy_cmd_handler'], ['hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler', '.text.hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler'], ['hci_vs_ble_qa_scan_forever_cmd_handler', '.text.hci_vs_ble_qa_scan_forever_cmd_handler'], ['hci_vs_ble_qa_enable_cca_cmd_handler', '.text.hci_vs_ble_qa_enable_cca_cmd_handler'], ['hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler', '.text.hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler'], ['esp_ble_internal_test_reset', '.text.esp_ble_internal_test_reset'], ['hci_vs_ble_qa_reset_vs_hci_params_cmd_handler', '.text.hci_vs_ble_qa_reset_vs_hci_params_cmd_handler'], ['hci_vs_ble_qa_set_bb_agc_gain_cmd_handler', '.text.hci_vs_ble_qa_set_bb_agc_gain_cmd_handler'], ['hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler', '.text.hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler'], ['hci_vs_ble_qa_get_scan_backoff_upperlimit_cmd_handler', '.text.hci_vs_ble_qa_get_scan_backoff_upperlimit_cmd_handler'], ['hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler', '.text.hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler'], ['hci_vs_ble_qa_set_adv_aux_offset_cmd_handler', '.text.hci_vs_ble_qa_set_adv_aux_offset_cmd_handler'], ['hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler', '.text.hci_vs_ble_qa_get_ctrl_compile_version_cmd_handler'], ['hci_vs_ble_qa_get_ctrl_status_cmd_handler', '.text.hci_vs_ble_qa_get_ctrl_status_cmd_handler'], ['hci_vs_ble_qa_set_scan_chan_cmd_handler', '.text.hci_vs_ble_qa_set_scan_chan_cmd_handler'], ['hci_vs_ble_qa_set_adv_aa_cmd_handler', '.text.hci_vs_ble_qa_set_adv_aa_cmd_handler'], ['hci_vs_ble_qa_set_scan_aa_cmd_handler', '.text.hci_vs_ble_qa_set_scan_aa_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_range_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_range_cmd_handler'], ['hci_vs_ble_qa_get_max_txpwr_cmd_handler', '.text.hci_vs_ble_qa_get_max_txpwr_cmd_handler'], ['hci_vs_ble_qa_clear_rand_addr_cmd_handler', '.text.hci_vs_ble_qa_clear_rand_addr_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler'], ['hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler', '.text.hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler'], ['hci_vs_ble_qa_get_scan_rxed_cnt_cmd_handler', '.text.hci_vs_ble_qa_get_scan_rxed_cnt_cmd_handler'], ['hci_vs_ble_qa_get_adv_txed_cnt_cmd_handler', '.text.hci_vs_ble_qa_get_adv_txed_cnt_cmd_handler'], ['hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler', '.text.hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler'], ['hci_vs_ble_qa_test_en_cmd_handler', '.text.hci_vs_ble_qa_test_en_cmd_handler'], ['hci_vs_ble_qa_get_txpwr_lvl_cmd_handler', '.text.hci_vs_ble_qa_get_txpwr_lvl_cmd_handler'], ['hci_vs_ble_qa_set_txpwr_lvl_cmd_handler', '.text.hci_vs_ble_qa_set_txpwr_lvl_cmd_handler']]}
                if member in w59_lfns:
                    lfn_names = {lfn for lfn, _ in w59_lfns[member]}
                    for i, s in enumerate(symbols.iter_symbols()):
                        if s.name in lfn_names and s["st_shndx"] != "SHN_UNDEF":
                            entry = s.entry.copy()
                            entry["st_shndx"] = "SHN_UNDEF"
                            entry["st_size"] = 0
                            entry["st_value"] = 0
                            start = symbols["sh_offset"] + i * symbols["sh_entsize"]
                            image[start:start + symbols["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                            remove.extend(["--globalize-symbol", s.name])
                    for _lfn, lsec in w59_lfns[member]:
                        if elf.get_section_by_name(lsec) is not None and lsec not in removed_sections:
                            removed_sections.add(lsec)
                            remove.extend(["--remove-section", lsec])
                        if lsec.startswith(".text."):
                            jt = ".rodata." + lsec[6:]
                            if elf.get_section_by_name(jt) is not None and jt not in removed_sections:
                                removed_sections.add(jt)
                                remove.extend(["--remove-section", jt])
                w59_dotted = {'aes.o': [['r_rw_crypto_aes_encrypt.part.0', '.text.r_rw_crypto_aes_encrypt.part.0']], 'lld_adv.o': [['r_lld_adv_start_hook.part.0', '.text.r_lld_adv_start_hook.part.0']], 'lld_debug_snap.o': [['snap_dump_txdesc.part.0', '.text.snap_dump_txdesc.part.0'], ['snap_list_cnt.isra.0', '.text.snap_list_cnt.isra.0']], 'lld_init.o': [['r_lld_init_start_hook.part.0', '.text.r_lld_init_start_hook.part.0']], 'lld_scan.o': [['r_lld_scan_start_hook.part.0.isra.0', '.text.r_lld_scan_start_hook.part.0.isra.0']], 'rwip.o': [['r_rwip_wlcoex_set.part.0', '.text.r_rwip_wlcoex_set.part.0']]}
                if member in w59_dotted:
                    for _dfn, dsec in w59_dotted[member]:
                        if elf.get_section_by_name(dsec) is not None and dsec not in removed_sections:
                            removed_sections.add(dsec)
                            remove.extend(["--remove-section", dsec])
            if Path(archive).name == "libble_mesh.a":
                import runpy as _runpy
                w60_lm = _runpy.run_path(str(Path(__file__).resolve().parent / "rv32-capacity/wave60_callbacks.py"))["W60_LINK_META"]
                sym_names = {s.name for s in symbols.iter_symbols() if s.name}
                for orig_s, c_s in w60_lm["anchors"].get(member, ()):
                    if orig_s in sym_names:
                        remove.extend(["--redefine-sym", f"{orig_s}={c_s}", "--globalize-symbol", c_s])
                for orig_s, c_s in w60_lm["glob"].get(member, ()):
                    if orig_s in sym_names and not orig_s.startswith("__func__."):
                        remove.extend(["--globalize-symbol", orig_s])
                if member in w60_lm["lfns"]:
                    lfn_map = {lfn: c_name for lfn, _, c_name in w60_lm["lfns"][member]}
                    for i, s in enumerate(symbols.iter_symbols()):
                        if s.name in lfn_map and s["st_shndx"] != "SHN_UNDEF":
                            entry = s.entry.copy()
                            entry.update({"st_shndx": "SHN_UNDEF", "st_size": 0, "st_value": 0})
                            start = symbols["sh_offset"] + i * symbols["sh_entsize"]
                            image[start:start + symbols["sh_entsize"]] = elf.structs.Elf_Sym.build(entry)
                            if lfn_map[s.name] != s.name:
                                remove.extend(["--redefine-sym", f"{s.name}={lfn_map[s.name]}"])
                            remove.extend(["--globalize-symbol", lfn_map[s.name]])
                    for _lfn, lsec, _cn in w60_lm["lfns"][member]:
                        if elf.get_section_by_name(lsec) is not None and lsec not in removed_sections:
                            removed_sections.add(lsec)
                            remove.extend(["--remove-section", lsec])
                        if lsec.startswith(".text."):
                            jt = ".rodata." + lsec[6:]
                            if elf.get_section_by_name(jt) is not None and jt not in removed_sections:
                                removed_sections.add(jt)
                                remove.extend(["--remove-section", jt])
                for _dfn, dsec in w60_lm.get("dotted", {}).get(member, ()):
                    if elf.get_section_by_name(dsec) is not None and dsec not in removed_sections:
                        removed_sections.add(dsec)
                        remove.extend(["--remove-section", dsec])
                for _keep_d in ("send_opcodes_aggregator_status.constprop.0", "cancel_blob_receive.isra.0", "send_blob_block_status.isra.0", "send_blob_transfer_status.isra.0"):
                    if _keep_d in sym_names:
                        remove.extend(["--globalize-symbol", _keep_d])
        path.write_bytes(image)
        subprocess.run([objcopy, *remove, path, output], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("manifest", "archive", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--ar", required=True)
    parser.add_argument("--objcopy", required=True)
    parser.add_argument("--free-bss", action="store_true",
                        help="remove the destructor from ieee80211_scan.o instead of the ioctl bodies")
    parser.add_argument("--clear-bss", action="store_true",
                        help="remove clear_bss_queue from ieee80211_scan.o")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != manifest["archive"]["sha256"]:
        parser.error("retail archive differs from the manifest")
    targets = [symbol for enabled, symbol in ((args.free_bss, "free_bss_info"),
                                              (args.clear_bss, "clear_bss_queue")) if enabled]
    targets = targets or manifest["getter_pilot_retire"]
    entries = dict(manifest["entries"])
    # A candidate can be measured before it enters the accepted manifest.
    entries.setdefault("clear_bss_queue", dict(member="ieee80211_scan.o", section=".text.clear_bss_queue"))
    member, = {entries[name]["member"] for name in targets}
    sections = {name: entries[name]["section"] for name in targets}
    try:
        remove_member(args.archive, args.output, member, sections, args.ar, args.objcopy)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
