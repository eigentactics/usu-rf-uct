# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave53', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


# arity-crossarchive-01 (bttyped): bodies whose catalog prototype gained arguments, with the
# index of the first argument the generic cases now give a field value (_w53_field).
W53_WIDE = {
    'rw_ble_CS_init': 3, 'rw_le_init_cs': 1, 'rw_le_pq_adv_evt_refresh': 2,
    'rw_le_v9_prep_et': 6, 'rw_bt_v9_prep_et': 6, 'rw_le_v9_prep_cs': 7, 'rw_bt_v9_prep_cs': 7,
    # stack words after a0..a7 (frameless bodies loading 0..N(sp))
    'rw_le_v9_init_tx_descriptor_old': 8, 'rw_le_init_tx_descriptor': 8, 'rw_init_tx_descriptor': 8,
    'rw_bt_v9_fill_FHS_buf': 8,
}
# a2 is a flag compared with 1 (`bne a2,s0|s1`); the callers pass `li` 0/1. w53_ptrs gave it a buffer.
W53_FLAG2 = {'rw_le_pq_adv_evt_refresh', 'rw_le_pq_scan_evt_refresh', 'rw_le_pq_dtm_txevt_refresh',
             'rw_le_pq_dtm_rxevt_refresh'}
_W53_FIELDS = (0, 1, 0xffffffff, 0x1fe68100, 2, 1000, 15, 0x5a5a5a5a, 0x27, 0x80000000, 3, 0xffff)


