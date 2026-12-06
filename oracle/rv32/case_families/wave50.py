# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave50', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import mesh_state_cases
import targets as _targets
import mesh_null_args
import mesh_int_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave50_callbacks as w50
    nargs = 0 if params == "void" else len(params.split(","))
    osi_ptr = arena + 0x840
    nvs_ptr = arena + 0x810
    nvs_obj = arena + 0x3500
    osi_tbl = arena + 0x2500
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    tbl_writes = (
        [(osi_ptr, pack("<I", osi_tbl)), (nvs_ptr, pack("<I", nvs_obj)), (arena + 0x37c0, b"".join(pack("<I", w50.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16)))]
        + [(osi_tbl + i * 4, pack("<I", w50.ADDR_MAP[f"osi_slot_{i * 4}"])) for i in range(128)]
    )
    ptr_globals = {
        "g_mesh_chain", "g_mesh_nvs_settings", "mesh_conn_mutex", "mesh_ioctl_sem",
        "s_mesh_send_mutex", "s_mesh_stop_mutex", "mesh_xmit_sem", "mesh_nvs_settings",
        "mesh_nvs_handle", "mesh_rx_task", "send_block_task", "g_wifi_global_lock",
        "WIFI_EVENT", "WIFI_MESH_EVENT", "libmesh_reversion_git",
    }
    for idx_c, (v0, v1, v2, v3, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00, 0),
        (1, 16, 1, 16, 0x11, 1),
        (2, 32, 2, 32, 0x22, 0),
        (0, 8, 3, 8, 0x33, 0xffffffff),
        (1, 20, 0, 20, 0x44, 0),
        (2, 64, 1, 64, 0x55, 1),
        (3, 12, 2, 12, 0x66, 0),
        (4, 24, 3, 24, 0x77, 2),
        (5, 100, 0, 100, 0x88, 0),
        (6, 4, 1, 4, 0x99, 1),
        (7, 48, 2, 48, 0xaa, 0),
        (0, 0, 0, 0, 0xff, 0),
    )):
        # libmesh-ints-01: integer a1/a3 vary (v1/v3 are multiples of 4, so v1 & 3 was always 0)
        int_a1, int_a3 = mesh_int_args.a1_a3(name, idx_c)
        raw_list = [v0 & 3, int_a1, v2 & 3, int_a3, 2, 2, 0, 0]
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        bi = 0
        fptrs = set({'esp_mesh_ap_list_clear': [0], 'esp_mesh_ap_list_clear_expire': [0], 'esp_mesh_ap_list_clear_invalid': [0], 'esp_mesh_ap_list_find_expire': [0, 1], 'esp_mesh_check_multi_redundant_ack': [0, 1], 'esp_mesh_combine_multi_redundant_ack': [3, 5], 'esp_mesh_copy_mgmt_announce': [0], 'esp_mesh_create_context': [0], 'esp_mesh_create_mbox': [0], 'esp_mesh_delete_group_addr': [0], 'esp_mesh_delete_sub_children': [0, 1], 'esp_mesh_discard_context': [0, 1], 'esp_mesh_force_txupQ_pending': [0], 'esp_mesh_forward_check_active': [1, 2], 'esp_mesh_free_context': [0], 'esp_mesh_free_mbox': [0], 'esp_mesh_get_announce_interval': [0], 'esp_mesh_get_attempts': [0], 'esp_mesh_get_config': [0], 'esp_mesh_get_group_list': [0], 'esp_mesh_get_id': [0], 'esp_mesh_get_optlen': [0], 'esp_mesh_get_root_addr': [0], 'esp_mesh_get_router': [0], 'esp_mesh_get_switch_parent_paras': [0], 'esp_mesh_ie_update_capacity': [0, 1], 'esp_mesh_insert_group_addr': [0], 'esp_mesh_lookup_route': [0], 'esp_mesh_lookup_sub_route': [0, 1], 'esp_mesh_match_self': [0], 'esp_mesh_monitor_nonassociated_children': [0], 'esp_mesh_nvs_operate': [0], 'esp_mesh_nwk_redundant_route': [0], 'esp_mesh_operation_rxseqno': [1], 'esp_mesh_pm_rx_beacon_process': [0, 3], 'esp_mesh_pm_tx_data_process': [0], 'esp_mesh_push_to_tcpip_queue': [0], 'esp_mesh_refresh_routing_table': [0], 'esp_mesh_scan_done_get_channel': [0, 1], 'esp_mesh_send_rtable_ack': [1], 'esp_mesh_send_xon': [0, 1, 2, 5], 'esp_mesh_set_attempts': [0], 'esp_mesh_set_switch_parent_paras': [0], 'esp_mesh_set_vote_percentage': [0], 'esp_mesh_txupQ_pending_get_cidx': [0], 'esp_mesh_txupQ_pending_get_xonseq': [0, 1], 'mesh_add_option': [0], 'mesh_construct_rmv_announcement': [0], 'mesh_encrypt_ie_plain_key': [0], 'mesh_fill_rmv_sub_child': [0, 1, 3], 'mesh_get_subnet_nodes_list': [0], 'mesh_get_subnet_nodes_num': [0], 'mesh_get_tx_pending': [0], 'mesh_malloc_rmv_announcement': [0], 'mesh_nwk_io_process': [0], 'mesh_nwk_process_reselect': [0, 1, 2], 'mesh_pack_rmv_announcement': [1], 'mesh_parse_option': [0], 'mesh_recv_add_option': [0], 'mesh_recv_process_flag': [0], 'mesh_send_process_flag': [0], 'mesh_send_stop_vote': [0], 'mesh_set_id': [0], 'mesh_set_io_process': [0], 'mesh_set_parent': [0], 'mesh_set_router': [0], 'mesh_timer_do_process': [0], 'mesh_tx_cb': [0], 'mesh_waive_root': [0, 1], 'mesh_xon_deliver_packet': [0], 'mesh_xon_process_disconnected': [0], 'mesh_xon_process_expired': [0]}.get(name, ()))
        for pi, pt in enumerate(p_types):
            if "*" in pt or pi in fptrs:
                raw_list[pi] = bufs[bi % len(bufs)]
                bi += 1
        if name == "esp_mesh_set_vote_percentage":
            raw_list[0] = (0x3f000000, 0x3f800000, 0x3e800000, 0x3f400000)[idx_c & 3]
        elif name in ("esp_mesh_check_nonassociated_children", "esp_mesh_get_routing_table", "esp_mesh_lookup_route", "esp_mesh_monitor_nonassociated_children"):
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], bufs[3]]
        elif name == "esp_mesh_txupQ_pending_insert_child":
            raw_list[0] = bufs[0]
        elif name in ("esp_mesh_send_block_start", "esp_mesh_send_mgmt"):
            raw_list[0:3] = [bufs[0], bufs[1], bufs[2]]
        elif name == "mesh_process_mgmt_routing_table":
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], bufs[3]]
        elif name == "esp_mesh_delete_sub_children":
            raw_list[0:4] = [idx_c & 3, idx_c & 3, idx_c & 3, idx_c & 3]
        elif name in ("mesh_tx_cb", "mesh_xon_flush_packets"):
            raw_list[0:4] = [bufs[0], idx_c & 3, idx_c & 3, idx_c & 3]
        elif name in ("esp_mesh_check_multi_redundant_ack", "esp_mesh_process_redundant_subchildren", "tx_task_main", "xon_task_main"):
            raw_list[0:4] = [idx_c & 3, bufs[1], bufs[2], idx_c & 3]
        elif name == "mesh_remove_myself_from_forwarding":
            raw_list[0:3] = [bufs[0], bufs[1], 0]
        elif name == "esp_mesh_get_parent_bssid":
            # esp_mesh_get_parent_bssid(mesh_addr_t *bssid): NULL or a buffer, never 1..3.
            # A non-root node memcpy's the parent's 6 bytes there (.text+0x8a..0x98).
            raw_list[0] = bufs[0] if v0 & 3 else 0
        mesh_null_args.apply(name, idx_c, raw_list)  # libmesh-arity-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w50.LAYOUT.items():
            if sym_n in mesh_state_cases.LINKED["wave50"]:
                continue  # state globals: set by mesh_state_cases, never by this loop
            if sym_n in ptr_globals:
                lay_writes.append((arena + off, pack("<I", bufs[4] if (idx_c & 1) else 0)))
            elif sym_n == "esp_mesh_quick_funcs":
                lay_writes.append((arena + off, b"".join(pack("<I", w50.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))))
            elif sym_n in ("mesh_route_table", "mesh_xon") and name != "esp_mesh_process_redundant_subchildren":
                lay_writes.append((arena + off, pack("<I", bufs[5]) * (sz // 4)))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(sz)))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        rv_use = 0 if name == "esp_mesh_check_nonassociated_children" else ret_v
        ret_writes = [(w50.RET_MAP[cb], pack("<I", rv_use)) for cb in w50.CALLBACKS if cb not in ("wifi_log", "mesh_printf", "strnlen", "snprintf", "sprintf")]
        ret_writes.append((w50.RET_MAP["osi_slot_360"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w50.RET_MAP["osi_slot_368"], pack("<I", 1 if (idx_c & 1) else 0)))
        ret_writes.append((w50.RET_MAP["osi_slot_372"], pack("<I", 1 if (idx_c & 1) else 0)))
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = []
        for bi2, b in enumerate(bufs):
            if bi2 == 4:
                ba = bytearray(pack("<I", bufs[5]) * (0x160 // 4))
                ba[0:4] = pack("<I", 0)
            elif bi2 == 5:
                ba = bytearray(0x160)
                for k in range(0, 0x160, 4):
                    ba[k:k+4] = pack("<I", bufs[3])
            else:
                ba = bytearray(0x160)
                for k in range(0, 0x160, 4):
                    ba[k] = (idx_c + bi2 + (k >> 2)) & 3
                ba[0:8] = pack("<II", 0, 0)
                if name == "mesh_remove_myself_from_forwarding":
                    ba = bytearray(0x160)
                elif bi2 == 0 and name == "mesh_tx_cb":
                    ba = bytearray(0x160)
                    ba[4:8] = pack("<I", bufs[5])
                    ba[44:48] = pack("<I", bufs[5])
                elif bi2 == 3 and name == "mesh_tx_cb":
                    ba = bytearray(0x160)
                elif bi2 in (1, 2) and name in ("tx_task_main", "xon_task_main"):
                    ba[0] = 1
                elif bi2 == 0 and name in ("esp_mesh_check_multi_redundant_ack", "esp_mesh_delete_sub_children", "esp_mesh_process_redundant_subchildren", "esp_mesh_push_to_tx_queue", "mesh_xon_flush_packets", "mesh_process_mgmt_routing_table"):
                    for k in range(0, 32, 4):
                        ba[k:k+4] = pack("<I", bufs[5])
            ba = mesh_null_args.fill(name, idx_c, bi2, ba, bufs)  # libmesh-arity-01
            buf_writes.append((b, bytes(ba)))
        yield case(raw_args, [*tbl_writes, *lay_writes, *buf_writes, *ret_writes])
    # Targeted in-arena cases for top-3 weakest wave50 libmesh.a bodies
    # (esp_mesh_send, esp_mesh_set_config, mesh_set_parent).
    def _w50_base(log_lvl=3, ret_overrides=None, extra_lay=None):
        lay = []
        for sym_n, (_, off, sz) in w50.LAYOUT.items():
            if sym_n in mesh_state_cases.LINKED["wave50"]:
                continue  # state globals: set by mesh_state_cases, never by this loop
            if sym_n in ptr_globals:
                lay.append((arena + off, pack("<I", bufs[4])))
            elif sym_n == "esp_mesh_quick_funcs":
                lay.append((arena + off, b"".join(pack("<I", w50.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))))
            else:
                lay.append((arena + off, bytes(sz)))
        lay.append((arena + w50.LAYOUT["g_log_level"][1], pack("<I", log_lvl)))
        lay.append((arena + w50.LAYOUT["MESH_BCAST_ADDR"][1], bytes([0xff] * 6)))
        lay.append((arena + w50.LAYOUT["g_mesh_self_sta_addr"][1], bytes([0x10, 0x20, 0x30, 0x40, 0x50, 0x60])))
        if extra_lay:
            lay.extend(extra_lay)
        rets = [(w50.RET_MAP[cb], pack("<I", 0)) for cb in w50.CALLBACKS if cb not in ("wifi_log", "mesh_printf", "strnlen", "snprintf", "sprintf")]
        rets.append((w50.RET_MAP["osi_slot_340"], pack("<I", 1000)))
        if ret_overrides:
            for cb, val in ret_overrides.items():
                rets.append((w50.RET_MAP[cb], pack("<I", val)))
        return [*tbl_writes, *lay, *rets]

    if name == "esp_mesh_send":
        dst_p = arena + 0x3100
        dat_p = arena + 0x3120
        pay_p = arena + 0x3140
        opt_p = arena + 0x3180
        ctx_p = arena + 0x2f80  # esp_mesh_create_context stub returns arena + 0x2f80
        frm_p = arena + 0x3800
        # Pre-check error paths + full send paths (data, options, toSelf, forward, sem_wait, xmit_state_mbox)
        for (started, use_dst, dst_mac, use_dat, d_ptr, d_len, d_proto, d_tos,
             flags, use_opt, opt_type, opt_cnt, root, rfixed, wconn, topo,
             parse_ret, ctx_ret, match_self, fwd_ret, mbox_q, q_ret, ctx_fl) in (
            # not started -> 0x4004
            (0, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # opt_cnt != 1 -> 0x4008
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 1, 8, 2, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # opt_type <= 6 -> 0x4011
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 1, 6, 1, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # opt_type == 7 with unicast dest -> 0x4008
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 1, 7, 1, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # flags&8 with !wifi_connected -> 0x400b
            (1, 0, b"\x00\x00\x00\x00\x00\x00", 1, pay_p, 16, 1, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # flags&14 == 0 -> 0x4008
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # data->data == NULL -> 0x4008
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, 0, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # payload > 1472 -> 0x4008
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 1480, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # tos == 1 -> 0x4005
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # mesh_parse_option != 0 -> 0x4011
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 1, 8, 1, 0, 0, 1, 0, 1, ctx_p, 0, 0, 0, 1, 0),
            # create_context NULL -> 0x4007
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0),
            # full send: unicast toSelf (match_self=1), tos=0, topo=0
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 3, 0, 2, 1, 8, 1, 0, 0, 1, 0, 0, ctx_p, 1, 0, 0, 1, 0),
            # full send: dest=NULL, root=1 -> MESH_ZERO_ADDR -> delivery_toSelf, topo=1
            (1, 0, b"\x00\x00\x00\x00\x00\x00", 1, pay_p, 16, 3, 2, 0, 0, 0, 0, 1, 1, 0, 1, 0, ctx_p, 0, 0, 0, 1, 0),
            # full send: broadcast addr -> tos=2, forward returns 0x400d -> sem_wait
            (1, 1, b"\xff\xff\xff\xff\xff\xff", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0x400d, 0, 1, 0),
            # full send: multicast non-bcast -> wire_dest[0..2]=01:00:5e, forward returns error -> free_context
            (1, 1, b"\x03\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0x4008, 0, 1, 2),
            # full send: data=NULL, opt_type=8, tos=0, mbox_q != 0, q_ret=0 -> 0x4018
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 1, 8, 1, 0, 0, 1, 0, 0, ctx_p, 0, 0, arena + 0x3300, 0, 0),
            # full send: tos=0, mbox_q != 0, q_ret=1 -> send_state_result(9 -> default log)
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, arena + 0x3300, 1, 0),
            # full send: tos=0, mbox_q == 0 -> return 0
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 0, 0, 1, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # libmesh-layout-01: until then the root and topo columns of these rows went to dead
            # LAYOUT offsets and every row ran as a root (fill 0x38) with topology 0x06882ce2.
            # The rows below give that root and chain state in domain, so the flags&8, +0x2d0
            # (chain header length) and +0x424 (root) outcomes keep a case each.
            # flags&8 on a root that is not fixed, router disconnected -> 0x400b (+0x104 not taken)
            (1, 0, b"\x00\x00\x00\x00\x00\x00", 1, pay_p, 16, 1, 0, 8, 0, 0, 0, 1, 0, 0, 0, 0, ctx_p, 0, 0, 0, 1, 0),
            # the full-send rows above (toSelf, broadcast, multicast, mbox) on a root in a chain
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 3, 0, 2, 1, 8, 1, 1, 0, 1, 1, 0, ctx_p, 1, 0, 0, 1, 0),
            (1, 1, b"\xff\xff\xff\xff\xff\xff", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 1, 0, 1, 1, 0, ctx_p, 0, 0x400d, 0, 1, 0),
            (1, 1, b"\x03\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 1, 0, 1, 1, 0, ctx_p, 0, 0x4008, 0, 1, 2),
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 1, 0, 1, 1, 0, ctx_p, 0, 0, arena + 0x3300, 1, 0),
            (1, 1, b"\x02\x11\x22\x33\x44\x55", 1, pay_p, 16, 1, 0, 2, 0, 0, 0, 1, 0, 1, 1, 0, ctx_p, 0, 0, 0, 1, 0),
        ):
            dbuf = bytearray(0x20)
            dbuf[0:4] = pack("<I", d_ptr)
            dbuf[4:6] = pack("<H", d_len)
            dbuf[8:12] = pack("<I", d_proto)
            dbuf[12:16] = pack("<I", d_tos)
            cbuf = bytearray(0x40)
            cbuf[0:4] = pack("<I", frm_p)
            cbuf[40:44] = pack("<I", ctx_fl)
            obuf = bytes([opt_type, 4, 0, 0, 1, 2, 3, 4])
            mbox = pack("<III", mbox_q, 0, 0)
            yield case(
                (dst_p if use_dst else 0, dat_p if use_dat else 0, flags, opt_p if use_opt else 0, opt_cnt),
                [
                    *_w50_base(
                        ret_overrides={
                            "mesh_parse_option": parse_ret,
                            "esp_mesh_create_context": ctx_ret,
                            "esp_mesh_match_self": match_self,
                            "esp_mesh_forward_packet": fwd_ret,
                            "esp_mesh_delivery_toSelf": 0,
                            "osi_slot_116": q_ret,
                        },
                        extra_lay=[
                            (arena + w50.LAYOUT["g_is_mesh_started"][1], bytes([started])),
                            (arena + w50.LAYOUT["g_is_root_fixed"][1], bytes([rfixed])),
                            (arena + w50.LAYOUT["g_is_wifi_connected"][1], bytes([wconn])),
                            (arena + w50.LAYOUT["g_mesh_is_root"][1], pack("<I", root)),
                            (arena + w50.LAYOUT["g_mesh_topology"][1], pack("<I", topo)),
                            (arena + w50.LAYOUT["mesh_xmit_state_mbox"][1], mbox),
                            (arena + w50.LAYOUT["g_mesh_stop_event_group"][1], pack("<I", 1 if mbox_q else 0)),
                        ],
                    ),
                    (dst_p, dst_mac), (dat_p, bytes(dbuf)), (pay_p, b"ABCDEFGHIJKLMNOP"),
                    (opt_p, obuf), (ctx_p, bytes(cbuf)), (frm_p, bytes(0x80)),
                ],
            )

    if name == "esp_mesh_set_config":
        cfg_p = arena + 0x3100
        ap_p = arena + 0x3800
        for (inited, started, use_cfg, rfixed, r_ret, ch, ch_ok, jp_ret, mlim, nlim,
             ap_ret, nm_ret, mode_ret, malloc_ret, setcfg_ret, ext200, ext204, sta_only) in (
            (0, 0, 1, 0, 0, 6, 1, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # not inited
            (1, 1, 1, 0, 0, 6, 1, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # already started
            (1, 0, 0, 0, 0, 6, 1, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # NULL config
            (1, 0, 1, 0, 5, 6, 1, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # set_router fail
            (1, 0, 1, 0, 0, 6, 0, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # invalid channel
            (1, 0, 1, 0, 0, 14, 1, 1, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0), # ch 14 JP fail
            (1, 0, 1, 0, 0, 6, 1, 0, 0, 2, 0, 0, 0, ap_p, 0, 3, 1, 0),  # invalid mesh_limit=0
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 10, 0, 0, 0, ap_p, 0, 3, 1, 0), # invalid non_mesh=10
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 5, 0, 0, 0, ap_p, 0, 3, 1, 0),  # invalid total=11
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 2, 1, 0, 0, ap_p, 0, 3, 1, 0),  # set_ap_connections fail
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 2, 0, 1, 0, ap_p, 0, 3, 1, 0),  # set_non_mesh fail
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 2, 0, 0, 1, ap_p, 0, 3, 1, 0),  # set_mode fail
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 2, 0, 0, 0, 0, 0, 3, 1, 0),     # mesh_malloc NULL -> 0x4007
            (1, 0, 1, 0, 0, 6, 1, 0, 6, 2, 0, 0, 0, ap_p, 1, 3, 1, 0),  # set_config fail -> free
            (1, 0, 1, 1, 5, 14, 1, 0, 6, 2, 0, 0, 0, ap_p, 0, 3, 1, 0), # full success (encrypted, ch 14, root_fixed)
            (1, 0, 1, 0, 0, 0, 1, 0, 4, 0, 0, 0, 0, ap_p, 0, 0, 0, 1),  # full success (open, ch 0, standalone_sta)
        ):
            cbuf = bytearray(0xc0)
            cbuf[0] = ch
            cbuf[1] = 2
            cbuf[2:8] = b"\xaa\xbb\xcc\xdd\xee\xff"
            cbuf[112:120] = b"meshpass"
            cbuf[176] = mlim
            cbuf[177] = nlim
            cbuf[180:184] = pack("<I", 0x12345678)
            ext = bytearray(208)
            ext[180] = 6
            ext[188] = 2
            ext[200:204] = pack("<I", ext200)
            ext[204] = ext204
            yield case(
                (cfg_p if use_cfg else 0,),
                [
                    *_w50_base(
                        ret_overrides={
                            "esp_mesh_set_router": r_ret,
                            "chm_check_channel_is_valid": ch_ok,
                            "esp_mesh_channel_enable_jp": jp_ret,
                            "esp_mesh_set_ap_connections": ap_ret,
                            "esp_mesh_set_non_mesh_connections": nm_ret,
                            "esp_wifi_set_mode": mode_ret,
                            "mesh_malloc": malloc_ret,
                            "esp_wifi_set_config": setcfg_ret,
                        },
                        extra_lay=[
                            (arena + w50.LAYOUT["g_is_mesh_inited"][1], bytes([inited])),
                            (arena + w50.LAYOUT["g_is_mesh_started"][1], bytes([started])),
                            (arena + w50.LAYOUT["g_is_root_fixed"][1], bytes([rfixed])),
                            (arena + w50.LAYOUT["g_is_standalone_sta"][1], bytes([sta_only])),
                            (arena + w50.LAYOUT["g_mesh_ext_cfg"][1], bytes(ext)),
                        ],
                    ),
                    (cfg_p, bytes(cbuf)), (ap_p, bytes(0x100)),
                ],
            )

    if name == "mesh_set_parent":
        par_p = arena + 0x3100
        id_p = arena + 0x3200
        node_row = (1, 0, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 0, 3, 0, 1, 0, 0, 0, 0, 0, 0, 1)
        leaf_row = (1, 0, 3, 3, 6, 0, 1, b"MyAP", b"", 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        for (use_p, use_id, ptype, layer, max_l, ch, ch_ok, ssid, pwd, bssid_set,
             ext200, wconn, wconn_ing, mode_ret, getcfg_ret, setcfg_ret, jp_ret, id_ret, rtr_ret, nwk_in), root0 in [(row, None) for row in (
            (0, 1, 1, 1, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # NULL parent
            (1, 1, 1, 1, 6, 6, 0, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # invalid channel
            (1, 1, 1, 1, 6, 6, 1, b"", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),      # empty ssid
            (1, 1, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # authmode=0 with pwd
            (1, 1, 1, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # type=1 layer!=1
            (1, 1, 2, 1, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # type=2 layer==1
            (1, 1, 4, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # invalid type=4
            (1, 1, 3, 0, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 1),  # invalid layer=0
            (1, 1, 3, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 1, 0, 0, 0, 0, 0, 1),  # type=3 set_mode fail
            (1, 1, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 1, 0, 0, 0, 0, 0, 1),  # type=2 set_mode fail
            (1, 1, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 1, 0, 0, 0, 0, 1),  # get_config fail
            (1, 1, 2, 2, 6, 14, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 1, 0, 0, 1), # ch 14 JP fail
            (1, 1, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 1, 0, 0, 0, 1),  # set_config fail
            (1, 1, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 1, 0, 1),  # set_id fail
            (1, 1, 1, 1, 6, 6, 1, b"MyAP", b"pass1234", 1, 3, 0, 0, 0, 0, 0, 0, 0, 1, 1),  # set_router fail
            (1, 1, 1, 1, 6, 14, 1, b"MyAP", b"pass1234", 1, 3, 1, 0, 0, 0, 0, 0, 0, 0, 1), # full root success (ch14, connected, bssid_set)
            (1, 0, 2, 2, 6, 6, 1, b"MyAP", b"pass1234", 0, 3, 0, 1, 0, 0, 0, 0, 0, 0, 1),  # full node success (connecting, no bssid, pwd)
            (1, 0, 3, 3, 6, 0, 1, b"MyAP", b"", 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0),          # full leaf success (nwk not inited)
        )] + [(node_row, 0), (leaf_row, 0)]:
            # libmesh-layout-01: the node and leaf successes again on a node that is not root.
            # The rows above leave g_mesh_is_root at the fill (0x38, a root); until then the
            # layout_linked repeats gave it the 0 that _w50_base wrote at the dead LAYOUT offset.
            pbuf = bytearray(184)
            pbuf[0:len(ssid)] = ssid
            pbuf[32:32 + len(pwd)] = pwd
            pbuf[100] = bssid_set
            pbuf[101:107] = b"\xde\xad\xbe\xef\x00\x01"
            pbuf[107] = ch
            ext = bytearray(208)
            ext[188] = 2
            ext[196] = 0xff
            ext[200:204] = pack("<I", ext200)
            yield case(
                (par_p if use_p else 0, id_p if use_id else 0, ptype, layer),
                [
                    *_w50_base(
                        ret_overrides={
                            "chm_check_channel_is_valid": ch_ok,
                            "esp_wifi_set_mode": mode_ret,
                            "esp_wifi_get_mode": 1,
                            "esp_wifi_disconnect": 0,
                            "esp_wifi_get_config": getcfg_ret,
                            "esp_wifi_set_config": setcfg_ret,
                            "esp_mesh_channel_enable_jp": jp_ret,
                            "esp_mesh_set_id": id_ret,
                            "esp_mesh_set_router": rtr_ret,
                            "esp_mesh_is_nwk_inited": nwk_in,
                        },
                        extra_lay=[
                            (arena + w50.LAYOUT["g_mesh_max_layer"][1], pack("<H", max_l)),
                            (arena + w50.LAYOUT["g_mesh_ext_cfg"][1], bytes(ext)),
                            (arena + w50.LAYOUT["g_is_wifi_connected"][1], bytes([wconn])),
                            (arena + w50.LAYOUT["g_is_wifi_connecting"][1], bytes([wconn_ing])),
                            *([] if root0 is None else [(arena + w50.LAYOUT["g_mesh_is_root"][1], bytes([root0]))]),
                        ],
                    ),
                    (par_p, bytes(pbuf)), (id_p, b"\x01\x02\x03\x04\x05\x06"),
                ],
            )

    if name == "mesh_ps_tx":
        # Domain (retail callers tx_task_main +0x1ee..+0x20c and xon_task_main +0xa6..+0xc2):
        # a0 selector 0 (tx task) or 1 (xon task: a0 is the receive's 1), a1 queue index
        # 0..6, a2 the packet the task just received, a3/a4 counts, a5 the task's own result
        # byte (its incoming a1; it reads it back with lbu after the call). The generic cases
        # pass a5 = 2, which only the stubbed esp_mesh_forward_check_active keeps from being
        # written. PS_TX_CHECK (wave50_callbacks) makes that stub model the real callee.
        pkt_p = arena + 0x3100
        res_p = arena + 0x3180
        mbox_off = w50.LAYOUT["mesh_tx_mbox"][1]
        mbox = bytearray(168)
        for q in range(7):
            mbox[12 * q:12 * q + 4] = pack("<I", arena + 0x3200 + 0x10 * q)
        mbox[120:124] = pack("<I", arena + 0x3300)
        mbox[132:136] = pack("<I", arena + 0x3310)
        for (ps_type, wconn, sel, qidx, cur, lim, awake, recv_ret, flags) in (
            (1, 0, 0, 6, 0, 4, 0, 1, 0x00000003),  # queue 6 while disconnected: -1
            (1, 1, 0, 6, 0, 4, 0, 1, 0x00000003),  # queue 6 connected, tx task: result 1
            (1, 1, 0, 2, 1, 4, 1, 1, 0x00000001),  # not awake: forward = 0, -1, result kept
            (2, 0, 1, 0, 2, 2, 0, 0, 0x00004000),  # xon task (+132), receive fails: log 2041
            (1, 0, 1, 3, 5, 1, 0, 1, 0x00000000),  # xon task, queue 3: result 1
            (0, 1, 0, 1, 0, 4, 0, 1, 0x00000000),  # PS not initialised: -1
        ):
            pkt = bytearray(0x40)
            pkt[0:4] = pack("<I", arena + 0x3140)
            pkt[4:6] = pack("<H", 0x30)
            pkt[40:44] = pack("<I", flags)
            yield case(
                (sel, qidx, pkt_p, cur, lim, res_p),
                [
                    *_w50_base(
                        ret_overrides={
                            "esp_mesh_forward_check_active": w50.PS_TX_CHECK | awake,
                            "esp_mesh_ps_control_check_awake": awake,
                            "esp_mesh_get_layer": 2,
                            "osi_slot_112": recv_ret,
                            "osi_slot_108": 1,
                        },
                        extra_lay=[
                            (arena + w50.LAYOUT["g_mesh_init_ps_type"][1], pack("<I", ps_type)),
                            (arena + w50.LAYOUT["g_is_wifi_connected"][1], bytes([wconn])),
                            (arena + mbox_off, bytes(mbox)),
                        ],
                    ),
                    (pkt_p, bytes(pkt)), (res_p, b"\xaa" * 4), (arena + 0x3140, bytes(0x40)),
                ],
            )

    if name == "esp_mesh_push_to_tcpip_queue":
        # string_audit: the q full / q error formats (line 2014 / 2031) were never logged by
        # a case. entry -> packet -> header, with the TCP/IP mbox set: queue count (osi +120)
        # is 0, so qsize 0 takes the full path and qsize 4 sends (osi +108); a send result
        # other than 1 takes the error path. Retail callers pass a queued packet entry.
        ent_p, pkt_p, hdr_p, mbx_p = arena + 0x3100, arena + 0x3140, arena + 0x3200, arena + 0x3280
        for qsize, flags, send_ret, log_lvl in ((0, 0, 0, 3), (0, 4, 0, 3), (4, 0, 0, 3),
                                                (4, 4, 0, 1), (4, 0, 1, 3)):
            pkt = bytearray(0x40)
            pkt[0:4] = pack("<I", hdr_p)
            pkt[4:6] = pack("<H", 0x123)
            pkt[12:18] = bytes([0x0a, 0x1b, 0x2c, 0x3d, 0x4e, 0x5f])
            pkt[40:44] = pack("<I", flags)
            hdr = bytearray(0x40)
            hdr[28:34] = bytes([0x02, 0x13, 0x24, 0x35, 0x46, 0x57])
            hdr[38:42] = pack("<I", 0x2468)
            yield case(
                (ent_p, 7),
                [
                    *_w50_base(
                        log_lvl=log_lvl,
                        ret_overrides={"osi_slot_108": send_ret, "esp_mesh_available_txupQ_num": 3},
                        extra_lay=[
                            (arena + w50.LAYOUT["mesh_tcpip_mbox"][1], pack("<III", mbx_p, 0, 0)),
                            (arena + w50.LAYOUT["g_mesh_xon_cfg_qsize"][1], pack("<I", qsize)),
                        ],
                    ),
                    (ent_p, pack("<I", pkt_p)), (pkt_p, bytes(pkt)), (hdr_p, bytes(hdr)),
                ],
            )

    if name == "mesh_xon_deliver_packet":
        # Root delivery of an XON context (mesh_xon_task_main and
        # mesh_xon_process_disconnected call it with a non-NULL context whose buffer is set).
        # g_mesh_is_root is placed by PROVIDE at arena + 0x367c (verify.build).
        ctx_p, pkt_p = arena + 0x3100, arena + 0x3200
        for root, b14, b20, dst, match, ret_self, ret_ds in (
            (0, 0x20, 0x40, bytes(6), 0, 0, 0),             # not root: -1
            (1, 0x01, 0x40, bytes(6), 0, 0, 0),             # root, no flag bit 0x20: -1
            (1, 0x20, 0x40, bytes(5) + b"\x01", 0, 0, 0),   # to self, not us, not zero: 0
            (1, 0x20, 0x40, bytes(6), 0, 0x4008, 0),        # to self (zero address) fails
            (1, 0x20, 0x40, b"\x02\x11\x22\x33\x44\x55", 1, 0, 0),  # to self (us) succeeds
            (1, 0x21, 0x00, bytes(6), 0, 0, 0x400b),        # to DS fails
            (2, 0x20, 0x00, bytes(6), 0, 0, 0),             # to DS succeeds
        ):
            cbuf = bytearray(0x40)
            cbuf[0:4] = pack("<I", pkt_p)
            cbuf[40:44] = pack("<I", 0x600)
            pbuf = bytearray(0x80)
            pbuf[14] = b14
            pbuf[20] = b20
            pbuf[22:28] = dst
            pbuf[28] = 0x77  # a seventh address byte that differs from MESH_ZERO_ADDR's neighbour
            yield case((ctx_p,), [
                *_w50_base(ret_overrides={"esp_mesh_match_self": match, "esp_mesh_delivery_toSelf": ret_self,
                                          "esp_mesh_delivery_toDS": ret_ds}),
                (ctx_p, bytes(cbuf)), (pkt_p, bytes(pbuf)), (arena + 0x367c, pack("<I", root)),
            ])

    if name == "mesh_xon_flush_packets":
        # Drain of the XON TX queue (xon_task_main's flush message, process_disconnected):
        # queue count and receive are scripted per call; receive stores the context
        # pointer (never NULL in domain: a NULL context or buffer faults retail after the
        # log). g_mesh_topology and g_mesh_is_root are placed by PROVIDE at arena + 0x3be0
        # and + 0x367c (verify.build).
        ctx_p, pkt_p = arena + 0x3100, arena + 0x3200
        got = (1, [(1, 0, pack("<I", ctx_p))])
        for ln, topo, root, pflags, pseq, recv, deliver in (
            (41, 0, 0, 0, 0, [got], 0),                     # short (42): logged, discarded
            (42, 0, 0, 0x01000001, 7, [got], 0),            # upstream with a sequence: pending
            (46, 1, 1, 0x01004000, 7, [got], 0),            # short (47); not upstream-only
            (47, 1, 1, 0x01000000, 0x10000000, [got], 1),   # root delivery fails
            (64, 0, 1, 0x01000000, 0x0ffffffe, [got], 0),   # root delivery ok
            (64, 0, 1, 0x05000000, 0x0fffffff, [0, got], 0),  # receive fails once; upstream-only drop
            (64, 1, 2, 0x00000001, 0, [got], 0),
        ):
            cbuf = bytearray(0x40)
            cbuf[0:4] = pack("<I", pkt_p)
            cbuf[4:6] = pack("<H", ln)
            cbuf[40:44] = pack("<I", 0x600)
            pbuf = bytearray(0x80)
            pbuf[18:22] = pack("<I", pflags)
            pbuf[34:38] = pack("<I", 0x77)
            pbuf[38:42] = pack("<I", pseq)
            args, memory = case((0, 0, 0, 0), [
                *_w50_base(), (ctx_p, bytes(cbuf)), (pkt_p, bytes(pbuf)),
                (arena + 0x3be0, pack("<I", topo)), (arena + 0x367c, pack("<I", root)),
            ])
            memory = CaseMemory(memory)
            memory.ret_by_cb = {"osi_slot_120": [1] * len(recv) + [0], "osi_slot_116": recv,
                                "mesh_xon_deliver_packet": deliver}
            yield args, memory

    if name == "mesh_xon_process_no_wnd":
        # mesh_xon_task_main's no-window back-off: a0 = the no-window count (>= 1),
        # a1:a2 = the context's 64-bit esp_timer timestamp (ctx + 24/28, past the declared
        # one-argument prototype). With lifetime 0xffffffff it only waits; otherwise it
        # gives up (1) once the remaining lifetime is at most the next wait. Timer reads
        # (osi_slot_264) return a scripted 64-bit time; thresholds are taken one apart.
        lt_sym = arena + w50.LAYOUT["g_mesh_packet_lifetime"][1]

        def nw(count, lifetime, ts, now):
            args, memory = case((count, ts & 0xffffffff, ts >> 32), [
                *_w50_base(), (lt_sym, pack("<I", lifetime & 0xffffffff))])
            memory = CaseMemory(memory)
            memory.ret_by_cb = {"osi_slot_264": ((now & 0xffffffff, now >> 32), ()),
                                "osi_slot_160": 9}
            return args, memory

        for count in (1, 3, 4, 6, 7, 9, 10, 12):
            yield nw(count, 0xffffffff, 0x1000, 0x2000)
        now = (1 << 32) + 0x100000  # past 71 minutes: a non-zero high word
        for count, wait in ((3, 50), (4, 100), (6, 100), (7, 200), (9, 200), (10, 1000)):
            for extra in (0, 1):
                # elapsed = 10 KiB-units plus a high-word part (ts in the previous 2^32 us)
                ts = now - (10 << 10) - (1 << 32)
                yield nw(count, wait + 10 + (1 << 22) + extra, ts, now)
                # timestamp just ahead of the clock (retail's wrap branch: hi words added,
                # low word complemented, then + 1); e10 below is that branch's elapsed >> 10
                for ahead in ((5 << 10) - 1, 5 << 10, (5 << 10) + 1):
                    ts = now + ahead
                    m = 0xffffffff
                    s0 = ~ts & m
                    a5 = (s0 + (now & m)) & m
                    a4 = (a5 + 1) & m
                    hi = ((a5 < s0) + (ts >> 32) + (now >> 32) + (a4 < a5)) & m
                    e10 = ((hi << 22) | (a4 >> 10)) & m
                    yield nw(count, wait + e10 + extra, ts, now)
        for extra in (0, 1):
            # same high word, earlier low word; and a timestamp a whole 2^32 us ahead
            yield nw(3, 50 + 10 + extra, now - (10 << 10), now)
            ts = now + (1 << 32) + 0x400
            s0 = ~ts & 0xffffffff
            a5 = (s0 + (now & 0xffffffff)) & 0xffffffff
            a4 = (a5 + 1) & 0xffffffff
            hi = ((a5 < s0) + (ts >> 32) + (now >> 32) + (a4 < a5)) & 0xffffffff
            yield nw(12, 1000 + (((hi << 22) | (a4 >> 10)) & 0xffffffff) + extra, ts, now)

    if name == "mesh_xon_process_disconnected":
        # mesh_xon_task_main's wait for a parent: (control queue, context, &status, line).
        # The loop ends when Wi-Fi reconnects (or reconnection is off / stopped), the TX
        # task stops, or the context may not wait. Receive on the control queue is
        # scripted per call (message 16 = flush); a scripted callee that sets
        # g_is_wifi_connected or clears the running byte stands for the event task or
        # esp_mesh_tx_task_deinit running meanwhile. g_mesh_is_root is placed by PROVIDE at
        # arena + 0x367c (verify.build).
        lay = lambda sym: arena + w50.LAYOUT[sym][1]
        ctx_p, pkt_p, st_p = arena + 0x3100, arena + 0x3200, arena + 0x3280
        conn = (None, lay("g_is_wifi_connected"), b"\x01")
        stop = (None, lay("mesh_tx_task") + 36, b"\x00")
        msg = lambda v, *w: (1, [(1, 0, pack("<I", v)), *w])

        def dcase(script, log=3, connected=0, ext196=0, stop_reconn=0, root=0, running=1,
                  cflags=0, pflags=0, pdst=b"\x02\x11\x22\x33\x44\x55", b14=0):
            ext = bytearray(208)
            ext[196] = ext196
            cbuf = bytearray(0x40)
            cbuf[0:4] = pack("<I", pkt_p)
            cbuf[4:6] = pack("<H", 64)
            cbuf[40:44] = pack("<I", cflags)
            pbuf = bytearray(0x80)
            pbuf[14] = b14
            pbuf[18:22] = pack("<I", pflags)
            pbuf[22:28] = pdst
            pbuf[28] = 0x77
            tbuf = bytearray(48)
            tbuf[36] = running
            args, memory = case((arena + 0x3300, ctx_p, st_p, 0xbae), [
                *_w50_base(log_lvl=log, extra_lay=[
                    (lay("g_is_wifi_connected"), bytes([connected])), (lay("g_mesh_ext_cfg"), bytes(ext)),
                    (lay("g_mesh_stop_reconnection"), pack("<I", stop_reconn)), (lay("mesh_tx_task"), bytes(tbuf)),
                ]),
                (ctx_p, bytes(cbuf)), (pkt_p, bytes(pbuf)), (st_p, pack("<I", 0x5a5a5a5a)),
                (arena + 0x367c, pack("<I", root)),
            ])
            memory = CaseMemory(memory)
            memory.ret_by_cb = {"osi_slot_116": 0, "osi_slot_160": 3, **script}
            return args, memory

        # Connected (or no reconnection / stopped): non-root returns; root delivers.
        yield dcase({}, ext196=1, running=0)
        yield dcase({"mesh_xon_deliver_packet": 0}, ext196=2, root=1, pflags=1)
        yield dcase({"mesh_xon_deliver_packet": 1}, stop_reconn=1, root=1)
        yield dcase({}, connected=1, root=1, pflags=0x04000000)
        # Waiting: flush messages (logged as root / non-root), other messages, receive
        # failures, then reconnection or a stop.
        yield dcase({"osi_slot_116": [msg(16), msg(15), (0, []), msg(17, conn)]}, ext196=1)
        yield dcase({"osi_slot_116": [msg(16, conn)], "mesh_xon_deliver_packet": 0}, root=1, log=2)
        yield dcase({"osi_slot_116": [(2, [(1, 0, pack("<I", 16))]), msg(16, stop)]})
        # Upstream (flag 0x01000000) context that may not wait: dropped (7) unless it is a
        # root's zero-address packet without the 4 flag or a flagged group packet (8 + 0x20).
        for cflags, pflags, pdst, b14, root in (
            (0x01, 0x01000001, b"\x02\x11\x22\x33\x44\x55", 0, 0),
            (0x01, 0x01000000, bytes(6), 0, 1),
            (0x01, 0x01000000, bytes(5) + b"\x01", 0, 1),
            (0x05, 0x01000000, bytes(6), 0, 1),
            (0x09, 0x01000000, b"\x01\x00\x5e\x01\x02\x03", 0x20, 0),
            (0x09, 0x01000000, b"\x01\x00\x5e\x01\x02\x03", 0x01, 0),
            (0x11, 0x01000000, b"\x01\x00\x5e\x01\x02\x03", 0x20, 0),
            (0x01, 0x01004000, b"\x02\x11\x22\x33\x44\x55", 0, 0),
        ):
            yield dcase({"osi_slot_116": [msg(16, conn)], "esp_mesh_match_self": 0}, cflags=cflags,
                        pflags=pflags, pdst=pdst, b14=b14, root=root)
        yield dcase({"esp_mesh_match_self": 1, "osi_slot_116": [msg(14, conn)]}, cflags=1, pflags=0x01000000)
        # The TX task stops while the address is matched: dropped as stopped (6).
        yield dcase({"esp_mesh_match_self": (0, [stop])}, cflags=1, pflags=0x01000000)

    if name == "mesh_xon_task_main":
        # The XON TX task (mesh_schedule.o), run as esp_mesh_tx_task_init starts it: one
        # pass of its loop per context that xon_task_main hands over, then the stop path.
        # Callees are scripted per call (wave50_callbacks: ret_by_cb), each only with values
        # its retail body can produce: xon_task_main returns a context, may set the TX stop
        # flag (a1) or clear the running flag (a2) as its stop/ps paths do;
        # mesh_xon_process_expired/_disconnected always store 0 or 1 to their status
        # pointer; esp_mesh_get_parent_bssid stores a MAC; receive stores the message.
        # Clearing the running byte from inside a blocking callee stands for
        # esp_mesh_tx_task_deinit running on another task.
        lay = lambda sym: arena + w50.LAYOUT[sym][1]
        task, mbox, xon = lay("mesh_tx_task"), lay("mesh_tx_mbox"), lay("mesh_xon")
        ctx_p, pkt_p = arena + 0x3100, arena + 0x3200
        parent = b"\x24\x0a\xc4\x11\x22\x33"
        other = b"\x24\x0a\xc4\x44\x55\x66"
        u32 = lambda v: pack("<I", v)
        stop_running = (0, [(2, 0, b"\x00")])  # xon_task_main: <break>xon, running cleared
        st = lambda v: (0, [(1, 0, u32(v))])     # mesh_xon_process_expired(ctx, &status)
        dc = lambda v: (0, [(2, 0, u32(v))])     # mesh_xon_process_disconnected(q, ctx, &status)
        bssid = (0, [(0, 0, parent)])            # esp_mesh_get_parent_bssid(out)
        reply = lambda wnd, mac, extra=0x1234: (1, [(1, 0, u32(wnd) + u32(0x5a5a) + mac + pack("<H", extra))])
        msg = lambda v: (1, [(1, 0, u32(v))])

        def xcase(script, log=3, ps=0, topo=0, root=0, group=0, running=1, reseq=5,
                  lifetime=1500, qsize=40, ext189=2, ln=64, dest=parent, ifx=0, cflags=3 << 9,
                  pflags=0, pdst=b"\x02\x11\x22\x33\x44\x55", b14=0, pseq=0, cur=parent,
                  xwnd=0, xseq=0, xmac=bytes(6), buf=True, cur_tail=b""):
            ext = bytearray(208)
            ext[189] = ext189
            cbuf = bytearray(0x40)
            cbuf[0:4] = u32(pkt_p if buf else 0)
            cbuf[4:6] = pack("<H", ln)
            cbuf[6:12] = dest
            cbuf[12] = 0x5c  # context bytes around the destination and interface: not
            cbuf[17] = 0x05  # read by retail, so a shifted index or length shows
            cbuf[18] = ifx
            cbuf[19] = 0x06
            cbuf[24:32] = pack("<II", 0x11, 0x22)
            cbuf[40:44] = u32(cflags)
            pbuf = bytearray(0x80)
            pbuf[14] = b14
            pbuf[18:22] = u32(pflags)
            pbuf[22:28] = pdst
            pbuf[34:38] = u32(0x77)
            pbuf[38:42] = u32(pseq)
            pbuf[28] = 0x77  # after the destination address
            tbuf = bytearray(48)
            tbuf[24:28] = u32(arena + 0x3300)  # control queue handle
            tbuf[36] = running
            tbuf[39] = 0x5a
            tbuf[40:44] = u32(0x01010101)
            tbuf[44] = 1  # cleared at entry
            mbuf = bytearray(168)
            mbuf[132:136] = u32(arena + 0x3310)  # power-save queue handle
            mbuf[156:160] = u32(arena + 0x3320)  # stop mailbox handle
            xbuf = u32(xwnd) + u32(xseq) + xmac + bytes(2)
            args, memory = case((0, 0, 0, 0), [
                *_w50_base(log_lvl=log, extra_lay=[
                    (lay("g_mesh_stop_event_group"), u32(group)),
                    (lay("mesh_reassign_xseqno"), u32(reseq)), (lay("g_mesh_packet_lifetime"), u32(lifetime)),
                    (lay("g_mesh_xon_cfg_qsize"), u32(qsize)), (lay("g_mesh_ext_cfg"), bytes(ext)),
                    (lay("g_mesh_current_parent"), cur + cur_tail), (lay("mesh_new_wnd_mbox"), u32(arena + 0x3330)),
                    (lay("mesh_ack_state_mbox"), u32(0) + u32(arena + 0x3340) + u32(0)),
                    (task, bytes(tbuf)), (mbox, bytes(mbuf)), (xon, xbuf),
                ]),
                (ctx_p, bytes(cbuf)), (pkt_p - 0x40, bytes(0x40)), (pkt_p, bytes(pbuf)),
                # verify.build places these three by PROVIDE (not w50.LAYOUT's offsets).
                (arena + 0x3be8, u32(ps)), (arena + 0x3be0, u32(topo)), (arena + 0x367c, u32(root)),
            ])
            memory = CaseMemory(memory)
            memory.ret_by_cb = {"xon_task_main": [ctx_p, stop_running], "osi_slot_116": 0,
                                "mesh_xon_process_expired": [st(0), st(1)],
                                "mesh_xon_process_disconnected": dc(0), "esp_mesh_get_parent_bssid": bssid,
                                "osi_slot_160": 7, "wifi_get_macaddr": (0, [(1, 0, b"\x30\xae\xa4\x01\x02\x03")]),
                                **script}
            return args, memory

        # Not running at entry: stop path only, with and without a stop event group.
        yield xcase({}, running=0)
        yield xcase({}, running=0, group=0x55, log=2)
        # TX stop flag (cleared at entry; set by xon_task_main on the first pass): the stop
        # mailbox yields <stop> (15), another message, or nothing; power-save queue
        # waiting / received / failed (pandora).
        set_stop = (ctx_p, [(1, 0, b"\x01")])
        yield xcase({"osi_slot_116": [msg(15), 0], "osi_slot_120": [0, 3, 2], "xon_task_main": [set_stop, stop_running]}, ps=1)
        yield xcase({"osi_slot_116": [msg(16), msg(4)], "osi_slot_120": [0, 1], "xon_task_main": [set_stop, stop_running]}, ps=1, log=2)
        yield xcase({"osi_slot_116": [0], "osi_slot_120": [0, 0], "xon_task_main": [set_stop, stop_running]}, ps=1)
        yield xcase({"osi_slot_116": [msg(15)], "osi_slot_120": [5], "xon_task_main": [set_stop, stop_running]}, log=2)
        # Context checks: short length (both topologies) is logged and discarded, then the
        # pass continues; root delivery or upstream-only drop; non-root on the SoftAP interface.
        yield xcase({}, ln=41, root=1, pflags=0x04000000)
        yield xcase({"mesh_xon_deliver_packet": 0}, ln=46, topo=1, root=1, log=2)
        yield xcase({"mesh_xon_deliver_packet": 1}, ln=47, topo=1, root=1, pflags=0x01000000)
        yield xcase({}, ln=42, pflags=0x01000000, pseq=0x0fffffff, ifx=1)
        # Upstream packet with a sequence number: pending check drops it or lets it on.
        yield xcase({"esp_mesh_txupQ_pending": 0x4004}, pflags=0x01000000, pseq=7)
        yield xcase({"esp_mesh_txupQ_pending": (0, [(None, task + 36, b"\x00")])}, pflags=0x01000000, pseq=7,
                    reseq=0x0ffffffe)
        yield xcase({"esp_mesh_txupQ_pending": 1}, pflags=0x0100c000, pseq=7, reseq=0x0fffffff)
        # Inner loop exits: expired, disconnected.
        yield xcase({"mesh_xon_process_expired": st(1)})
        yield xcase({"mesh_xon_process_disconnected": dc(1)}, log=2)
        # Window already granted by the current parent: transmit at once.
        # Best effort (unicast / group with flag), reasons 1, 7, other, and 0x4004.
        yield xcase({"esp_mesh_best_effort_tx": (0, [(1, 0, u32(1))])}, xwnd=3, xmac=parent)
        yield xcase({"esp_mesh_best_effort_tx": (0, [(1, 0, u32(7))])}, xwnd=3, xmac=parent,
                    pdst=b"\x01\x00\x5e\x01\x02\x03", b14=0x20)
        yield xcase({"esp_mesh_best_effort_tx": (0x4004, [(1, 0, u32(3))])}, xwnd=2, xmac=parent, reseq=9)
        yield xcase({"esp_mesh_best_effort_tx": (5, [(1, 0, u32(1))])}, xwnd=1, xmac=parent)
        yield xcase({"esp_mesh_best_effort_tx": (0, [(1, 0, u32(2))])}, xwnd=4, xmac=parent, cflags=0x1f << 9)
        # Raw TX (multi-hop flags, broadcast, group without flag): ok, busy then ok, 0x4004.
        yield xcase({"esp_wifi_mesh_tx": 0}, xwnd=3, xmac=parent, pflags=0x8000, ifx=0)
        yield xcase({"esp_wifi_mesh_tx": [84, 0]}, xwnd=3, xmac=parent, pdst=b"\xff" * 6, pflags=0x01000000,
                    pseq=0)
        yield xcase({"esp_wifi_mesh_tx": 84}, xwnd=3, xmac=parent, pdst=b"\x01\x00\x5e\x01\x02\x03")
        yield xcase({"esp_wifi_mesh_tx": 0x4004}, xwnd=3, xmac=parent, pflags=0x08000000)
        # Destination differs from the parent: refreshed from the parent BSSID; a window
        # for an old parent is dropped and xseqno restarts ([parent change]); the request
        # itself fails (mesh not started, at both log levels) after draining old replies.
        yield xcase({"osi_slot_116": [msg(1), 0], "esp_mesh_send_xon": 0x4004}, dest=other, xwnd=3, xmac=other)
        yield xcase({"esp_mesh_send_xon": 0x4004}, dest=other, xwnd=3, xmac=other, log=2)
        yield xcase({"esp_mesh_best_effort_tx": (0, [(1, 0, u32(1))])}, dest=other, xwnd=2, xmac=parent)
        # Request errors: 0x400d (3 s back-off) and others (110 ms); window 0 but same parent.
        yield xcase({"esp_mesh_send_xon": 0x400d}, xseq=0)
        yield xcase({"esp_mesh_send_xon": 0x400d}, log=2, ps=1)
        yield xcase({"esp_mesh_send_xon": 0x4007, "mesh_xon_process_expired": [st(0), st(0), st(1)]},
                    xwnd=2, xmac=other)
        # Request granted: the reply sets the window and parent (power save and not).
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, reply(3, parent)],
                     "esp_mesh_best_effort_tx": (0, [(1, 0, u32(1))])}, ps=1, lifetime=2500)
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, reply(3, parent)],
                     "esp_wifi_mesh_tx": 0}, lifetime=900, pflags=0x4000)
        # No window: retried, then dropped by mesh_xon_process_no_wnd.
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, reply(0, parent), 0, reply(0, parent)],
                     "mesh_xon_process_no_wnd": [0, 1], "mesh_xon_process_expired": st(0)})
        # Timeouts (logged with the window limits), then a window from another parent,
        # then expiry; and a second context in the same run keeps the counters and flag.
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, 0, 0, 0, 0, reply(2, other), 0],
                     "mesh_xon_process_expired": [st(0), st(0), st(0), st(1)]}, ps=1, ext189=1, qsize=37)
        yield xcase({"esp_mesh_send_xon": [0, 0x4004, 0], "osi_slot_116": [0, 0, 0],
                     "xon_task_main": [ctx_p, ctx_p, stop_running],
                     "mesh_xon_process_expired": [st(0), st(0), st(0), st(1)]}, log=2, lifetime=5000)
        yield xcase({"esp_mesh_send_xon": [0x4005, 0], "osi_slot_116": [0, 0, reply(1, parent)],
                     "xon_task_main": [ctx_p, ctx_p, stop_running],
                     "mesh_xon_process_expired": [st(0), st(1), st(0)],
                     "esp_mesh_best_effort_tx": (0, [(1, 0, u32(1))])})
        # Flag-mask, sequence-wrap and address-compare edges (each differs from a
        # one-bit or one-byte neighbour only).
        be1 = (0, [(1, 0, u32(1))])
        yield xcase({"esp_mesh_txupQ_pending": 0}, pflags=0x01000001, pseq=7)
        yield xcase({"esp_mesh_txupQ_pending": 0}, pflags=0x01004000, pseq=7)
        yield xcase({"mesh_xon_deliver_packet": 0}, root=1, pflags=1)
        yield xcase({}, reseq=0x0ffffffd)
        yield xcase({"esp_mesh_best_effort_tx": be1}, xwnd=3, xmac=parent, cur_tail=b"\x99", pflags=1)
        yield xcase({"esp_mesh_best_effort_tx": be1}, dest=other, xwnd=3, xmac=parent, cur_tail=b"\x99")
        yield xcase({}, dest=other, xwnd=3, xmac=parent[:5] + b"\x34")
        yield xcase({}, dest=parent[:5] + b"\x34", xwnd=3, xmac=parent)
        yield xcase({}, xwnd=3, xmac=parent[:5] + b"\x34")
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, reply(3, parent[:5] + b"\x34")]}, cur_tail=b"\x99")
        yield xcase({"esp_mesh_send_xon": 0, "osi_slot_116": [0, reply(3, parent)],
                     "esp_mesh_best_effort_tx": be1}, cur_tail=b"\x99")
        yield xcase({"esp_mesh_send_xon": 0x4004}, dest=other, xwnd=3, xmac=other, pflags=0x12345a00)
        # Best effort versus raw TX on the destination: broadcast (and its neighbours),
        # group with or without the flag bit (0x20, not 0x01).
        yield xcase({"esp_mesh_best_effort_tx": be1}, xwnd=3, xmac=parent, pdst=b"\xff" * 6, b14=0x20)
        yield xcase({"esp_mesh_best_effort_tx": be1}, xwnd=3, xmac=parent, pdst=b"\xff" * 5 + b"\xfe", b14=0x20)
        yield xcase({"esp_mesh_best_effort_tx": be1}, xwnd=3, xmac=parent, pdst=b"\x01\x00\x5e\x01\x02\x03", b14=0x01)
        # Raw TX busy: flag bit 0 only (no retry), and retries with clean low flag bits.
        yield xcase({"esp_wifi_mesh_tx": 84}, xwnd=3, xmac=parent, pflags=0x8001)
        yield xcase({"esp_wifi_mesh_tx": [84, 0]}, xwnd=0x20, xmac=parent, pdst=b"\xff" * 6, pflags=0x01000000)
        yield xcase({"esp_wifi_mesh_tx": [84, 84, 0]}, xwnd=0x20, xmac=parent, pflags=0x01008000)
        # Window counters printed by the timeout log after each reset.
        yield xcase({"esp_mesh_send_xon": [0, 0x4007, 0], "osi_slot_116": [0, 0, 0, 0],
                     "mesh_xon_process_expired": [st(0), st(0), st(0), st(1)]})
        yield xcase({"esp_mesh_send_xon": 0, "mesh_xon_process_no_wnd": 0,
                     "osi_slot_116": [0, 0, 0, reply(0, parent), 0, 0, 0, reply(2, other), 0, 0],
                     "mesh_xon_process_expired": [st(0)] * 5 + [st(1)]})
        yield xcase({"esp_mesh_send_xon": 0, "mesh_xon_process_no_wnd": 1,
                     "osi_slot_116": [0, 0, 0, reply(0, parent), 0, 0],
                     "xon_task_main": [ctx_p, ctx_p, stop_running],
                     "mesh_xon_process_expired": [st(0), st(0), st(0), st(1)]})
        # Running cleared while the window is requested: dropped at the next pass.
        yield xcase({"esp_mesh_send_xon": (0x4007, [(None, task + 36, b"\x00")])})

    if name == "nwk_event_id2str":
        # ptr_content_audit: retail indexes .rodata.CSWTCH.52 (48 string pointers) for
        # ids 0..47 (li a5,47; bltu) and returns "MESH_NWK_MAX" (.LC34) above. GCC filled
        # the table hole at id 36 with that default; the C names table had 0 there, so
        # the C returned NULL. verify.py compares a *2str result by the string it points
        # at, but the generic cases reach only ids 0..7 and 32767. Every table index and
        # the first id past it (48, the bound): mesh_nwk_task_main passes the queued
        # message's id word (lw a0,8(s1)) unchecked, and the committed 32767 case already
        # grades ids no enum constant names.
        for event_id in range(49):
            yield case((event_id,), _w50_base())

    if name == "wifi_event_id2str":
        # ptr_content_audit: the C's 69-entry wifi_event_names table stands for retail's
        # switch (li a5,68; bltu; jump table .L61), whose arms each return one string; the
        # audit matched them arm by arm, NULL words on the shared "Unknown id:%d" arm. The
        # generic cases reach ids 0..7 and the mesh_cases search id only, so the oracle
        # (a *2str result compared by its string) saw 8 entries. Every id of the table and
        # the first past it (69): the body is the name lookup of mesh_wifi_event_cb, the
        # libmesh WIFI_EVENT handler, whose ids are esp_wifi's event enumeration.
        for event_id in range(70):
            yield case((event_id,), _w50_base())
    return
    return FALLTHROUGH
