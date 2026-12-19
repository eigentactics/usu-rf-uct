# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave41', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave41_callbacks as w41
    osi_tbl = arena + 0x2a00
    eb = arena + 0x1000
    eb2 = arena + 0x1080
    pb = arena + 0x1100
    tx_ctrl = arena + 0x1180
    hdr = arena + 0x1200
    pkt_buf = arena + 0x1300
    out_buf = arena + 0x1500
    rx_dscr = arena + 0x1700
    trc_p = arena + 0x1800
    txrx = arena + 0x2000  # TxRxCxt (960B)
    osi_writes = [(arena + 0x840, pack("<I", osi_tbl))]
    for slot in (0, 4, 8, 12, 40, 44, 48, 52, 56, 60, 64, 84, 88, 100, 104, 116, 120, 144, 152, 156, 160, 168, 176, 376, 380, 408, 412, 420, 424):
        osi_writes.append((osi_tbl + slot, pack("<I", w41.ADDR_MAP[f"osi_slot_{slot}"])))
    pp_base = [
        *osi_writes,
        (arena + 0x890, pack("<I", 0x00010000)),
        (txrx, b"\x00" * 960),
        *[(txrx + q * 48 + 36, pack("<I", txrx + q * 48 + 32)) for q in range(16)],
        (txrx + 820, pack("<IIII", 0, txrx + 820, 0, txrx + 828)),
        (txrx + 836, pack("<II", 0, txrx + 836)),
        (txrx + 844, pack("<II", 0, txrx + 844)),
        (txrx + 952, pack("<I", 128)),
        (arena + 0x23c0, b"\x00" * 400),  # SigInMacISR
        (arena + 0x2550, b"\x00" * 160),  # bars
        (arena + 0x25f0, b"\x00" * 40),   # pp_sig_cnt
        (arena + 0x2618, b"\x00" * 20),   # DefFreqCalTimer
        (arena + 0x2630, b"\x00" * 16),   # s_fragment
        (arena + 0x263c, b"\x00" * 36),   # scalars
        (arena + 0x2644, pack("<H", 100)),  # NoiseTimerInterval
        (arena + 0x264a, b"\x01"),          # CanDoFreqCal
        (arena + 0x2660, pack("<IIIIIIIIIIIII",
            txrx, arena + 0x1900, arena + 0x1904, arena + 0x1908, arena + 0x190c,
            arena + 0x1910, arena + 0x1914, arena + 0x1918,
            w41.ADDR_MAP["cb_net80211_tx"], w41.ADDR_MAP["cb_config"],
            w41.ADDR_MAP["cb_timer"], w41.ADDR_MAP["cb_tx_done"],
            w41.ADDR_MAP["cb_mic_fail"])),
        (arena + 0x2694, pack("<BBI", 0, 0, 1000)),
        (arena + 0x2700, b"\x00" * 56),   # wDevCtrl
        (arena + 0x2740, b"\x00" * 64),   # lmacConfMib
        (arena + 0x2800, b"\x00" * 256),  # g_lmac_cnt
        (arena + 0x3740, b"\x00" * 128),  # g_wifi_menuconfig
        (eb, b"\x00" * 128),
        (eb + 4, pack("<II", pb, hdr)),
        (eb + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)),
        (eb + 36, pack("<III", trc_p, 0, tx_ctrl)),
        (eb2, b"\x00" * 128),
        (eb2 + 4, pack("<II", pb, hdr)),
        (eb2 + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)),
        (eb2 + 36, pack("<III", trc_p, 0, tx_ctrl)),
        (pb, pack("<IIII", 0x00080040, pkt_buf, 0, 0)),
        (tx_ctrl, b"\x00" * 128),
        (hdr, b"\x00" * 128),
        (pkt_buf, b"\x00" * 512),
        (out_buf, b"\x00" * 512),
        (rx_dscr, pack("<IIII", 0x80080040, pkt_buf, 0, 0)),
        (trc_p, b"\x00" * 256),
        (w41.RET_MAP["esf_buf_alloc"], pack("<I", eb)),
        (w41.RET_MAP["osi_slot_376"], pack("<I", out_buf)),
        (w41.RET_MAP["osi_slot_380"], pack("<I", out_buf)),
        (w41.RET_MAP["ppRegisterTxCallback"], pack("<I", 0x1234)),
        (w41.RET_MAP["ppUnregisterTxCallback"], pack("<I", 0x1234)),
    ]
    if name == "pp_deattach":
        for has_eb in (0, 1):
            yield case((), [*pp_base, (txrx, pack("<I", eb if has_eb else 0) * 240)])
        return
    if name in ("ppSetBarRate", "ppReSendBar", "ppFillAMPDUBar"):
        for a0, a1, a2, frame_len, b16 in (
            (0, 0, out_buf + 16, 0x10, 0),
            (1, 1, out_buf + 16, 0x20, 1),
            (2, 4, out_buf + 16, 0x30, 0),
            (3, 0, out_buf + 16, 0x40, 1),
            # Odd length makes the low bit of the 12-bit length mask
            # observable in the descriptor written by ppReSendBar.
            (5, 1, out_buf + 16, 0x51, 0),
            (7, 1, out_buf + 16, 0x60, 1),
            (8, 0, out_buf + 16, 0x70, 0),
        ):
            nargs = len(params.split(","))
            if name == "ppFillAMPDUBar":
                args = (a0, out_buf, a2, frame_len)
            else:
                args = (a0, a1, a2, frame_len)[:nargs]
            yield case(args, [
                *pp_base,
                (txrx + 800, pack("<IIIII", eb, eb, eb, eb, eb)),
                # Make every ppReSendBar descriptor store observable:
                # word1 has high bytes to truncate and SOSF starts set.
                (tx_ctrl + 4, pack("<I", 0xa5a55a31)),
                # Bit zero must survive the queue-field replacement.
                (tx_ctrl + 16, pack("<I", (b16 << 20) | 1)),
                (pb, pack("<IIII", 0x20080040, pkt_buf, 0, 0)),
                (eb + 22, pack("<H", frame_len)),
                (arena + 0x2550, pack("<I", eb) * 40),
            ])
        return
    if name == "ppAddTimCount":
        buf2 = arena + 0x1600
        for e12, f0, pb0, e22, ie_off, dtim_cnt, dtim_per, eb16_off in (
            (3, 0, 0x040, 64, 36, 1, 3, 0),
            (1, 0, 0x010, 64, 36, 1, 3, 0),
            (0, 0, 0x080, 64, 36, 2, 3, 0),
            (0, 0, 0x080, 64, 36, 1, 3, 0),
            (0, 0, 0x080, 64, 36, 0, 3, 0),
            (0, 0x40000, 0x080, 64, 44, 1, 3, 0),
            (2, 0, 0x028, 64, 36, 1, 3, 0),
            (2, 0, 0x027, 64, 36, 1, 3, 0),
            (2, 0, 0x026, 64, 36, 1, 3, 0),
            (2, 0, 0x025, 64, 36, 1, 3, 0),
            (2, 0, 0x024, 64, 36, 1, 3, 0),
            (2, 0, 0x020, 64, 36, 1, 3, 0),
            (2, 0, 0x02c, 64, 36, 0, 1, 0),
            (2, 0, 0x080, 64, 36, 1, 3, 200),
            (2, 0, 0x02a, 64, 36, 1, 3, 0),
            (2, 0, 0x029, 64, 36, 1, 3, 0),
            (0, 0, 0x080, 64, 36, 1, 3, 200),
            (2, 0, 0x02b, 64, 36, 1, 3, 0),
            (2, 0, 0x02d, 64, 36, 1, 3, 0),
        ):
            ie_bytes = bytes([0, 2, 0, 0, 5, 4, dtim_cnt, dtim_per, 0, 0])
            yield case((eb,), [
                *pp_base,
                (eb + 12, pack("<H", e12)),
                (eb + 16, pack("<I", pkt_buf + eb16_off)),
                (eb + 22, pack("<H", e22)),
                (pb, pack("<II", pb0, pkt_buf)),
                (hdr + 4, pack("<I", buf2)),
                (tx_ctrl, pack("<I", f0)),
                (pkt_buf + ie_off, ie_bytes),
                (buf2, bytes([5, 4, dtim_cnt, dtim_per, 0, 0, 5, 4, dtim_cnt, dtim_per, 0, 0]) + b"\x00" * 40),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", 24)),
            ])
        # The element walk's end, end = frame + 24 + (len - 4 - 24): the TIM at
        # frame + 40 with len 43..47 leaves end - cursor at 0..4 (the
        # `remaining <= 1` test and the `- 4u - header_size` terms one either
        # side), a header size of 26 with len 48/47, and an element whose length
        # overshoots the end (remaining wraps negative).
        for count, frame_len, hs, first_len in (
            (0, 43, 24, 2), (0, 44, 24, 2), (0, 45, 24, 2), (0, 46, 24, 2), (0, 47, 24, 2),
            (1, 45, 24, 2), (1, 46, 24, 2), (0, 47, 26, 2), (0, 48, 26, 2), (0, 64, 24, 40),
        ):
            cur = 36 + (hs - 24)
            ie_bytes = bytes([0, first_len, 0x11, 0x22, 5, 4, 1, 3, 0x40, 0])
            yield case((eb,), [
                *pp_base,
                (eb + 12, pack("<H", count)),
                (eb + 16, pack("<I", pkt_buf)),
                (eb + 22, pack("<H", frame_len)),
                (pb, pack("<II", 0x080, pkt_buf)),
                (hdr + 4, pack("<I", buf2)),
                (tx_ctrl, pack("<I", 0)),
                (pkt_buf + cur, ie_bytes),
                (buf2, bytes([5, 4, 2, 3, 0, 0]) + b"\x00" * 40),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", hs)),
            ])
        return
    if name == "ppProcTxDone":
        for deq_r, f0, f16, c19, e26, has_trc, t11, has_cb, mesh in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (eb, 0x00002000, 0, 0, 1, 0, 0, 0, 0),
            (eb, 0x00002008, 0x00080000, 0, 0, 1, 0, 1, 0),
            (eb, 0x00002000, 0x00080000, 1, 0, 1, 0xff, 1, 0),
            (eb, 0x00042008, 0x00000000, 1, 0, 1, 0, 1, 0),
            (eb, 0x00042008, 0x00000000, 1, 0, 1, 0, 1, 1),
            (eb, 0x00042000, 0x00000000, 0, 0, 1, 0, 0, 1),
            (eb, 0x00800000, 0x00000000, 0, 0, 0, 0, 0, 0),
            (eb, 0x00000000, 0x00000000, 0, 5, 0, 0, 0, 0),
            (eb, 0x00000000, 0x00000000, 0, 1, 0, 0, 0, 0),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x268c, pack("<I", w41.ADDR_MAP["cb_tx_done"] if has_cb else 0)),
                (arena + 0x3be4, bytes([mesh])),
                (eb + 26, bytes([e26])),
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (trc_p + 11, bytes([t11])),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                (tx_ctrl + 19, bytes([c19])),
                (w41.RET_MAP["ppDequeueTxDone_Locked"], pack("<I", deq_r)),
            ])
        # A dirty last-descriptor word for the tail trim (bits 0, 12 and 24 set),
        # cipher fields one bit outside 0xf00, flag words with bit 0 beside the
        # 0x80008 test, and the three pm_on_data_tx_done arguments in each state.
        for f0, f16, c19, mesh, ctrl in (
            (0x00800000, 0, 0, 0, 0x81fff001), (0x00800001, 0, 0, 0, 0x01003fff),
            (0x00002009, 0x00000001, 1, 1, 0), (0x00002008, 0x00000100, 1, 1, 0),
            (0x00002008, 0x00001000, 1, 1, 0), (0x00002001, 0x00000000, 1, 0, 0),
            (0x00002000, 0x00000000, 2, 0, 0),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x268c, pack("<I", w41.ADDR_MAP["cb_tx_done"])),
                (arena + 0x3be4, bytes([mesh])),
                (eb + 26, bytes([1])),
                (eb + 36, pack("<I", trc_p)),
                (trc_p + 11, bytes([0])),
                (hdr, pack("<I", ctrl)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                (tx_ctrl + 19, bytes([c19])),
                (w41.RET_MAP["ppDequeueTxDone_Locked"], pack("<I", eb)),
            ])
        return
    if name == "ppRxPkt":
        for deq_r, f0, proto_r, frag_r, is_frag, r0, st47, has_mic, has_rx0, has_rx1 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (eb, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (eb, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 0, 0, 1, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 0, 0, 0, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 198, 0, 1, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 245, 1, 1, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 245, 0, 1, 0),
            (eb, 0, 0, eb, 0, 0x10000000, 1, 0, 1, 0),
            (eb, 0, 0, eb, 0, 0x20000000, 0, 0, 0, 1),
            (eb, 0, 0, eb, 0, 0x20000000, 0, 0, 0, 0),
            (eb, 0, 0, eb, 0, 0x00000000, 0, 0, 0, 0),
            (eb, 16, 1, 0, 0, 0, 0, 0, 0, 0),
            (eb, 16, 0, 0, 1, 0, 0, 0, 0, 0),
            (eb, 16, 0, 0, 0, 0x10000000, 0, 0, 1, 0),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x2690, pack("<I", w41.ADDR_MAP["cb_mic_fail"] if has_mic else 0)),
                (txrx + 936, pack("<II", w41.ADDR_MAP["cb_rx"] if has_rx0 else 0, w41.ADDR_MAP["cb_rx"] if has_rx1 else 0)),
                (tx_ctrl, pack("<I", f0)),
                (pkt_buf, pack("<I", r0)),
                (pkt_buf + 47, bytes([st47])),
                (w41.RET_MAP["ppDequeueRxq_Locked"], pack("<I", deq_r)),
                (w41.RET_MAP["ppRxProtoProc"], pack("<I", proto_r)),
                (w41.RET_MAP["ppRxFragmentProc"], pack("<I", frag_r)),
                (w41.RET_MAP["is_fragmented_pkt"], pack("<I", is_frag)),
            ])
        return
    if name == "ppProcessTxQ":
        for a0, idle, mesh, root, waked, stf_r, f0, has_trc, op1, op2, amp_r, nxt, q32, t131, easy, mib24, req_r, frag_r, word1, frame_len in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0x40000, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0x40000, 1, 0, 0, 0, eb2, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0x40000, 1, 1, 0, 0, eb2, eb2, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0x40000, 1, 1, 1, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0x40000, 1, 1, 1, 1, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 1, 0, 200, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 2, 1, 0, 0, 0, 0, 0, 0, 1, 50, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 0, 1, 50, 0, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 1, 0, 50, 1, 0, 0, 64),
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 1, 0, 50, 1, 1, 0, 64),
            # Distinguish the TID mask 15 from both 14 and 16.
            (0, 1, 0, 0, 0, eb, 0x40000, 1, 1, 0, 0, 0, 0, 0, 0, 200, 0, 0, 0x1f, 64),
            # Exact fragmentation threshold: retail uses strictly greater-than.
            (0, 1, 0, 0, 0, eb, 0, 1, 0, 0, 0, 0, 0, 1, 0, 50, 1, 0, 0, 50),
            # Bit zero must not stand in for the descriptor's no-fragment bit.
            (0, 1, 0, 0, 0, eb, 1, 1, 0, 0, 0, 0, 0, 1, 0, 50, 1, 0, 0, 64),
        ):
            eb3 = arena + 0x1600
            yield case((a0,), [
                *pp_base,
                (arena + 0x264e, bytes([easy])),
                (arena + 0x367c, bytes([root])),
                (arena + 0x3be4, bytes([mesh])),
                (arena + 0x2740 + 24, pack("<H", mib24)),
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (eb + 40, pack("<I", nxt)),
                (eb2 + 40, pack("<I", eb3 if (nxt and q32) else 0)),
                (eb3, b"\x00" * 128),
                (eb3 + 4, pack("<II", pb, hdr)),
                (eb3 + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)),
                (eb3 + 36, pack("<III", trc_p, 0, tx_ctrl)),
                (txrx + 32, pack("<II", q32, q32 or txrx + 32)),
                (trc_p + 131, bytes([t131])),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 4, pack("<I", word1)),
                # The word1=0x1f case also falls back from AMPDU and
                # distinguishes queue-index masks 15, 14, and 16.
                (tx_ctrl + 16, pack("<I", (word1 & 0x1f) << 20)),
                (txrx + 48 * 14 + 52, pack("<I", 0xdeadbeef)),
                (txrx + 48 * 15 + 52, pack("<I", 0xdeadbeef)),
                (txrx + 48 * 16 + 52, pack("<I", 0xdeadbeef)),
                (eb + 22, pack("<H", frame_len)),
                (w41.RET_MAP["lmacIsIdle"], pack("<I", idle)),
                (w41.RET_MAP["pm_is_waked"], pack("<I", waked)),
                (w41.RET_MAP["ppSearchTxframe"], pack("<I", stf_r)),
                (w41.RET_MAP["trc_isTxAmpduOperational"], pack("<I", op1)),
                (w41.RET_MAP["trc_tid_isTxAmpduOperational"], pack("<I", op2)),
                (w41.RET_MAP["ppCalTxAMPDULength"], pack("<I", amp_r)),
                (w41.RET_MAP["lmacRequestTxopQueue"], pack("<I", req_r)),
                (w41.RET_MAP["ppTxFragmentProc"], pack("<I", frag_r)),
            ])
        return
    if name == "ppAssembleAMPDU":
        for a2 in (200, 300):
            yield case((eb, eb2, a2), [
                *pp_base,
                (tx_ctrl + 12, bytes([16])),
            ])
        # Distinct descriptor bytes around +4 and the word at +24 of the second
        # buffer's descriptor, a dirty destination word at +23..+28, and both ends
        # of the HT rate range (16 and 31; retail hangs on any other rate).
        for a2, rate, sec_desc in ((200, 31, arena + 0x1a00), (300, 16, arena + 0x1a00), (77, 23, arena + 0x1a00)):
            yield case((eb, eb2, a2), [
                *pp_base,
                (tx_ctrl, pack("<I", 0x01020304) + bytes([0x9a, 0x9b, 0x9c, 0x9d]) + bytes([0xa1, 0xa2, 0xa3, 0xa4, rate, 0xa6])
                 + bytes(range(0xb0, 0xb0 + 18))),
                (eb + 20, pack("<HH", 40, 0x5555)),
                (eb2 + 8, pack("<I", arena + 0x1a80)),
                (eb2 + 44, pack("<I", sec_desc)),
                (sec_desc, bytes(range(0x40, 0x40 + 32))),
                (arena + 0x1a80, pack("<I", 0x00000123)),
            ])
        return
    if name == "ppAMPDU2Normal":
        for a1, a2, f0, b0 in (
            (0, 200, 0, 0x08),
            (1, 200, 0x00400000, 0x88),
            (2, 200, 0x00080000, 0x40),
            (0, 200, 0xffffffff, 0x80),
        ):
            yield case((eb,), [
                *pp_base,
                (tx_ctrl, pack("<I", f0)),
                (pkt_buf, bytes([b0, 0]) + b"\x00" * 6 + bytes([b0, 0]) + b"\x00" * 22),
            ])
        return
    if name == "ppMapTxQueue":
        for f0, f4, has_trc, t11, b0, pm_r, mesh, sq_r in (
            (0, 0x40, 1, 0, 0x08, 0, 0, 0),
            (0x40000, 0, 0, 0, 0x08, 0, 0, 0),
            (0, 0, 1, 0xff, 0x08, 0, 0, 0),
            (0, 0, 1, 0, 0x40, 0, 0, 0),
            (0, 0, 1, 0, 0x40, 1, 1, 0),
            (0, 0, 1, 0, 0x40, 1, 0, 0),
            (0, 0, 1, 0, 0x80, 1, 0, 0),
            (0x10000, 0, 1, 0, 0x80, 1, 0, 0),
            (0x100000, 0, 1, 0, 0x80, 1, 0, 0),
            (0x2000, 0, 1, 0, 0x08, 0, 0, 0),
            (0x2000, 0, 1, 0, 0x08, 0, 0, 16),
            (0, 0, 1, 0, 0x48, 0, 0, 0),
            (0, 0, 1, 0, 0x08, 0, 0, 0),
            (0, 0, 1, 0, 0x08, 0, 0, 16),
            (0, 0, 1, 0, 0x04, 0, 0, 0),
        ):
            yield case((eb,), [
                *pp_base,
                (arena + 0x3be4, bytes([mesh])),
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (trc_p + 11, bytes([t11])),
                (tx_ctrl, pack("<II", f0, f4)),
                (pkt_buf, bytes([b0, 0]) + b"\x00" * 6 + bytes([b0, 0]) + b"\x00" * 22),
                (w41.RET_MAP["pm_on_data_tx"], pack("<I", pm_r)),
                (w41.RET_MAP["ppSearchTxQueue"], pack("<I", sq_r)),
            ])
        # word4 with bit 19 (ifidx) beside differing bits 18/20, selectors with both
        # nibbles nonzero and one bit off the 0x40 test, the peer's byte 128 and
        # byte 11 bit 7 alone or beside bit 0, a prefixed frame whose bytes at +7/+9
        # differ from the control byte at +8, and word0 bit 0 next to the 0x2000 and
        # 0x10000 tests.
        for f0, f4, w16, t11, fr, pm_r, sq_r in (
            (0x00000000, 0x41, 0x00080000, 0x00, b"\x40\x00", 0, 0),
            (0x00000000, 0x50, 0x00080000, 0x00, b"\x08\x00", 0, 3),
            (0x00000000, 0x00, 0x00080000, 0x80, b"\x08\x00", 0, 0),
            (0x00000000, 0x00, 0x00140000, 0x01, b"\x08\x00", 0, 2),
            (0x00000001, 0x00, 0x00080000, 0x00, b"\x80\x00", 1, 0),
            (0x00000001, 0x00, 0x00080000, 0x00, b"\x48\x00", 0, 0),
            (0x00000000, 0xa5, 0x00080000, 0x00, b"\x08\x00", 0, 5),
            (0x00000000, 0x3c, 0x00000000, 0x00, b"\x88\x00", 0, 9),
            (0x00002001, 0x96, 0x00180000, 0x00, b"\x88\x00", 1, 7),
        ):
            for prefixed in (0, 1):
                frame = (b"\xc4" * 7 + fr + b"\xc4" * 23) if prefixed else (fr + b"\x00" * 30)
                yield case((eb,), [
                    *pp_base,
                    (arena + 0x3be4, b"\x00"),
                    (eb + 36, pack("<I", trc_p)),
                    (trc_p + 11, bytes([t11])),
                    (trc_p + 127, bytes([0x0d, 0x06, 0x0e])),
                    (tx_ctrl, pack("<IIIII", f0 | (0x40000 if prefixed else 0), f4, 0, 0, w16)),
                    (pkt_buf, frame),
                    (w41.RET_MAP["pm_on_data_tx"], pack("<I", pm_r)),
                    (w41.RET_MAP["ppSearchTxQueue"], pack("<I", sq_r)),
                ])
        return
    if name == "pp_coex_tx_request":
        for b0, f0, recon, band in (
            (0x80, 0, 0, 0),
            (0xa0, 0, 0, 0),
            (0x48, 0, 0, 0),
            (0x40, 0, 1, 0),
            (0x40, 0, 0, 2),
            (0x40, 0, 0, 1),
            (0x08, 4, 1, 0),
            (0x08, 4, 0, 0),
            (0x08, 0, 0, 0),
            (0x00, 0, 1, 0),
            (0xb0, 0, 1, 0),
            (0x30, 0, 0, 0),
            (0x04, 0, 0, 0),
            # pp-round3: word 0 with bit 0 but not bit 2 (the `& 4` test); management frames
            # with the protocol-version bits set and subtype 0 (the 0xd0 mask)
            (0x08, 1, 1, 0),
            (0x88, 0xfffffffb, 1, 0),
            (0x01, 0, 1, 0),
            (0x03, 0, 1, 0),
        ):
            yield case((eb,), [
                *pp_base,
                (tx_ctrl, pack("<I", f0)),
                (pkt_buf, bytes([b0, 0]) + b"\x00" * 30),
                (w41.RET_MAP["pm_coex_reconnect_policy"], pack("<I", recon)),
                (w41.RET_MAP["chm_get_current_band"], pack("<I", band)),
            ])
        return
    if name == "ppTxPkt":
        # Domain (C3 snowball 07; checked in libpp/libnet80211): every caller (ic_tx_pkt and
        # ieee80211_output_process / _raw_process / _pending_eb / pm_tx_null_process) passes a1 = 1;
        # TX buffers carry esf type 1, 3, 4 or 9 (ic_ebuf_alloc's callers), never 0; ppMapTxQueue
        # returns 0 or 1 here, also on pm_tx_data_process's mesh branch (esp_mesh_pm_tx_data_process
        # stores only 0/1; snowball 08 PROOF-ppTxPkt M');
        # TID and AC must be one of retail's own pairs (any other reaches the 0x8c hang), and TID >= 8
        # is labelled too. Cases outside that are labelled beyond-domain (labels only under-count).
        import domain_label
        PAIRS = {0: 2, 3: 2, 1: 3, 2: 3, 4: 1, 5: 1, 6: 0, 7: 0}

        def dom(item, f4, map_r, a1, e26):
            tid, ac = f4 & 15, (f4 >> 4) & 15
            why = [w for w, bad in (("a1 != 1: every caller passes 1", a1 != 1),
                                    ("ppMapTxQueue result >= 2: every return is 0/1, mesh callback included", map_r not in (0, 1)),
                                    ("TID/AC not a pair retail accepts below TID 8", PAIRS.get(tid) != ac),
                                    ("esf type not a TX buffer type (1/3/4/9)", e26 not in (1, 3, 4, 9))) if bad]
            return (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        for en, f4, sec_r, map_r, a1, idle, e26 in (
            (0, 0x20, 0, 0, 1, 0, 3),
            (0, 0x20, 0, 0, 1, 0, 1),
            (1, 0x20, 1, 0, 1, 0, 3),
            (1, 0x31, 0, 0, 1, 0, 3),
            (1, 0x14, 0, 0, 1, 0, 3),
            (1, 0x06, 0, 0, 1, 1, 3),
            (1, 0x48, 0, 1, 0, 0, 0),
            (1, 0x23, 0, 2, 0, 0, 0),
            (1, 0x20, 0, 3, 0, 0, 0),
            (1, 0x20, 0, 0, 0, 0, 3),
            # In-domain witnesses: ppMapTxQueue 1 with a real TID/AC; a secured frame of type 1.
            (1, 0x20, 0, 1, 1, 0, 1),
            (1, 0x31, 0, 1, 1, 1, 1),
            (1, 0x20, 1, 0, 1, 0, 1),
        ):
            yield dom(case((eb, a1), [
                *pp_base,
                (eb + 26, bytes([e26])),
                (tx_ctrl + 4, pack("<I", f4)),
                (w41.RET_MAP["ic_interface_enabled"], pack("<I", en)),
                (w41.RET_MAP["ppProcTxSecFrame"], pack("<I", sec_r)),
                (w41.RET_MAP["ppMapTxQueue"], pack("<I", map_r)),
                (w41.RET_MAP["lmacIsIdle"], pack("<I", idle)),
            ]), f4, map_r, a1, e26)
        # Every TID with the access category retail expects for it (TID 8+ maps
        # to 4), so a wrong table entry or TID bound reaches the hang retail
        # reserves for a mismatch.
        for tid, ac in ((0, 2), (1, 3), (2, 3), (3, 2), (4, 1), (5, 1), (6, 0), (7, 0), (8, 4), (15, 4)):
            yield dom(case((eb, 1), [
                *pp_base,
                (eb + 26, bytes([1])),
                (tx_ctrl + 4, pack("<I", (ac << 4) | tid)),
                (w41.RET_MAP["ic_interface_enabled"], pack("<I", 1)),
                (w41.RET_MAP["ppProcTxSecFrame"], pack("<I", 0)),
                (w41.RET_MAP["ppMapTxQueue"], pack("<I", 0)),
            ]), (ac << 4) | tid, 0, 1, 1)
        return
    if name == "ppProcTxSecFrame":
        # Domain (C3 snowball 07 audit, strength/audit-A.md): cipher nibble (word 4 bits 8..11) in
        # {0, 1 WEP, 2 TKIP, 3 CCMP, 4 SMS4, 9 GCMP}; PREFIXED (word 0 bit 18) only on aggregated
        # frames, never with WEP/TKIP; trc+126 (AMPDU spacing) in {0, 20, 40, 76, 148}
        # (rcUpdateAMPDUParam); eb+20 a real header length on the prefixed path. Cases outside that
        # are labelled beyond-domain.
        import domain_label

        def dom(item, f0, f16, t126, real_hdr):
            nib = (f16 >> 8) & 15
            pref = bool(f0 & 0x40000)
            why = [w for w, bad in (
                ("cipher nibble not a real cipher", nib not in (0, 1, 2, 3, 4, 9)),
                ("prefixed (aggregated) frame with WEP/TKIP", pref and nib in (1, 2)),
                ("trc+126 not in {0, 20, 40, 76, 148}", pref and t126 not in (0, 20, 40, 76, 148)),
                ("eb+20 header length not set (fixture pointer halves)", pref and not real_hdr)) if bad]
            return (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        for f0, f16, has_trc, t126 in (
            (0, 0x000, 1, 100),
            (0x40000, 0x100, 0, 100),
            (0x44000, 0x900, 1, 100),
            (0x40000, 0x300, 1, 0),
            (0x40000, 0x300, 1, 5000),
            (0x40000, 0x000, 1, 100),
            (0x40000, 0x900, 1, 5000),
        ):
            yield dom(case((eb,), [
                *pp_base,
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (trc_p + 126, pack("<H", t126)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
            ]), f0, f16, t126, False)
        # Explicit prefix/length, a nonzero descriptor word (field bits,
        # low bits and bit 0 set) and a nonzero segment word, so the length,
        # field and mask arithmetic is observable. Control-fail cases walk
        # every overhead-table nibble (2, 4..8, 0xa past the table, 0xf).
        def sec_case(f0, f16, t126, prefix, length, hdr_w=0x5a5a5a5b,
                     seg_w=0xffffffff, extra=()):
            return dom(case((eb,), [
                *pp_base,
                (eb + 20, pack("<HH", prefix, length)),
                (trc_p + 126, pack("<H", t126)),
                (hdr, pack("<I", hdr_w)),
                (pkt_buf, pack("<I", seg_w)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                *extra,
            ]), f0, f16, t126, True)
        for f16 in (0x200, 0x400, 0x500, 0x600, 0x700, 0x800, 0xa00, 0xf00):
            yield sec_case(0, f16, 100, 24, 101)
        # Control bit 0 beside the 0x40000 test bit.
        yield sec_case(0x40001, 0x300, 100, 24, 101)
        # Control passes with cipher 0x401 (overhead 20): odd segment length
        # 24 + 121 - 8 = 137, padding limit exactly seg+4 (padding 1), seg-2
        # (no padding) and well above; then even segment length 136 under a
        # segment word with bit 0 set.
        for t126 in (141, 135, 200):
            yield sec_case(0x40000, 0x401, t126, 24, 101)
        yield sec_case(0x40000, 0x401, 200, 24, 100)
        # Cipher 0x305 read again at control+16: the words at control+15,
        # control+17 and control-16 hold cipher nibble 5, so a mis-addressed
        # second read reaches the assert.
        yield sec_case(0x40000, 0x305, 200, 24, 101, extra=(
            (tx_ctrl + 15, b"\x05"),
            (tx_ctrl + 18, b"\x05"),
            (tx_ctrl - 16, pack("<I", 0x500)),
        ))
        # In-domain prefixed frames (audit): open, CCMP, SMS4 and GCMP; real spacings; a QoS data
        # header plus the 8-byte prefix (34) and plain (32); a short frame (padding with large
        # spacing) and a long one (no padding); and a prefixed CCMP frame whose trc is gone (NULL).
        for f16 in (0x000, 0x300, 0x400, 0x900):
            for t126 in (20, 40, 76, 148):
                for prefix, length in ((34, 40), (32, 1400)):
                    yield sec_case(0x40000, f16, t126, prefix, length)
        yield sec_case(0x40000, 0x300, 20, 34, 40, extra=((eb + 36, pack("<I", 0)),))
        return
    if name == "ppCalTxopDur":
        for q32, f0, f0_2, q48, cts_r, a1, nchain in (
            (0, 0, 0, 0, 10, 1000, 0),
            (eb2, 0x00008, 0x00402, 0, 10, 1000, 1),
            (eb2, 0x00008, 0x400000, 0, 10, 1000, 1),
            (eb2, 0x00008, 0x00000, 0, 10, 1000, 1),
            (eb2, 0x00008, 0x00008, 1, 10, 1000, 1),
            (eb2, 0x00008, 0x00008, 0, 500, 100, 1),
            (eb2, 0x40008, 0x00008, 0, 10, 1000, 1),
            (eb2, 0x00008, 0x00008, 0, 10, 5000, 16),
        ):
            tx_ctrl2 = arena + 0x1680
            extra = []
            if nchain > 1:
                nodes = [eb2] + [arena + 0x2b00 + i * 64 for i in range(1, nchain)]
                for i, nd in enumerate(nodes):
                    nxt_nd = nodes[i + 1] if i + 1 < len(nodes) else 0
                    extra.append((nd, b"\x00" * 64))
                    extra.append((nd + 4, pack("<II", pb, hdr)))
                    extra.append((nd + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)))
                    extra.append((nd + 36, pack("<III", trc_p, nxt_nd, tx_ctrl2)))
                tail = nodes[-1]
            else:
                extra.append((eb2 + 44, pack("<I", tx_ctrl2)))
                extra.append((eb2 + 40, pack("<I", 0)))
                tail = q32 or (txrx + 32)
            yield case((eb, a1), [
                *pp_base,
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl2, pack("<I", f0_2)),
                *extra,
                (txrx + 32, pack("<II", q32, tail)),
                (txrx + 48, bytes([q48])),
                (w41.RET_MAP["RC_GetCtsTime"], pack("<I", cts_r)),
            ])
        # A nonzero queue index (descriptor+16 bits 20..23, with neighbour bits set),
        # timing and rate bytes beside distinct neighbours, the mirrored queue slot
        # (txrx - 48q) made nonzero, candidate flag words that satisfy exactly one
        # reject clause or sit one bit off a mask, a byte before the candidate's next
        # pointer, and limits one either side of an odd total (timing 0x1235 + 2 * 10).
        for q, f0, f2, limit, cts_r in (
            (5, 0x00000001, 0x0000040a, 0x7fffffff, 10),
            (5, 0x00000000, 0x00400008, 0x7fffffff, 10),
            (5, 0x00000000, 0x00400009, 0x7fffffff, 10),
            (5, 0x00000000, 0x00000009, 0x7fffffff, 10),
            (5, 0x00000001, 0x00000008, 4680, 10),
            (5, 0x00000001, 0x00000008, 4681, 10),
            (1, 0x00040000, 0x00000008, 4681, 10),
            (15, 0x00000001, 0x00000008, 0x7fffffff, 10),
            (3, 0x00000000, 0x00000008, -1 & 0xffffffff, 10),
        ):
            tx_ctrl2 = arena + 0x1680
            qoff = 48 * q
            w16 = 0x5a0f0000 | (q << 20)
            yield case((eb, limit), [
                *pp_base,
                (tx_ctrl, pack("<I", f0) + bytes([0x81, 0x82, 0x83, 0x84, 0x85, 0x86, 0x35, 0x12,
                                                  0x2b, 0x93, 0x94, 0x95]) + pack("<I", w16)),
                (tx_ctrl2, pack("<I", f2)),
                (eb2 + 36, pack("<BBBBII", 0, 0, 0, 0x6c, 0, tx_ctrl2)),
                (txrx + qoff + 32, pack("<II", eb2, eb2)),
                (txrx + qoff + 48, b"\x00"),
                (txrx - qoff + 32, pack("<II", eb, eb)),
                (txrx - qoff + 48, b"\x01"),
                (w41.RET_MAP["RC_GetCtsTime"], pack("<I", cts_r)),
            ])
        return
    if name == "ppCheckTxConnTrafficIdle":
        for gtf, conn, m0, w820, w828, q32, q52 in (
            (0, 0, 0, 0, 0, 0, 0),
            (eb, 1, 0, 0, 0, 0, 0),
            (eb, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 0, 0, eb, 0),
            (0, 0, 1, 0, 0, eb, 0),
            (0, 1, 1, 0, 0, 0, eb),
            (0, 0, 1, 0, 0, 0, eb),
            (0, 1, 0, eb, 0, 0, 0),
            (0, 0, 0, eb, 0, 0, 0),
            (0, 1, 0, 0, eb, 0, 0),
            (0, 0, 0, 0, eb, 0, 0),
            (0, 1, 0, 0, 0, eb, 0),
            (0, 0, 0, 0, 0, eb, 0),
        ):
            yield case((), [
                *pp_base,
                (txrx, pack("<I", m0)),
                (txrx + 32, pack("<I", q32)),
                (txrx + 52, pack("<I", q52)),
                (txrx + 820, pack("<IIII", w820, txrx + 820, w828, txrx + 828)),
                (w41.RET_MAP["lmacGetTxFrame"], pack("<I", gtf)),
                (w41.RET_MAP["ppCheckIsConnTraffic"], pack("<I", conn)),
            ])
        return
    if name == "ppRecycleRxPkt":
        for b26 in (0, 6):
            yield case((eb,), [
                *pp_base,
                (eb + 26, bytes([b26])),
                (pb, pack("<I", 128)),
            ])
        return
    if name == "is_fragmented_pkt":
        for b0, b1, seq in ((0x04, 0, 0), (0x08, 0x04, 0), (0x08, 0, 1), (0x08, 0, 0)):
            yield case((eb,), [*pp_base, (pkt_buf, bytes([b0, b1]) + b"\x00" * 20 + pack("<H", seq))])
        return
    if name == "ppEmptyDelimiterLength":
        for w0 in (0, 1, 2, 3):
            yield case((eb,), [*pp_base, (pkt_buf, pack("<IB", w0, 5))])
        return
    if name in ("ppAdd2AMPDUTail", "ppSubFromAMPDU"):
        yield case((eb, eb2), [*pp_base])
        return
    if name == "ppDisableQueue":
        for a0, a1 in ((0, 0), (1, 1), (2, 0)):
            yield case((a0, a1), [*pp_base])
        # All-ones (and patterned) queue masks, so the cleared bit, the shift
        # and the 5-bit count show; queues on both sides of bit 31.
        for a0, a1, fill in ((0, 0, 0xffffffff), (5, 2, 0xffffffff), (17, 4, 0x5a5aa5a5), (31, 1, 0xffffffff),
                             (33, 3, 0xffffffff), (12, 0, 0x0000f000)):
            yield case((a0, a1), [*pp_base, (txrx, pack("<6I", fill, fill ^ 1, fill, fill ^ 2, fill, fill ^ 4))])
        return
    if name == "ppRollBackTxQ":
        for q_idx, h in ((0, 0), (0, eb2), (1, eb2)):
            yield case((eb,), [
                *pp_base,
                (tx_ctrl + 16, pack("<I", q_idx << 20)),
                (txrx + q_idx * 48 + 32, pack("<II", h, h)),
            ])
        return
    if name in ("ppGetTxQFirstAvail_Locked", "ppFetchTxQFirstAvail"):
        for idx, paused, h, nxt, f0 in (
            (20, 0, 0, 0, 0),
            (0, 1, 0, 0, 0),
            (0, 0, 0, 0, 0),
            (0, 0, eb, 0, 0),
            (0, 0, eb, eb2, 0),
            (0, 0, eb, eb2, 0xffffffff),
            (0, 0, eb, 0, 0xffffffff),
        ):
            yield case((idx,), [
                *pp_base,
                (txrx + 48, bytes([paused])),
                (txrx + 32, pack("<II", h, eb2 if nxt else (eb if h else txrx + 32))),
                (eb + 40, pack("<I", nxt)),
                (tx_ctrl, pack("<I", f0)),
            ])
        return
    if name == "ppCheckIsConnTraffic":
        for f16, f0, has_trc, t11, b0 in (
            (0x80000, 0, 1, 1, 0x08),
            (0, 0x00200000, 1, 1, 0x08),
            (0, 0, 0, 1, 0x08),
            (0, 0, 1, 0xff, 0x08),
            (0, 0x00002000, 1, 1, 0x08),
            (0, 0x00040000, 1, 1, 0x08),
            (0, 0, 1, 1, 0x08),
            (0, 0, 1, 1, 0x00),
        ):
            yield case((eb,), [
                *pp_base,
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (trc_p + 11, bytes([t11])),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                (pkt_buf, bytes([b0])),
            ])
        # Neighbouring words and bytes that would satisfy a test read one byte
        # off (descriptor+15/+17, peer+10/+12, trc_p-11, frame+7/+9), flag words
        # with bit 0 beside each tested mask, and frame-control bytes with bit 0
        # or bit 2 alone.
        for f16b, f0, t10, t11, t12, frame in (
            (bytes([0x08, 0x00, 0x00, 0x00, 0x08, 0x08]), 0x00000000, 0x00, 0x00, 0x00, b"\x00"),
            (bytes([0x00, 0x01, 0x00, 0x00, 0x00, 0x00]), 0x00000000, 0x00, 0x00, 0x00, b"\x00"),
            (bytes([0x00, 0x00, 0x01, 0x00, 0x00, 0x00]), 0x00000000, 0x00, 0x00, 0x00, b"\x00"),
            (bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x08]), 0x00000000, 0x00, 0x00, 0x00, b"\x00"),
            (bytes([0x00, 0x00, 0x00, 0x08, 0x00, 0x00]), 0x00000000, 0x00, 0x00, 0x00, b"\x00"),
            (bytes(6), 0x00000001, 0x00, 0x00, 0x00, b"\x08"),
            (bytes(6), 0x00000000, 0x80, 0x00, 0x80, b"\x00"),
            (bytes(6), 0x00000000, 0x00, 0x80, 0x00, b"\x00"),
            (bytes(6), 0x00000000, 0x00, 0x7f, 0x00, b"\x01"),
            (bytes(6), 0x00000000, 0x00, 0x00, 0x00, b"\x04"),
            (bytes(6), 0x00040000, 0x00, 0x00, 0x00, b"\x08" * 7 + b"\x00" + b"\x08"),
            (bytes(6), 0x00040001, 0x00, 0x00, 0x00, b"\x00" * 7 + b"\x08" + b"\x00"),
        ):
            yield case((eb,), [
                *pp_base,
                (eb + 36, pack("<I", trc_p + 16)),
                (trc_p, b"\x80" * 16),
                (trc_p + 16 + 10, bytes([t10, t11, t12])),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 14, f16b),
                (pkt_buf, frame),
            ])
        return
    if name == "ppDirectRecycleAmpdu":
        for nxt in (0, eb2):
            yield case((eb,), [*pp_base, (eb + 40, pack("<I", nxt))])
        return
    if name == "ppCalFrameTimes":
        for f0 in (0, 0x00000402, 0x00400000, 0xffffffff):
            yield case((eb,), [*pp_base, (tx_ctrl, pack("<I", f0))])
        return
    if name == "pp_coex_tx_release":
        for b0 in (0x80, 0x00, 0x10, 0x20, 0x30, 0x40, 0x50, 0xb0, 0xc0, 0x04, 0x08, 0x48):
            yield case((eb,), [*pp_base, (pkt_buf, bytes([b0]))])
        return
    if name == "ppProcTxCallback":
        for c20, st, m852, m956, has_cb in (
            (0, 0, 0, 0, 0),
            (1, 0, 1, 0, 1),
            (1, 0, 1, 1, 0),
            (1, 1, 0, 1, 1),
            (1, 1, 0, 0, 0),
            (1, 0, 0, 1, 0),
            (1, 1, 0, 1, 0),
            (3, 0, 3, 3, 1),
        ):
            yield case((eb, st), [
                *pp_base,
                (tx_ctrl + 20, pack("<I", c20)),
                (txrx + 860, pack("<II", w41.ADDR_MAP["cb_tx_cb"] if has_cb else 0, w41.ADDR_MAP["cb_tx_cb"] if has_cb else 0)),
                (txrx + 852, pack("<I", m852)),
                (txrx + 956, pack("<I", m956)),
            ])
        return
    if name == "ppProcessWaitingQueue":
        for cur_if, allow, map_r in ((0, 0, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 0, 0)):
            yield case((), [
                *pp_base,
                (arena + 0x264f, bytes([cur_if])),
                (w41.RET_MAP["pm_allow_tx"], pack("<I", allow)),
                (w41.RET_MAP["ppMapWaitTxq"], pack("<I", map_r)),
            ])
        return
    if name == "ppTxqEmpty":
        for idle, w820, w828, w836, q9, q20, q0 in (
            (0, 0, 0, 0, 0, 0, 0),
            (1, eb, 0, 0, 0, 0, 0),
            (1, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, eb, 0, 0, 0),
            (1, 0, 0, 0, 1, 0, 0),
            (1, 0, 0, 0, 0, 1, 0),
            (1, 0, 0, 0, 0, 0, eb),
            (1, 0, 0, 0, 0, 0, 0),
        ):
            yield case((), [
                *pp_base,
                (txrx + 32, pack("<I", q0)),
                (txrx + 41, bytes([q9])),
                (txrx + 52, pack("<I", q20)),
                (txrx + 820, pack("<I", w820)),
                (txrx + 828, pack("<I", w828)),
                (txrx + 836, pack("<I", w836)),
                (w41.RET_MAP["is_lmac_idle"], pack("<I", idle)),
            ])
        return
    if name == "ppCheckTxAMPDUlength":
        for cur_len, a2, a4, t122, t124, q47, w0 in (
            (0, 0, 0, 2000, 2000, 5, 100),
            (100, 1, 0, 2000, 50, 5, 100),
            (1900, 1, 1, 2000, 2000, 5, 200),
            (1900, 1, 0, 2000, 2000, 5, 200),
            (100, 10, 1, 2000, 2000, 2, 100),
            (100, 2, 1, 50, 50, 5, 100),
        ):
            yield case((trc_p, cur_len, a2, eb, a4), [
                *pp_base,
                (trc_p + 122, pack("<HH", t122, t124)),
                (txrx + 47, bytes([q47])),
                (pkt_buf, pack("<I", w0)),
            ])
        # Boundary and field-routing cases.  The descriptor bytes are
        # deliberately independent: byte 2 is the sequence byte, while
        # bytes 3/4/5 distinguish accidental desc[] index changes.
        for cur_len, a2, a4, limits, desc, info_words, q_spans in (
            # First peer limit exceeded, but arg4 permits the second test.
            (100, 0, 1, pack("<HH", 199, 300),
             pack("<HBBBB", 100, 0, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            # Exact first and second peer-limit boundaries.
            (100, 0, 0, pack("<HH", 200, 300),
             pack("<HBBBB", 100, 0, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            (100, 0, 1, pack("<HH", 300, 200),
             pack("<HBBBB", 100, 0, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            # Exact sequence-span boundary.
            (0, 0, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 100, 5, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            # The total is a sum, not a difference.
            (200, 0, 1, pack("<HH", 500, 200),
             pack("<HBBBB", 100, 0, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            # Queue 3 is encoded only in txdesc word 4.  Every wrong word,
            # shift, or mask selects a queue whose span remains zero.
            (0, 0, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 100, 0, 0, 0, 0),
             (0, 3 << 20, 0), ((3, 5),)),
            # Offset 124 is intentionally not interchangeable with 123:
            # source limits are 255 and 300, while +123 reads 0x2c00.
            (300, 0, 1, bytes((0xff, 0x00, 0x2c, 0x01)),
             pack("<HBBBB", 100, 0, 0, 0, 0), (0, 0, 0), ((0, 5),)),
            # Sequence subtraction, mask boundaries, and desc[2] routing.
            (0, 1, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 100, 1, 0, 0, 0), (0, 0, 0), ((0, 1),)),
            (0, 1, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 100, 2, 0, 0, 0), (0, 0, 0), ((0, 1),)),
            (0, 0, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 100, 5, 0, 0, 0), (0, 0, 0), ((0, 3),)),
            # Odd length exercises both the 0x3fff mask and roundup-to-4;
            # distinct bytes 3/4/5 pin the final delimiter lookup.
            (0, 0, 1, pack("<HH", 2000, 2000),
             pack("<HBBBB", 5, 0, 0, 2, 4), (0, 0, 0), ((0, 5),)),
        ):
            yield case((trc_p, cur_len, a2, eb, a4), [
                *pp_base,
                (trc_p + 122, limits),
                (pkt_buf, desc),
                (tx_ctrl + 12, pack("<III", *info_words)),
                *[(txrx + 32 + queue * 48 + 15, bytes([span]))
                  for queue, span in q_spans],
                # In the queue-3 case, a wrong pTxRx-slot_offset points
                # here after adding the shared +47 field offset.
                (txrx - 97, b"\x00"),
            ])
        return
    if name == "ppRxProtoProc":
        for r0, r44, b0, b1, f0, e12, trc_r, slp_r, hsz in (
            (0x00000000, 0x040, 0x08, 0x00, 0, 0, 0, 0, 24),
            (0x10000000, 0x040, 0x08, 0x00, 0, 0, trc_p, 0, 24),
            (0x30000000, 0x040, 0x08, 0x01, 16, 0, trc_p, 1, 24),
            (0x20000000, 0x040, 0x88, 0x02, 0, 1, trc_p, 1, 24),
            (0x10000000, 0x040, 0x00, 0x00, 0, 1, trc_p, 1, 24),
            (0x10000000, 0x040, 0x80, 0x00, 16, 1, trc_p, 1, 24),
            (0x10000000, 0x010, 0x80, 0x00, 0, 1, trc_p, 0, 24),
            (0x10000000, 0x040, 0x80, 0x00, 0, 0, trc_p, 1, 24),
            (0x10000000, 0x040, 0x80, 0x00, 0, 1, trc_p, 1, 24),
            (0x10000b00, 0x040, 0x80, 0x00, 0, 1, trc_p, 1, 24),
            (0x10000000, 0x040, 0x04, 0x00, 0, 0, 0, 0, 24),
        ):
            yield case((eb, out_buf), [
                *pp_base,
                (eb + 12, pack("<H", e12)),
                (tx_ctrl, pack("<I", f0)),
                (out_buf, pack("<I", r0)),
                (out_buf + 44, pack("<I", r44)),
                (pkt_buf, bytes([b0, b1]) + b"\x00" * 30),
                (w41.RET_MAP["rc_get_trc"], pack("<I", trc_r)),
                (w41.RET_MAP["pm_sleep_for"], pack("<I", slp_r)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", hsz)),
            ])
        # Beacon length/duration arithmetic, flag-bit and frame-control mask edges, and the
        # pm_on_data_rx / pm_on_beacon_rx arguments (all four recorded for this target).
        # r44 = duration[23:12] | len[11:0]; bit 24 and bit 12 sit just outside each field.
        bcn = 0x01123051  # duration 0x123, len 81 -> body_len 53 with a 24-byte header
        for r0, r44, b0, b1, f0, e12, trc_r, slp_r, hsz in (
            (0x10000b00, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 24),         # rate 6
            (0x10000b01, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 24),         # rate 6, bit 0 outside the rate mask
            (0x10001b00, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 24),         # rate field 0x1b -> rate 1
            (0x10000a00, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 24),         # rate field 0x0a -> rate 1
            (0x20000000, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 30),         # ifidx 1, 30-byte header
            (0x10000000, bcn, 0x80, 0x5a, 0, 1, trc_p, 1, 0x10018),    # header size above 16 bits
            (0x10000000, 0x0012301b, 0x80, 0x5a, 0, 1, trc_p, 1, 24),  # len 27 == hdr + 3 -> body_len 0
            (0x10000000, 0x0012301c, 0x80, 0x5a, 0, 1, trc_p, 1, 24),  # len 28 -> body_len 0
            (0x10000000, 0x00123016, 0x80, 0x5a, 0, 1, trc_p, 1, 24),  # len 22 < hdr
            (0x10000000, 0x00fff0ff, 0x80, 0x5a, 0, 1, trc_p, 1, 24),  # all-ones duration field
            (0x10000000, bcn, 0x80, 0x5a, 1, 1, trc_p, 1, 24),         # desc bit 0 set, bit 4 clear
            (0x10000000, bcn, 0x80, 0x5a, 0, 1, trc_p, 0, 24),         # beacon, not sleeping
            (0x10000000, bcn, 0x80, 0x5a, 0, 2, trc_p, 1, 24),         # beacon, e12 != 1
            (0x10000000, bcn, 0x81, 0x5a, 0, 1, trc_p, 1, 24),         # fc 0x81: beacon under 0xfc
            (0x10000000, bcn, 0x84, 0x5a, 0, 1, trc_p, 1, 24),         # fc 0x84: neither
            (0x10000000, bcn, 0x0c, 0x5a, 0, 1, trc_p, 1, 24),         # fc 0x0c: neither
            (0x10000000, bcn, 0x09, 0x5a, 0, 1, trc_p, 1, 24),         # fc 0x09: data
            (0x00000001, bcn, 0x08, 0x5a, 0, 1, trc_p, 1, 24),         # flags bit 0 only -> ifidx 2
            (0x10000001, bcn, 0x08, 0x5a, 0, 1, trc_p, 1, 24),         # bit 28 + bit 0 -> ifidx 0
            (0x30000000, bcn, 0x88, 0x5a, 0, 1, trc_p, 1, 24),         # bits 28+29 -> ifidx 2, QoS data
            (0x20000000, bcn, 0x08, 0xa5, 0, 1, 0, 1, 24),             # ifidx 1, rc_get_trc returns 0
        ):
            yield case((eb, out_buf), [
                *pp_base,
                (eb + 12, pack("<H", e12)),
                (tx_ctrl, pack("<II", f0, 0x11223344)),
                (out_buf, pack("<I", r0)),
                (out_buf + 44, pack("<I", r44)),
                (pkt_buf, bytes([b0, b1, 0x33, 0x44]) + bytes(range(0x60, 0x7c))),
                (w41.RET_MAP["rc_get_trc"], pack("<I", trc_r)),
                (w41.RET_MAP["pm_sleep_for"], pack("<I", slp_r)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", hsz)),
            ])
        return
    if name == "ppRecycleAmpdu":
        for nxt, q32, final_arg, word1 in (
            (0, 0, 0, 0),
            (eb2, 0, 0, 0),
            (0, eb2, 0, 0),
            (eb2, eb2, 0, 0),
            # The high and low nibbles make every access extraction
            # mutation distinct; a two-frame chain observes the forced
            # zero flags on the intermediate discard separately from the
            # caller's final flags.
            (eb2, 0, 7, 0xb3),
        ):
            yield case((eb, final_arg), [
                *pp_base,
                (eb + 40, pack("<I", nxt)),
                (txrx + 32, pack("<II", q32, q32)),
                (txrx + 52, pack("<I", eb2)),
                (hdr + 8, pack("<I", 0xdeadbeef)),
                (tx_ctrl + 4, pack("<I", word1)),
            ])
        return
    if name == "ppRegressAmpdu":
        for a1, nxt, q32, word1 in (
            (0, 0, 0, 0),
            (1, eb2, 0, 0),
            (0, 0, eb2, 0),
            (1, eb2, eb2, 0),
            # The posted access category comes from the high nibble.
            (1, eb2, 0, 0xb3),
        ):
            yield case((eb, a1), [
                *pp_base,
                (eb + 40, pack("<I", nxt)),
                (txrx + 32, pack("<II", q32, q32)),
                (txrx + 52, pack("<I", eb2)),
                (hdr + 8, pack("<I", 0xdeadbeef)),
                (tx_ctrl + 4, pack("<I", word1)),
            ])
        return
    if name == "ppCalTkipMic":
        for hdr_len, tot_len in ((24, 48), (26, 60), (30, 50)):
            yield case((out_buf, eb, hdr_len, out_buf + 64), [
                *pp_base,
                (arena + 0x2630 + 4, pack("<HHH", tot_len, tot_len, tot_len)),
                (out_buf, b"\x11\x22\x33\x44\x55\x66\x77\x88"),
            ])
        # Functional helpers (TXFRAG magic): the two MIC words written to the output
        # depend on the 16-byte MIC header, the copied payload, the 0x5a marker and
        # the zero padding. Fragment lengths take the high byte of s_fragment[4..5]
        # (> 255) and every padding remainder; the payload is a non-repeating ramp
        # and the bytes after it are dirty so a wrong copy length or pad shows.
        for hdr_len, tot_len in ((24, 41), (24, 42), (24, 43), (24, 44), (26, 47), (30, 290), (24, 300), (32, 40)):
            frame = bytes((i * 7 + 3) & 0xff for i in range(400))
            yield case((out_buf, eb, hdr_len, out_buf + 64), [
                *pp_base,
                (arena + 0x2630, bytes([0xa1, 0xa2, 0xa3, 0xa4]) + pack("<H", tot_len) + bytes([0xa7, 0xa8])),
                (out_buf, bytes(range(0x30, 0x30 + 24))),
                (eb + 4, pack("<I", pb)),
                (pb + 4, pack("<I", arena + 0x3000)),
                (arena + 0x3000, frame),
                (arena + w41.TXFRAG_FLAG, pack("<I", w41.TXFRAG_MAGIC)),
                (arena + w41.TXFRAG_STALE, pack("<H", 0)),
            ])
        return
    if name == "ppTask":
        for ev, q120, has_del, has_cb in (
            (0, 0, 1, 1), (4, 0, 1, 1), (5, 0, 1, 1), (6, 0, 1, 1), (6, 0, 1, 0),
            (7, 0, 1, 1), (7, 0, 1, 0), (8, 0, 1, 1), (13, 0, 1, 1),
            (15, 0, 0, 1), (15, 1, 1, 1), (0xfffffffd, 1, 1, 1), (16, 0, 1, 1), (17, 0, 1, 1), (18, 0, 1, 1),
            (19, 0, 1, 1), (22, 0, 1, 1), (23, 0, 1, 1), (24, 0, 1, 1), (25, 0, 1, 1),
            (26, 0, 1, 1), (27, 0, 1, 1), (29, 0, 1, 1),
            (0xffffffff, 0, 1, 1),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x25f0, bytes([1] * 33)),
                (arena + 0x267c, pack("<I", arena + 0x1918 if has_del else 0)),
                (arena + 0x2684, pack("<II", w41.ADDR_MAP["cb_config"] if has_cb else 0, w41.ADDR_MAP["cb_timer"] if has_cb else 0)),
                (w41.RET_MAP["osi_slot_116"], pack("<I", ev)),
                (w41.RET_MAP["osi_slot_120"], pack("<I", q120)),
                (w41.RET_MAP["osi_slot_60"], pack("<I", 1)),
            ])
        # Signals that reach pp_default_event_handler (28, 30..33, and two out
        # of range), with distinct pp_sig_cnt bytes and a byte just past the
        # array, so the `signal <= 32` bound on the decrement shows. Retail's
        # handler logs and hangs; the opt-in stub ends the run at the call.
        for ev in (28, 30, 31, 32, 33, 34, 0x100):
            yield case((), [
                *pp_base,
                (arena + 0x25f0, bytes(range(0x41, 0x41 + 34))),
                (arena + 0x267c, pack("<I", arena + 0x1918)),
                (arena + 0x2684, pack("<II", w41.ADDR_MAP["cb_config"], w41.ADDR_MAP["cb_timer"])),
                (w41.RET_MAP["osi_slot_116"], pack("<I", ev)),
                (w41.RET_MAP["osi_slot_120"], pack("<I", 0)),
                (w41.RET_MAP["osi_slot_60"], pack("<I", 1)),
                (w41.RET_MAP["pp_default_event_handler"], pack("<I", w41.PPTASK_DEFAULT_HANGS)),
            ])
        return
    if name == "ppCheckTxIdle":
        for idle, m0, w820, w828, q32, q80, q128, q52, q44 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, eb, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, eb, 0, 0),
            (1, 0, eb, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, eb, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, eb, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0, eb, 0),
            (1, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0, 0, 1),
            (1, 1, 0, 0, 0, 0, 0, 0, 3),
            (1, 1, 0, 0, 0, 0, 0, 0, 5),
            (1, 1, 0, 0, 0, 0, 0, 0, 8),
        ):
            yield case((), [
                *pp_base,
                (txrx, pack("<III", m0, m0, m0)),
                (txrx + 32, pack("<I", q32)),
                (txrx + 44, bytes([q44])),
                (txrx + 52, pack("<I", q52)),
                (txrx + 80, pack("<I", q80)),
                (txrx + 128, pack("<I", q128)),
                (txrx + 820, pack("<IIII", w820, txrx + 820, w828, txrx + 828)),
                (w41.RET_MAP["lmacIsIdle"], pack("<I", idle)),
            ])
        return
    if name == "ppProcessLifeTime":
        # Conservative labels (C3 snowball 07 audit, strength/audit-D.md; they only under-count).
        # Writers of the tested TX word0 bits: bit 5 (0x20) only ieee80211_pm_tx_null_process, on
        # null/keep-alive DATA frames, and ieee80211_set_tx_desc ORs its a3 into word0, where
        # ieee80211_send_probereq passes 0x30 (bit 5 on PROBE REQUESTS, fc 0x40); TX_DISCARD (0x10000) only offchan_txop_start, on the vendor
        # action frame (fc 0xd0, not prefixed); PREFIXED (0x40000) only ieee80211_encap_esfbuf, on
        # data frames; AMPDU (0x400000) only ppRecycleAmpdu/ppResortTxAMPDU (on a bit-5 frame: not
        # established). g_offchan_packet_lifetime is NOT always 0 (libpp gap audit, snowball 08,
        # correcting audit-D): wl_offchan.o offchan_action_tx_req stores the request's wait_time_ms
        # (wifi_action_tx_req_t +24, public esp_wifi_action_tx_req, "must be greater than 0") into it
        # through the .bss section anchor (+0x22e), so any non-zero value is in domain.
        import domain_label

        def lifetime_why(f0, fc, off_life):
            data = (fc & 0x0c) == 0x08
            return [w for w, bad in (
                ("bit 5 is set only on data frames and probe requests",
                 bool(f0 & 0x20) and not data and fc != 0x40),
                ("TX_DISCARD is set only on the unprefixed off-channel action frame (fc 0xd0)",
                 bool(f0 & 0x10000) and (fc != 0xd0 or bool(f0 & 0x40020))),
                ("PREFIXED is set only on data frames", bool(f0 & 0x40000) and not data),
                ("AMPDU on a bit-5 null/keep-alive frame is not established", bool(f0 & 0x400000) and bool(f0 & 0x20)),
            ) if bad]

        def lifetime_case(item, f0, fc, off_life):
            why = lifetime_why(f0, fc, off_life)
            return (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        for f0, mib0, b0, off_life in (
            (0x00000000, 100, 0x08, 1000),
            (0x00400000, 100, 0x08, 1000),
            (0x00410020, 100, 0x08, 1000),
            (0x00450020, 100, 0x08, 1000),
            (0x00010020, 100, 0x40, 0),
            (0x00010020, 0, 0xd0, 0),
            (0x00410020, 100, 0xd0, 500),
        ):
            item = case((eb, 0, out_buf), [
                *pp_base,
                (arena + 0x3d64, pack("<I", off_life)),
                (tx_ctrl, pack("<I", f0)),
                (arena + 0x2740, pack("<III", mib0, mib0, mib0)),
                (pkt_buf, bytes([b0, 0]) + b"\x00" * 6 + bytes([b0, 0]) + b"\x00" * 22),
            ])
            yield lifetime_case(item, f0, b0, off_life)
        # Distinct lmacConfMib words at +0/+4/+8, flag words that set only one bit
        # of each tested mask (or a neighbour bit), a header at +8 that differs from
        # the one at +0, the PM bit (header[1] bit 4, with bits 3 and 5 as decoys),
        # meta+24 next to differing words, and the 0x40/0xd0 subtype tests against
        # neighbouring frame-control values.
        for f0, h0, h1, h8, h9, off_life in (
            (0x00000001, 0x08, 0x10, 0x08, 0x00, 0),
            (0x00000020, 0x08, 0x10, 0x40, 0x00, 0),
            (0x00010000, 0x08, 0x08, 0x40, 0x00, 0),
            (0x00400020, 0x08, 0x20, 0x40, 0x00, 0),
            (0x00440020, 0x40, 0x00, 0x08, 0x10, 0),
            (0x00050000, 0xd0, 0x00, 0x48, 0x30, 7),
            (0x00010020, 0x41, 0x00, 0x08, 0x00, 0),
            (0x00010020, 0xd1, 0x00, 0x08, 0x00, 5),
            (0x00010020, 0x09, 0x10, 0x08, 0x00, 0),
            (0x00010020, 0x18, 0x10, 0x08, 0x00, 0),
            (0x00010020, 0xd0, 0x00, 0x40, 0x00, 3),
            (0x00410020, 0xd0, 0x10, 0x40, 0x00, 9),
            (0x00000000, 0x00, 0x00, 0x00, 0x00, 0),
            (0x00400000, 0x00, 0x00, 0x00, 0x00, 0),
            (0x00400001, 0x00, 0x00, 0x00, 0x00, 0),
            (0x003fffdf, 0x00, 0x00, 0x00, 0x00, 0),
            (0x00010021, 0x08, 0x10, 0x40, 0x00, 0),
            (0x00010020, 0xd0, 0x00, 0x08, 0x00, 1),
            # In-domain witnesses (audit): the prefixed keep-alive data frame (encap_esfbuf sets
            # PREFIXED when the node has a block-ack session for the frame's TID, 0x2bc-0x2d8;
            # pm_tx_null_process then sets bit 5), header at +8; and the off-channel vendor action
            # frame (TX_DISCARD, fc 0xd0) with the lifetime global at its only value, 0.
            (0x00040020, 0x00, 0x00, 0x08, 0x10, 0),
            (0x00040020, 0x00, 0x00, 0x08, 0x00, 0),
            (0x00010000, 0xd0, 0x00, 0x00, 0x00, 0),
            # The same off-channel action frame after esp_wifi_action_tx_req stored wait_time_ms 200
            # in g_offchan_packet_lifetime: 0x84 falls through to 0x86 (lifetime 200 << 10).
            (0x00010000, 0xd0, 0x00, 0x00, 0x00, 200),
            # A probe request as ieee80211_send_probereq builds it: set_tx_desc ORs a3 = 0x30
            # into word0 (bit 5 and bit 4), fc 0x40.
            (0x00000030, 0x40, 0x00, 0x00, 0x00, 0),
        ):
            # 0x41/0xd1/0x09 set frame-control bit 0 beside an accepted subtype or
            # type 8. Retail hangs (wifi_log then a self-loop) on any other parsed
            # frame control, so those are outside the domain and never generated.
            fc = h8 if f0 & 0x00040000 else h0
            if (f0 & 0x00010020) and not ((fc & 0x0c) == 8 or ((fc & 0x0c) == 0 and (fc & 0xf0) in (0x40, 0xd0))):
                continue
            item = case((eb, 0, out_buf), [
                *pp_base,
                (arena + 0x3d64, pack("<I", off_life)),
                (tx_ctrl, pack("<I", f0) + bytes(range(0x10, 0x24)) + pack("<III", 0x1111, 0x2222, 0x3333)),
                (arena + 0x2740, pack("<III", 101, 202, 303)),
                (w41.RET_MAP["pm_get_null_max_tx_time"], pack("<I", 0x4321)),
                (pkt_buf, bytes([h0, h1]) + b"\x00" * 6 + bytes([h8, h9]) + b"\x00" * 22),
            ])
            yield lifetime_case(item, f0, fc, off_life)
        return
    if name == "ppAssembleMicHdr":
        for b0, b1, tid in ((0x08, 0x00, 0), (0x08, 0x03, 0), (0x88, 0x00, 16), (0x88, 0x03, 3), (0x08, 0x01, 0), (0x08, 0x02, 16)):
            yield case((hdr, out_buf), [
                *pp_base,
                (hdr, bytes([b0, b1]) + b"\x11\x22\x33\x44\x55\x66\xaa\xbb\xcc\xdd\xee\xff" + b"\x00" * 20),
                (w41.RET_MAP["pp_gettid"], pack("<I", tid)),
            ])
        # Every header byte distinct (so each address offset and copy length shows)
        # and a dirty output buffer (so the zeroed bytes 13..15 and nothing past
        # them show), for each of the four DS combinations.
        for b1, tid in ((0x00, 5), (0x01, 16), (0x02, 7), (0x03, 2)):
            frame = bytes([0x88, 0xf0 | b1]) + bytes(range(0x21, 0x21 + 30))
            yield case((hdr, out_buf), [
                *pp_base,
                (hdr, frame),
                (out_buf, b"\xee" * 32),
                (w41.RET_MAP["pp_gettid"], pack("<I", tid)),
            ])
        return
    if name == "pp_create_task":
        for hdl, sq, q_r, q0_val, s_r, t_r, take_r in (
            (arena + 0x1910, 0, 0, 0, 0, 0, 0),
            (0, arena + 0x190c, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0),
            (0, 0, arena + 0x190c, 0, 0, 0, 0),
            (0, 0, arena + 0x190c, arena + 0x1920, 0, 0, 0),
            (0, 0, arena + 0x190c, arena + 0x1920, arena + 0x1914, 0, 0),
            (0, 0, arena + 0x190c, arena + 0x1920, arena + 0x1914, 1, 0),
            (0, 0, arena + 0x190c, arena + 0x1920, arena + 0x1914, 1, 1),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x190c, pack("<I", q0_val)),
                (arena + 0x2670, pack("<II", sq, hdl)),
                (w41.RET_MAP["osi_slot_84"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_104"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_48"], pack("<I", s_r)),
                (w41.RET_MAP["osi_slot_52"], pack("<I", s_r)),
                (w41.RET_MAP["osi_slot_144"], pack("<I", t_r)),
                (w41.RET_MAP["osi_slot_156"], pack("<I", t_r)),
                (w41.RET_MAP["osi_slot_168"], pack("<I", t_r)),
                (w41.RET_MAP["osi_slot_60"], pack("<I", take_r)),
                (w41.RET_MAP["osi_slot_376"], pack("<I", q_r)),
            ])
        # 0xea: s_wifi_queue (arena + 0x2670) re-read on the cleanup path after the store at 0x9a.
        # In the rev101 mask ROM, ppTask's exit clears pp_task_hdl before s_wifi_queue, after giving
        # s_pp_task_del_sem; a caller at the Wi-Fi task's priority that calls esp_wifi_deinit and
        # then esp_wifi_init can be time-sliced out between those stores, so this call sees no old
        # task (no delete at 0x5a) and the old task's last store clears the new queue pointer
        # (evidence/c3-snowball-07/strength/DOMAINS.md). Reads: 0x60 sees 0, 0xe6 sees 0
        # (verify.py read_seq); the queue's handle is NULL, so the cleanup path runs.
        yield _targets.with_read_seq(case((), [
            *pp_base,
            (arena + 0x190c, pack("<I", 0)),
            (arena + 0x2670, pack("<II", 0, 0)),
            (w41.RET_MAP["osi_slot_376"], pack("<I", arena + 0x190c)),
        ]), {arena + 0x2670: [0, 0]})
        return
    if name == "pp_post":
        for ev, isr, q_r, q_cnt, scnt, used in (
            (0, 0, 1, 0, 0, 0),
            (0, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 1, 0),
            (7, 0, 1, 0, 1, 0),
            (13, 0, 1, 10, 0, 10),
            (13, 0, 1, 150, 0, 10),
            (13, 0, 1, 10, 0, 49),
            (18, 0, 1, 0, 0, 0),
            (18, 1, 1, 0, 0, 0),
            (18, 0, 0, 0, 1, 0),
        ):
            yield case((ev, 0x1234), [
                *pp_base,
                (txrx + 948, pack("<I", used)),
                (arena + 0x25f0, bytes([scnt] * 33)),
                (w41.RET_MAP["osi_slot_4"], pack("<I", isr)),
                (w41.RET_MAP["osi_slot_100"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_104"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_120"], pack("<I", q_cnt)),
            ])
        # Each end of the repost range (5/6, 8/9) with a signal already pending,
        # the last task signal 17/18, and the queue-depth (149/150) and signal-
        # space (48/49 of 50) limits one either side.
        for ev, q_cnt, scnt, used in (
            (5, 0, 1, 0), (6, 0, 1, 0), (8, 0, 1, 0), (9, 0, 1, 0), (17, 0, 1, 0), (18, 0, 1, 0),
            (13, 149, 0, 10), (13, 150, 0, 10), (13, 10, 0, 48), (13, 10, 0, 49), (17, 149, 0, 48),
        ):
            yield case((ev, 0x1234), [
                *pp_base,
                (txrx + 948, pack("<I", used)),
                (arena + 0x25f0, bytes([scnt] * 33)),
                (w41.RET_MAP["osi_slot_4"], pack("<I", 0)),
                (w41.RET_MAP["osi_slot_100"], pack("<I", 1)),
                (w41.RET_MAP["osi_slot_104"], pack("<I", 1)),
                (w41.RET_MAP["osi_slot_120"], pack("<I", q_cnt)),
            ])
        # ISR path (signal > 17) with a send that leaves the woken flag alone, as
        # xQueueSendFromISR does when no task wakes: only the initial value of
        # task_woken then decides the yield. Sent and not sent; 18 and 32.
        for ev, q_r in ((18, 1), (18, 0), (32, 1)):
            yield case((ev, 0x1234), [
                *pp_base,
                (txrx + 948, pack("<I", 0)),
                (arena + 0x25f0, bytes([0] * 33)),
                (w41.RET_MAP["osi_slot_4"], pack("<I", w41.PP_POST_WOKEN_UNTOUCHED)),
                (w41.RET_MAP["osi_slot_100"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_104"], pack("<I", q_r)),
                (w41.RET_MAP["osi_slot_120"], pack("<I", 0)),
            ])
        return
    if name == "ppGetTxframe":
        for idx, q44, q41, q52, h, nxt in (
            (0, 0, 1, 0, 0, 0),
            (0, 1, 0, eb, 0, 0),
            (0, 2, 0, 0, 0, 0),
            (0, 3, 0, 0, eb, 0),
            (0, 4, 0, 0, eb, eb2),
            (0, 5, 0, 0, eb, 0),
            (0, 6, 0, 0, eb, 0),
            (0, 7, 0, 0, eb, 0),
            (0, 8, 0, 0, eb, eb2),
        ):
            yield case((idx,), [
                *pp_base,
                (txrx + idx * 48 + 32, pack("<II", h, eb2 if nxt else (h or txrx + idx * 48 + 32))),
                (txrx + idx * 48 + 41, bytes([q41, 0, 0, q44])),
                (txrx + (idx + 1) * 48 + 4, pack("<I", q52)),
                (eb + 40, pack("<I", nxt)),
            ])
        return
    if name == "ppSelectNextQueue":
        for a0, s2, m4, q32, q49, q52 in (
            (0, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0),
            (0, 0, 1, 0, 1, 0),
            (0, 0, 1, 0, 1, eb),
            (0, 0, 3, eb, 1, 0),
            (0, 2, 5, eb, 1, 0),
            (0, 2, 4, eb, 1, 0),
        ):
            yield case((a0,), [
                *pp_base,
                (txrx + 4, pack("<I", m4)),
                (txrx + 24, bytes([s2])),
                (txrx + s2 * 48 + 32, pack("<I", q32)),
                (txrx + s2 * 48 + 49, bytes([q49])),
                (txrx + s2 * 48 + 52, pack("<I", q52)),
            ])
        return
    if name == "ppSearchTxframe":
        for a0, s0, m4, gtf, q1 in (
            (4, 0, 0, eb, 0),
            (0, 0, 0, 0, 0),
            (0, 0, 0, eb, 0),
            (0, 0, 0, 1, 0),
            (0, 0, 1, 0, 0),
            (0, 0, 1, 0, 1),
            (0, 0, 1, eb, 1),
            (0, 2, 5, eb, 1),
            (0, 2, 5, 0, 1),
            (1, 2, 1, eb, 0),
            (1, 2, 1, 0, 0),
        ):
            yield case((a0,), [
                *pp_base,
                (txrx + 4 + a0 * 4, pack("<I", m4)),
                (txrx + 24 + a0, bytes([s0])),
                (txrx + (s0 + 1) * 48 + 1, bytes([q1])),
                (w41.RET_MAP["ppGetTxframe"], pack("<I", gtf)),
            ])
        return
    if name == "ppMapWaitTxq":
        for a0, m0, h, nxt, sq_r, f0, b0, info, peer_id, word4 in (
            (0, 0xffff, 0, 0, 0, 0, 0x08, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0x08, 0, 0, 0),
            (0, 0, eb, 0, 0, 0, 0x00, 0, 0, 0),
            (0, 0, eb, eb2, 1, 0x00040000, 0x08, 0, 0, 0),
            (1, 0, eb, eb2, 16, 0, 0x08, 0, 0, 0),
            # All four ppSearchTxQueue arguments are distinct.  In
            # particular, swapping tid (2) and access category (3) must
            # change the callback trace.
            (0, 0, eb, 0, 3, 0, 0x08, 0x32, 5, 0x00080000),
        ):
            yield case((a0,), [
                *pp_base,
                (txrx, pack("<I", m0)),
                (txrx + 820, pack("<IIII", h if a0 == 0 else 0, txrx + 820, h if a0 == 1 else 0, txrx + 828)),
                (eb + 40, pack("<I", nxt)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 4, pack("<I", info)),
                (tx_ctrl + 16, pack("<I", word4)),
                (trc_p + 128, bytes([peer_id])),
                (pkt_buf, bytes([b0, 0]) + b"\x00" * 6 + bytes([b0, 0]) + b"\x00" * 22),
                (w41.RET_MAP["ppSearchTxQueue"], pack("<I", sq_r)),
            ])
        # pp-round3: every non-reserved queue busy (mask 0xfff8: only `| 7` makes it full);
        # a prefixed and an unprefixed frame whose bytes 0 and 8 differ in type (mgmt vs
        # data), so the +8 skip decides the path; an odd TID (info 0x33) and word 4 with
        # bit 0 and other queue bits set.
        for m0, f0, fc_at0, fc_at8, sq_r, info, word4 in (
            (0xfff8, 0, 0x08, 0x08, 3, 0x21, 0),
            (0, 0x00040000, 0x00, 0x08, 3, 0x21, 0x00500000),
            (0, 0x00040000, 0x08, 0x00, 3, 0x21, 0x00500000),
            (0, 0, 0x08, 0x00, 4, 0x21, 0x00500000),
            (0, 0, 0x00, 0x08, 4, 0x21, 0x00500000),
            (0, 0, 0x08, 0x08, 2, 0x33, 0x00f80001),
            (0, 0, 0x00, 0x00, 2, 0x33, 0x00380001),
        ):
            frame = bytearray(32)
            frame[0], frame[8] = fc_at0, fc_at8
            yield case((0,), [
                *pp_base,
                (txrx, pack("<I", m0)),
                (txrx + 820, pack("<IIII", eb, txrx + 820, 0, txrx + 828)),
                (eb + 40, pack("<I", 0)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 4, pack("<I", info)),
                (tx_ctrl + 16, pack("<I", word4)),
                (trc_p + 128, bytes([7])),
                (pkt_buf, bytes(frame)),
                (w41.RET_MAP["ppSearchTxQueue"], pack("<I", sq_r)),
            ])
        return
    if name == "ppSearchTxQueue":
        for m0, m4, s_idx, q44, q45, q46, a0, a1, a2, a3 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 3, 0, 1, 2, 3, 3, 2, 1, 0),
            (1, 3, 0, 1, 2, 0, 3, 2, 1, 0),
            (1, 3, 0, 1, 0, 0, 3, 2, 1, 0),
            (1, 3, 0, 0, 0, 0, 3, 2, 1, 0),
            (0xffff, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0x0008, 0, 5, 0, 0, 0, 0, 0, 0, 0),
            (0xfff0, 0, 5, 0, 0, 0, 0, 0, 0, 0),
            (0x000f, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0x8000, 0, 15, 0, 0, 0, 0, 0, 0, 0),
            (0x0010, 0, 4, 0, 0, 0, 0, 0, 0, 0),
            (0x0080, 0, 7, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((a0, a1, a2, a3), [
                *pp_base,
                (txrx, pack("<II", m0, m4)),
                (txrx + 24, bytes([s_idx])),
                (txrx + 44, bytes([q44, q45, q46])),
            ])
        # Key (ifx 1, peer 5, tid 3) on access category 2. txq[i] is at
        # txrx + 0x20 + 48 * i with tid, peer_id, ifx at +12..+14.
        # - The candidate loop: a match in the second or third candidate, and
        #   candidates that each differ from the key in one field only.
        # - The allocation: odd current queues (5) and odd chosen indexes (3, 5)
        #   for the `& 31` shifts, an enabled bit 2 just below index 3, and
        #   delta = index - clz(enabled & upper) at -14 and -13, either side of
        #   the `delta + 44 > 30` test.
        def sq_case(cands, keys, cur, enabled):
            writes = [*pp_base, (txrx, pack("<I", enabled)), (txrx + 4 + 4 * 2, pack("<I", cands)),
                      (txrx + 24, bytes([9, 10, cur, 11, 12]))]
            for q, key in keys.items():
                writes.append((txrx + 0x20 + 48 * q + 12, bytes(key)))
            return case((1, 5, 3, 2), writes)
        miss = {"tid": (2, 5, 1), "peer": (3, 4, 1), "ifx": (3, 5, 0)}
        yield sq_case(0x0060, {5: miss["tid"], 6: (3, 5, 1)}, 4, 0x0060)
        yield sq_case(0x0260, {5: miss["peer"], 6: miss["ifx"], 9: (3, 5, 1)}, 4, 0x0260)
        yield sq_case(0x0260, {5: miss["tid"], 6: miss["peer"], 9: miss["ifx"]}, 12, 0x0260)
        for cur, enabled in ((4, 0x4000), (4, 0x8000), (5, 0x4000), (5, 0x8000), (4, 0x4004),
                             (6, 0x0010), (6, 0x0030), (13, 0x4000), (3, 0x8000)):
            yield sq_case(enabled & 0xfff8, {q: miss["tid"] for q in range(16) if enabled >> q & 1},
                          cur, enabled)
        return
    if name == "ppCalTxAMPDULength":
        eb3 = arena + 0x1600
        # Both real callers (flash ppProcessTxQ at 0x3a..0x46, ROM ppProcessTxQ through the
        # wdev_funcs_init table) call this only when the head frame's descriptor word 0 has bit 18
        # set and eb+36 (trc) is non-NULL (C3 snowball 07 domain audit): every case sets the bit, and
        # cases without a trc are labelled beyond-domain.
        HEAD_AMPDU = 0x00040000
        import domain_label
        no_trc = "trc (eb+36) NULL: ppProcessTxQ calls this only with eb+36 set"
        tx_ctrl2 = arena + 0x1680
        for has_trc, f0, f0_2, t130, chk_r, nxt, nxt2, q32, q32_nxt in (
            (0, 0, 0, 0, 100, 0, 0, 0, 0),
            (1, 0x00404000, 0, 4, 100, 0, 0, 0, 0),
            (1, 0x00404000, 0, 5, 2, eb2, 0, 0, 0),
            (1, 0x00404000, 0, 0, 2, eb2, 0, 0, 0),
            (1, 0x00404000, 0, 4, 4, eb2, eb3, eb3, 0),
            (1, 0x00404000, 0x40000, 4, 3, 0, 0, eb2, 0),
            (1, 0x00404000, 0x40000, 0, 3, 0, 0, eb2, eb3),
            (1, 0x00404000, 0x40000, 4, 4, 0, 0, eb2, eb3),
            (1, 0x00404000, 0x40000, 4, 1, 0, 0, eb2, 0),
            (1, 0x00404000, 0, 4, 1, 0, 0, eb2, 0),
            (1, 0x00004000, 0, 4, 100, 0, 0, 0, 0),
        ):
            item = case((eb,), [
                *pp_base,
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (eb + 40, pack("<I", nxt)),
                (eb2 + 40, pack("<I", nxt2 if nxt else q32_nxt)),
                (eb2 + 44, pack("<I", tx_ctrl2)),
                (eb3, b"\x00" * 128),
                (eb3 + 4, pack("<II", pb, hdr)),
                (eb3 + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)),
                (eb3 + 36, pack("<III", trc_p, 0, tx_ctrl2)),
                (tx_ctrl, pack("<I", f0 | HEAD_AMPDU)),
                (tx_ctrl2, pack("<I", f0_2)),
                (trc_p + 130, bytes([t130])),
                (txrx + 32, pack("<II", q32, q32_nxt or q32 or txrx + 32)),
                (w41.RET_MAP["ppCheckTxAMPDUlength"], pack("<I", chk_r)),
                (w41.RET_MAP["ppCalSubFrameLength"], pack("<I", 100)),
            ])
            yield item if has_trc else (item[0], domain_label.label(item[1], no_trc))
        # Queue index other than 0 (word 4 bits 23:20, with bit 24 set beside
        # them), peer byte 130 just outside 4..5, flag words with bit 0 set,
        # nonzero descriptors, a rejected frame with followers, and requeue
        # heads with and without word-0 bit 18. These cases also record
        # TxRxCxt and the descriptors at each length check (CALTX_OBSERVE).
        obs = w41.CALTX_OBSERVE
        d1, d2, d3 = hdr, arena + 0x1a00, arena + 0x1a40
        old_q = arena + 0x1c00
        for qw, f0, f0_2, t130, chk_r, nxt, nxt2, qhead in (
            (0x01500000, 0x00404000, 0x00040000, 4, 1, eb2, eb3, 0),
            (0x01500000, 0x00404000, 0x00000000, 4, 1, eb2, eb3, old_q),
            (0x00000000, 0x00400001, 0x00000000, 6, 100, 0, 0, 0),
            (0x00000000, 0x00004001, 0x00000000, 3, 100, 0, 0, 0),
            (0x00300000, 0x00404000, 0x00000001, 4, 100, 0, 0, eb3),
            (0x00300000, 0x00404000, 0x00040000, 4, 100, 0, 0, eb3),
            (0x00000000, 0x00404000, 0x00000000, 5, 4, eb2, eb3, 0),
            (0x00700000, 0x00404000, 0x00000000, None, 1, eb2, 0, old_q),
            (0x00f00000, 0x00404000, 0x00040000, 5, 100, 0, 0, eb3),
        ):
            q = (qw >> 20) & 15
            qf = txrx + 32 + 48 * q
            item = case((eb,), [
                *pp_base,
                (eb + 4, pack("<II", pb, d1)),
                (eb + 27, bytes([7, 9])),
                (eb + 36, pack("<III", trc_p if t130 is not None else 0, nxt, tx_ctrl)),
                (eb2 + 4, pack("<II", pb, d2)),
                (eb2 + 40, pack("<II", nxt2, tx_ctrl2)),
                (eb3, b"\x00" * 128),
                (eb3 + 4, pack("<II", pb, d3)),
                (eb3 + 16, pack("<IIHH", pkt_buf, hdr, 128, 128)),
                (eb3 + 36, pack("<III", trc_p, 0, tx_ctrl2)),
                (old_q, b"\x00" * 64),
                (pkt_buf, bytes([0x88, 0x21, 0x32, 0x43])),
                (d1, pack("<IIII", 0xc0000001, 0x11111111, 0x22222222, 0x33333333)),
                (d2, pack("<IIII", 0xc0000003, 0x44444444, 0x55555555, 0x66666666)),
                (d3, pack("<IIII", 0xc0000005, 0x77777777, 0x88888888, 0x99999999)),
                (tx_ctrl, pack("<I", f0 | HEAD_AMPDU)),
                (tx_ctrl + 16, pack("<I", qw)),
                (tx_ctrl2, pack("<I", f0_2)),
                (trc_p + 130, bytes([t130 or 0])),
                (qf, pack("<II", qhead, (qhead + 40) if qhead else qf)),
                (w41.RET_MAP["ppCheckTxAMPDUlength"], pack("<I", chk_r | obs)),
                (w41.RET_MAP["ppCalSubFrameLength"], pack("<I", 100)),
                (w41.RET_MAP["ppEmptyDelimiterLength"], pack("<I", 4)),
            ])
            yield item if t130 is not None else (item[0], domain_label.label(item[1], no_trc))
        return
    if name == "ppRxFragmentProc":
        # s_fragment at arena+0x262c: {eb, uint16 len, pad, uint32 pn_lo, uint32 pn_hi}
        # Domain (C3 snowball 07 audit, strength/AUDIT.md): lmacConfMib+16 (fragment age) is 512
        # (lmacInit; ieee80211_mesh_quick_init via esp_wifi_internal_set_msdu_lifetime), and
        # pTxRx+952 (reassembly limit) is 1600 (pp_attach) or 2212 (wdev, with the menuconfig flag).
        # Every case takes 512 and 1600; the two limit-edge cases below keep their small limit and
        # are labelled beyond-domain until they are rebuilt with a buffer that can hold ~1.5 KB.
        # The frame argument is never NULL in domain: the only flash caller, ppRxPkt, passes the frame
        # it has just dequeued (tested non-zero at 0x3c), and no ROM revision calls through the
        # wdev_funcs_init table slot (pp_wdev_funcs + 432); NULL-argument cases are labelled.
        null_arg = "frame argument NULL: ppRxPkt passes a dequeued frame; no ROM caller of the table slot"
        import domain_label
        MIB16, LIMIT952 = 512, 1600
        pb2 = arena + 0x1600
        pkt2 = arena + 0x1640
        for has_old, mib16, arg_eb, has_trc, alg, b0, b1, b4, seq, old_seq, iv3, iv_pn, tid_r, cmp_r, old_len, obt_r, mic_cb, trc129 in (
            (0, 100, 0, 0, 0, 0x08, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 0, 0, 0, 0, 0x08, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x04, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 0, 0, 0x08, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 0, 0x08, 4, 1, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 1, 0x08, 4, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 0, 0x08, 4, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 0, 0x08, 4, 0, 1, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 2, 0x08, 0x44, 0, 0, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 9, 0x08, 0x44, 0, 0, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 4, 0x08, 0x44, 0, 0, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 3, 0x08, 0x44, 0, 0, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (0, 1000, eb, 1, 2, 0x08, 0x44, 0, 0, 0, 0x00, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 1, 0, 0, 0, 0, 1, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 16, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 17, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 3, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x44, 0, 1, 0, 0x20, 5, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x44, 0, 1, 0, 0x20, 1, 1, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x44, 0, 1, 0, 0x21, 1, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x44, 0, 1, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x04, 0, 1, 0, 0, 0, 0, 0, 100, 0, 0, 0),
            (1, 1000, eb, 1, 0, 0x08, 0x00, 0, 1, 0, 0, 0, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x40, 0, 1, 0, 0x20, 1, 0, 0, 32, 0, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x40, 0, 1, 0, 0x20, 1, 0, 0, 32, 1, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x40, 0, 1, 0, 0x20, 1, 0, 2, 32, 1, 0, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x40, 0, 1, 0, 0x20, 1, 0, 2, 32, 1, 1, 0),
            (1, 1000, eb, 1, 2, 0x08, 0x40, 0, 1, 0, 0x20, 1, 0, 2, 32, 1, 1, 1),
        ):
            iv_bytes = bytes([0, 0, iv_pn, 0x20 if iv3 else 0, 0, 0, 1 if iv3 == 0x21 else 0, 0])
            addr_b = b"\x22" if cmp_r == 1 else b"\x00"
            mic_b = b"\x55" * 48 if cmp_r == 2 else b"\x00" * 48
            item = case((arg_eb,), [
                *pp_base,
                (arena + 0x2630, pack("<IHxxII", eb2 if has_old else 0, old_len, 0, 0)),
                (arena + 0x2690, pack("<I", w41.ADDR_MAP["cb_mic_fail"] if mic_cb else 0)),
                (arena + 0x2740 + 16, pack("<I", MIB16)),
                (eb + 36, pack("<I", trc_p if has_trc else 0)),
                (trc_p + 129, bytes([trc129])),
                (eb2 + 4, pack("<I", pb2)),
                (pb2, pack("<II", 0x00080040, pkt2)),
                (pkt_buf, bytes([b0, b1, 0, 0, b4]) + addr_b + b"\x00" * 16 + pack("<H", seq) + iv_bytes + b"\x55" * 40 if cmp_r == 2 else bytes([b0, b1, 0, 0, b4]) + addr_b + b"\x00" * 16 + pack("<H", seq) + iv_bytes + b"\x00" * 40),
                (pkt_buf + 44, pack("<I", 64)),
                (pkt2, bytes([0x08, 0x04]) + b"\x00" * 20 + pack("<H", old_seq) + mic_b),
                (w41.RET_MAP["ic_get_ptk_alg"], pack("<I", alg)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", 24)),
                (w41.RET_MAP["pp_gettid"], pack("<I", tid_r)),
                (w41.RET_MAP["ic_obtain_key"], pack("<I", obt_r)),
            ])
            yield item if arg_eb else (item[0], domain_label.label(item[1], null_arg))
        # Reassembly cases with distinct, non-zero fixture bytes (r2pprx). Separate
        # descriptors for the current (desc1) and saved (desc2) packets, a real age
        # stamp for the saved packet, seeded g_lmac_cnt, and distinct IV/PN, address,
        # sequence and payload bytes, so that offsets, shifts and masks are observable.
        # ic_obtain_key's RET slot with bit 8 set selects the full-argument observers
        # for ic_obtain_key / ppCalTkipMic in wave41_callbacks (this block only).
        desc1 = arena + 0x1a00
        desc2 = arena + 0x1a40
        stamp = arena + 0x1a80
        mic_src = arena + 0x1aa0
        f_addr = bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88, 0x99, 0xaa, 0xbb])
        ivb = bytes([0x11, 0x23, 0x35, 0x00, 0x5b, 0x6d, 0x7f, 0x91])  # iv[3] set per case
        d2_words = ((0x5ffe1234, 0x12fff0ab, 0x6b4feff1), (0xa0013c5d, 0xedcb0154, 0x94b01002),
                    (0x3c7a9e65, 0x8a5f3c2e, 0x2d1c0b7f))

        def frag_pn(alg, iv):
            hi = iv[7] << 8 | iv[6]
            lo = iv[4] << 16 | iv[5] << 24
            if alg == 2:
                lo |= iv[2] | iv[0] << 8
            elif alg == 4:
                lo |= iv[3] << 8 | iv[2]
            else:
                lo |= iv[0] | iv[1] << 8
            return lo, hi

        def frag_case(arg=eb, saved=0, used=30, old_pn=None, stamp_v=0x00010000, stamp_nb=(0, 0),
                      mib16=MIB16, fc0=0x08, fc1=0x44, seq=0x1231, alg=3, ext=1, iv3=None, iv=ivb,
                      flen=65, s_seq=0x1230, s_fc1=0x45, diff15=0, limit952=LIMIT952, d2=0,
                      key=0, mic=None, mic_cb=0, trc129=0, mcast=0):
            iv = bytearray(iv)
            iv[3] = (0x20 if ext else 0x01) if iv3 is None else iv3
            iv = bytes(iv)
            frame = bytearray(bytes([fc0, fc1, 0x3a, 0x01]) + f_addr + bytes([0xcc, 0xdd, 0xee, 0xf0, 0xf1, 0xd2])
                              + pack("<H", seq) + iv + bytes((0x40 + 3 * i) & 0xff for i in range(96)))
            if mcast:
                frame[4] |= 1
            sframe = bytearray(bytes([0x08, s_fc1, 0x3b, 0x02]) + f_addr + bytes([0xcd, 0xdd, 0xee, 0xf0, 0xf1, 0xe3])
                               + pack("<H", s_seq) + bytes((0x80 + 5 * i) & 0xff for i in range(168)))
            if diff15:
                sframe[15] ^= 0x10
            pn = frag_pn(alg, iv) if ext else (0, 0)
            if old_pn is None:
                old_pn = ((pn[0] - 1) & 0xffffffff, (pn[1] - (pn[0] == 0)) & 0xffffffff)
            w0, w4, w44 = d2_words[d2]
            mem = [
                *pp_base,
                (arena + 0x2630, pack("<IHHII", eb2 if saved else 0, used, 0x5a5a, *old_pn)),
                (arena + 0x2690, pack("<I", w41.ADDR_MAP["cb_mic_fail"] if mic_cb else 0)),
                (arena + 0x2740 + 12, pack("<II", 0, mib16)),
                (arena + 0x2800 + 184, bytes([0x31, 0x42, 0x53, 0x64, 0x34, 0x12, 0x75, 0x86])),
                (txrx + 952, pack("<I", limit952)),
                (eb + 16, pack("<I", desc1)),
                (eb + 36, pack("<I", trc_p)),
                (trc_p + 129, bytes([trc129])),
                (eb2 + 4, pack("<I", pb2)),
                (eb2 + 16, pack("<I", desc2)),
                (eb2 + 44, pack("<I", stamp)),
                (stamp, pack("<III", stamp_nb[0], stamp_v, stamp_nb[1])),
                (pb2, pack("<II", 0x00080040, pkt2)),
                (pkt_buf, bytes(frame)),
                (pkt2, bytes(sframe)),
                (desc1, pack("<IIIIIIIIIIIII", *[0x13579bdf] * 11, 0x9c3a5000 | flen, 0x2468ace0)),
                (desc2, pack("<II", w0, w4) + pack("<I", 0x0f1e2d3c) * 9 + pack("<II", w44, 0x4b5a6978)),
                (mic_src, bytes(mic) if mic is not None else b"\x00" * 8),
                (w41.RET_MAP["ic_get_ptk_alg"], pack("<I", alg)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", 24)),
                (w41.RET_MAP["pp_gettid"], pack("<I", 0)),
                (w41.RET_MAP["ic_obtain_key"], pack("<I", 0x100 | key)),
                (w41.RET_MAP["ppCalTkipMic"], pack("<I", mic_src if mic is not None else 0)),
            ]
            item = case((arg,), mem)
            why = [w for w, bad in (("pTxRx+952 (reassembly limit) not 1600/2212", limit952 not in (1600, 2212)),
                                    (null_arg, not arg)) if bad]
            return (item[0], domain_label.label(item[1], "; ".join(why))) if why else item

        # Age-out of the saved fragment (arg 0): elapsed == timeout, just under, just over,
        # and stamps whose neighbouring words would age it if read at the wrong offset.
        for sv, nb in ((0x00000000, (0, 0)), (0x00000001, (0, 0)), (0xffffffff, (0, 0)),
                       (0x0000ff00, (0, 0)), (0x00000000, (0, 0x000000ff))):
            yield frag_case(arg=0, saved=1, stamp_v=sv, stamp_nb=nb)
        # Age-out against the in-domain limit (lmacConfMib+16 = 512, so 512 << 10 timer ticks): the
        # MAC timer at 0x60035000 reads T (verify.py read_seq); elapsed just over, equal, under.
        T = 0x40000000
        for dv in ((512 << 10) + 1, 512 << 10, (512 << 10) - 1):
            yield _targets.with_read_seq(frag_case(saved=1, stamp_v=(T - dv) & 0xffffffff), {0x60035000: [T]})
        # Frame-control bits: fc0 bit 0 (not bit 2), fc1 bit 0 only, fc1 bits 0|2 plaintext.
        yield frag_case(fc0=0x09, fc1=0x04, seq=0x1230, alg=0)
        yield frag_case(fc1=0x01, seq=0x1230, alg=0)
        yield frag_case(fc1=0x05, seq=0x1230, alg=0, flen=67)
        # First fragment cached (no saved packet): PN extraction for each cipher, no ExtIV.
        for alg, ext, flen in ((3, 1, 65), (2, 1, 65), (9, 1, 65), (4, 1, 81), (3, 0, 65)):
            yield frag_case(seq=0x1230, alg=alg, ext=ext, flen=flen)
        yield frag_case(seq=0x1230, alg=0, fc1=0x04, flen=69)
        # Continuation appended (more fragments follow) for each cipher and plaintext.
        for i, (alg, ext, fc1, flen) in enumerate(((3, 1, 0x44, 65), (2, 1, 0x44, 65), (9, 1, 0x44, 65),
                                                   (4, 1, 0x44, 81), (3, 0, 0x44, 65), (0, 0, 0x04, 69))):
            yield frag_case(saved=1, alg=alg, ext=ext, fc1=fc1, flen=flen, d2=i % 3)
        # PN carry into the high word; mismatching address byte 15.
        yield frag_case(saved=1, alg=3, iv=bytes([0, 0, 0, 0, 0, 0, 0x35, 0x12]), old_pn=(0xffffffff, 0x1234))
        yield frag_case(saved=1, alg=3, diff15=1)
        # Reassembly limit: used + payload == limit and == limit - 1 (plaintext payload 41).
        yield frag_case(saved=1, alg=0, ext=0, fc1=0x04, flen=69, used=30, limit952=30 + 41 + 48)
        yield frag_case(saved=1, alg=0, ext=0, fc1=0x04, flen=69, used=30, limit952=30 + 41 + 49)
        # Last fragment: completion for CCMP-like and TKIP (MIC match, last-byte mismatch,
        # no key, mismatch with callback on ifidx 0 and 1).
        yield frag_case(saved=1, alg=3, fc1=0x40, d2=1)
        tk_flen = 65  # TKIP payload = flen - 8 - 32 = 25; MIC = frame[flen-16:flen-8]
        tk = bytes((0x40 + 3 * i) & 0xff for i in range(96))
        tk_mic = tk[tk_flen - 16 - 32:tk_flen - 8 - 32]
        yield frag_case(saved=1, alg=2, fc1=0x40, key=1, mic=tk_mic, d2=2)
        yield frag_case(saved=1, alg=2, fc1=0x40, key=1, mic=tk_mic[:7] + bytes([tk_mic[7] ^ 1]), mic_cb=1)
        yield frag_case(saved=1, alg=2, fc1=0x40, key=0, mic=tk_mic, mic_cb=1)
        yield frag_case(saved=1, alg=2, fc1=0x40, key=1, mic=bytes(8), mic_cb=1)
        yield frag_case(saved=1, alg=2, fc1=0x40, key=1, mic=bytes(8), mic_cb=1, trc129=1)
        return
    if name == "ppResortTxAMPDU":
        hdr2 = arena + 0x1680
        eb3 = arena + 0x1600
        pb2 = arena + 0x16c0
        pkt2 = arena + 0x1740
        for q44, has_s11, q77, q65, q40, s3_hdr, s3_hdr2, seq_off, seq_off2, bmap_lo, bmap_hi, aged, trc_op1, trc_op2, f0, t38, nxt, nxt2, q32 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0x00080000, 1, 0, 0, 0),
            (0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0x00000000, 1, 0, 0, 0),
            (0, 1, 0, 2, 1, 0x40000000, 0, 0, 0, 1, 0, 0, 1, 1, 0x000c0000, 1, eb2, 0, 0),
            (0, 1, 0, 2, 0, 0x40000000, 0, 32, 32, 0, 1, 0, 1, 1, 0x00000000, 0, eb2, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 1, 1, 1, 0x00080000, 1, 0, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 1, 1, 1, 0x000c0000, 1, 0, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 1, 1, 1, 0x00000000, 0, 0, 0, 0),
            (0, 1, 0, 2, 0, 0x40000000, 0x00000000, 0, 0, 0, 0, 0, 1, 1, 0x00040000, 0, eb2, 0, 0),
            (0, 1, 0, 2, 0, 0x40000000, 0x40000000, 0, 0, 0, 0, 0, 1, 1, 0x00000000, 0, eb2, eb3, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 0, 0, 1, 0x00000000, 0, eb2, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 0, 1, 0, 0x00000000, 0, eb2, 0, eb2),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 5, 1, 0, 0, 0, 0, 0x00000000, 0, eb2, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 0, 0, 1, 0, 0, 0, 0, 0x00000000, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0x00000000, 0, 64, 64, 0, 0, 0, 1, 1, 0x00000000, 0, 0, 0, 0),
        ):
            yield case((0,), [
                *pp_base,
                (txrx + 32, pack("<I", q32)),
                (txrx + 40, bytes([q40, 1, 0, 0, q44])),
                (txrx + 52, pack("<III", eb if has_s11 else 0, bmap_hi, bmap_lo)),
                (txrx + 65, bytes([q65])),
                (txrx + 77, bytes([q77])),
                (eb + 40, pack("<I", nxt)),
                (eb2 + 4, pack("<II", pb2, hdr2)),
                (eb2 + 40, pack("<I", nxt2)),
                (eb3, b"\x00" * 64),
                (eb3 + 4, pack("<II", pb2, hdr2)),
                (eb3 + 16, pack("<IIHH", pkt2, hdr2, 128, 128)),
                (eb3 + 36, pack("<III", trc_p, 0, tx_ctrl)),
                (pb2, pack("<II", 0x00080040, pkt2)),
                (hdr, pack("<I", s3_hdr)),
                (hdr2, pack("<I", s3_hdr2)),
                (pkt_buf + 2, bytes([seq_off])),
                (pkt2 + 2, bytes([seq_off2])),
                (tx_ctrl, pack("<I", f0)),
                (trc_p + 38, bytes([t38])),
                (w41.RET_MAP["lmacMSDUAged"], pack("<I", aged)),
                (w41.RET_MAP["trc_isTxAmpduOperational"], pack("<I", trc_op1)),
                (w41.RET_MAP["trc_tid_isTxAmpduOperational"], pack("<I", trc_op2)),
            ])
        yield from _resort_detail_cases(arena, case, pp_base, txrx, w41)
        return
    if name == "ppTxFragmentProc":
        for mib24, e22, f0, f16, alloc_r, getkey_r in (
            (40, 200, 0, 0x000, eb2, 0),
            (64, 200, 0, 0x000, eb2, 0),
            (64, 200, 0x40000, 0x100, eb2, 0),
            (64, 200, 0, 0x200, eb2, 0),
            (64, 200, 0, 0x200, eb2, 1),
            (64, 200, 0, 0x300, eb2, 0),
            (64, 200, 0, 0x400, eb2, 0),
            (64, 200, 0, 0x500, eb2, 0),
            (64, 200, 0, 0x900, eb2, 0),
            (64, 200, 0, 0xa00, eb2, 0),
            (64, 200, 0, 0x000, 0, 0),
            (64, 100, 0, 0x200, eb2, 0),
        ):
            pb2 = arena + 0x1600
            pkt2 = arena + 0x1680
            tx_ctrl2 = arena + 0x1780
            yield case((eb,), [
                *pp_base,
                (arena + 0x2740 + 24, pack("<H", mib24)),
                (eb + 20, pack("<HH", 24, e22)),
                (eb2 + 4, pack("<I", pb2)),
                (eb2 + 44, pack("<I", tx_ctrl2)),
                (pb2, pack("<II", 0x00080040, pkt2 + 64)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                (tx_ctrl2, pack("<I", f0)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", 24)),
                (w41.RET_MAP["esf_buf_alloc"], pack("<I", alloc_r)),
                (w41.RET_MAP["ic_get_key"], pack("<I", getkey_r)),
            ])
        # Fragmentation with observable frames. TXFRAG_MAGIC makes the stubs
        # act like the real helpers (wave41_callbacks._txfrag_observe):
        # distinct buffers per esf_buf_alloc, real getle32/putle32/xswap and a
        # key from ic_get_key, so payload, IVs and the TKIP MIC land in memory.
        # Packet: eb (desc pb -> buffer tf_pb, patterned), ctrl tx_ctrl.
        # Fragment k: esf tf_f+0x40k, desc tf_fd+0x10k, second desc
        # tf_fs+0x10k, ctrl tf_fc+0x20k, buffer tf_fb+0xc0k (+0x30).
        tf_pb = arena + 0x2c00
        tf_f, tf_fd, tf_fs, tf_fc, tf_fb = (arena + 0x3800, arena + 0x3900, arena + 0x3940,
                                            arena + 0x3980, arena + 0x3400)
        prefix_trailer = {0x000: (0, 4), 0x100: (4, 8), 0x200: (8, 16), 0x300: (8, 12),
                          0x400: (18, 20), 0x900: (8, 20)}

        def txfrag(cipher, limit, orig, hs=24, e20=None, f0=0, ff0=0, allocs=None, getkey_r=0,
                   iv=b"", key_byte=0x47, mic_stale=True):
            e20 = hs if e20 is None else e20
            prefix, trailer = prefix_trailer.get(cipher, (0, 4))
            lim = 512 if limit == 0 or orig // limit > 3 else limit
            remaining = e20 + orig - trailer - (lim + hs + prefix)
            chunks = []
            while remaining > 0 and remaining < 0x10000:
                chunks.append(min(remaining, lim))
                remaining -= chunks[-1]
            if allocs is None:
                allocs = list(range(len(chunks)))
            table = [tf_f + 0x40 * k if k is not None else 0 for k in allocs][:8]
            writes = [
                *pp_base,
                (arena + w41.TXFRAG_FLAG, pack("<I", w41.TXFRAG_MAGIC)),
                (arena + w41.TXFRAG_ALLOC, pack("<I", 0) + b"".join(pack("<I", v) for v in table)
                 + b"\x00" * (4 * (8 - len(table)))),
                (arena + w41.TXFRAG_KEY, bytes((0x91 + 37 * i) & 0xFF for i in range(32))),
                (arena + 0x2740 + 24, pack("<H", limit)),
                (eb + 20, pack("<HH", e20, orig)),
                (eb + 40, pack("<I", 0)),
                (pb, pack("<II", 0x2B0157A3, tf_pb)),
                (tf_pb, bytes((7 + 29 * i) & 0xFF for i in range(0x600))),
                (tx_ctrl, pack("<IIII", f0 | 0x00000101, 0xC3A5965A, 0x24681357, 0x0000005E)),
                (tx_ctrl + 16, pack("<II", 0x00A1B000 | cipher | key_byte, 0x0BADF00D)),
                (tx_ctrl + 24, pack("<I", 0x13579BDF)),
                (w41.RET_MAP["pp_hdrsize"], pack("<I", hs)),
                (w41.RET_MAP["ic_get_key"], pack("<I", getkey_r)),
            ]
            hdr_at = tf_pb + (8 if f0 & 0x00040000 else 0)
            writes.append((hdr_at, bytes([0x88, 0x41]) + bytes((0x60 + 11 * i) & 0xFF for i in range(20))
                           + bytes([0x30, 0x12])))
            if iv:
                writes.append((tf_pb + hs, iv))
            for k in range(4):
                alloc_len = (chunks[k] + prefix + (8 if cipher == 0x200 and k == len(chunks) - 1 else 0)
                             if k < len(chunks) else 0x41)
                writes += [
                    (tf_f + 0x40 * k + 4, pack("<II", tf_fd + 0x10 * k, tf_fs + 0x10 * k)),
                    (tf_f + 0x40 * k + 20, pack("<HH", 0x7E7E, alloc_len)),
                    (tf_f + 0x40 * k + 44, pack("<I", tf_fc + 0x20 * k)),
                    (tf_fd + 0x10 * k, pack("<II", 0x2B0007A3 | (k << 4), tf_fb + 0xC0 * k + 0x30)),
                    (tf_fs + 0x10 * k, pack("<I", 0xA50003C5 | ((alloc_len | 1) << 12))),
                    (tf_fc + 0x20 * k, pack("<IIII", ff0 | 0x00000206, 0x5A5A5A5A, 0x66666666, 0x99)),
                    (tf_fc + 0x20 * k + 16, pack("<IIII", 0xFFFFF0FF, 0x77777777, 0x88888888, 0x44444444)),
                ]
            pl = e20 + orig - (hs + prefix + trailer)
            stale = ((pl + 21 + 3) & ~3) - 16 if cipher == 0x200 and mic_stale else 0
            writes.append((arena + w41.TXFRAG_STALE, pack("<H", stale)))
            return case((eb,), writes)

        # Plain, WEP and every cipher, two or three fragments.
        yield txfrag(0x000, 64, 180)
        yield txfrag(0x000, 64, 133)                 # last chunk is one byte
        yield txfrag(0x100, 60, 170, hs=30)
        yield txfrag(0x300, 64, 200, iv=bytes([0xFF, 0xFF, 0x00, 0x20, 0xFF, 0xFF, 0x34, 0x12]))
        yield txfrag(0x300, 64, 200, iv=bytes([0xFE, 0x00, 0x00, 0x20, 0x00, 0x00, 0xFF, 0xFF]))
        yield txfrag(0x900, 64, 210, iv=bytes([0xFF, 0xFF, 0x00, 0x20, 0xFF, 0xFF, 0xFF, 0x00]))
        yield txfrag(0x400, 48, 160, iv=bytes([0x01, 0x00, 0xFE, 0xFF, 0xFF, 0xFF, 0x00, 0x05]))
        yield txfrag(0x400, 48, 160, iv=bytes([0x01, 0x00, 0x05, 0x01, 0x00, 0x00, 0x00, 0x05]))
        # TKIP: Michael MIC over the reassembled payload, padding lengths 0..3 mod 4,
        # a last chunk exactly at the limit, IVs about to carry, and key failure.
        yield txfrag(0x200, 64, 190, iv=bytes([0xFF, 0x7F, 0xFF, 0x20, 0xFF, 0xFF, 0x00, 0x00]))
        yield txfrag(0x200, 64, 191)
        yield txfrag(0x200, 64, 192, iv=bytes([0x12, 0x34, 0x56, 0x20, 0x00, 0x00, 0x00, 0x00]))
        yield txfrag(0x200, 64, 193, mic_stale=False)
        yield txfrag(0x200, 64, 216)                 # remaining == limit on the last chunk
        yield txfrag(0x200, 64, 190, getkey_r=1)
        yield txfrag(0x200, 64, 190, key_byte=0x86)
        # 802.11 header 8 bytes in (word-0 bit 18) on packet and fragments; bit 0 alone.
        yield txfrag(0x300, 64, 200, f0=0x00040000, ff0=0x00040000)
        yield txfrag(0x000, 64, 180, f0=0x00000001, ff0=0x00000001)
        # Allocation failure after one fragment, and an unknown cipher.
        yield txfrag(0x100, 60, 170, allocs=[0, None])
        yield txfrag(0x500, 64, 180)
        # Fragment threshold edges: 1 (kept: orig/1 <= 3), 0, orig/limit == 3 and 4.
        yield txfrag(0x000, 1, 3, e20=100, allocs=[None])
        yield txfrag(0x000, 0, 1000, allocs=[None])
        yield txfrag(0x000, 50, 150, allocs=[0, None])
        yield txfrag(0x000, 50, 200, allocs=[None])
        return
    if name == "ppTxProtoProc":
        for b0, b1, b4, f0, f16 in (
            (0x00, 0x00, 0, 0, 0),
            (0x04, 0x00, 1, 0, 0),
            (0x08, 0x00, 0, 0, 0),
            (0x40, 0x00, 0, 0, 0),
            (0x40, 0x00, 0, 2, 0),
            (0x50, 0x00, 0, 0, 0),
            (0x50, 0x00, 0, 2, 0),
            (0x48, 0x00, 0, 0, 0),
            (0x80, 0x00, 1, 0, 0),
            (0x88, 0x00, 0, 0x00040000, 0),
            (0x88, 0x40, 1, 0x00040000, 0x00100000),
            (0xb0, 0x00, 0, 0, 0),
            (0xc0, 0x00, 0, 0, 0),
            (0xd0, 0x00, 0, 0, 0),
            (0x08, 0x03, 1, 0xffffffff, 0),
        ):
            yield case((eb,), [
                *pp_base,
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 16, pack("<I", f16)),
                (pkt_buf, bytes([b0, b1, 0, 0, b4]) + b"\x00" * 27),
            ])
        # Patterned frames (distinct sequence-control bytes at +21..+24, also at
        # +29..+32 for the prefixed layout), frame-control values with bit 0 set
        # beside each type/subtype test, and flag words with bit 0 (not bit 1) or
        # many other bits set.
        for fc, f0, prefixed in (
            (0x09, 0x00000000, 0), (0x49, 0xfffb00f1, 0), (0x48, 0x5a5a5a51, 0), (0x51, 0x00000001, 0),
            (0x40, 0x00000001, 0), (0x50, 0x00000001, 0), (0x88, 0x00000001, 0), (0x08, 0x00000000, 1),
            (0x48, 0x00000009, 1), (0x41, 0x00000000, 1), (0xd0, 0x00000004, 1),
        ):
            frame = bytearray((i * 0x1d + 0x35) & 0xff for i in range(48))
            hdr_off = 8 if prefixed else 0
            frame[hdr_off] = fc
            frame[hdr_off + 4] &= 0xfe
            frame[hdr_off ^ 8] = 0x0c   # the other layout's frame control: type 3
            yield case((eb,), [
                *pp_base,
                (tx_ctrl, pack("<I", f0 | (0x00040000 if prefixed else 0))),
                (pkt_buf, bytes(frame)),
            ])
        return
    if name == "pp_delete_task":
        for hdl, q, sem_r, post_r, take_r in (
            (0, 0, 0, 0, 0),
            (arena + 0x1910, 0, 0, 0, 0),
            (arena + 0x1910, arena + 0x190c, 0, 0, 0),
            (arena + 0x1910, arena + 0x190c, arena + 0x1918, 0, 0),
            (arena + 0x1910, arena + 0x190c, arena + 0x1918, 1, 0),
            (arena + 0x1910, arena + 0x190c, arena + 0x1918, 1, 1),
        ):
            yield case((), [
                *pp_base,
                (arena + 0x2670, pack("<II", q, hdl)),
                (w41.RET_MAP["osi_slot_52"], pack("<I", sem_r)),
                (w41.RET_MAP["pp_post"], pack("<I", post_r)),
                (w41.RET_MAP["osi_slot_60"], pack("<I", take_r)),
            ])
        return
    if name == "DefFreqCalTimerCB":
        for v in (0, 1):
            yield case((), [*pp_base, (arena + 0x264a, bytes([v]))])
        return
    if name == "pp_delete_task_manually":
        for hdl, q in ((0, 0), (arena + 0x1910, 0), (0, arena + 0x190c), (arena + 0x1910, arena + 0x190c)):
            yield case((), [*pp_base, (arena + 0x2670, pack("<II", q, hdl))])
        return
    if name == "pp_hdrsize":
        for b0, b1 in ((0x08, 0x00), (0x08, 0x03), (0x88, 0x00), (0x88, 0x03)):
            yield case((hdr,), [*pp_base, (hdr, bytes([b0, b1]))])
        return
    if name == "pp_gettid":
        for b0, b1, q24, q30 in ((0x08, 0x00, 3, 5), (0x88, 0x00, 3, 5), (0x88, 0x03, 3, 5)):
            yield case((hdr,), [*pp_base, (hdr, bytes([b0, b1]) + b"\x00" * 22 + bytes([q24]) + b"\x00" * 5 + bytes([q30]))])
        return
    if name == "RxNodeNum":
        rx2 = arena + 0x1740
        for head, d0, d2_0 in ((0, 0, 0), (rx_dscr, 0x40000000, 0), (rx_dscr, 0x00000000, 0x40000000)):
            yield case((), [
                *pp_base,
                (arena + 0x2700, pack("<I", head)),
                (rx_dscr, pack("<IIII", d0, pkt_buf, rx2, 0)),
                (rx2, pack("<IIII", d2_0, pkt_buf, 0, 0)),
            ])
        return
    if name == "SigSpaceMalloc":
        for used, idx in ((0, 0), (1, 18), (49, 49), (50, 49)):
            yield case((), [
                *pp_base,
                (txrx + 948, pack("<I", used)),
                (arena + 0x2648, pack("<H", idx)),
            ])
        return
    if name == "ppProcessRxPktHdr":
        for has_cb in (0, 1):
            yield case((eb,), [
                *pp_base,
                (txrx + 944, pack("<I", w41.ADDR_MAP["cb_promis_rx"] if has_cb else 0)),
            ])
        return
    if name == "pp_process_hmac_waiting_txq":
        for en in (0, 1):
            yield case((), [*pp_base, (w41.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", en))])
        return
    if name in ("ppRegisterTxCallback", "ppUnregisterTxCallback"):
        for mask, r956, idx, out_p in (
            (0, 0, 0, out_buf),
            (0xffffffff, 0xffffffff, 0, out_buf),
            (0x1, 0x1, 0, 0),
            (0x0, 0x1, 1, out_buf),
            (0x0, 0xffffffff, 1, out_buf),
            (0x5, 0x0, 2, out_buf),
        ):
            args = (w41.ADDR_MAP["cb_tx_cb"], 1, out_p) if name == "ppRegisterTxCallback" else (idx,)
            yield case(args, [
                *pp_base,
                (txrx + 852, pack("<I", mask)),
                (txrx + 956, pack("<I", r956)),
            ])
        return
    if name == "ppCheckTxQIdle":
        for idle in (0, 1):
            yield case((), [*pp_base, (w41.RET_MAP["lmacIsIdle"], pack("<I", idle))])
        return
    if name == "ppClearRxFragment":
        for p in (0, eb):
            yield case((0,), [*pp_base, (arena + 0x2630, pack("<IIII", p, p, p, p))])
        return
    if name == "ppDequeueRxq_Locked":
        for head, nxt in ((0, 0), (eb, 0), (eb, eb2)):
            yield case((), [
                *pp_base,
                (txrx + 844, pack("<II", head, eb2 if nxt else (eb if head else txrx + 844))),
                (eb + 40, pack("<I", nxt)),
            ])
        return
    if name == "ppPrepareBarFrame":
        for alloc_r in (0, eb):
            yield case((0, 0x1234), [*pp_base, (w41.RET_MAP["esf_buf_alloc"], pack("<I", alloc_r))])
        # Every AC with all-ones BAR records and an all-ones descriptor word 1, so
        # the AC field mask and shift and the BAR control-word mask show.
        for ac in (1, 2, 3, 0):
            yield case((ac, 0x1234), [
                *pp_base,
                (arena + 0x2550, b"\xff" * 160),
                (tx_ctrl + 4, pack("<I", 0xffffffff if ac != 2 else 0x5a5a5a5a)),
                (w41.RET_MAP["esf_buf_alloc"], pack("<I", eb)),
            ])
        return
    if name == "pp_attach":
        for r1, r2 in ((0, 0), (1, 0), (1, 1)):
            yield case((), [
                *pp_base,
                (w41.RET_MAP["esf_buf_setup"], pack("<I", r1)),
                (w41.RET_MAP["osi_slot_104"], pack("<I", r2)),
                (w41.RET_MAP["osi_slot_60"], pack("<I", r2)),
            ])
        return
    if name == "ppEnqueueTxDone":
        for f0 in (0, 0xffffffff):
            yield case((eb,), [*pp_base, (tx_ctrl, pack("<I", f0))])
        return
    if name in ("ppEnqueueRxq", "ppDiscardMPDU"):
        yield case((eb,), [*pp_base])
        yield case((eb2,), [*pp_base])
        return
    if name == "ppDisableQueue_unused":
        for idx in (0, 1, 2):
            yield case((idx, out_buf), [*pp_base])
        return
    if name == "pp_stop_sw_txq":
        for h1, n1, h2, n2 in ((0, 0, 0, 0), (eb, 0, eb2, 0), (eb, eb2, 0, 0), (0, 0, eb, eb2)):
            yield case((), [
                *pp_base,
                (txrx + 820, pack("<IIII", h1, h1, h2, h2)),
                (eb + 40, pack("<I", n1 or n2)),
                (eb2 + 40, pack("<I", 0)),
            ])
        return
    if name == "ppDequeueTxQ":
        for idx, h, nxt in ((20, 0, 0), (0, 0, 0), (0, eb, 0), (0, eb, eb2)):
            yield case((idx,), [
                *pp_base,
                (txrx + 32, pack("<II", h, eb2 if nxt else (eb if h else txrx + 32))),
                (eb + 40, pack("<I", nxt)),
            ])
        return
    if name in ("ppClearTxq", "ppClearAlldataTxq_ifx", "ppDequeueTxDone_Locked"):
        for idx, qlen, has_eb, a41, bar_p in (
            (0, 0, 0, 0, 0),
            (0, 1, 1, 0, eb),
            (1, 2, 1, 1, 0),
            (2, 0, 1, 0, eb),
        ):
            nargs = 0 if params == "void" else len(params.split(","))
            args = (idx, idx & 1, 0, 0)[:nargs]
            qbase = txrx + idx * 48
            yield case(args, [
                *pp_base,
                (qbase, pack("<IIII", eb if has_eb else 0, eb2 if has_eb else 0, qlen, 0)),
                (qbase + 41, bytes([a41])),
                (qbase + 48 + 4, pack("<I", bar_p)),
                (txrx + 812, pack("<III", eb if has_eb else 0, eb2 if has_eb else 0, eb if has_eb else 0)),
                (txrx + 828, pack("<IIII", eb if has_eb else 0, eb2 if has_eb else 0, eb if has_eb else 0, eb2 if has_eb else 0)),
                (eb + 40, pack("<I", eb2 if qlen > 1 else 0)),
                (eb2 + 40, pack("<I", 0)),
                (w41.RET_MAP["ppDequeueTxQ"], pack("<I", eb if has_eb else 0)),
                (w41.RET_MAP["ppCheckIsConnTraffic"], pack("<I", has_eb)),
            ])
        return
    if name == "getle32":
        # Distinct nonzero bytes at each offset (the generic probe's eb is all
        # zero, so no byte order, shift or OR/AND mutant could change the
        # result); unaligned addresses check the byte-wise loads.
        for addr, data in ((pkt_buf, bytes([0x11, 0x22, 0x44, 0x88])),
                           (pkt_buf, bytes([0xff, 0x00, 0xa5, 0x5a])),
                           (pkt_buf + 1, bytes([0x01, 0x80, 0x7f, 0xfe])),
                           (pkt_buf + 3, bytes([0xc3, 0x3c, 0x96, 0x69]))):
            yield case((addr,), [*pp_base, (pkt_buf, b"\x00" * 8), (addr, data)])
        return
    if name == "putle32":
        # Distinct bytes per lane, aligned and unaligned destinations; the bytes
        # around the word stay as a guard (the generic probe stored 0..3).
        for off, value in ((0, 0x88442211), (0, 0x5aa500ff), (1, 0xfe7f8001), (3, 0x6996c33c)):
            yield case((pkt_buf + off, value), [*pp_base, (pkt_buf, bytes(range(0xe0, 0xe8)))])
        return
    if name == "xswap":
        for value in (0x11223344, 0xff00ff00, 0x00ff00ff, 0x80000001, 0xdeadbeef):
            yield case((value,), [*pp_base])
        return
    if name in ("rotl", "rotr"):
        # Counts beyond 31 exercise the & 31 masks; 0 and 16 are the two counts
        # where (0 - count) & 31 equals count & 31.
        for value in (0x80000001, 0x12345678):
            for count in (0, 1, 4, 15, 16, 17, 31, 32, 33, 63, 0xffffffff):
                yield case((value, count), [*pp_base])
        return
    if name in ("pp_register_tx_cb", "pp_unregister_tx_cb"):
        # arity-crossarchive-01: retail callers pass (txcb, id 8/10/11, 0) and (id);
        # the callee sets or clears bit id of pTxRx+852 / +956 and slot +860 + 4 * id.
        fn = w41.ADDR_MAP[w41.CALLBACKS[0]]
        for idx, flag, m852, m956 in ((10, 0, 0, 0), (11, 1, 0, 0), (8, 0, 1 << 8, 0),
                                      (10, 1, 0, 1 << 10), (11, 0, 1 << 10, 0)):
            args = (fn, idx, flag) if name == "pp_register_tx_cb" else (idx,)
            yield case(args, [*pp_base, (txrx + 852, pack("<I", m852)), (txrx + 956, pack("<I", m956)),
                              (txrx + 860 + 4 * idx, pack("<I", 0x5a5a5a5a))])
        return
    # Generic probe pass for remaining Wave 41 functions
    nargs = 0 if params == "void" else len(params.split(","))
    if name == "ppInitTxq":
        # A dirty TxRxCxt, so every queue reset, the AC mask loop's bound and the
        # untouched ac_current_queue[4] show (the generic cases follow).
        for fill in (b"\xa5", b"\x5a"):
            yield case((), [*pp_base, (txrx, fill * 960)])
    if name == "ppCalSubFrameLength":
        # Subframe length words with bits 0 and 14 set beside the 0x3fff field,
        # each length remainder mod 4, and count bytes beside distinct
        # neighbours at +3 and +5 (the generic cases follow).
        for w0, cnt in ((0x00007ffd, 3), (0x00004001, 0), (0x00000002, 7), (0x0000ffff, 1), (0x12343ffc, 255)):
            yield case((eb,), [*pp_base, (pkt_buf, pack("<I", w0) + bytes([cnt, 0x5a, 0xa5, 0x3c]))])
    is_ptr_a0 = name in (
        "pp_hdrsize", "getle32", "putle32", "ppProcessRxPktHdr", "ppTxProtoProc",
        "ppAddTimCount", "ppRecycleRxPkt", "ppCheckIsConnTraffic", "pp_coex_tx_release",
        "ppProcTxCallback", "pp_coex_tx_request", "ppRxProtoProc", "pp_gettid",
        "ppAssembleMicHdr", "ppCalTkipMic", "ppTxFragmentProc", "ppRxFragmentProc",
        "is_fragmented_pkt", "ppCalSubFrameLength", "ppEmptyDelimiterLength",
        "ppCheckTxAMPDUlength", "ppAdd2AMPDUTail", "ppSubFromAMPDU",
        "ppProcTxDone", "ppEnqueueRxq", "ppRxPkt",
        "ppDiscardMPDU", "ppProcTxSecFrame", "ppCalTxopDur", "ppCalFrameTimes",
        "ppTxPkt", "ppDirectRecycleAmpdu", "ppRecycleAmpdu", "ppRegressAmpdu",
        "ppProcessLifeTime", "ppRollBackTxQ",
    )
    for v0, v1, v2, v3, flag in (
        (eb if is_ptr_a0 else 0, out_buf if is_ptr_a0 else 0, pkt_buf if is_ptr_a0 else 0, 0, 0),
        (eb if is_ptr_a0 else 1, 1, 1, 1, 1),
        (eb if is_ptr_a0 else 2, pkt_buf, 4, 2, 1),
        (eb if is_ptr_a0 else 0, 1, 0, 0, 1),
        (eb if is_ptr_a0 else 1, pkt_buf, 24, 1, 0),
        (eb if is_ptr_a0 else 3, 3, 16, 0, 1),
    ):
        raw_args = (v0, v1, v2, v3, 0, 0, 0, 0)[:nargs]
        if name == "pbus_rx_dco_cal":
            ret_writes = [
                (addr, pack("<I", ((idx_c % 6) << 6) | (idx_c & 0x3f)) if addr == w43.RET_MAP["phyfun_slot_464"] else val)
                for addr, val in ret_writes
            ]
        yield case(raw_args, [
            *pp_base,
            (arena + 0x264c, bytes([flag, flag])),
            (w41.RET_MAP["osi_slot_4"], pack("<I", flag)),
            (w41.RET_MAP["osi_slot_116"], pack("<I", v0 if isinstance(v0, int) and v0 < 30 else 0xffffffff)),
        ])
    return
    return FALLTHROUGH


def _resort_detail_cases(arena, case, pp_base, txrx, w41):
    """ppResortTxAMPDU with multi-node aggregates in detail-observation mode.

    Each node lives at arena + 0x3000 + 0x100 * i: the esf_buf (128 bytes,
    aged result at +124), its pbuf at +0x80, descriptor at +0x88, tx-control
    record at +0x98 and MPDU header at +0xc8. The peer (trc) is at 0x3400.
    RESORT_FLAG switches the wave41 observers to record the tx-done record,
    the descriptor chain and lmacRecycleMPDU's third argument."""
    peer = arena + 0x3400
    flag = (arena + w41.RESORT_FLAG_OFF, pack("<I", w41.RESORT_FLAG))

    def node_writes(i, seq, status, flags, aged, nxt, bar_seq=0, l20=0x30, l22=0x200, peer=peer):
        base = arena + 0x3000 + 0x100 * i
        pb, desc, info, pkt = base + 0x80, base + 0x88, base + 0x98, base + 0xc8
        info_bytes = bytearray((0x40 + 3 * i + k) & 0xff for k in range(48))
        info_bytes[0:4] = pack("<I", flags)
        hdr = bytearray((0x11 * (i + 1) + k) & 0xff for k in range(0x38))
        hdr[1] = 0x02 + i  # frame-control byte 1; bit 3 is the retry flag
        hdr[2] = seq & 0xff
        hdr[10] = seq & 0xff  # sequence byte when the header is offset by 8
        hdr[22:24] = pack("<H", bar_seq)
        hdr[30:32] = pack("<H", bar_seq ^ 0x5a50)
        return [
            (base, b"\x00" * 0x100),
            (base + 4, pack("<II", pb, desc)),
            (base + 20, pack("<HH", l20 + i, l22 + 0x10 * i)),
            (base + 36, pack("<III", peer, nxt, info)),
            (base + w41.RESORT_AGED_OFF, bytes([aged])),
            (pb, pack("<II", 0x00080040, pkt)),
            (desc, pack("<IIII", (status << 30) | 0x0a5 + i, 0x1c2d3e4f + i,
                        0xd0000000 + 0x100 * i, 0x5e6f7081 + i)),
            (info, bytes(info_bytes)),
            (pkt, bytes(hdr)),
        ]

    # Each case: index, tid, bar_rrc, ba_start, q77, q65, (bitmap_hi,
    # bitmap_lo), boundary length, trc operational pair, old queue head,
    # peer pending bits, ppProcessTxQ return, and the nodes as
    # (seq, status, flags, aged, bar_seq).
    plans = [
        # status path, deltas 0/31/32/63 around both bitmap halves
        (3, 5, 0, 10, 0, 2, (0x00000001, 0x80000001), 0x12345, (1, 1), 0, 0xff, 0x77,
         [(10, 0, 0x00080000, 0, 0x1235), (41, 1, 0x000c0000, 1, 0x2345),
          (42, 1, 0x00000001, 0, 0x3455), (73, 0, 0x000c0001, 0, 0x4565)]),
        # same list on the plain path, BAR retry bump, operational queue
        (3, 5, 2, 10, 1, 2, (0x00000001, 0x80000001), 0x12345, (1, 1), 0, 0x20, 0x78,
         [(10, 0, 0x00080000, 0, 0x1235), (41, 1, 0x000c0000, 1, 0x2345),
          (42, 1, 0x00000001, 0, 0x3455), (73, 0, 0x000c0001, 0, 0x4565)]),
        # non-operational: re-queue kept nodes ahead of an existing queue head
        (2, 1, 0, 200, 1, 0, (0x80000000, 0x00000001), 0x999, (1, 0), 1, 0x02, 0x79,
         [(200, 0, 0x00080000, 0, 0x0ab5), (231, 0, 0x00080001, 0, 0x0bc5),
          (8, 1, 0x000c0000, 0, 0x0cd5), (9, 0, 0x00000000, 0, 0x0de5)]),
        # non-operational, queue empty, first node acked so head moves on
        (0, 2, 3, 0x1f0, 0, 3, (0x00000000, 0x00000003), 0x777, (0, 1), 0, 0x04, 0x7a,
         [(0xf0, 1, 0x000c0000, 0, 0xfff5), (0xf1, 0, 0x00080000, 0, 0x0015),
          (0xf2, 1, 0x00000001, 0, 0x0025)]),
        # status path with a 1,0,1 status pattern, all unacked and fresh
        (1, 7, 0, 0x40, 0, 2, (0x00000000, 0x00000000), 0x4242, (1, 1), 0, 0x80, 0x7b,
         [(0x60, 1, 0x00040001, 0, 0), (0x61, 0, 0x00000001, 0, 0),
          (0x62, 1, 0x00040000, 0, 0), (0x63, 1, 0x00000000, 0, 0)]),
        # status path: first status bit clear, second set
        (1, 6, 1, 0x40, 0, 2, (0x00000000, 0x00000000), 0x4243, (0, 0), 0, 0x40, 0x7c,
         [(0x60, 0, 0x00040001, 0, 0), (0x61, 1, 0x00000001, 0, 0),
          (0x62, 1, 0x00040000, 0, 0)]),
        # tid above 7 (access category 4), every node acked: bitmap bit 63
        (4, 9, 0, 0x81, 1, 2, (0xc0000000, 0x00000001), 0x55, (1, 1), 0, 0xff, 0x7d,
         [(0x81, 0, 0x00080000, 0, 0x7775), (0xc0, 1, 0x000c0000, 0, 0x8885)]),
        # tid 3 with its pending bit set, deltas 64 and 255 are never acked
        (5, 3, 0, 0x10, 1, 2, (0xffffffff, 0xffffffff), 0x66, (0, 0), 1, 0x08, 0x7e,
         [(0x50, 0, 0x00080000, 1, 0x1115), (0x0f, 1, 0x00080000, 1, 0x2225),
          (0x10, 0, 0x000c0000, 0, 0x3335), (0x11, 0, 0x00000000, 0, 0x4445)]),
        # tid 4, every node aged out on the status path
        (6, 4, 4, 0x33, 0, 2, (0x00000000, 0x00000000), 0x1234, (0, 1), 0, 0x10, 0x7f,
         [(0x33, 1, 0x000c0000, 1, 0x5555), (0x34, 1, 0x00080000, 1, 0x6665)]),
        # tid 0 single kept node on a non-operational queue with an old head
        (15, 0, 0, 0x2a, 1, 1, (0x00000000, 0x00000000), 0x10, (1, 0), 1, 0x01, 0x80,
         [(0x2a, 1, 0x00040001, 0, 0)]),
    ]
    # The first node's tx-control byte 13 doubles as the peer's pending-BAR
    # byte: retail re-reads byte 13 after the loop has cleared the tid bit,
    # so the tx-done record carries the cleared value.
    alias_peer = arena + 0x3000 + 0x98 + 13 - 38
    plans.append(
        (3, 2, 0, 0x20, 1, 2, (0x00000000, 0x00000001), 0x88, (1, 1), 0, 0x0c, 0x81,
         [(0x20, 0, 0x00080000, 0, 0x9995), (0x21, 0, 0x00000000, 0, 0)], alias_peer))
    for plan in plans:
        (idx, tid, rrc, ba_start, q77, q65, (bm_hi, bm_lo), blen, (op1, op2),
         old_head, pending, txq_ret, nodes) = plan[:13]
        p_peer = plan[13] if len(plan) > 13 else peer
        e = txrx + idx * 48
        writes = [*pp_base, flag]
        if p_peer == peer:
            writes.append((peer, bytes((0x90 + k) & 0xff for k in range(64))))
        node_addrs = [arena + 0x3000 + 0x100 * i for i in range(len(nodes))]
        for i, (seq, status, flags, aged, bar_seq) in enumerate(nodes):
            nxt = node_addrs[i + 1] if i + 1 < len(nodes) else 0
            writes += node_writes(i, seq, status, flags, aged, nxt, bar_seq, peer=p_peer)
        writes.append((p_peer + 38, bytes([pending])))
        old = arena + 0x3800 if old_head else 0
        writes += [
            (arena + 0x3800, pack("<II", 0, 0)),
            (arena + 0x3800 + 40, pack("<I", 0x3c3c3c3c)),
            (e + 32, pack("<II", old, arena + 0x3800 + 40 if old_head else e + 32)),
            (e + 40, bytes([rrc, 1]) + pack("<H", ba_start)
                + bytes([tid, 0x21, 0x32, 0x43, 0x54, 0x65, 0x76, 0x87])),
            (e + 52, pack("<III", node_addrs[0], bm_hi, bm_lo)),
            (e + 64, bytes([0x07, q65, 0x5a, 0xa5]) + pack("<I", blen)
                + bytes([0x31, 0x42, 0x53, 0x64, 0x19, q77, 0x2b, 0x3c])),
            (w41.RET_MAP["GetAccess"], pack("<I", 0x0d)),
            (w41.RET_MAP["ppProcessTxQ"], pack("<I", txq_ret)),
            (w41.RET_MAP["trc_isTxAmpduOperational"], pack("<I", op1)),
            (w41.RET_MAP["trc_tid_isTxAmpduOperational"], pack("<I", op2)),
        ]
        yield case((idx,), writes)
