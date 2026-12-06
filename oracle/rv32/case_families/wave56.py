# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave56', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave56_callbacks as w56
    nargs = 0 if params == "void" else len(params.split(","))
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    ptr_map = {
        "r_ip_funcs_p": w56.IP_TBL,
        "r_modules_funcs_p": w56.MOD_TBL,
        "r_osi_funcs_p": w56.OSI_TBL,
        "r_plf_funcs_p": w56.PLF_TBL,
        "bt_rf_coex_hooks_p": w56.COEX_TBL,
        "r_bt_rf_coex_hooks_p": w56.COEX_TBL,
    }
    for sym in w56.PTR_4B:
        ptr_map.setdefault(sym, w56.ENV_BUF)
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
        if name == "r_flash_writebyte":
            raw_list[0:2] = [0x20 + idx_c, 0xa0 + idx_c]
        if name in ['ble_txpwr_lvl_range_get', 'btdm_hli_funcs_register', 'lld_priv_rpa_res', 'llm_adv_is_in_duplicate_scan_duplicate_exceptional_list', 'r_bt_rf_coex_cfg_set', 'r_flash_identify', 'r_lld_aa_gen', 'r_lld_cca_con_evt_start_handle', 'r_lld_ch_map_set', 'r_lld_con_evt_canceled_cbk_eco', 'r_lld_con_evt_canceled_cbk_hack', 'r_lld_con_rx_channel_assess_hack', 'r_lld_con_rx_link_info_check', 'r_lld_con_rx_llcp_check', 'r_lld_ext_scan_dynamic_pti_process', 'r_lld_ext_scan_dynamic_pti_process_eco', 'r_lld_res_list_add', 'r_lld_rpa_renew_evt_start_cbk', 'r_lld_scan_evt_start_cbk_eco', 'r_lld_scan_params_update', 'r_lld_scan_sync_info_unpack', 'r_llm_update_duplicate_scan_exceptional_list', 'r_rwip_aes_encrypt', 'r_sdk_config_set_opts', 'sdk_config_set_opts_ext']:
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name in ['bt_controller_txpwr_level_2_index', 'lld_le_pkt_err_get', 'r_lld_con_activity_act_offset_compute', 'r_lld_con_enc_key_load', 'r_lld_con_evt_sd_evt_time_get', 'r_lld_con_start_hook', 'r_lld_per_adv_list_add', 'r_lld_white_list_add']:
            raw_list[0:6] = [idx_c & 3, bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name in ("r_lld_scan_process_pkt_rx_adv_rep_hack", "r_lld_scan_process_pkt_rx_aux_adv_ind", "r_lld_scan_process_pkt_rx_aux_chain_ind", "r_lld_scan_process_pkt_rx_aux_scan_rsp"):
            raw_list[0:4] = [idx_c & 3, 0, idx_c & 3, bufs[3]]
        elif name == "r_lld_scan_process_pkt_rx_legacy_adv":
            raw_list[0:4] = [idx_c & 1, idx_c % 8, idx_c & 3, bufs[3]]
        elif name == "rwip_aes_encrypt_sync":
            raw_list[0:4] = [bufs[0], bufs[1], 16, bufs[3]]
        elif name in ("r_flash_read", "r_flash_write"):
            raw_list[0:4] = [idx_c & 1, 0, 8, bufs[3]]
        elif name in ("r_lld_con_free_all_tx_buf", "lld_update_rxbuf_handler"):
            raw_list[0:2] = [bufs[0], bufs[1]]
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w56.LAYOUT.items():
            if off >= 0x4000:
                continue
            if sym_n == 'kick_delay':
                lay_writes.append((arena + off, bytes([200, 0, 0, 0])))
                continue
            if sym_n == "con_evt_func_cb":
                lay_writes.append((arena + off, pack("<I", w56.ADDR_MAP["coex_slot_0"])))
            elif sym_n == "g_rf_pwr_tbl_desc":
                lay_writes.append((arena + off, pack("<III", w56.ENV_BUF, w56.ENV_BUF + 0x100, w56.ENV_BUF + 0x200)))
            elif sym_n in ptr_map:
                lay_writes.append((arena + off, pack("<I", ptr_map[sym_n])))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(((j * 13 + idx_c * 7 + p_fill) & 0xff) for j in range(sz))))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        buf_writes = [(b, bytes(0x160) if name.startswith(("r_lld_scan_process_pkt_rx_", "r_bt_rtp_")) or name == "r_lld_con_free_all_tx_buf" else bytes(((j + idx_c) & 3) for j in range(0x160))) for b in bufs]
        ret_ptr = (idx_c & 3) if name in ('r_bt_rtp_deregister_rule_cs_fmt', 'r_bt_rtp_register_rule_cs_fmt') else (0 if name in ['lld_update_rxbuf_handler', 'llm_util_flush_list', 'r_lld_con_rx_hack', 'r_lld_scan_process_pkt_rx_hack', 'r_rwble_isr_hack', 'r_sch_prog_skip_isr'] else (w56.ENV_BUF + 0x800 + (idx_c & 3) * 0x100))
        yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w56.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
    return
    return FALLTHROUGH
