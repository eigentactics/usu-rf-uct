# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave54', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave54_callbacks as w54
    nargs = 0 if params == "void" else len(params.split(","))
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    ptr_map = {
        "r_ip_funcs_p": w54.IP_TBL,
        "r_modules_funcs_p": w54.MOD_TBL,
        "r_osi_funcs_p": w54.OSI_TBL,
        "r_plf_funcs_p": w54.PLF_TBL,
        "bt_rf_coex_hooks_p": w54.COEX_TBL,
        "bt_rf_coex_cfg_p": w54.ENV_BUF,
        "p_lld_env": w54.ENV_BUF,
        "p_llm_env": w54.ENV_BUF,
        "p_lld_cca": w54.ENV_BUF,
        "sdk_cfg_priv_opts": w54.ENV_BUF,
    }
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
        if name in (
            "f_hci_le_set_phy_cmd_handler", "f_hci_le_start_enc_cmd_handler",
            "hci_le_con_upd_cmd_handler", "hci_le_rd_phy_cmd_handler",
            # arity-crossarchive-01: (link_id, param, opcode), as retail's llc command handlers
            "hci_le_rem_con_param_req_reply_cmd_handler", "hci_le_rem_con_param_req_neg_reply_cmd_handler",
            "f_hci_le_ltk_req_reply_cmd_handler",
            # arity-crossarchive-01 spill: the wrappers forward (a0, a1, a2) to the f_ handlers above
            "hci_le_start_enc_cmd_handler", "hci_le_ltk_req_reply_cmd_handler", "hci_le_set_phy_cmd_handler",
        ):
            raw_list[0:4] = [idx_c & 3, bufs[1], idx_c & 3, idx_c & 3]
        elif name.endswith("_cmd_handler") or name.endswith("_cmd_pre_handler"):
            raw_list[0:4] = [bufs[0], idx_c & 3, idx_c & 3, idx_c & 3]
        elif name.endswith("_handler") or name.endswith("_handler_hack"):
            raw_list[0:4] = [idx_c & 3, bufs[1], idx_c & 3, idx_c & 3]
        elif name in (
            "r_llc_hci_con_upd_info_send_eco", "r_llc_loc_con_upd_proc_err_cb",
            "r_llc_rem_encrypt_proc_continue_eco", "r_lld_adv_frm_isr_eco",
            "r_lld_adv_set_tx_power", "r_lld_adv_start_update_filter_policy_hack",
            "r_lld_init_process_pkt_rx_adv_ind_or_direct_ind",
            "r_lld_init_process_pkt_rx_aux_connect_rsp",
            "r_lld_init_process_pkt_tx_cal_con_timestamp",
            "r_lld_init_set_tx_power", "r_phy_upd_proc_start",
            "r_lld_adv_start_hook",
        ):
            raw_list[0] = idx_c & 3
            if name == "r_lld_adv_start_hook":
                raw_list[1:4] = [idx_c & 3, idx_c & 3, bufs[3]]
        elif name in ("r_lld_adv_ext_chain_none_construct_hack", "r_lld_adv_ext_chain_scannable_construct_hack"):
            raw_list[0:6] = [idx_c & 3, idx_c & 3, idx_c & 7, idx_c & 7, idx_c & 3, idx_c & 3]
        elif name == "r_lld_ext_adv_dynamic_pti_get":
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], bufs[3]]
        elif name in ("r_aes_ccm_xor_128_lsb", "r_aes_ccm_xor_128_msb"):
            raw_list[0:5] = [bufs[0], bufs[1], bufs[2], idx_c & 7, idx_c & 3]
        elif name == "r_hci_tl_save_pkt":
            raw_list[0:2] = [bufs[0], idx_c & 7]
        elif name in (
            "r_Add2SelfBigHex256", "r_AddBigHex256", "r_MultiplyBigHexModP256",
            "r_SubtractBigHex256", "r_SubtractBigHexMod256", "r_SubtractFromSelfBigHex256",
            "r_notEqual256", "r_isValidSecretKey_256", "r_ecc_generate_key256", "r_ecc_get_debug_Keys",
            "r_hci_tl_send",
            "r_lld_cca_chan_sel_remap",
            "llm_ext_adv_get_own_addr",
        ):
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name == "r_aes_ccm_process_e":
            raw_list = [bufs[0], bufs[1], bufs[2], bufs[3], idx_c & 3, bufs[5], idx_c & 3, bufs[4]]
            nargs = 8
        elif name == "r_rw_crypto_aes_ccm":
            # The entry consumes a0..a7 plus three incoming stack words.  a5 is a
            # stored byte flag; the request/context fields keep their caller-like
            # arena values, including the likely callback in stack argument 9.
            raw_list = [bufs[0], bufs[1], bufs[2], bufs[3], idx_c & 3,
                        idx_c & 3, idx_c & 3, bufs[4], idx_c & 3,
                        bufs[5], idx_c & 3]
            nargs = 11
        elif name == "r_lld_cca_chan_sel_1":
            # The caller supplies an 8-bit base/step and a 16-bit event counter.
            # Keep those scalar domains while spanning remainders around every
            # byte and modulo boundary; the old all-buffer rule reached them only
            # through arena addresses that no caller supplies.
            base, step, event = (
                (0, 0, 0), (37, 0, 0), (36, 0, 0), (7, 0, 0),
                (8, 0, 0), (15, 0, 0), (31, 0, 0), (1, 1, 0),
                (0, 1, 36), (255, 255, 65535), (255, 1, 65535),
                (0, 255, 255),
            )[idx_c]
            raw_list[0:5] = [base, step, event, bufs[3], idx_c & 3]
        elif name == "r_lld_cca_chan_sel_2":
            raw_list[0:4] = [idx_c & 3, idx_c & 3, bufs[2], idx_c & 3]
        elif name in ("llc_ll_enc_req_pdu_send", "llc_ll_enc_rsp_pdu_send", "r_llc_aes_res_cb", "r_llc_hci_ltk_request_evt_send"):
            raw_list[0:5] = [idx_c & 3, bufs[1], bufs[2], bufs[3], bufs[4]]
        elif name in ("r_llc_rem_encrypt_proc_err_cb", "r_llc_rem_phy_upd_proc_err_cb"):
            raw_list[0:3] = [idx_c & 3, idx_c & 3, bufs[2]]
            nargs = 3
        elif name == "r_lld_adv_ext_pkt_prepare":
            # Exact 13-argument ABI: stack arguments 8..12 are int, int,
            # pointer, int, pointer.  a5 is the target-address presence flag,
            # not an address: retail only tests it and copies env+44 when set.
            # The old 15-buffer rule was out of domain.
            raw_list = [idx_c & 3, idx_c & 3, idx_c & 3, idx_c & 3,
                        idx_c & 3, idx_c & 3, idx_c & 3, idx_c & 3,
                        idx_c & 3, idx_c & 3, bufs[4], idx_c & 3, bufs[5]]
            nargs = 13
        elif name == "r_lld_adv_ext_pkt_prepare_set_hack":
            raw_list = [idx_c & 3, idx_c & 3, bufs[2], bufs[3], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4]]
            nargs = 15
        elif name == "r_lld_adv_pkt_rx_connect_post":
            raw_list[0:6] = [idx_c & 3, bufs[1], bufs[2], bufs[3], bufs[4], idx_c & 3]
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w54.LAYOUT.items():
            if off >= 0x4000:
                continue
            if sym_n in ptr_map:
                pv = w54.COEX_TBL if (sym_n == "p_lld_cca" and name == "r_lld_cca_con_evt_end_handle") else ptr_map[sym_n]
                lay_writes.append((arena + off, pack("<I", pv)))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(((j * 13 + idx_c * 7 + p_fill) & 0xff) for j in range(sz))))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        if name == "r_bigHexInversion256":
            # Real inversions (c3-reach 2026-12-07): the old cases packed count 0, so the loop never
            # ran, and the r_modules_funcs_p slots it calls were no-op stubs; the source hung on every
            # real input on the board. Each case now inverts a field element modulo a prime written
            # to bigHexP256, and wave54_callbacks.observe() gives slots 860/936/952/956 their
            # arithmetic, so the loop runs to its tie and a body that does not return fails the
            # instruction bound.
            modulus, value = w54.INVERSION_CASES[idx_c]
            raw_args = (bufs[0], bufs[1])
            bh = w54.bighex(value) + bytes(0x160 - 44)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            # bigHexP256 lies past the arena (LAYOUT offset 0x10700): an overlay, compared as a world range.
            from targets import CaseMemory
            args_c, raw = case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", w54.ENV_BUF + 0x800)),
                                          *[(a, d) for a, d in lay_writes if a < arena + 0x4000], *buf_writes])
            mem = CaseMemory(raw)
            mem.overlay = ((arena + w54.LAYOUT["bigHexP256"][1], w54.bighex(modulus)),)
            mem.world_ranges = ((arena + w54.LAYOUT["bigHexP256"][1], 44),)
            yield args_c, mem
            continue
        buf_writes = [(b, pack("<I", bufs[5]) * (0x160 // 4) if (bi == 0 and name in ("r_hci_build_acl_data", "f_hci_le_set_ext_adv_data_cmd_handler", "f_hci_le_set_ext_scan_rsp_data_cmd_handler", "f_hci_le_set_per_adv_data_cmd_handler")) else bytes(((j + idx_c) & 3) for j in range(0x160))) for bi, b in enumerate(bufs)]
        if name == "r_lld_cca_chan_sel_1" and idx_c == 3:
            # rem=7 for this case.  Give channel 7 a set map bit while channel
            # 6 stays clear, distinguishing both the shift direction and the
            # `rem & 7` selector from their adjacent mutants.
            channel_map = bytearray(buf_writes[3][1])
            channel_map[0] = 0x80
            buf_writes[3] = (bufs[3], bytes(channel_map))
        ret_ptr = w54.ENV_BUF + 0x800 + (idx_c & 3) * 0x100
        yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
    return
    return FALLTHROUGH
