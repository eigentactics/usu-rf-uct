# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave57', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave57_callbacks as w57
    nargs = 0 if params == "void" else len(params.split(","))
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    ptr_map = {
        "r_ip_funcs_p": w57.IP_TBL,
        "r_modules_funcs_p": w57.MOD_TBL,
        "r_osi_funcs_p": w57.OSI_TBL,
        "r_plf_funcs_p": w57.PLF_TBL,
        "bt_rf_coex_hooks_p": w57.COEX_TBL,
        "r_bt_rf_coex_hooks_p": w57.COEX_TBL,
        "btdm_osi_funcs": w57.OSI_TBL,
        "llm_hci_command_handler_tab": w57.ENV_BUF,
    }
    for sym in w57.PTR_4B:
        ptr_map.setdefault(sym, w57.ENV_BUF)
    for idx_c, (v0, v1, v2, v3, mmio_seed, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00000000, 0x00, 0),
        (1, 1, 1, 1, 0xffffffff, 0x11, 1),
        (2, 3, 2, 1, 0x12345678, 0x22, 0),
        (0, 1, 0, 2, 0xa5a5a5a5, 0x33, 0xffffffff),
        (3, 0, 1, 0, 0x0000ffff, 0x44, 0),
        (1, 2, 3, 1, 0xffff0000, 0x55, 1),
        (2, 0, 0, 3, 0x55555555, 0x66, 0),
        (3, 2, 1, 2, 0x0f0f0f0f, 0x77, 2),
        (0, 3, 2, 0, 0x80000001, 0x88, 0),
        (1, 0, 3, 3, 0x01020304, 0x99, 1),
        (2, 1, 0, 1, 0xdeadbeef, 0xaa, 0),
        (0, 0, 0, 0, 0x00ff00ff, 0xff, 0),
    )):
        raw_list = [v0, v1, v2, v3, 1, 1, 0, 0]
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        for pi, pt in enumerate(p_types):
            if "*" in pt and pi < len(raw_list):
                raw_list[pi] = bufs[pi % len(bufs)]
        if name in ['f_hci_le_add_dev_to_per_adv_list_cmd_handler', 'f_hci_le_enh_rx_test_cmd_handler', 'f_hci_le_enh_tx_test_cmd_handler', 'f_hci_le_per_adv_create_sync_cmd_handler', 'f_hci_le_per_adv_term_sync_cmd_handler', 'f_hci_le_rmv_dev_from_per_adv_list_cmd_handler', 'f_hci_le_rx_test_cmd_handler', 'f_hci_le_set_ext_scan_en_cmd_handler', 'f_hci_le_set_scan_en_cmd_handler', 'f_hci_le_tx_test_cmd_handler', 'f_hci_vendor_ble_init_adv_flow_control_cmd_handler', 'f_hci_vendor_ble_update_adv_report_flow_control_cmd_handler', 'f_hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler', 'f_lld_adv_rep_ind_handler_hack', 'f_lld_per_adv_rep_ind_handler', 'f_lld_per_adv_rx_end_ind_handler_hack', 'f_lld_scan_end_ind_handler_hack', 'f_lld_sync_start_req_handler', 'hci_dbg_common_echo_cmd_handler', 'hci_host_buf_size_cmd_handler', 'hci_host_nb_cmp_pkts_cmd_handler', 'hci_le_add_dev_to_rslv_list_cmd_handler', 'hci_le_add_dev_to_wlst_cmd_handler', 'hci_le_rd_loc_rslv_addr_cmd_handler', 'hci_le_rd_peer_rslv_addr_cmd_handler', 'hci_le_rmv_dev_from_rslv_list_cmd_handler', 'hci_le_rmv_dev_from_wlst_cmd_handler', 'hci_le_set_dft_phy_cmd_handler', 'hci_le_set_evt_mask_cmd_handler', 'hci_le_set_host_ch_class_cmd_handler', 'hci_le_set_rslv_priv_addr_to_cmd_handler', 'hci_le_wr_suggted_dft_data_len_cmd_handler', 'hci_set_ctrl_to_host_flow_ctrl_cmd_handler', 'hci_vendor_ble_csa_select_cmd_handler', 'hci_vendor_ble_qa_test_cmd_handler', 'hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler', 'hci_vs_ble_qa_dis_adv_delay_cmd_handler', 'hci_vs_ble_qa_enable_cca_cmd_handler', 'hci_vs_ble_qa_enable_ch_assess_cmd_handler', 'hci_vs_ble_qa_get_txpwr_lvl_cmd_handler', 'hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler', 'hci_vs_ble_qa_scan_forever_cmd_handler', 'hci_vs_ble_qa_set_adv_aa_cmd_handler', 'hci_vs_ble_qa_set_adv_aux_offset_cmd_handler', 'hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler', 'hci_vs_ble_qa_set_bb_agc_gain_cmd_handler', 'hci_vs_ble_qa_set_dflt_priv_mode_cmd_handler', 'hci_vs_ble_qa_set_rx_sense_thresh_cmd_handler', 'hci_vs_ble_qa_set_scan_aa_cmd_handler', 'hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler', 'hci_vs_ble_qa_set_scan_chan_cmd_handler', 'hci_vs_ble_qa_set_txpwr_lvl_cmd_handler', 'hci_vs_ble_qa_set_txpwr_lvl_enhanced_cmd_handler', 'hci_vs_ble_qa_switch_coded_phy_cmd_handler', 'hci_vs_ble_qa_test_en_cmd_handler', 'lld_llcp_tx_cfm_handler', 'lld_test_end_ind_handler', 'llm_dh_key_gen_ind_handler', 'llm_encrypt_ind_handler', 'llm_pub_key_gen_ind_handler', 'misc_free_em_buf_handler', 'r_llc_llcp_pdu_handler_pre', 'r_lld_llcp_rx_ind_handler_hack', 'r_llm_aes_res_cb', 'r_llm_hci_command_handler', 'scan_stack_enableAdvFlowCtrlVsCmd']:
            raw_list[0:4] = [bufs[0], bufs[1], idx_c & 3, idx_c & 3]
        elif name in ['btdm_gpio_init', 'esp_ble_qa_set_scan_perfer_addr', 'llm_hash_function_blob', 'llm_scan_check_mesh_adv_data', 'llm_util_check_adv_report_list_by_hash', 'r_hci_pack_bytes', 'r_llc_llcp_send_eco', 'r_nvds_init_memory', 'r_platform_reset', 'rw_pre_main', 'rw_stop']:
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name in ['ble_ll_scan_set_perfer_addr', 'bt_rf_coex_hook_st_param_set', 'btdm_lpclk_select_src', 'btdm_lpclk_set_div', 'f_nvds_get', 'f_nvds_put', 'hci_host_nb_cmp_pkts_cmd_pkupk', 'hci_le_adv_report_evt_pkupk', 'hci_le_dir_adv_report_evt_pkupk', 'hci_le_ext_adv_report_evt_pkupk', 'hci_le_ext_create_con_cmd_upk', 'hci_le_set_ext_adv_en_cmd_upk', 'hci_le_set_ext_scan_param_cmd_upk', 'hci_vendor_ble_ext_cmd_upk', 'r_assert_err', 'r_assert_param', 'r_dump_data', 'r_hci_look_for_le_evt_desc', 'r_llm_adv_flow_control_event_check_hack', 'r_nvds_browse_tag', 'r_nvds_is_magic_number_ok', 'r_nvds_purge', 'r_nvds_walk_tag']:
            raw_list[0:6] = [idx_c & 3, bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        if name == "llm_hash_function_blob":
            raw_list[0:4] = [bufs[0], 16, bufs[2], 16]
        elif name == "r_platform_reset":
            raw_list[0] = 0xc3c3c3c3 if (idx_c & 1) == 0 else 0xa5a5a5a5
        elif name == "r_dump_data":
            raw_list[0:4] = [bufs[0], 0, 0, 0]
        elif name == "lld_llcp_tx_cfm_handler":
            raw_list[0:4] = [idx_c & 3, bufs[1], (idx_c & 3) << 8, 0]
        elif name == "r_llc_llcp_send":
            raw_list[0:4] = [idx_c & 3, bufs[1], bufs[2], 0]
        elif name in ("r_assert_err", "r_assert_param", "ble_ll_scan_set_perfer_addr", "r_llm_hci_command_handler", "llm_util_check_adv_report_list_by_hash"):
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], bufs[3]]
        elif name == "bt_rf_coex_hook_st_param_set":
            raw_list[0:4] = [0, 0, 0, 0]
        elif name in ("hci_le_set_ext_scan_param_cmd_upk", "hci_le_ext_create_con_cmd_upk",
                      "hci_le_set_ext_adv_en_cmd_upk", "hci_vendor_ble_ext_cmd_upk"):
            # arity-crossarchive-01: unpacker (out, in, out_len, in_len); a0/a1 are buffers retail
            # NULL-checks (arity_null_btdm), a2 a uint16 out length, a3 the input length.
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], 8 + (idx_c & 7)]
        elif name == "r_llc_llcp_send_eco":
            # arity-crossarchive-01: (link_id, pdu, tx_cfm_cb); retail shifts by the link index.
            raw_list[0:3] = [idx_c & 3, bufs[1], bufs[2]]
        if name in ("r_assert_err", "r_assert_param", "r_dump_data", "lld_llcp_tx_cfm_handler", "r_llm_hci_command_handler"):
            nargs = 4
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (secs, off, sz) in w57.LAYOUT.items():
            if off >= 0x4000 or (secs and any(s.startswith((".rodata", ".dram1", ".data")) for s in secs)):
                continue
            if sym_n in ptr_map:
                lay_writes.append((arena + off, pack("<I", ptr_map[sym_n])))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(((j * 13 + idx_c * 7 + p_fill) & 0xff) for j in range(sz))))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        buf_writes = [(b, bytes(((j + idx_c) & 3) for j in range(0x160))) for b in bufs]
        ret_ptr = 1 if name == "f_hci_le_add_dev_to_per_adv_list_cmd_handler" else ((idx_c & 3) if name == "hci_le_add_dev_to_wlst_cmd_handler" else (w57.ENV_BUF + 0x800 + (idx_c & 3) * 0x100))
        if idx_c == 0:
            base_lay = list(lay_writes)
        yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w57.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
    # Function-specific inputs where the generic patterns leave a retail
    # branch outcome unreached (see W57_EXTRA).
    for raw_args, writes in W57_EXTRA.get(name, lambda a, w: ())(arena, w57):
        yield case(raw_args, [*base_lay, *writes])
    return
    return FALLTHROUGH
