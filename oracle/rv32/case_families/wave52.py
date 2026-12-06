# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave52', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets
import arity_null_args

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave52_callbacks as w52
    nargs = 0 if params == "void" else len(params.split(","))
    phyfuns_tbl = arena + 0x2600
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    first = None
    tbl_writes = [(phyfuns_tbl + i * 4, pack("<I", w52.ADDR_MAP[f"phyfun_slot_{i * 4}"])) for i in range(128)]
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
        bi = 0
        for pi, pt in enumerate(p_types):
            if "*" in pt:
                raw_list[pi] = bufs[bi % len(bufs)]
                bi += 1
        if name in ("rx_ampdu_buffer_fresh", "rx_ampdu_entry_fresh", "rx_ampdu_entrysd_fresh", "rx_buffer_init"):
            raw_list[0:4] = [bufs[0], idx_c & 3, idx_c & 3, idx_c & 3]
        elif name == "tx_ack_start":
            # arity-crossarchive-01 (bttyped): a1 is a count (`bnez s1` at 0xd8), not a buffer.
            raw_list[0:5] = [idx_c & 3, idx_c & 3, idx_c & 3, idx_c & 3, bufs[2]]
        elif name == "crystal_test":
            raw_list[0:4] = [idx_c & 3, bufs[1], idx_c & 3, idx_c & 3]
        elif name == "test_noise_floor":
            raw_list[0:4] = [idx_c & 3, idx_c & 3, idx_c & 3, idx_c & 3]
        elif name == "read_efuse_byte":
            bidxs = [0, 4, 8, 12, 16, 20, 24, 280, 28, 1, 5, 9]
            raw_list[0:4] = [idx_c % 3, bidxs[idx_c % len(bidxs)], 7 - (idx_c & 3), idx_c & 3]
            nargs = 4
        elif name == "get_length_delay":
            raw_list[0:2] = [bufs[0], idx_c & 7]
        elif name == "dc_iq_est_test":
            raw_list[0:4] = [idx_c & 3, idx_c & 3, bufs[0], bufs[1]]
        elif name == "rx_data_check":
            raw_list[0:2] = [0x2000 + (idx_c & 3) * 0x100, idx_c * 3]
        elif name in ("auto_ack_test", "get_rxctrl_addr"):
            raw_list[0:4] = [bufs[0], idx_c & 3, idx_c & 3, idx_c & 3]
        elif name == "fill_txdataframe":
            raw_list[0:7] = [idx_c & 3, idx_c & 3, bufs[2], bufs[3], idx_c & 3, bufs[4], bufs[5]]
        elif name == "fill_txbeacon":
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name == "ate_txframe_dut":
            raw_list[0:6] = [idx_c & 3, idx_c & 3, bufs[2], bufs[3], bufs[4], bufs[5]]
        elif name == "test_delay_us":
            # arity-crossarchive-01 (bttyped): a0 is the delay in microseconds; retail waits in
            # 60000 us steps while a0 - 60000 > 0 (blez at 0x1a), then a0 & 0xffff.
            raw_list[0] = (0, 1, 59999, 60000, 60001, 120000, 0x1234, 180005, 65535, 65536, 119999, 3)[idx_c]
        elif name == "adctrig":
            # arity-crossarchive-01 (bttyped): the ninth argument (dwell) is the stack word at
            # 0(sp); run_rftest_case passes the command's ninth integer, get_rx_buffer1 zero.
            raw_list.append((0, 1, 0x0102_0011, 0x10, 0xffff_0007, 2)[idx_c % 6])
        elif name == "FillTxPacket":
            # arity-crossarchive-01 (bttyped): four stack words (p8..p11) after a0..a7, forwarded
            # to fill_tx_frame (phy_hook_cases/FillTxPacket.py passes the same shape).
            raw_list[7] = 0x40 + idx_c
            raw_list += [0x100 + idx_c, 0x200 + 3 * idx_c, 0x300 + 5 * idx_c, idx_c & 1]
        arity_null_args.apply(name, idx_c, raw_list)  # arity-crossarchive-01: retail's NULL checks
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (_, off, sz) in w52.LAYOUT.items():
            if off >= 0x4000:
                continue
            if sym_n == "g_phyFuns":
                lay_writes.append((arena + off, pack("<I", phyfuns_tbl)))
            elif sym_n == "RX_ampdu_buff0_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_ampdu_buff0_buf"][1])))
            elif sym_n == "RX_ampdu_entry0_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_ampdu_entry0_buf"][1])))
            elif sym_n == "RX_ampdu_entrysd0_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_ampdu_entrysd0_buf"][1])))
            elif sym_n == "RX_aplenbk_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_aplenbk"][1])))
            elif sym_n == "RX_aplkbk_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_aplkbk"][1])))
            elif sym_n == "RX_bufflk_start":
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["RX_bufflk"][1])))
            elif sym_n in ("TXBUF_START", "PSDU0_OFFSET", "PSDU1_OFFSET", "PSDU2_OFFSET", "PSDU3_OFFSET"):
                lay_writes.append((arena + off, pack("<I", arena + w52.LAYOUT["txbuffer"][1])))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(sz)))
            else:
                lay_writes.append((arena + off, bytes([idx_c & 3] + [0] * (sz - 1))))
        ret_writes = [(w52.RET_MAP[cb], pack("<I", ret_v)) for cb in w52.CALLBACKS if cb not in ("phy_printf", "ets_printf", "printf", "puts", "putchar", "wifi_log")]
        if name == "r_bigHexInversion256":
            raw_args = (bufs[0], bufs[1])
            bh = pack("<8III", 3 + 2 * (idx_c & 3), 0, 0, 0, 0, 0, 0, 0, 1, 0) + bytes(0x160 - 40)
            buf_writes = [(bufs[0], bh), *[(b, bytes(0x160)) for b in bufs[1:]]]
            yield case(raw_args, [(arena + 0x890, pack("<I", mmio_seed)), (w54.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes])
            continue
        buf_writes = [(b, pack("<I", bufs[5]) * (0x160 // 4) if (bi in (0, 5) and name in ("auto_ack_test", "rx_data_check", "get_rxctrl_addr", "dc_iq_est_test")) else bytes(0x160)) for bi, b in enumerate(bufs)]
        writes = [(arena + 0x890, pack("<I", bufs[5] if name in ("ate_txframe_dut", "auto_ack_test", "dc_iq_est_test", "fill_txbeacon", "fill_txdataframe", "get_rxctrl_addr", "rx_data_check", "tx_ack_start") else mmio_seed)), *tbl_writes, *lay_writes, *buf_writes, *ret_writes]
        if idx_c == 0:
            first = writes
        yield case(raw_args, writes)
    # Hand-written cases (phy_hook_cases/<name>.py, opt-in phy_hooks), after the generic
    # ones so searched-case base indices are unchanged.  phy_base is the first generic
    # case's memory (MMIO seed 0, every stub returning 0); w43 is this family's module.
    import phy_hook_cases
    yield from phy_hook_cases.cases(name, dict(
        w43=w52, case=case, arena=arena, bufs=bufs, phy_base=first, params=params,
        phy_param=arena + w52.LAYOUT["phy_param"][1]))
    return
    return FALLTHROUGH
