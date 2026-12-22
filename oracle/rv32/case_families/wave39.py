# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave39', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave39_callbacks as w39
    ac_arr = arena + 0x1000   # 12 * 40 = 480B (0x1000..0x11df)
    eb = arena + 0x1200       # 128B
    tx_ctrl = arena + 0x1300  # 128B
    hdr = arena + 0x1400      # 64B
    ampdu = arena + 0x1480    # 64B
    trc_p = arena + 0x1500    # 144B
    sched_p = arena + 0x1600  # 64B
    ptxrx = arena + 0x1700    # 256B
    mib_init = bytearray(48)
    mib_init[20] = 4
    mib_init[21] = 7
    mib_init[25] = 1
    mib_init[43] = 1
    mib_init[44] = 1
    ac_init = bytearray(480)
    for i in range(12):
        ac_init[i * 40 + 0:i * 40 + 4] = pack("<I", eb)
        ac_init[i * 40 + 18] = 1 if i == 0 else 0
        ac_init[i * 40 + 19] = i
        ac_init[i * 40 + 20] = i
    lmac_base = [
        (arena + 0x890, pack("<I", 0x100000)),
        (arena + 0x2000, bytes(mib_init)),
        (arena + 0x2040, bytes([1, 1, 1])),
        (arena + 0x2048, bytes([5])),
        (arena + 0x2050, pack("<I", ac_arr)),
        (arena + 0x205c, pack("<I", ptxrx)),
        (arena + 0x2080, pack("<12I", *([eb] * 12))),
        (arena + 0x20c0, pack("<12I", *([eb] * 12))),
        (ac_arr, bytes(ac_init)),
        (tx_ctrl, b"\x00" * 64),
        (ptxrx, b"\x00" * 256),
        (eb + 4, pack("<II", arena + 0x13c0, hdr)),
        (arena + 0x13c0 + 4, pack("<I", hdr)),
        (eb + 20, pack("<HH", 500, 10)),
        (eb + 40, pack("<II", 0, tx_ctrl)),
        (tx_ctrl + 4, pack("<I", ampdu)),
        (tx_ctrl + 24, pack("<II", trc_p, sched_p)),
        (sched_p, bytes([0x10, 2, 0x0b, 2, 0x06, 3, 0x00, 25, 0x20, 0x40, 0, 0])),
    ]
    if name == "lmac_offchan_in_progress":
        # Reads the byte offchan_tx_progress_in, which the shared layout places
        # at arena + 0x3d68 (its PROVIDE precedes the wave39 one at + 0x2060).
        for flag in (0, 1, 0xff):
            yield case((), [*lmac_base, (arena + 0x3d68, bytes([flag]))])
        return
    if name in ("dbg_lmac_get_acs", "lmac_update_tx_statistic",
                "lmacProcessCollisions", "lmacProcessAllTxTimeout", "lmacPostTxComplete",
                "lmacProcessRxSucData", "lmacInit", "lmacRxDone"):
        for flag in (0, 1):
            yield case((), [*lmac_base, (arena + 0x2060, bytes([flag]))])
        if name == "lmacRxDone":
            # arity-crossarchive-01: lmacRxDone(rx) forwards a0 to ppEnqueueRxq, which
            # dereferences it; its callers (wDev_ProcessFiq) pass a descriptor.
            for flag in (0, 1):
                yield case((arena + 0x1800,), [*lmac_base, (arena + 0x2060, bytes([flag])), (arena + 0x1800, bytes(range(64)))])
        return
    if name in ("lmacIsIdle", "lmacGetTxFrame", "GetAccess"):
        for idx, busy in product((0, 1, 7), (0, 1)):
            yield case((idx,), [*lmac_base, (ac_arr + idx * 40 + 18, bytes([busy]))])
        return
    if name in ("lmacReachShortLimit", "lmacReachLongLimit"):
        for cnt, lim in product((0, 4, 7, 10), (4, 7)):
            yield case((cnt,), [*lmac_base, (arena + 0x2000 + 20, bytes([lim, lim]))])
        return
    if name == "lmacIsLongFrame":
        for ln, rts in product((100, 500, 1500), (500, 2347)):
            yield case((eb,), [*lmac_base, (eb + 20, pack("<H", ln)), (arena + 0x2000 + 22, pack("<H", rts))])
        return
    if name in ("lmacProcessLongFrameSuccess", "lmacProcessShortFrameSuccess"):
        for v in (0, 5):
            yield case((ac_arr,), [*lmac_base, (ac_arr + 8, bytes([v, v]))])
        return
    if name == "lmacRequestTxopQueue":
        for st in ((1, 1, 1), (0, 1, 1), (0, 0, 1), (0, 0, 0)):
            yield case((0,), [*lmac_base, (arena + 0x2040, bytes(st))])
        return
    if name == "lmacReleaseTxopQueue":
        for q in (0, 1, 2, 3, 5, 6, 7):
            yield case((q,), [*lmac_base])
        return
    if name in ("lmacSetAcParam", "lmacInitAc"):
        for ac_i, cwmin, cwmax, aifs, txop, cur_cw in (
            (0, 3, 7, 2, 0, 0), (1, 5, 3, 2, 100, 5), (2, 3, 7, 5, 47, 10), (3, 4, 2, 5, 94, 4),
        ):
            yield case((ac_i, cwmin, cwmax, aifs, txop), [
                *lmac_base,
                (ac_arr + ac_i * 40 + 8, bytes([cur_cw])),
            ])
        return
    if name in ("esp_wifi_internal_set_retry_counter", "esp_wifi_internal_set_msdu_lifetime", "esp_wifi_set_11b_tx_plcp"):
        for a0, a1 in ((0, 0), (1, 5), (2, 100), (7, 1)):
            yield case((a0, a1), [*lmac_base])
        return
    if name in ("esp_wifi_internal_get_mib", "esp_wifi_internal_get_rts"):
        out = arena + 0x1800
        for ptr in (0, out):
            yield case((ptr,), [*lmac_base, (arena + 0x2000 + 22, pack("<H", 1234))])
        return
    if name == "esp_wifi_internal_set_rts":
        cfg = arena + 0x1800
        for ptr, v in ((0, 0), (cfg, 0), (cfg, 500), (cfg, 2347), (cfg, 2348)):
            yield case((ptr,), [*lmac_base, (cfg, pack("<HBBB", v, 1, 2, 3))])
        return
    if name == "dbg_cnt_lmac_drop":
        for ptr, p0, p4, c6, c7, is_l, aged in (
            (0, 0, 0, 0, 0, 0, 0), (eb, 0, 0, 0, 0, 0, 0), (eb, 0x05050550, 0x50, 0, 0, 1, 0),
            (eb, 0x01010101, 0x10, 10, 0, 0, 0), (eb, 0x02020202, 0x20, 0, 10, 1, 0), (eb, 0x03030303, 0x30, 10, 10, 0, 1),
            (eb, 0x02020202, 0x60, 0, 10, 0, 1), (eb, 0x00000010, 0x10, 0, 0, 0, 1),
        ):
            yield case((ptr,), [
                *lmac_base,
                (tx_ctrl, pack("<II", p0, p4)),
                (tx_ctrl + 6, bytes([c6, c7])),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
                (w39.RET_MAP["lmacMSDUAged"], pack("<I", aged)),
            ])
        return
    if name == "lmacAdjustTimestamp":
        for mesh, f0, m0, m4, t24, now in (
            (1, 0, 10, 2, 0, 0x100000),
            (0, 32, 10, 2, 0, 0x100000),
            (0, 0, 10, 2, 0, 0x100000),
            (0, 0x00400000, 10, 2, 0, 0x100000),
            (0, 0x00400000, 1000, 2, 0xff000, 0x100000),
            (0, 0, 1000, 2, 0xff000, 0x100000),
        ):
            yield case((eb,), [
                *lmac_base,
                (arena + 0x3be4, bytes([mesh])),
                (arena + 0x890, pack("<I", now)),
                (arena + 0x2000, pack("<IIII", m0, m4, m0, m4)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 24, pack("<I", t24)),
            ])
        # Distinct msdu_lifetime[0]/[1] (lifetime, adjust_margin) pairs, so only the entry
        # LMAC_TXDESC_AMPDU selects decides whether the timestamp is clamped.
        for f0, entries in product((0, 0x00400000), ((10, 2, 1000, 2), (1000, 2, 10, 2), (60, 50, 60, 2))):
            yield case((eb,), [
                *lmac_base,
                (arena + 0x3be4, bytes([0])),
                (arena + 0x890, pack("<I", 0x100000)),
                (arena + 0x2000, pack("<IIII", *entries)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 24, pack("<I", 0x100000 - 50000)),
            ])
        return
    if name == "lmac_record_txtime":
        for f0, h0, h24, h25, h26, t19, ftm_p, cbw, t_raw in (
            (0x00000000, 0x00, 0, 0, 0, 0, 0, 0, 0),
            (0x20000000, 0xd0, 0, 0, 0, 0, 0, 0, 0),
            (0x20000000, 0xd0, 4, 0, 0, 0, 0, 0, 0),
            (0x20000000, 0xd0, 4, 33, 0, 0, 0, 0, 0),
            (0x00000000, 0xd0, 4, 33, 0, 1, 0, 0, 0),
            (0x20040000, 0xd0, 4, 33, 0, 1, arena + 0x1800, 0, 0),
            (0x20000000, 0xd0, 4, 33, 1, 1, arena + 0x1800, 1, 0x20400),
            (0x20000000, 0xd0, 4, 33, 0, 1, arena + 0x1800, 1, 0x00400),
            (0x20000000, 0xd0, 4, 33, 0, 0, arena + 0x1800, 1, 0x00400),
        ):
            yield case((eb,), [
                *lmac_base,
                (arena + 0x890, pack("<I", t_raw)),
                (tx_ctrl, pack("<II", f0, 0)),
                (tx_ctrl + 19, bytes([t19])),
                (hdr, pack("<H", h0)),
                (hdr + 24, bytes([h24, h25, h26])),
                (w39.RET_MAP["hal_mac_tx_is_cbw40"], pack("<I", cbw)),
                (w39.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", ftm_p)),
            ])
        # FTM responder timestamps. wDev_ftm_record_t1t4 is recorded with all seven
        # argument registers for this target (wave39_callbacks.FTM_T1T4_FULL_TARGETS),
        # and the three MAC timestamp registers of the descriptor's queue
        # (0x60034338 - 76 * q, +4, +8) get distinct per-case words through an
        # out-of-arena overlay applied after the seed fill.
        def ftm_case(regs, q_word=0, rssi=0, t18=0, t19=1, f0=0x20000000, h0=0xd0,
                     h24=4, h25=33, token=0x5a, at8=False, ftm_p=arena + 0x1800):
            frame = bytes([h0]) + b"\x00\x00\x00" + bytes([0x02, 0x11, 0x22, 0x33, 0x44, 0x55])
            frame = frame.ljust(24, b"\x00") + bytes([h24, h25, token])
            q = (q_word >> 4) & 0xf
            base = 0x60034338 - 76 * q
            args, memory = case((eb,), [
                *lmac_base,
                (arena + 0x890, pack("<I", 0xa5c3e187)),
                (tx_ctrl, pack("<II", f0, q_word)),
                (tx_ctrl + 13, bytes([rssi])),
                (tx_ctrl + 18, bytes([t18, t19])),
                (hdr, b"\x00" * 40),
                (hdr + 8 if at8 else hdr, frame),
                (w39.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", ftm_p)),
            ])
            memory = CaseMemory(memory)
            memory.overlay = ((base, pack("<III", *regs)),)
            return args, memory
        r1 = (0x12345678, 0xabcd4055, 0x9876f3a1)
        yield ftm_case(r1, q_word=0x00000000, rssi=0xc5)
        yield ftm_case((0x00f1e2d3, 0x5555c07f, 0x00031f80), q_word=0xffffff5f, rssi=0x40, token=3)
        # Correction field (bits 7..17 of +8) on both sides of 0x400 and at its edges.
        for corr, rssi in ((0x400, 128), (0x3ff, 127), (0x401, 0x80), (0x001, 0xff), (0x7ff, 0x7f), (0x000, 0)):
            yield ftm_case((0x0badf00d, 0x3c00c012, (0x2b << 18) | (corr << 7) | 0x33),
                           q_word=0x000000f0 | 0xab00000a, rssi=rssi)
        yield ftm_case((0x00000007, 0xdead8001, 0x40000000 | (0x155 << 7) | 0x41), q_word=0x37, rssi=0x81)
        # Large coarse values put bits in the high words of t1 and t4.
        yield ftm_case((0xffffffff, 0xffffffff, 0xffffffff), q_word=0x30, rssi=0x01)
        # Coarse and fine zero: t1 and t4 wrap below zero.
        yield ftm_case((0, 0, 0), q_word=0x90, rssi=0x10)
        # tx[19] != 1 records zero timestamps; tx[18] is not the selector.
        yield ftm_case(r1, t18=1, t19=0, rssi=0x22)
        yield ftm_case(r1, t18=0, t19=2, rssi=0x22)
        yield ftm_case(r1, t18=1, t19=1, rssi=0x22)
        # Frame-control subtype bits are masked; type/subtype mismatch rejects.
        yield ftm_case(r1, h0=0xd1)
        yield ftm_case(r1, h0=0xdf)
        yield ftm_case(r1, h0=0xc0)
        yield ftm_case(r1, h0=0xe0)
        # Flags: bit 0 alone neither shifts the frame nor enables recording.
        yield ftm_case(r1, f0=0x20000001)
        yield ftm_case(r1, f0=0x00000001)
        yield ftm_case(r1, f0=0x00040001)
        # Bit 18 moves the header 8 bytes on.
        yield ftm_case(r1, f0=0x20040000, at8=True, rssi=0x9c)
        yield ftm_case(r1, f0=0x20000000, at8=True)
        yield ftm_case(r1, ftm_p=0)
        return
    if name in ("lmacDiscardFrameExchangeSequence", "lmacProcessTxseckiderr"):
        for f0, c6, c7, a29 in (
            (0, 0, 0, 0), (0, 1, 10, 0), (0, 1, 1, 0),
            (0x00400000, 10, 10, 3), (0x00400000, 1, 1, 2),
            (0x00100000, 10, 0, 2), (0x00200000, 0, 10, 4), (0x00200000, 0, 1, 4),
        ):
            yield case((ac_arr,), [
                *lmac_base,
                (ac_arr + 29, bytes([a29])),
                (tx_ctrl, pack("<I", f0) + bytes([0, 0, c6, c7])),
            ])
        # Retry counters exactly at their limits (short 7, long 4) and word-0
        # bit 0 beside the BAR-retry bit.
        for f0, c6, c7 in ((0, 7, 0), (0, 6, 4), (0, 6, 3), (0x00000001, 0, 0)):
            yield case((ac_arr,), [
                *lmac_base,
                (ac_arr + 18, bytes([6])),
                (tx_ctrl, pack("<I", f0) + bytes([0, 0, c6, c7])),
            ])
        return
    if name == "lmacMSDUAged":
        for life, ts, f0 in (
            (0, 0, 0), (10, 0, 0), (1000, 0xfff00, 0), (10, 0, 0x00400000), (10, 0, 0x08000000),
        ):
            yield case((eb,), [
                *lmac_base,
                (arena + 0x2000, pack("<IIII", life, 0, life, 0)),
                (eb + 32, pack("<I", ts)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 24, pack("<I", ts)),
            ])
        # Distinct msdu_lifetime[0]/[1].lifetime: an MSDU 50000 ticks old is aged under
        # one entry and not under the other, so the LMAC_TXDESC_AMPDU selection shows.
        for f0, (life0, life1) in product((0, 0x00400000), ((10, 1000), (1000, 10))):
            ts = 0x100000 - 50000
            yield case((eb,), [
                *lmac_base,
                (arena + 0x2000, pack("<IIII", life0, 7, life1, 9)),
                (eb + 32, pack("<I", ts)),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 24, pack("<I", ts)),
            ])
        # Age boundaries against the MAC clock: exactly at and one past
        # lifetime - 0x1400 (100 TU), and at/around the lifetime itself when it is
        # shorter than 0x1400 (1 TU), where the second comparison wraps.
        for life, age in ((100, 97280), (100, 97281), (1, 1023), (1, 1024), (1, 1025)):
            ts = 0x100000 - age
            yield case((eb,), [
                *lmac_base,
                (arena + 0x890, pack("<I", 0x100000)),
                (arena + 0x2000, pack("<IIII", life, 0, life, 0)),
                (eb + 32, pack("<I", ts)),
                (tx_ctrl, pack("<I", 0)),
                (tx_ctrl + 24, pack("<I", ts)),
            ])
        return
    if name in ("lmacDisableTransmit", "lmacStopTransmit"):
        for ac_i, valid, busy, has_eb, e26, f0, w_eb, q4 in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, eb, 0),
            (0, 0, 0, 1, 5, 0, eb, eb),
            (0, 0, 0, 1, 5, 0, eb, 0),
            (0, 1, 1, 1, 0, 0, 0, 0),
            (0, 1, 1, 1, 5, 0x00400000, eb, eb),
            (0, 1, 1, 1, 5, 0x00400000, eb, 0),
            (0, 1, 1, 1, 5, 0x00000000, 0, eb),
            (0, 1, 1, 1, 5, 0x00000000, 0, 0),
            (0, 1, 1, 1, 0, 0x00400000, eb, eb),
            (1, 0, 1, 1, 5, 0x00100000, eb, 0),
            (1, 1, 0, 1, 5, 0x00000000, 0, 0),
            (1, 1, 1, 0, 0, 0, eb, 0),
        ):
            yield case((ac_i,), [
                *lmac_base,
                (ac_arr + ac_i * 40 + 0, pack("<I", eb if has_eb else 0)),
                (ac_arr + ac_i * 40 + 18, bytes([busy])),
                (eb + 26, bytes([e26])),
                (arena + 0x20c0 + ac_i * 4, pack("<I", w_eb)),
                (tx_ctrl, pack("<I", f0)),
                (ptxrx + 4, pack("<I", q4)),
                (ptxrx + 40 + 4, pack("<I", q4)),
                (ptxrx + 48 + 4, pack("<I", q4)),
                (ptxrx + 80 + 4, pack("<I", q4)),
                (ptxrx + 96 + 4, pack("<I", q4)),
                (w39.RET_MAP["hal_mac_is_txq_valid"], pack("<I", valid)),
                (w39.RET_MAP["hal_mac_get_txq_state"], pack("<I", valid)),
            ])
        # A BAR (type 5) whose TX descriptor word 4 names queue 2: only
        # txq[2].ampdu (TxRxCxt + 0x94) holds an AMPDU, so the queue index shows.
        for ac_i, valid in ((0, 1), (0, 0), (1, 1)):
            yield case((ac_i,), [
                *lmac_base,
                (ac_arr + ac_i * 40 + 0, pack("<I", eb)),
                (ac_arr + ac_i * 40 + 18, bytes([1])),
                (eb + 26, bytes([5])),
                (tx_ctrl, pack("<I", 0)),
                (tx_ctrl + 16, pack("<I", 0x00200000)),
                (ptxrx + 0x94, pack("<I", ampdu)),
                (w39.RET_MAP["hal_mac_is_txq_valid"], pack("<I", valid)),
                (w39.RET_MAP["hal_mac_get_txq_state"], pack("<I", valid)),
            ])
        return
    if name in ("lmacProcessCollisions_task", "lmacProcessTxComplete", "lmacProcessTxTimeout",
                "lmac_stop_hw_txq", "is_lmac_idle"):
        for st, pmd, busy in (
            (0, 0, 0), (1, 0, 1), (0xff, 0x1000, 1), (0x1005, 0x6000, 1),
            (0x0005, 0x6000, 0), (0xf005, 0x3000, 0), (0x0001, 0x7000, 1),
        ):
            yield case((), [
                *lmac_base,
                (ac_arr + 18, bytes([busy])),
                (w39.RET_MAP["hal_mac_get_txq_state"], pack("<I", st)),
                (w39.RET_MAP["hal_mac_get_txq_pmd"], pack("<I", pmd)),
                (w39.RET_MAP["hal_mac_is_txq_valid"], pack("<I", st & 1)),
                (w39.RET_MAP["lmacIsIdle"], pack("<I", 0 if busy else 1)),
            ])
        if name == "lmacProcessTxComplete":
            # One transmitting AC per case (ACs 1..4, plus a transmitting slot 5
            # past LMAC_AC_NUM), PMD words with every status nibble, a nonzero
            # ack-SNR byte at bits 16..23 beside set bits 15 and 24, and bit 0
            # beside the 0xf000 GPIO test.
            for st, pmd in (
                (0x02, 0x01a50001), (0x04, 0x01a52000), (0x08, 0x01a54012), (0x10, 0x01a55000),
                (0x02, 0x01a51034), (0x20, 0x00000000), (0x24, 0x01a53000), (0x01, 0x0f5af000),
                (0x01, 0x00c30000),
            ):
                states = bytearray(6)
                for q in range(6):
                    if st & (1 << q):
                        states[q] = 1
                yield case((), [
                    *lmac_base,
                    *[(ac_arr + q * 40 + 18, bytes([states[q]])) for q in range(6)],
                    (w39.RET_MAP["hal_mac_get_txq_state"], pack("<I", st)),
                    (w39.RET_MAP["hal_mac_get_txq_pmd"], pack("<I", pmd)),
                ])
        return
    if name in ("lmacDiscardAgedMSDU", "lmacRecycleMPDU", "lmacDiscardMSDU"):
        eb2 = arena + 0x1280
        eb3 = arena + 0x1900
        for a1, a2, a3, f0, a29, chain, q32 in (
            (0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0x001000c0, 3, 1, eb2),
            (0, 1, 0xc0, 0x002000c0, 2, 2, 0),
            (1, 1, 0xc0, 0x080000c0, 4, 0, eb2),
            (1, 0, 0x40, 0x00000040, 1, 2, eb2),
            (0, 0, 0x40, 0x00000040, 1, 1, 0),
            (1, 1, 0x40, 0x00000080, 1, 2, 0),
            (0, 0, 0xc0, 0x00000080, 1, 2, eb2),
            (1, 0, 0, 0x00000000, 1, 1, 0),
            (1, 1, 0, 0x00000000, 1, 2, eb2),
        ):
            args = (ac_arr, eb, a2, a3) if name == "lmacDiscardMSDU" else (ac_arr, eb, a1)
            yield case(args, [
                *lmac_base,
                (ac_arr + 29, bytes([a29])),
                (ptxrx + 32, pack("<I", q32)),
                (eb + 40, pack("<I", eb2 if chain >= 1 else 0)),
                (eb2 + 40, pack("<II", eb3 if chain >= 2 else 0, tx_ctrl)),
                (eb3 + 40, pack("<II", 0, tx_ctrl)),
                (tx_ctrl, pack("<I", f0)),
                (w39.RET_MAP["ppDequeueTxQ"], pack("<I", eb if a1 else 0)),
                (w39.RET_MAP["trc_isTxAmpduOperational"], pack("<I", a2)),
            ])
        return
    if name == "lmacEndFrameExchangeSequence":
        eb2 = arena + 0x1280
        for a1, a2, a18, f0, c5, c6, c7, e26, a29, is_l, has_nxt, op, deq in (
            (0, 0, 6, 0x00000000, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 6, 0x00000000, 0, 8, 5, 0, 0, 0, 0, 0, 0),
            (0, 0, 6, 0x00000000, 0, 2, 5, 0, 0, 0, 0, 0, 0),
            (0, 0, 6, 0x00000000, 0, 2, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 6, 0x00200000, 5, 8, 5, 0, 3, 1, 1, 1, eb2),
            (0, 0, 6, 0x00400000, 0, 2, 5, 0, 2, 0, 1, 0, 0),
            (0, 0, 6, 0x001000c0, 5, 2, 1, 0, 4, 0, 0, 1, eb2),
            (1, 0, 5, 0x00080000, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 5, 0x00280000, 5, 0, 0, 5, 3, 1, 1, 1, eb2),
            (0, 0, 5, 0x000a0000, 0, 0, 0, 5, 3, 0, 0, 0, 0),
            (0, 0, 5, 0x000a0000, 0, 0, 0, 0, 3, 0, 0, 0, 0),
            (0, 0, 5, 0x00400000, 5, 0, 0, 0, 3, 0, 0, 1, 0),
            (0, 0, 5, 0x00400000, 5, 0, 0, 0, 3, 0, 0, 0, 0),
            (0, 0, 5, 0x00000000, 5, 0, 0, 0, 3, 0, 0, 0, 0),
            (0, 0, 1, 0x00000000, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0x00000000, 5, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 1, 1, 0x00400000, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0x00400000, 5, 0, 0, 0, 0, 1, 0, 0, 0),
            (1, 1, 1, 0x00400000, 5, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0x00400000, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 0x00000000, 5, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((ac_arr, a1, a2), [
                *lmac_base,
                (arena + 0x2000 + 43, bytes([1, 3])),
                (ac_arr + 18, bytes([a18])),
                (ac_arr + 29, bytes([a29])),
                (eb + 26, bytes([e26])),
                (eb + 40, pack("<I", eb2 if has_nxt else 0)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (tx_ctrl, pack("<I", f0) + bytes([0, c5, c6, c7])),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
                (w39.RET_MAP["trc_isTxAmpduOperational"], pack("<I", op)),
                (w39.RET_MAP["ppDequeueTxQ"], pack("<I", deq)),
            ])
        # Discriminating cases: a TXOP state on the retry path, attempts equal to
        # rts_short_ampdu (+44 = 3), retry counters equal to their limits (short 7,
        # long 4), word-0 bit 0 next to the BAR-retry bit, a nonzero TID nibble in
        # word 1 and nonzero attempts on the BlockAckReq and AMPDU paths.
        for a1, a2, a18, f0, w1, c5, c6, c7, e26, is_l, op in (
            (1, 1, 2, 0x00000000, 0x00, 0, 0, 0, 0, 0, 0),
            (1, 1, 6, 0x00000000, 0x00, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0x00400000, 0x00, 3, 0, 0, 0, 0, 0),
            (0, 0, 6, 0x00000001, 0x00, 0, 7, 0, 0, 0, 0),
            (0, 0, 6, 0x00000000, 0x00, 0, 6, 4, 0, 0, 0),
            (0, 0, 6, 0x00000000, 0x00, 0, 6, 3, 0, 0, 0),
            (0, 0, 5, 0x00080001, 0x35, 6, 0, 0, 0, 0, 0),
            (0, 0, 5, 0x00280000, 0x35, 6, 0, 0, 0, 0, 0),
            (0, 0, 5, 0x00400000, 0x3b, 6, 0, 0, 0, 0, 1),
            (0, 0, 5, 0x00400000, 0x3b, 6, 0, 0, 0, 0, 0),
        ):
            yield case((ac_arr, a1, a2), [
                *lmac_base,
                (arena + 0x2000 + 43, bytes([1, 3])),
                (ac_arr + 18, bytes([a18])),
                (eb + 26, bytes([e26])),
                (tx_ctrl, pack("<I", f0) + bytes([w1, c5, c6, c7])),
                (tx_ctrl + 16, pack("<I", 0x00500000)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
                (w39.RET_MAP["trc_isTxAmpduOperational"], pack("<I", op)),
                (w39.RET_MAP["hal_mac_tx_get_blockack"], pack("<I", 0x5a5a0123)),
            ])
        return
    if name == "lmacProcessTxopQComplete":
        eb2 = arena + 0x1280
        eb3 = arena + 0x1900
        eb4 = arena + 0x1980
        for pmd, f0, a28, has_nxt, q32 in (
            (0x00000000, 0x00000080, 0, 0, 0),
            (0x00000000, 0x00000000, 0, 0, 0),
            (0x00000000, 0x00000000, 2, 1, 0),
            (0x00000000, 0x00000000, 2, 1, eb4),
            (0x10000000, 0x00000000, 1, 1, 0),
            (0x20000000, 0x00000000, 2, 1, 0),
            (0x20000000, 0x00000000, 3, 1, 0),
        ):
            yield case((ac_arr, 0), [
                *lmac_base,
                (ac_arr + 28, bytes([a28])),
                (eb + 40, pack("<I", eb2 if has_nxt else 0)),
                (eb2 + 40, pack("<II", eb3 if has_nxt else 0, tx_ctrl)),
                (eb3 + 40, pack("<II", eb4 if has_nxt else 0, tx_ctrl)),
                (eb4 + 40, pack("<II", 0, tx_ctrl)),
                (tx_ctrl, pack("<I", f0)),
                (ptxrx + 32, pack("<I", q32)),
                (w39.RET_MAP["hal_mac_get_txq_pmd"], pack("<I", pmd)),
            ])
        # Word-0 bit 0 beside the bit-7 early return, and an odd TXOP queue
        # index in word 1 bits 7:4 for lmacReleaseTxopQueue().
        for f0, w1 in ((0x00000001, 0x10), (0x00000000, 0x30)):
            yield case((ac_arr, 0), [
                *lmac_base,
                (ac_arr + 28, bytes([2])),
                (eb + 40, pack("<I", eb2)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (tx_ctrl, pack("<II", f0, w1)),
                (w39.RET_MAP["hal_mac_get_txq_pmd"], pack("<I", 0)),
            ])
        return
    if name == "lmacRetryTxFrame":
        for a1, f0, a13, a15 in (
            (0, 0x00000000, 0, 0),
            (1, 0x00000000, 0, 0),
            (0, 0x00000000, 1, 0),
            (0, 0x00040040, 0, 1),
            (0, 0x00020000, 0, 0),
            (0, 0x00420000, 0, 0),
        ):
            yield case((ac_arr, a1), [
                *lmac_base,
                (ac_arr + 13, bytes([a13, 0, a15])),
                (tx_ctrl, pack("<I", f0)),
            ])
        # A set byte 14 next to the two cleared flags, and a duration copied into
        # a header without the 8-byte prefix.
        for f0, a14 in ((0x00040040, 1), (0x00000040, 1)):
            yield case((ac_arr, 0), [
                *lmac_base,
                (ac_arr + 13, bytes([0, a14, 1])),
                (tx_ctrl, pack("<I", f0) + bytes(6) + pack("<H", 0x1234)),
            ])
        return
    if name in ("lmacProcessShortRetryFail", "lmacProcessLongRetryFail"):
        eb2 = arena + 0x1280
        eb_tx = arena + 0x1900
        tx_ctrl2 = arena + 0x1980
        # Every case also runs with distinct lmacConfMib rts_long_ampdu (+43) and
        # rts_short_ampdu (+44); lmac_base sets both to 1.
        for (a1, a2, a3, a8, a11, a12, c6, c7, r_lim, is_l, aged, f0, has_nxt), rts in product((
            (0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 1, 6, 0, 0, 0, 0, 0, 0, 0, 0x00040000, 0),
            (0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0x00000002, 0),
            (0, 1, 1, 5, 3, 3, 2, 2, 0, 0, 0, 0, 1),
            (1, 0, 1, 5, 7, 4, 7, 4, 1, 1, 0, 0x00400100, 1),
            (1, 0, 1, 5, 7, 4, 7, 4, 1, 0, 0, 0x00000000, 0),
            (1, 1, 0, 2, 6, 3, 1, 1, 1, 0, 0, 0x00400100, 0),
            (0, 0, 0, 2, 7, 4, 1, 1, 0, 0, 1, 0x00040000, 0),
            (0, 0, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0x00440000, 1),
            (0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0x00400000, 1),
            (0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0x00200000, 1),
            (0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0x10000000, 0),
            (0, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0x00000000, 1),
            (1, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0x00000000, 0),
            (0, 0, 1, 2, 0, 0, 7, 4, 0, 0, 0, 0x00400100, 0),
            (0, 0, 1, 2, 0, 0, 0, 0, 1, 0, 0, 0x00200000, 0),
            (0, 0, 0, 2, 0, 0, 0, 0, 1, 1, 0, 0x00200000, 0),
            (0, 1, 1, 2, 0, 0, 0, 0, 1, 1, 0, 0x00200000, 0),
        ), (b"\x01\x01", b"\x03\x09")):
            args = (ac_arr, a1, a2, a3) if name == "lmacProcessShortRetryFail" else (ac_arr, a1, a2)
            yield case(args, [
                *lmac_base,
                (arena + 0x2000 + 43, rts),
                (arena + 0x2080, pack("<I", eb_tx)),
                (eb_tx, b"\x00" * 48),
                (eb_tx + 4, pack("<II", arena + 0x13c0, hdr)),
                (eb_tx + 40, pack("<II", eb2 if has_nxt else 0, tx_ctrl2)),
                (tx_ctrl2, pack("<I", f0) + bytes([0, 0, c6, c7])),
                (ac_arr + 8, bytes([a8, 1, 5, a11, a12])),
                (eb + 40, pack("<I", eb2 if has_nxt else 0)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (eb2 + 4, pack("<II", arena + 0x13c0, hdr)),
                (tx_ctrl, pack("<I", f0) + bytes([0, 0, c6, c7])),
                (w39.RET_MAP["rcReachRetryLimit"], pack("<I", r_lim)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
                (w39.RET_MAP["lmacMSDUAged"], pack("<I", aged)),
            ])
        # Boundaries: AC state TXOP (2) and an unexpected state (5), the
        # contention window already at cw_max (5), and a retry counter that
        # reaches its limit (long 4, short 7) exactly on this failure.
        for a18, a8, a11, a12, c6, c7 in (
            (2, 2, 0, 0, 0, 0), (5, 2, 0, 0, 0, 0), (1, 5, 0, 0, 0, 0),
            (1, 2, 0, 0, 6, 3), (1, 2, 0, 0, 5, 2),
        ):
            args = (ac_arr, 0, 0, 0) if name == "lmacProcessShortRetryFail" else (ac_arr, 0, 0)
            yield case(args, [
                *lmac_base,
                (ac_arr + 8, bytes([a8, 1, 5, a11, a12])),
                (ac_arr + 18, bytes([a18])),
                (tx_ctrl, pack("<I", 0) + bytes([0, 0, c6, c7])),
                (w39.RET_MAP["rcReachRetryLimit"], pack("<I", 0)),
                (w39.RET_MAP["lmacMSDUAged"], pack("<I", 0)),
            ])
        # An AMPDU chain whose second MPDU has its own data descriptor and
        # header, so marking the Retry bit in every MPDU shows; and word-0
        # bit 0 alone, beside the bits the retry paths test.
        eb2 = arena + 0x1280
        desc2 = arena + 0x13d0
        hdr2 = arena + 0x1440
        for f0, has_nxt, a3 in ((0x00400000, 1, 1), (0x00400000, 1, 0), (0x00000001, 0, 1),
                                (0x00000001, 0, 0), (0x00400001, 0, 0)):
            args = (ac_arr, 0, 0, a3) if name == "lmacProcessShortRetryFail" else (ac_arr, 0, 0)
            yield case(args, [
                *lmac_base,
                (tx_ctrl, pack("<II", f0, 0)),
                (eb + 40, pack("<I", eb2 if has_nxt else 0)),
                (eb2, b"\x00" * 48),
                (eb2 + 4, pack("<II", desc2, desc2)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (desc2 + 4, pack("<I", hdr2)),
                (hdr2, b"\x00" * 32),
                (w39.RET_MAP["rcReachRetryLimit"], pack("<I", 0)),
                (w39.RET_MAP["lmacMSDUAged"], pack("<I", 0)),
            ])
        # An aggregate (bits 22 and 8) that has reached its retry limit.
        for f0 in (0x00400100, 0x00400101, 0x00400000):
            args = (ac_arr, 0, 0, 0) if name == "lmacProcessShortRetryFail" else (ac_arr, 0, 0)
            yield case(args, [
                *lmac_base,
                (tx_ctrl, pack("<II", f0, 0)),
                (w39.RET_MAP["rcReachRetryLimit"], pack("<I", 1)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", 0)),
            ])
        return
    if name == "lmacSetTxFrame":
        eb2 = arena + 0x1280
        # Domain (C3 snowball 07 audit, strength/AUDIT.md): lmacConfMib +0/+4/+8/+12/+16 hold
        # lmacInit's 1536/1024/1024/512/512, with +8 = 768 or 1280 and +16 = 512 after
        # ieee80211_mesh_quick_init (esp_wifi_internal_set_msdu_lifetime's only caller). Cases with
        # a1 != 0 (the only caller, lmacTxFrame, passes 0) or mib+46 set (only the uncalled
        # esp_wifi_set_11b_tx_plcp writes it) are labelled beyond-domain. g_mesh_is_started set is in
        # domain (libpp gap audit, snowball 08: ieee80211_mesh_quick_init stores it through its
        # section anchor; review 09's lemma M is withdrawn), but mesh_quick_init also calls
        # esp_wifi_internal_set_msdu_lifetime, so mesh set with mib+8 still 1024 is labelled.
        import domain_label

        def mib(l8=1024):
            return (arena + 0x2000, pack("<IIIII", 1536, 1024, l8, 512, 512))

        def dom(item, a1, mesh, m46, l8):
            why = [w for w, bad in (("a1 != 0: lmacTxFrame passes 0", a1),
                                    ("g_mesh_is_started set but lmacConfMib+8 not set by mesh_quick_init", mesh and l8 == 1024),
                                    ("lmacConfMib+46 set: its only writer has no caller", m46)) if bad]
            return (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        for a1, f0, a12, a24, a28, c12, m45, m46, mesh, req, dur, q0, has_trc, t130, life, has_nxt, t24 in (
            (0, 0x00000000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
            (0, 0x00000000, 0, 0, 0, 20, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0x100000),
            (0, 0x00000000, 0, 100, 0, 2, 5, 1, 0, 1, 500, 0, 1, 1, 0, 0, 0),
            (0, 0x000000c0, 0, 0, 0, 6, 5, 1, 1, 1, 500, 0, 1, 1, 10, 0, 0x100000),
            (1, 0x004400c0, 0, 100, 0, 2, 5, 1, 1, 1, 500, 0, 1, 1, 10, 1, 0),
            (0, 0x00000080, 0, 100, 0, 2, 0, 1, 0, 1, 500, 0, 1, 1, 10, 1, 0),
            (0, 0x00000080, 0, 100, 1, 6, 0, 1, 0, 1, 0, 0, 1, 1, 1000, 0, 0xff000),
            (0, 0x00000008, 0, 100, 0, 20, 5, 0, 0, 1, 500, 0, 1, 1, 0, 0, 0),
            (0, 0x00000008, 0, 100, 0, 2, 5, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0),
            (0, 0x00000008, 0, 100, 0, 2, 5, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0),
            (0, 0x00000008, 0, 100, 0, 2, 5, 1, 0, 1, 500, 1, 1, 1, 0, 0, 0),
            (0, 0x00000402, 0, 100, 0, 2, 5, 1, 0, 1, 500, 0, 1, 1, 0, 0, 0),
            (0, 0x00400008, 0, 100, 0, 2, 5, 1, 0, 1, 500, 0, 1, 1, 1000, 0, 0xff000),
            (0, 0x00000008, 0, 100, 0, 2, 5, 1, 0, 1, 500, 0, 0, 1, 0, 0, 0),
            (0, 0x00000008, 0, 100, 0, 2, 5, 1, 0, 1, 500, 0, 1, 0, 0, 0, 0),
            (0, 0x00000008, 0x0100, 100, 0, 2, 5, 1, 1, 1, 500, 0, 1, 1, 1000, 0, 0xff000),
            (0, 0x00000000, 0, 100, 1, 2, 5, 1, 1, 1, 500, 0, 1, 1, 10, 0, 0x100000),
            # trc NULL (eb+36 == 0) on the TXOP-request path, in domain (mib+46 clear): 0x148 -> 0x19a.
            (0, 0x00000008, 0, 100, 0, 2, 5, 0, 0, 1, 500, 0, 0, 1, 0, 0, 0),
        ):
            yield dom(case((ac_arr, a1), [
                *lmac_base,
                (arena + 0x3be4, bytes([mesh])),
                mib({0: 1024, 10: 768, 1000: 1280}[life]),
                (arena + 0x2000 + 45, bytes([m45, m46])),
                (ac_arr + 12, pack("<I", a12)),
                (ac_arr + 24, pack("<H", a24)),
                (ac_arr + 28, bytes([a28])),
                (eb + 36, pack("<II", trc_p if has_trc else 0, eb2 if has_nxt else 0)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (ptxrx + 48, bytes([q0])),
                (trc_p + 130, bytes([t130])),
                (tx_ctrl, pack("<I", f0)),
                (tx_ctrl + 12, bytes([c12])),
                (tx_ctrl + 24, pack("<I", t24)),
                (w39.RET_MAP["lmacRequestTxopQueue"], pack("<I", req)),
                (w39.RET_MAP["ppCalTxopDur"], pack("<I", dur)),
            ]), a1, mesh, m46, {0: 1024, 10: 768, 1000: 1280}[life])
        # Boundary and field-placement cases. Defaults reach the TXOP request
        # (ac+12 clear, ac+24 != 0, ac+28 == 0, queue byte 0, flags & 0x40088 == 8,
        # peer byte 130 == 1). Unlike the cases above, the descriptor carries a
        # distinct duration (desc+9..11), the two MSDU lifetimes differ, and the
        # frame's duration field starts at a marker, so each write is visible.
        eb3 = arena + 0x1980
        eb4 = arena + 0x19c0
        eb_alt = arena + 0x1a00
        now = 0x100000

        def stf(a1=0, f0=0x00000008, a12=0, a24=100, a28=0, c12=2, m45=0, m46=0, mesh=0,
                req=1, dur=5, q0=0, t130=1, life1=1024, t24=now, desc4=0x80,
                desc16=0, chain=0, ac27=0, ac29=0, slots=(), wait1=False):
            writes = [
                *lmac_base,
                (arena + 0x890, pack("<I", now)),
                (arena + 0x3be4, bytes([mesh])),
                mib(life1),
                (arena + 0x2000 + 45, bytes([m45, m46])),
                (ac_arr + 12, pack("<I", a12)),
                (ac_arr + 24, pack("<H", a24)),
                (ac_arr + 27, bytes([ac27, a28, ac29])),
                (eb + 36, pack("<II", trc_p, eb2 if chain else 0)),
                (eb2, b"\x00" * 48),
                (eb2 + 40, pack("<I", eb3 if chain > 1 else 0)),
                (eb3, b"\x00" * 48),
                (eb3 + 40, pack("<I", eb4 if chain > 2 else 0)),
                (eb4, b"\x00" * 48),
                # Every per-queue busy byte pTxRx + 48 * (index + 1) starts clear
                # (the arena fill is not zero past ptxrx + 256).
                *[(ptxrx + 48 * k, b"\x00") for k in range(1, 17)],
                (ptxrx + 48, bytes([q0])),
                *[(ptxrx + off, b"\x01") for off in slots],
                (trc_p + 130, bytes([t130])),
                (tx_ctrl, pack("<II", f0, desc4)),
                (tx_ctrl + 8, bytes([0, 0x56]) + pack("<H", 0x1234) + bytes([c12])),
                (tx_ctrl + 16, pack("<I", desc16)),
                (tx_ctrl + 24, pack("<I", t24 & 0xffffffff)),
                (hdr, pack("<HHHHHH", 0xa5a5, 0xbeef, 0xc3c3, 0xd4d4, 0xe5e5, 0xf6f6)),
                (w39.RET_MAP["lmacRequestTxopQueue"], pack("<I", req)),
                (w39.RET_MAP["ppCalTxopDur"], pack("<I", dur)),
            ]
            if wait1:
                # our_wait_eb[1] (and ac[0]) name a second, fully formed buffer,
                # so reading the wrong slot shows up as a different eb argument.
                writes += [
                    (eb_alt, b"\x00" * 48),
                    (eb_alt + 4, pack("<I", arena + 0x13c0)),
                    (eb_alt + 36, pack("<III", trc_p, 0, tx_ctrl)),
                    (arena + 0x20c0 + 4, pack("<I", eb_alt)),
                    (ac_arr, pack("<I", eb_alt)),
                ]
            return dom(case((ac_arr, a1), writes), a1, mesh, m46, life1)

        # Wait-queue head is our_wait_eb[0], not [1] or ac[0].
        yield stf(a1=1)
        yield stf(a1=1, wait1=True)
        yield stf(a1=0, wait1=True)
        # Bit 0 beside the masks for the +8 header shift, AMPDU and the 0x80 count
        # branch; c12 = 20 rewrites the duration, c12 = 2 leaves it.
        yield stf(f0=0x00000001, a28=5, c12=20)
        yield stf(f0=0x00000001, a28=5, c12=2)
        yield stf(f0=0x00400001, c12=2)
        yield stf(f0=0x00440000, c12=2)
        # The 0x80 branch: bit 0 beside 0x40, chains of 1 and 3 with ac+27/ac+29 set.
        yield stf(f0=0x00000081, chain=1, a28=9)
        yield stf(f0=0x00000080, chain=3, a28=9, ac27=0x10, ac29=0x20)
        yield stf(f0=0x000000c0, chain=3, a28=9, ac27=0x10, ac29=0x20)
        # ac+12 bit 0; ac+24 = 0x0100 and 1; ac+27/ac+29 beside ac+28.
        yield stf(a12=0x00000001, a24=0, c12=20)
        yield stf(a12=0x00000001)
        yield stf(a24=0x0100)
        yield stf(a24=1)
        yield stf(ac27=1)
        yield stf(ac29=1)
        # Flag bit 0 / bit 1 beside the 0x402 and 0x40088 masks.
        yield stf(f0=0x00000009)
        yield stf(f0=0x0000000a)
        # Odd TXOP queue (desc+4 bits 4..7) for request and release.
        yield stf(desc4=0x35)
        yield stf(desc4=0x35, dur=0)
        yield stf(desc4=0xf5, dur=0)
        # Queue index from desc+16 bits 20..23: index 5 (slot 288) is clear and the
        # slots a misplaced field would read (48, 144, 240, 528) are busy.
        yield stf(desc16=0x00500000, slots=(48, 144, 240, 528))
        yield stf(desc16=0x00500000, slots=(48, 144, 240, 528, 288))
        yield stf(desc16=0x0fa00000, slots=(48, 96, 336))
        # Duration-rewrite rate window (uint8)(c12 - 16) <= 15 at its edges.
        for c12 in (15, 16, 31, 32):
            yield stf(a24=0, c12=c12)
        # 11b rate adjustment (mib+46 enable, mib+45 mode): mode 1 (rate - 4 <= 3) and mode 0 (rate - 1 <= 2) at
        # the window edges; with mesh on the a2 leftover reaches the timeout call.
        for mode, rates in ((1, (3, 4, 7, 8)), (0, (0, 1, 3, 4))):
            for c12 in rates:
                for mesh in (0, 1):
                    yield stf(f0=0x00000080, m45=mode, m46=1, c12=c12, mesh=mesh)
        # Non-mesh lifetime: AMPDU picks msdu_lifetime[0]; bit 30 / bit 0 beside it.
        for f0 in (0x00400000, 0x40000000, 0x00000001, 0x00000080):
            yield stf(f0=f0)
        # remaining == lifetime (stamp == now), remaining < 1024, == 1024, wrapped.
        yield stf(f0=0x80, t24=now)
        yield stf(f0=0x80, t24=now - (1024 << 10) + 500)
        yield stf(f0=0x80, t24=now - (1024 << 10) + 1024)
        yield stf(f0=0x80, t24=now - (1024 << 10) - 1)
        # In-domain witnesses (C3 snowball 07 audit) for arms whose earlier cases are labelled:
        # ac+12 & 0xff00ff00 set (0xfc), lmacRequestTxopQueue returning 0 (0x162), peer byte 130 not
        # 1 (0x150), all with mesh 0, a1 0 and mib+46 clear.
        yield stf(a12=0x0100)
        yield stf(req=0)
        yield stf(t130=0)
        # Mesh lifetime uses msdu_lifetime[1].
        yield stf(f0=0x80, mesh=1, t24=now - (500 << 10))
        yield stf(f0=0x80, mesh=1, t24=now - (1024 << 10))
        yield stf(f0=0x80, mesh=1, t24=now - (1025 << 10))
        # In-domain mesh witnesses (lemma M withdrawn): g_mesh_is_started set with the mib+8 value
        # ieee80211_mesh_quick_init leaves (768 or 1280); elapsed inside and past the lifetime, so
        # 0xa2 falls through and 0xb2 goes both ways.
        for life1 in (768, 1280):
            yield stf(f0=0x80, mesh=1, life1=life1, t24=now - (500 << 10))
            yield stf(f0=0x80, mesh=1, life1=life1, t24=now - ((life1 + 1) << 10))
        # Audit A-1222-full (DOUBT, the snowball 07 audit-A L3 item): descriptor word1 with a TID/AC
        # pair ieee80211_set_tx_desc writes (TID 0 -> AC 2, TID 1 -> AC 3), for the TXOP-request
        # result (0x162) and the TXOP-duration count (0x17e) both ways. Appended last.
        yield stf(desc4=0x20)
        yield stf(desc4=0x20, req=0)
        yield stf(desc4=0x31, dur=0)
        return
    if name == "lmacTxFrame":
        for ac_i, busy, offch, f0, a8, a9, is_l, c5, m42 in (
            (0, 0, 0, 0x00000000, 5, 2, 0, 0, 3),
            (0, 0, 1, 0x00010000, 5, 2, 0, 0, 3),
            (0, 0, 0, 0x00010000, 5, 2, 0, 0, 3),
            (0, 0, 0, 0x00410000, 5, 2, 0, 0, 3),
            (0, 4, 0, 0x00000000, 5, 2, 0, 0, 3),
            (0, 3, 0, 0x00003000, 2, 5, 1, 5, 3),
            (0, 3, 0, 0x00001000, 5, 2, 0, 5, 3),
            (0, 3, 0, 0x00001000, 5, 2, 0, 1, 3),
            (0, 1, 0, 0x00401000, 5, 2, 0, 5, 3),
            (0, 0, 0, 0x00000002, 5, 2, 1, 1, 3),
            (1, 0, 0, 0x20000000, 5, 2, 0, 5, 3),
            (1, 0, 0, 0x00000000, 5, 2, 0, 0, 3),
        ):
            yield case((eb, ac_i), [
                *lmac_base,
                (ac_arr + ac_i * 40 + 8, bytes([a8, a9])),
                (ac_arr + ac_i * 40 + 18, bytes([busy])),
                (arena + 0x2000 + 42, bytes([m42])),
                (tx_ctrl, pack("<I", f0) + bytes([0, c5, 0, 0])),
                (w39.RET_MAP["lmac_offchan_in_progress"], pack("<I", offch)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
            ])
        # Second table: flag words with neighbouring bits set, a nonzero
        # tx-count bucket byte (desc + 4), distinct bytes at desc + 6 and
        # desc + 7, retry counts at and around rts_mpdu_retry, contention
        # windows on both sides of (and equal to) 2 * cw_min < cw_current,
        # shifts of 32 or more, and a nonzero hal_random so the backoff mask
        # is observable.
        for ac_i, busy, offch, f0, a8, a9, is_l, b4, c5, b6, b7, m42, rnd in (
            (0, 0, 0, 0x00000001, 5, 2, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00010001, 5, 2, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00002000, 5, 2, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00002001, 5, 2, 0, 0x37, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00002002, 5, 2, 0, 0xf1, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00001000, 5, 2, 1, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00001001, 5, 2, 1, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 3, 0, 0x00000000, 5, 2, 0, 0x5a, 5, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 3, 0, 0x00000001, 5, 2, 0, 0x5a, 5, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 3, 0, 0x00001000, 5, 2, 0, 0x5a, 3, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 3, 0, 0x00001000, 5, 2, 0, 0x5a, 2, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 3, 0, 0x00001001, 5, 2, 0, 0x5a, 5, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00000000, 4, 2, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00000000, 5, 3, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xdeadbeef),
            (0, 0, 0, 0x00000000, 10, 2, 0, 0x5a, 0, 0x5a, 0x33, 3, 0xffffffff),
            (0, 0, 0, 0x00000000, 10, 2, 1, 0x5a, 0, 0x5a, 0x33, 3, 0xffffffff),
            (0, 0, 0, 0x00000000, 33, 20, 0, 0xa5, 0, 0x5a, 0x33, 3, 0x12345678),
            (1, 0, 0, 0x00000000, 40, 18, 0, 0xc3, 0, 0x5a, 0x33, 3, 0x87654321),
        ):
            yield case((eb, ac_i), [
                *lmac_base,
                (ac_arr + ac_i * 40 + 8, bytes([a8, a9])),
                (ac_arr + ac_i * 40 + 18, bytes([busy])),
                (arena + 0x2000 + 42, bytes([m42])),
                (tx_ctrl, pack("<I", f0) + bytes([b4, c5, b6, b7])),
                (w39.RET_MAP["lmac_offchan_in_progress"], pack("<I", offch)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_l)),
                (w39.RET_MAP["hal_random"], pack("<I", rnd)),
            ])
        return
    if name in ("lmacEndRetryAMPDUFail",
                "lmacProcessTxopSuccess", "lmacTxDone",
                "lmacProcessTBSuccess", "lmacProcessTxSuccess", "lmacProcessCtsTimeout",
                "lmacProcessCollision", "lmacProcessAckTimeout", "lmacProcessTxRtsError",
                "lmacProcessTxError"):
        eb2 = arena + 0x1280
        for ac_i, a2, a3, f0, r_lim, is_long, offch, a29, a13, a15, has_nxt, mcfg64 in (
            (0, 0, 0, 0x00000000, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0x0000044a, 0, 0, 0, 0, 1, 0, 1, 8),
            (0, 2, 1, 0x00400008, 1, 1, 0, 3, 0, 1, 1, 0),
            (1, 3, 1, 0x00100100, 0, 1, 1, 2, 0, 0, 0, 8),
            (1, 2, 0, 0x00100100, 1, 1, 0, 2, 0, 0, 0, 0),
            (1, 6, 0, 0x00200240, 1, 0, 0, 4, 0, 1, 1, 8),
            (1, 192, 1, 0x08040080, 0, 0, 1, 0, 0, 0, 0, 0),
            (1, 192, 0, 0x00040000, 1, 0, 0, 0, 0, 0, 0, 8),
            (10, 1, 0, 0x00040000, 0, 0, 1, 0, 0, 0, 0, 0),
            (0, 0x00300000, 1, 0x00000000, 0, 0, 0, 3, 0, 0, 1, 8),
            (0, 0x00100000, 0, 0x00000080, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            if name == "lmacEndRetryAMPDUFail":
                args = (ac_arr, eb)
            elif name == "lmacProcessTxRtsError":
                args = (a2, ac_i, a3)
            elif name == "lmacProcessTxError":
                args = (ac_i, a2, a3)
            elif name == "lmacTxDone":
                args = (eb, a2)
            else:
                args = (ac_i, a2)
            yield case(args, [
                *lmac_base,
                (arena + 0x3740 + 64, pack("<I", mcfg64)),
                (ac_arr + (ac_i if ac_i < 12 else 0) * 40 + 13, bytes([a13, 0, a15])),
                (ac_arr + (ac_i if ac_i < 12 else 0) * 40 + 28, bytes([2, a29])),
                (ac_arr + 8 * 40 + 28, bytes([2, a29])),
                (ac_arr + (ac_i if ac_i < 12 else 0) * 40 + 32, pack("<I", eb2 if has_nxt else 0)),
                (eb + 40, pack("<I", eb2 if has_nxt else 0)),
                (eb2 + 40, pack("<II", 0, tx_ctrl)),
                (tx_ctrl, pack("<I", f0)),
                (w39.RET_MAP["rcReachRetryLimit"], pack("<I", r_lim)),
                (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_long)),
                (w39.RET_MAP["lmac_offchan_in_progress"], pack("<I", offch)),
                (w39.RET_MAP["hal_mac_tx_get_blockack"], pack("<I", a2)),
                (w39.RET_MAP["ppCalTxopDur"], pack("<I", 1000 if a2 else 0)),
                (w39.RET_MAP["lmacRequestTxopQueue"], pack("<I", a2 & 1)),
                (w39.RET_MAP["ppDequeueTxQ"], pack("<I", eb if a2 else 0)),
                (w39.RET_MAP["lmacProcessTxopQComplete"], pack("<I", a2 & 1)),
                (w39.RET_MAP["ppRecycleAmpdu"], pack("<I", a2 & 1)),
                (w39.RET_MAP["ppDirectRecycleAmpdu"], pack("<I", a2 & 1)),
                (w39.RET_MAP["trc_isTxAmpduOperational"], pack("<I", a3)),
            ])
        if name == "lmacProcessCtsTimeout":
            # Queue 10 with our_tx_eb[1] a different frame and AC nibbles with
            # bit 0 set, so only our_tx_eb[0]'s descriptor nibble picks the AC.
            tx_ctrl2 = arena + 0x1a00
            for nib, st in ((1, 1), (3, 2), (0, 1), (4, 2)):
                yield case((10, 0x55), [
                    *lmac_base,
                    (ac_arr + nib * 40 + 18, bytes([st])),
                    (arena + 0x2084, pack("<I", eb2)),
                    (eb2 + 44, pack("<I", tx_ctrl2)),
                    (tx_ctrl2, pack("<II", 0, 0x00000020)),
                    (tx_ctrl + 4, pack("<I", (nib << 4) | 0x0000ff0e)),
                ])
        if name == "lmacProcessTxSuccess":
            # Distinct cw/retry bytes, flag words that take each reset path or sit
            # one bit off a mask, and both lmacIsLongFrame answers, per AC.
            for ac, status, f0, is_long in (
                (0, 0x5a, 0x00000100, 0), (0, 0x5a, 0x00000000, 0), (1, 0x5b, 0x00000001, 0),
                (1, 0x5c, 0x00000002, 1), (2, 0x5d, 0x00000400, 0), (2, 0x5e, 0x00000402, 1),
                (3, 0x5f, 0x00400001, 0), (3, 0x60, 0x00480000, 1), (4, 0x61, 0x00000101, 1),
            ):
                yield case((ac, status), [
                    *lmac_base,
                    (ac_arr + ac * 40 + 8, bytes([0x11, 0x22, 0x33, 0x44, 0x55])),
                    (ac_arr + ac * 40 + 18, bytes([2])),
                    (ac_arr + ac * 40 + 29, bytes([0xff])),
                    (tx_ctrl, pack("<I", f0)),
                    (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_long)),
                ])
        if name == "lmacProcessTxopSuccess":
            # Distinct cw/retry bytes in a TXOP-state AC, flag words that take each
            # reset path or sit one bit off a mask, both lmacIsLongFrame answers,
            # and queue 10 with our_tx_eb[1] a different frame (other descriptor
            # and AC nibble) so only our_tx_eb[0] selects the AC and the flags.
            tx_ctrl2 = arena + 0x1a00
            for queue, status, f0, is_long, nib in (
                (0, 0x5a, 0x00000100, 0, 0), (0, 0x5a, 0x00000000, 0, 0), (0, 0x5b, 0x00000001, 0, 0),
                (0, 0x5c, 0x00000002, 1, 0), (1, 0x5d, 0x00000400, 0, 0), (1, 0x5e, 0x00000402, 1, 0),
                (0, 0x5f, 0x00400001, 0, 0), (2, 0x60, 0x00480000, 1, 0), (4, 0x61, 0x00000101, 1, 0),
                (10, 0x62, 0x00000100, 0, 1), (10, 0x63, 0x00000000, 1, 3),
            ):
                ac = queue if queue < 5 else nib
                yield case((queue, status), [
                    *lmac_base,
                    (ac_arr + ac * 40 + 8, bytes([0x11, 0x22, 0x33, 0x44, 0x55])),
                    (ac_arr + ac * 40 + 18, bytes([2])),
                    (arena + 0x2084, pack("<I", eb2)),
                    (eb2 + 44, pack("<I", tx_ctrl2)),
                    (tx_ctrl2, pack("<II", 0x00000402, 0x00000040)),
                    (tx_ctrl, pack("<I", f0)),
                    (tx_ctrl + 4, pack("<I", (nib << 4) | 0x0000ff0e)),
                    (w39.RET_MAP["lmacIsLongFrame"], pack("<I", is_long)),
                ])
        if name == "lmacProcessAckTimeout":
            # A separate our_tx_eb[0] frame with its own descriptor, so the
            # status selection shows; TXOP queues that do and do not complete;
            # word-0 bit 8 (long frame) next to bit 0; distinct cw_min and retry
            # counters; queue 10 with an AC in its word 1; and AC 5, one past
            # the last valid one.
            eb_tx = arena + 0x1900
            tx_ctrl2 = arena + 0x1980
            for q, st, txopq, txop_ret, f0, f0_tx, w1_tx in (
                (0, 0, 0, 1, 0x100, 0x000, 0x00),
                (0, 0, 0, 0, 0x100, 0x000, 0x00),
                (0, 1, 0, 1, 0x000, 0x100, 0x00),
                (1, 0, 1, 1, 0x001, 0x100, 0x00),
                (1, 0, 1, 0, 0x001, 0x100, 0x00),
                (2, 1, 3, 1, 0x100, 0x001, 0x00),
                (3, 0, 2, 1, 0x101, 0x000, 0x00),
                (10, 1, 0, 1, 0x000, 0x100, 0x30),
                (5, 0, 3, 0, 0x000, 0x000, 0x00),
            ):
                ac_i = q if q != 10 else (w1_tx >> 4) & 15
                yield case((q, st), [
                    *lmac_base,
                    (ac_arr + ac_i * 40 + 8, bytes([6, 2, 9, 3, 4])),
                    (ac_arr + ac_i * 40 + 29, bytes([txopq])),
                    (arena + 0x2080, pack("<I", eb_tx)),
                    (eb_tx, b"\x00" * 48),
                    (eb_tx + 40, pack("<II", 0, tx_ctrl2)),
                    (tx_ctrl2, pack("<II", f0_tx, w1_tx)),
                    (tx_ctrl, pack("<II", f0, 0)),
                    (w39.RET_MAP["lmacProcessTxopQComplete"], pack("<I", txop_ret)),
                ])
        if name == "lmacEndRetryAMPDUFail":
            # A nonzero TID nibble in word 1, a queue in word 4 and a sequence
            # control in the 802.11 header, with and without the 8-byte prefix.
            for f0, op in ((0x00000000, 1), (0x00040000, 1), (0x00000000, 0)):
                yield case((ac_arr, eb), [
                    *lmac_base,
                    (tx_ctrl, pack("<I", f0) + bytes([0x37, 0, 0, 0])),
                    (tx_ctrl + 16, pack("<I", 0x00900000)),
                    (hdr + 22, pack("<H", 0x1235)),
                    (hdr + 30, pack("<H", 0x2468)),
                    (w39.RET_MAP["trc_isTxAmpduOperational"], pack("<I", op)),
                ])
        if name == "lmacTxDone":
            # Odd access categories in TX descriptor word 1 bits 7:4, so the AC
            # passed to lmacIsIdle()/ppProcessTxQ() and the TXOP check shows bit 0.
            for word1, a29, f0 in ((0x10, 3, 0x40), (0x30, 1, 0), (0x50, 3, 0x40)):
                ac_i = (word1 >> 4) & 15
                yield case((eb, 1), [
                    *lmac_base,
                    (ac_arr + ac_i * 40 + 28, bytes([2, a29])),
                    (tx_ctrl, pack("<II", f0, word1)),
                    (w39.RET_MAP["lmacIsIdle"], pack("<I", 1)),
                ])
        return
    return FALLTHROUGH
