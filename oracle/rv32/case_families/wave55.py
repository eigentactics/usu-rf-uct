# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave55', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave55_callbacks as w55
    nargs = 0 if params == "void" else len(params.split(","))
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    ptr_map = {
        "r_ip_funcs_p": w55.IP_TBL,
        "r_modules_funcs_p": w55.MOD_TBL,
        "r_osi_funcs_p": w55.OSI_TBL,
        "r_plf_funcs_p": w55.PLF_TBL,
        "bt_rf_coex_hooks_p": w55.COEX_TBL,
    }
    for sym in w55.PTR_4B:
        ptr_map.setdefault(sym, w55.ENV_BUF)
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
        if name == "r_llc_hci_command_handler_get":
            raw_list[0] = 0x1200 + idx_c
        w55_int0 = {'r_h4tl_read_payl', 'r_llc_le_ping_restart_hack', 'r_co_util_read_array_size', 'r_lld_sync_stop', 'r_lld_per_adv_ch_map_update', 'r_llc_llcp_trans_timer_set', 'ke_msg_find_by_id', 'r_aes_cmac_continue', 'hci_rd_rem_ver_info_cmd_handler', 'hci_disconnect_cmd_handler', 'r_lld_sync_trunc_ind', 'r_lld_per_adv_set_tx_power', 'r_lld_sync_cleanup', 'r_co_list_extract', 'r_co_list_push_back', 'r_lld_per_adv_data_update_hack', 'r_co_list_extract_after', 'r_h4tl_read_next_out_of_sync', 'hci_le_rd_rem_feats_cmd_handler', 'r_co_list_push_back_sublist', 'r_lld_per_adv_stop', 'r_lld_sync_process_pkt_rx_pkt_check', 'r_hci_ble_conhdl_unregister', 'r_co_list_find', 'r_lld_test_set_tx_power', 'r_h4tl_read_hdr', 'r_llc_rem_dl_upd_proc', 'r_hci_ble_conhdl_register', 'hci_le_set_data_len_cmd_handler', 'r_co_list_size', 'hci_le_set_data_len_cmd_pre_handler', 'r_co_list_pop_front', 'r_dl_upd_proc_start', 'r_h4tl_read_start', 'r_lld_per_adv_data_set', 'r_co_list_merge'}
        w55_ptr_all = {'r_ke_event_schedule', 'r_ke_mem_init', 'r_sch_arb_elt_cancel', 'r_ke_timer_active', 'r_rw_crypto_aes_k2', 'r_lld_per_adv_sync_info_get', 'r_aes_k1_continue', 'r_aes_k2_continue', 'r_btdm_task_post_impl', 'r_llc_hci_feats_info_send', 'r_co_util_pack', 'r_ke_free', 'r_ke_task_msg_flush', 'r_ke_timer_adjust_all', 'llc_llcp_ch_map_update_ind_pdu_send', 'r_sch_plan_clock_wrap_offset_update', 'r_llc_cleanup', 'r_ke_handler_search', 'r_hci_evt_mask_set', 'r_sch_slice_init', 'r_ke_malloc', 'r_co_bdaddr_compare', 'r_sch_plan_offset_max_calc', 'r_sch_alarm_set', 'r_aes_k3_continue', 'r_ke_check_malloc', 'r_rw_crypto_aes_encrypt', 'r_lld_per_adv_init_info_get', 'r_aes_xor_128', 'r_co_nb_good_le_channels', 'r_h4tl_out_of_sync_check', 'r_lld_per_adv_dynamic_pti_get'}
        w55_cmd_p1 = {'hci_wr_auth_payl_to_cmd_handler', 'hci_rd_auth_payl_to_cmd_handler', 'hci_rd_rssi_cmd_handler', 'hci_le_rd_chnl_map_cmd_handler', 'hci_rd_tx_pwr_lvl_cmd_handler'}
        w55_cmd_p1 |= {"hci_disconnect_cmd_handler", "hci_le_rd_rem_feats_cmd_handler", "hci_le_set_data_len_cmd_handler", "hci_le_set_data_len_cmd_pre_handler", "hci_rd_rem_ver_info_cmd_handler"}
        w55_int0 |= {"r_llc_cleanup", "r_lld_per_adv_init_info_get", "r_lld_per_adv_sync_info_get", "r_ke_mem_init", "r_ke_handler_search", "r_rf_txpwr_cs_get_hack"}
        w55_ptr_all |= {"r_co_list_extract", "r_co_list_extract_after", "r_co_list_find", "r_co_list_insert_after", "r_co_list_insert_before", "r_co_list_merge", "r_co_list_pop_front", "r_co_list_push_back", "r_co_list_push_back_sublist", "r_co_list_size", "r_co_util_read_array_size", "r_h4tl_read_hdr", "r_h4tl_read_next_out_of_sync", "r_h4tl_read_payl", "r_h4tl_read_start", "r_aes_cmac_continue", "r_lld_sync_ch_map_update", "r_lld_per_adv_ext_pkt_prepare"}
        w55_int0 -= w55_ptr_all
        if name == "r_lld_per_adv_ext_pkt_prepare":
            raw_list = [idx_c & 3, idx_c & 3, bufs[2], bufs[3], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4]]
            nargs = 15
        elif name == "r_lld_sync_ch_map_update":
            raw_list[0:3] = [idx_c & 3, bufs[1], bufs[2]]
        elif name == "r_llc_cleanup":
            raw_list[0] = idx_c & 3
        elif name == "r_ke_free":
            raw_list[0] = w55.ENV_BUF + 0x80
        elif name == "r_co_list_pool_init":
            raw_list[0:4] = [bufs[0], bufs[1], idx_c & 3, 16]
        elif name == "r_rw_crypto_aes_k2":
            raw_list[0:6] = [bufs[0], bufs[1], idx_c & 7, bufs[3], bufs[4], bufs[5]]
        elif name == "r_rf_txpwr_cs_get_hack":
            raw_list[0:2] = [idx_c & 3, idx_c & 1]
        elif name == "r_vhci_send_to_host":
            raw_list[0:2] = [bufs[0], (idx_c & 7) + 1]
            nargs = 2
        elif name == "r_co_list_find":
            raw_list[0:2] = [bufs[0], 0 if (idx_c & 1) == 0 else bufs[1]]
        elif name == "r_ke_mem_init":
            raw_list[0:3] = [idx_c & 3, bufs[1], 64]
        elif name == "r_ke_handler_search":
            raw_list[0:5] = [idx_c & 3, bufs[1], (idx_c & 3) + 1, idx_c & 3, idx_c & 3]
        elif name in w55_cmd_p1:
            raw_list[0:4] = [idx_c & 3, bufs[1], idx_c & 3, idx_c & 3]
        elif name.endswith("_cmd_handler") or name.endswith("_cmd_pre_handler"):
            raw_list[0:4] = [bufs[0], idx_c & 3, idx_c & 3, idx_c & 3]
        elif name.endswith("_handler") or name.endswith("_handler_hack"):
            raw_list[0:4] = [idx_c & 3, bufs[1], idx_c & 3, idx_c & 3]
        elif name in w55_int0:
            raw_list[0] = idx_c & 3
        elif name == "r_ke_queue_extract":
            raw_list[0:4] = [bufs[0], w55.ADDR_MAP["coex_slot_0"], idx_c & 3, bufs[3]]
        elif name == "r_ke_queue_insert":
            raw_list[0:4] = [bufs[0], bufs[1], w55.ADDR_MAP["coex_slot_0"], bufs[3]]
        elif name in ("r_lld_per_adv_init_info_get", "r_lld_per_adv_sync_info_get"):
            raw_list[0:4] = [idx_c & 3, bufs[1], bufs[2], bufs[3]]
            nargs = max(nargs, 3)
        elif name == "r_h4tl_init":
            raw_list[0:2] = [idx_c & 3, bufs[1]]
        elif name.endswith("_proc_err_cb"):
            raw_list[0:3] = [idx_c & 3, idx_c & 3, bufs[2]]
            nargs = max(nargs, 3)
        elif name in w55_ptr_all:
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name == "r_ke_mem_is_empty":
            raw_list[0] = idx_c & 3
        elif name == "r_ke_state_get":
            raw_list[0] = ((idx_c & 3) << 8) | (idx_c & 7)
        elif name == "r_ke_state_set":
            raw_list[0:2] = [((idx_c & 3) << 8) | (idx_c & 7), idx_c & 7]
        elif name == "r_ke_task_handler_get":
            raw_list[0:2] = [idx_c & 3, ((idx_c & 3) << 8) | (idx_c & 7)]
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w55.LAYOUT.items():
            if off >= 0x4000:
                continue
            if sym_n in ("ble_acl_data_tx_cb", "ble_acl_data_rx_cb"):
                lay_writes.append((arena + off, pack("<I", w55.ADDR_MAP["coex_slot_0"])))
            elif sym_n == "btdm_ol_task_env":
                lay_writes.append((arena + off, pack("<I", w55.ADDR_MAP["coex_slot_0"]) * (sz // 4)))
            elif sym_n in ptr_map:
                lay_writes.append((arena + off, pack("<I", ptr_map[sym_n])))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(((j * 13 + idx_c * 7 + p_fill) & 0xff) for j in range(sz))))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        buf_writes = [(b, pack("<I", w55.ADDR_MAP["coex_slot_0"]) * (0x160 // 4) if name in ("r_h4tl_init", "r_llc_proc_err_ind", "r_rw_crypto_aes_result_handler", "r_btdm_vnd_offload_process", "r_aes_k2_continue", "hci_acl_data_handler", "lld_acl_rx_ind_handler_hack") else (pack("<I", w55.ENV_BUF + 0x400) * (0x160 // 4) if name.startswith("r_h4tl_read_") else (pack("<I", bufs[5]) * (0x160 // 4) if ((bi == 0 and name in ("r_co_util_read_array_size", "r_aes_cmac_continue")) or (name == "r_ke_free")) else (bytes(0x160) if (name.startswith(("r_co_list_", "r_ke_", "r_sch_")) and name not in ("r_ke_is_free", "r_ke_msg_in_queue")) or name == "ke_msg_find_by_id" else bytes(((j + idx_c) & 3) for j in range(0x160)))))) for bi, b in enumerate(bufs)]
        if name == "r_ke_task_handler_get_overwrite":
            ke_ids = [0, 3, 6, 532, 513, 514, 515, 517, 518, 519, 525, 531]
            buf_writes.append((bufs[0] + 4, pack("<HH", ke_ids[idx_c], idx_c + 1)))
        overlay = ()
        if name == "r_ke_mem_is_empty":
            ke_env = arena + w55.LAYOUT["ke_env"][1]
            buf_writes.extend((bufs[t] + 2, pack("<H", 16)) for t in range(4))
            overlay = (
                (ke_env + 24, b"".join(pack("<I", bufs[t]) for t in range(4))),
                (ke_env + 40, pack("<HHHH", 16 if (idx_c & 1) == 0 else 20, 16, 20, 16)),
            )
        elif name in ("r_ke_state_get", "r_ke_state_set", "r_ke_task_handler_get"):
            ke_task_env = arena + w55.LAYOUT["ke_task_env"][1]
            # ke_task_desc at bufs[0]: {msg_handler_tab=bufs[1], state=bufs[2], idx_max=4, msg_cnt=2}
            buf_writes.append((bufs[0], pack("<IIHH", bufs[1], bufs[2], 4, 2)))
            buf_writes.append((bufs[1], pack("<II", 0, w55.ADDR_MAP["coex_slot_0"]) + pack("<II", 1, w55.ADDR_MAP["coex_slot_0"])))
            buf_writes.append((bufs[2], bytes([idx_c & 7, (idx_c + 1) & 7, 2, 3])))
            overlay = ((ke_task_env, pack("<I", bufs[0]) * 31),)
        ret_ptr = 1 if name == "r_ke_free" else (0 if name in ("r_ke_task_saved_update", "r_lld_sync_process_pkt_rx", "r_lld_test_rx_isr", "r_vhci_send_to_host", "r_ke_flush") else ((idx_c & 1) if name in {'r_emi_free_em_mapping_by_offset', 'r_ke_free', 'r_bt_rma_deregister_rule_cs_fmt', 'r_lld_test_rx_isr', 'r_lld_sync_process_pkt_rx', 'r_bt_rma_register_rule_cs_fmt', 'emi_reset_em_mapping_by_offset', 'r_emi_overwrite_em_mapping_by_offset', 'r_vhci_send_to_host', 'r_emi_alloc_em_mapping_by_offset', 'r_ke_flush', 'r_llc_cleanup', 'r_ke_task_saved_update', 'r_ke_handler_search', } else (w55.ENV_BUF + 0x800 + (idx_c & 3) * 0x100)))
        c_args, c_mem = case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w55.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
        if overlay:
            from targets import CaseMemory
            cm = CaseMemory(c_mem)
            cm.overlay = overlay
            c_mem = cm
        yield (c_args, c_mem)
    return
    return FALLTHROUGH