def _w53_field(idx_c, k):
    """Argument K of generic case IDX_C of a W53_WIDE body: rotates through _W53_FIELDS so each
    argument meets zero, small values, all-ones and full words across the twelve cases."""
    return _W53_FIELDS[(idx_c * 5 + k * 7) % len(_W53_FIELDS)]


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave53_callbacks as w53
    nargs = 0 if params == "void" else len(params.split(","))
    phyfuns_tbl = arena + 0x2600
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    tbl_writes = [(phyfuns_tbl + i * 4, pack("<I", w53.ADDR_MAP[f"phyfun_slot_{i * 4}"])) for i in range(128)]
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
        raw_list += [0] * (nargs - len(raw_list))  # arity-crossarchive-01: stack words (no-op up to 8 arguments)
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        bi = 0
        for pi, pt in enumerate(p_types):
            if "*" in pt:
                raw_list[pi] = bufs[bi % len(bufs)]
                bi += 1
        w53_ptrs = {'__start_toggle': [4, 5], '__toggle_service': [5], 'ble_get_mdata': [2, 3], 'ble_get_payload': [0, 2, 3], 'cmd_polling_test2': [0], 'prbs9_gen': [0], 'rw_bch_gen': [1, 2], 'rw_ble_init_rx_descryptor': [0], 'rw_ble_pq_get_ScanA': [0, 1, 2], 'rw_ble_pq_get_TMDA': [1, 2], 'rw_ble_rx_status_print': [0], 'rw_ble_write_buf': [3, 4], 'rw_bt_v9_cs_set_freq': [0], 'rw_bt_v9_cs_set_txdesc': [0], 'rw_bt_v9_cs_set_txpwr': [0], 'rw_bt_v9_em_clean': [4], 'rw_bt_v9_fill_FHS_buf': [0], 'rw_bt_v9_get_FHS_clkn': [0], 'rw_bt_v9_get_rxdone': [0], 'rw_bt_v9_get_status_et': [0], 'rw_bt_v9_init_rx_descryptor': [0], 'rw_bt_v9_prep_cs': [0], 'rw_bt_v9_prep_et': [0], 'rw_bt_v9_rx_head_get': [0, 1, 2, 3, 4], 'rw_bt_v9_rx_prbs9_status': [0, 1, 2, 4, 5], 'rw_bt_v9_rx_rssi_get': [0], 'rw_bt_v9_rx_status_print': [0], 'rw_bt_v9_rx_status_print_': [0], 'rw_bt_v9_rxstat_unpack': [0, 1, 2, 3, 4, 5], 'rw_bt_v9_set_finestp_et': [0], 'rw_bt_v9_set_rawstp_et': [0], 'rw_bt_v9_set_rxundone': [0], 'rw_bt_v9_set_status_et': [0], 'rw_byte_addr_inc': [0, 1], 'rw_init_tx_descriptor': [0], 'rw_le_cs_set_freq': [0], 'rw_le_cs_set_txdesc': [0], 'rw_le_init_rx_descryptor': [0], 'rw_le_init_tx_descriptor': [1], 'rw_le_pq_adv_evt_refresh': [0, 2, 4, 5], 'rw_le_pq_conm_refresh': [0, 2, 5], 'rw_le_pq_cons_refresh': [0, 2, 3, 4, 5], 'rw_le_pq_dtm_rxevt_refresh': [0, 2, 3, 5], 'rw_le_pq_dtm_txevt_refresh': [0, 2, 5], 'rw_le_pq_get_payload': [0, 5], 'rw_le_pq_master_refresh': [0, 2, 3, 4, 5], 'rw_le_pq_master_test': [3, 5], 'rw_le_pq_scan_evt_refresh': [0, 2, 5], 'rw_le_pq_wait_idle': [0, 5], 'rw_le_rx_status_print': [0], 'rw_le_rxdone': [0], 'rw_le_rxstat_unpack': [0, 1, 2, 3, 4, 5], 'rw_le_rxundone': [0], 'rw_le_v9_cs_set_freq': [0], 'rw_le_v9_cs_set_txdesc': [0], 'rw_le_v9_cs_set_txpwr': [0], 'rw_le_v9_em_clean': [4], 'rw_le_v9_get_rxdone': [0], 'rw_le_v9_get_status_et': [0], 'rw_le_v9_init_rx_descryptor': [0], 'rw_le_v9_init_tx_descriptor_old': [1], 'rw_le_v9_prep_cs': [0], 'rw_le_v9_prep_et': [0], 'rw_le_v9_rx_phyinfo': [0, 1, 2, 3, 4, 5], 'rw_le_v9_rx_status_print': [0], 'rw_le_v9_rxstat_unpack_adv': [0, 1, 2, 3, 4, 5], 'rw_le_v9_set_finestp_et': [0], 'rw_le_v9_set_rawstp_et': [0], 'rw_le_v9_set_rxundone': [0], 'rw_le_v9_set_status_et': [0]}
        for pi in w53_ptrs.get(name, ()):
            if pi < len(raw_list):
                raw_list[pi] = bufs[pi % len(bufs)]
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w53.LAYOUT.items():
            if off >= 0x4000:
                continue
            if sym_n == "g_phyFuns":
                lay_writes.append((arena + off, pack("<I", phyfuns_tbl)))
            elif sz > 4:
                if name == 'cmd_polling_dettach' and sym_n == 'cmd_polling_table':
                    b = bytearray(sz)
                    b[0] = 1
                    b[1] = idx_c & 3
                    b[8] = idx_c & 3
                    lay_writes.append((arena + off, bytes(b)))
                else:
                    lay_writes.append((arena + off, bytes(sz)))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        ret_writes = [(w53.RET_MAP[cb], pack("<I", ret_v)) for cb in w53.CALLBACKS if cb not in ("phy_printf", "ets_printf", "printf", "puts", "putchar", "wifi_log")]
        if name in ('esp_get_lerx_result', 'rw_bt_v9_fill_eir_buf', 'rw_fill_adv_buf', 'rw_fill_scanrsp_buf', 'rw_bt_v9_em_clean', 'rw_le_v9_em_clean'):
            raw_list[0] = bufs[0]
        elif name == 'rw_ble_write_buf':
            raw_list[0:2] = [bufs[0], bufs[1]]
        elif name == 'run_bt_testmode_case':
            raw_list[0:2] = [idx_c & 3, bufs[1]]
        elif name in ('rw_bt_v9_rxstat_unpack', 'rw_le_rxstat_unpack', 'rw_le_v9_rxstat_unpack_adv'):
            raw_list = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5], bufs[4], bufs[5]]
            nargs = 12
        elif name == 'rw_le_pq_master_test':
            # arity-crossarchive-01 (bttyped): a3 is t0_start_toggle's period (0x27e), not a buffer.
            raw_list = [idx_c & 3, idx_c & 3, idx_c & 3, 625 * (idx_c + 1), idx_c & 3, bufs[5], bufs[4], bufs[5], bufs[4], bufs[5]]
            nargs = 10
        elif name == '__start_toggle':
            raw_list[1] = idx_c & 1
            raw_list[6] = bufs[5]
        elif name == '__toggle_service':
            raw_list[0] = idx_c & 1
        elif name in W53_WIDE:
            # arity-crossarchive-01 (bttyped): register and stack arguments the catalog used to
            # leave out (they came from the harness's register fill or stack pattern). These
            # bodies pack each one into a bit field of an exchange-table or control-structure
            # word (slli/andi/or), and retail callers pass small field values, zero, all-ones
            # masks and full words (rw_le_v9_testmode_rx+0x52: 0x1fe68100 sync word, 1000, 15).
            first = W53_WIDE[name]
            for k in range(first, nargs):
                if k < len(raw_list):
                    raw_list[k] = _w53_field(idx_c, k)
                else:
                    raw_list.append(_w53_field(idx_c, k))
        if name in W53_FLAG2:
            raw_list[2] = idx_c & 1
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = [(b, pack('<I', bufs[2]) * (0x160 // 4) if ((bi == 1 and name == 'run_bt_testmode_case') or (name == 'rw_le_pq_master_test')) else bytes(((j * 37 + idx_c * 53 + p_fill + 1) & 0xff) for j in range(0x160))) for bi, b in enumerate(bufs)]
        yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), *tbl_writes, *lay_writes, *buf_writes, *ret_writes])
    return
    return FALLTHROUGH
