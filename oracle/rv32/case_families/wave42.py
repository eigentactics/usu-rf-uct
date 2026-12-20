# SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
"""Fixture cases for family 'wave42', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave42_callbacks as w42
    osi_tbl = arena + 0x2800
    bof_tbl = arena + 0x2a00
    mqf_tbl = arena + 0x2a80
    g_pm = arena + 0x2000
    g_pm_cfg = arena + 0x2280
    buf0 = arena + 0x1000
    buf1 = arena + 0x1200
    buf2 = arena + 0x1400
    osi_writes = [(arena + 0x840, pack("<I", osi_tbl))]
    for slot in (0, 4, 8, 12, 16, 20, 24, 28, 36, 40, 44, 48, 52, 56, 60, 64, 68, 120, 152, 156, 176, 228, 232, 236, 240, 248, 252, 264, 328, 360, 392, 400, 404, 408, 412, 428, 432, 436, 440, 444, 448, 452):
        osi_writes.append((osi_tbl + slot, pack("<I", w42.ADDR_MAP[f"osi_slot_{slot}"])))
    bof_writes = [(arena + 0x2440, pack("<I", bof_tbl))]
    for slot in range(0, 56, 4):
        bof_writes.append((bof_tbl + slot, pack("<I", w42.ADDR_MAP[f"bof_slot_{slot}"])))
    mqf_writes = [(arena + 0x3b00 + s, pack("<I", w42.ADDR_MAP[f"mqf_slot_{s}"])) for s in (0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 52, 120, 128, 132, 136, 140, 148)]
    pm_cfg_retail = bytes.fromhex("0000010040420f00b80b0000ac0d0000dc050000a8610000102700008096980050c300008813000000000000e0010000900100000000000020a107000019030000000000983a00001e000001")
    pm_base = [
        *osi_writes,
        *bof_writes,
        *mqf_writes,
        (arena + 0x890, pack("<I", 0x00010000)),
        (g_pm, b"\x00" * 584),
        (g_pm_cfg, pm_cfg_retail),
        (arena + 0x22d0, b"\x00" * 20),   # beacon_monitor_data_0
        (arena + 0x22e8, b"\x00" * 8),    # beacon_monitor_tbtt_time_1
        (arena + 0x22f0, pack("<III", w42.ADDR_MAP["cb_offchan_ready"], buf2, w42.ADDR_MAP["cb_tx_null"])),
        (arena + 0x2300, b"\x00" * 128),  # g_pm_cnt
        (arena + 0x2400, b"\x00" * 56),   # wDevCtrl
        (arena + 0x367c, b"\x00"),        # g_mesh_is_root
        (arena + 0x3be4, b"\x00"),        # g_mesh_is_started
        (arena + 0x3be8, b"\x00"),        # g_mesh_init_ps_type
        (buf0, b"\x00" * 256),
        (buf0 + 4, pack("<I", buf1)),
        (buf0 + 16, pack("<I", buf1)),
        (buf0 + 44, pack("<I", buf1)),
        (buf1, b"\x00" * 256),
        (buf2, b"\x00" * 256),
        (ic, b"\x00" * 256),
    ]
    if name == "pm_parse_beacon":
        for b0, b1, b2, b3, b4, interval, g17, g52, o400, g15, g11, g19, g469, g36, tbtt_cnt in (
            (0, 0, 0, 0, 0, 0, 0, 102400, 0, 0, 1, 0, 0, 0, 0),
            (5, 4, 0, 0, 0, 0, 1, 102400, 0, 0, 1, 0, 0, 0, 0),
            (5, 4, 0, 1, 0, 100, 0, 102400, 1, 1, 0, 0, 0, 0, 0),
            (5, 4, 0, 1, 0, 100, 0, 102400, 1, 0, 2, 0, 0, 0, 0),
            (5, 4, 0, 1, 0, 100, 0, 102400, 0, 1, 2, 0, 0, 0, 0),
            (5, 4, 1, 2, 0x01, 100, 1, 102400, 1, 1, 1, 1, 1, 1, 0),
            (5, 4, 1, 2, 0x01, 100, 1, 102400, 1, 1, 1, 1, 0, 1, 0),
            (5, 4, 1, 2, 0x01, 100, 1, 102400, 0, 1, 1, 1, 1, 0, 0),
            (5, 4, 1, 2, 0x01, 100, 1, 102400, 0, 1, 1, 1, 1, 1, 1),
            (5, 4, 1, 2, 0x01, 200, 1, 102400, 1, 1, 2, 1, 1, 1, 1),
            (5, 4, 0, 2, 0x01, 200, 1, 102400, 1, 0, 2, 1, 0, 1, 0),
            (5, 4, 1, 2, 0x01, 200, 1, 102400, 0, 0, 2, 0, 0, 0, 0),
            (5, 4, 1, 0, 0x01, 100, 1, 102400, 0, 1, 1, 1, 0, 1, 0),
            (5, 4, 1, 0, 0x01, 100, 0, 102400, 0, 1, 0, 1, 0, 1, 0),
            (10, 2, 0, 0, 0, 100, 1, 102400, 0, 0, 1, 0, 0, 0, 0),
            (10, 2, 0, 0, 0, 100, 0, 102400, 0, 0, 0, 0, 0, 0, 0),
            (10, 2, 0, 0, 0, 100, 0, 102400, 0, 0, 2, 0, 0, 0, 0),
            (5, 80, 0, 0, 0, 100, 1, 102400, 0, 0, 1, 0, 0, 0, 0),
            (5, 0, 0, 0, 0, 100, 0, 102400, 0, 0, 1, 0, 0, 0, 0),
        ):
            pkt = bytearray(48)
            pkt[8:10] = pack("<H", interval)
            pkt[12:17] = bytes([b0, b1, b2, b3, b4])
            yield case((buf0, buf0 + len(pkt), buf1, buf2), [
                *pm_base, (buf0, bytes(pkt)), (buf1, pack("<I", 0)),
                (g_pm + 17, bytes([g17])), (g_pm + 52, pack("<I", g52)),
                (g_pm + 15, bytes([g15])), (g_pm + 11, bytes([g11])),
                (g_pm + 19, bytes([g19])), (g_pm + 469, bytes([g469])),
                (g_pm + 36, pack("<I", g36)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["pm_get_tbtt_count"], pack("<I", tbtt_cnt)),
            ])
        yield case((buf0, buf0 + 10, buf1, buf2), [*pm_base])
        # Parser boundaries. Each entry is (element bytes after the 12-byte fixed
        # fields, extra bytes cut from the end, g_pm.beacon_parsed): the frame
        # exactly 11 and 12 bytes long; one and two bytes left for an element
        # header; an element that just fits and one that overruns by a byte; and
        # a TIM behind one or two other elements so the step to the next element
        # (length + 2) shows.
        for elems, cut, g17 in (
            (b"", 1, 0), (b"", 0, 0), (b"", 0, 1),
            (b"\x05", 0, 0), (b"\x05\x00", 0, 0),
            (b"\x05\x02\x00\x03", 0, 0), (b"\x05\x02\x00", 0, 0),
            (b"\x05\x03\x00\x03", 0, 0), (b"\x05\x03\x00\x03", 0, 1),
            (b"\x00\x03abc\x05\x04\x01\x03\x00\x01", 0, 0),
            (b"\x00\x03abc\x05\x04\x01\x03\x00\x01", 0, 1),
            (b"\x01\x01\x82\x00\x02xy\x05\x04\x00\x02\x00\x00", 0, 0),
            (b"\x00\x04\x05\x02\x00\x07\x05\x04\x00\x02\x00\x00", 0, 0),
        ):
            pkt = bytearray(12) + bytearray(elems)
            pkt[8:10] = pack("<H", 100)
            length = len(pkt) - cut
            yield case((buf0, buf0 + length, buf1, buf2), [
                *pm_base, (buf0, bytes(pkt) + b"\xee" * 16), (buf1, pack("<I", 0)),
                (g_pm + 17, bytes([g17])), (g_pm + 52, pack("<I", 102400)),
                (g_pm + 15, bytes([1])), (g_pm + 11, bytes([2])),
                (g_pm + 19, bytes([1])), (g_pm + 469, bytes([1])),
                (g_pm + 36, pack("<I", 1)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (w42.RET_MAP["pm_get_tbtt_count"], pack("<I", 0)),
            ])
        return
    if name == "pm_start":
        for g14, a3, o400, g289, bof_null in (
            (1, 100, 0, 0, 0),
            (0, 100, 0, 0, 0),
            (0, 0, 1, 1, 1),
            (0, 200, 1, 0, 0),
        ):
            bof_ov = [(bof_tbl + s, pack("<I", 0)) for s in range(0, 56, 4)] if bof_null else []
            yield case((1, 2, buf0, a3, 0, 0, 0), [
                *pm_base, *bof_ov,
                (g_pm + 14, bytes([g14])), (g_pm + 289, bytes([g289])),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (buf0, b"\x11\x22\x33\x44\x55\x66"),
            ])
        # Nonzero 64-bit TSF halves (last_tsf and the tbtt handed to
        # pm_update_next_tbtt). arg4 is passed through to pm_update_next_tbtt
        # untouched; TBTT_PROBE_A0 makes the stub record the tbtt behind a1.
        for g14, a3, a4, tsf_lo, tsf_hi in (
            (0, 100, 102400, 0x89abcdef, 0x01234567),
            (0, 100, w42.TBTT_PROBE_A0, 0xfffffff0, 0x80000001),
            (0, 100, w42.TBTT_PROBE_A0, 0x00000001, 0x00000002),
            (1, 200, 1, 0x00000001, 0x00000002),
        ):
            yield case((1, 2, buf0, a3, a4, tsf_lo, tsf_hi), [
                *pm_base,
                (g_pm + 14, bytes([g14])),
                (buf0, b"\x11\x22\x33\x44\x55\x66"),
            ])
        return
    if name == "pm_stop":
        for g14, cfg2, g1, g16, o400, g289, g292, bof_null, mst, mrt, mps in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
            (1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1),
            (1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 0),
            (1, 0, 1, 1, 1, 2, 0, 0, 1, 0, 1),
        ):
            bof_ov = [(bof_tbl + 52, pack("<I", 0))] if bof_null else []
            yield case((), [
                *pm_base, *bof_ov, (g_pm + 14, bytes([g14])), (g_pm_cfg + 2, bytes([cfg2])),
                (g_pm + 1, bytes([g1])), (g_pm + 16, bytes([g16])),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 289, bytes([g289])), (g_pm + 292, pack("<I", g292)),
                (g_pm + 152, pack("<II", 1000, 0)),
                (arena + 0x2300 + 16, pack("<IIII", 100, 0, 50, 0)),
                (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)),
            ])
        return
    if name == "pm_dream":
        for g1, mst, mrt, mps, mode, g469, o400, o264, g120, g124 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 0, 0, 0, 1, 0, 0, 0, 0),
            (2, 1, 1, 1, 0, 1, 1, 100, 200, 0),
            (2, 1, 0, 0, 0, 1, 1, 300, 200, 0),
            (2, 1, 0, 1, 4, 1, 1, 100, 200, 1),
            (2, 1, 0, 1, 1, 1, 1, 0xffffffff, 200, 0),
            (2, 1, 0, 1, 3, 0, 0, 0, 0, 0),
        ):
            yield case((), [
                *pm_base, (g_pm + 1, bytes([g1])), (g_pm + 469, bytes([g469])),
                (g_pm + 120, pack("<II", g120, g124)),
                (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)),
                (w42.RET_MAP["esp_wifi_get_mode"], pack("<I", mode)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        # Nonzero sleep start and totals (elapsed = now - start, both directions), and
        # now exactly at / one below the coex slice deadline.
        for g1, g469, o264, dl, start in (
            (2, 0, 55, (0, 0), (0x40, 0)),                 # now (hi 1) - start
            (2, 0, 0x30, (0, 0), (0x40, 0)),               # start ahead of now: wraps
            (2, 1, 100, (100, 0), (0x10, 0)),              # now == deadline -> slice cleared
            (2, 1, 100, (101, 0), (0x10, 0)),              # now == deadline - 1 -> rearm
            (0, 1, 100, (100, 0), (0x10, 0)),
            (0, 1, 55, (56, 1), (0, 0)),                   # deadline compare on hi word
        ):
            yield case((), [
                *pm_base, (g_pm + 1, bytes([g1])), (g_pm + 26, b"\x03"), (g_pm + 469, bytes([g469])),
                (g_pm + 0x78, pack("<IIII", *dl, *start)), (g_pm + 0x98, pack("<II", 0x7fffffff, 2)),
                (arena + 0x2300, pack("<32I", *range(0x101, 0x121))),
                (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        return
    if name == "pm_on_beacon_rx":
        for o400, per, mrt, mps, mqf_null, g14, a2, tsf_r, parse_r, bof12_null, bof12_r, bof44_null, cfg2 in (
            (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 0, 1, 1, 0, 0, 1, 0, 1, 0),
            (1, 2, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1),
            (1, 2, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1),
            (1, 2, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 1, 1, 1, 0, 0, 1, 0, 0),
            (1, 2, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1),
        ):
            ov = []
            if mqf_null: ov.append((arena + 0x3b00 + 148, pack("<I", 0)))
            if bof12_null: ov.append((bof_tbl + 12, pack("<I", 0)))
            if bof44_null: ov.append((bof_tbl + 44, pack("<I", 0)))
            yield case((buf0, buf0 + 48, 0, a2), [
                *pm_base, *ov, (g_pm + 14, bytes([g14])), (g_pm_cfg + 2, bytes([cfg2])),
                (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", per)),
                (w42.RET_MAP["pm_local_tsf_process"], pack("<I", tsf_r)),
                (w42.RET_MAP["pm_parse_beacon"], pack("<I", parse_r)),
                (w42.RET_MAP["bof_slot_12"], pack("<I", bof12_r)),
            ])
        return
    if name == "pm_process_tim":
        for g1, a0, a1, thr, o264, g112, g116, g60, g21, g22, g468 in (
            (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            (1, 1, 0, 0, 100, 200, 0, 50, 0, 0, 0),
            (1, 1, 0, 1, 100, 200, 0, 50, 0, 0, 0),
            (1, 1, 0, 1, 300, 200, 0, 50, 0, 0, 0),
            (1, 1, 0, 1, 100, 200, 1, 50, 0, 0, 0),
            (1, 1, 0, 1, 0xffffffff, 200, 0, 50, 0, 0, 0),
            (1, 0, 1, 0, 100, 200, 0, 50, 0, 0, 0),
            (1, 0, 1, 1, 100, 200, 0, 50, 0, 0, 0),
            (1, 0, 1, 1, 100, 200, 0, 200, 0, 0, 0),
            (1, 0, 1, 1, 300, 200, 0, 50, 0, 0, 0),
            (1, 0, 1, 1, 100, 200, 1, 50, 0, 0, 0),
            (1, 0, 1, 1, 0xffffffff, 200, 0, 50, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((a0, a1), [
                *pm_base, (g_pm + 1, bytes([g1])), (g_pm + 21, bytes([g21, g22])),
                (g_pm + 468, bytes([g468])), (g_pm + 60, pack("<I", g60)),
                (g_pm + 112, pack("<II", g112, g116)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", thr)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        # Boundaries: the clock exactly at wifi_slice_end on both TIM paths, the
        # time left exactly equal to beacon_timeout (+0x3c), and only a1 set while
        # awake with tbtt_quick_wake and rx_buffered set.
        for g1, a0, a1, o264, g60, g20, g468 in (
            (1, 1, 0, 200, 50, 0, 0),
            (1, 0, 1, 200, 50, 0, 0),
            (1, 0, 1, 100, 100, 0, 0),
            (1, 0, 1, 101, 100, 0, 0),
            (0, 0, 1, 0, 0, 1, 1),
        ):
            yield case((a0, a1), [
                *pm_base, (g_pm + 1, bytes([g1])), (g_pm + 20, bytes([g20])),
                (g_pm + 468, bytes([g468])), (g_pm + 60, pack("<I", g60)),
                (g_pm + 112, pack("<II", 200, 0)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", 1)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        # wifi_slice_end with a nonzero high word (+0x74): the clock past the low word
        # but below the full deadline, and a clock with high word 1 (lo 0xffffffff) on
        # either side of hi << 32 | lo; plus the awake quick-wake path, whose
        # pm_active_timeout_process a0 is recorded for this target.
        for g1, a0, a1, o264, hi in (
            (1, 1, 0, 300, 1), (1, 0, 1, 300, 1),
            (1, 1, 0, 0xffffffff, 1), (1, 0, 1, 0xffffffff, 1),
            (1, 1, 0, 0xffffffff, 2), (1, 0, 1, 0xffffffff, 2),
        ):
            yield case((a0, a1), [
                *pm_base, (g_pm + 1, bytes([g1])),
                (g_pm + 60, pack("<I", 50)),
                (g_pm + 112, pack("<II", 200, hi)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", 1)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        for ret in (0, 7):
            yield case((0, 0), [
                *pm_base, (g_pm + 1, bytes([0])), (g_pm + 468, bytes([1])),
                (w42.RET_MAP["pm_disable_active_timer"], pack("<I", ret)),
            ])
        return
    if name == "pm_tbtt_process":
        # Domain (C3 snowball 07): g_pm+468 (tbtt quick wake) is written only by pm_attach (0) and
        # pm_tbtt_quick_wake_configure, reached only from esp_wifi_tbtt_quick_wake_configure, which has
        # no caller and is declared in no ESP-IDF header (coordinator ruling: not public API); no ROM
        # revision stores at that offset through g_pm_ptr (romflow.py). Cases with it set are labelled;
        # each such row also runs as an in-domain twin with +468 clear. pm_mesh_set_next_tbtt returns
        # g_mesh_is_started, which is 0 or 1 in domain (ieee80211_mesh_quick_init stores 1 through its
        # section anchor; review 09's lemma M is withdrawn), so a mesh return of 1 is in domain.
        import domain_label
        rows = (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
            (1, 1, 1, 1, 0, 2, 1, 0, 0, 0, 1, 1, 0, 1, 0),
            (0, 0, 1, 0, 0, 0, 1, 1, 1, 1, 1, 0, 1, 2, 1),
            (1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 2, 0),
            (0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 0, 2, 0),
            (1, 1, 1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 1, 0),
            (0, 0, 1, 1, 0, 2, 1, 0, 0, 1, 1, 0, 0, 2, 0),
            (0, 1, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 2, 0),
            (0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0),
            (0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 2, 0),
            (1, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 2, 0),
        )
        twins = tuple(r[:7] + (0,) + r[8:14] + (0,) for r in rows if r[7] or r[14])
        # Mesh twins: rows with a mesh return of 1 and +468 clear, so 0x14e's taken arm is in domain.
        twins += tuple(r[:7] + (0,) + r[8:] for r in rows if r[14] == 1)
        for a0, chk, g14, g15, g16, g1, g360, g468, g400, g541, o400, en_r, allow, per, mesh_r in rows + twins:
            item = case((a0,), [
                *pm_base, (g_pm + 14, bytes([g14, g15, g16])), (g_pm + 1, bytes([g1])),
                (g_pm + 19, bytes([chk])),
                (g_pm + 360, bytes([g360])), (g_pm + 468, bytes([g468])),
                (g_pm + 400, bytes([g400])), (g_pm + 541, bytes([g541])),
                (w42.RET_MAP["pm_check_state"], pack("<I", chk)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["pm_enable_beacon_monitor_timer"], pack("<I", en_r)),
                (w42.RET_MAP["pm_beacon_monitor_tbtt_allowed"], pack("<I", allow)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", per)),
                (w42.RET_MAP["pm_mesh_set_next_tbtt"], pack("<I", mesh_r)),
            ])
            why = [w for w, bad in (("g_pm+468 set: only the uncalled esp_wifi_tbtt_quick_wake_configure writes it", g468),
                                    ("pm_mesh_set_next_tbtt result not 0/1: it returns g_mesh_is_started", mesh_r not in (0, 1))) if bad]
            yield (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        # A stale last_tbtt_time (+0x60) in both words: the TBTT stamp
        # stores the MAC clock in the low word and clears the high word.
        for g15, g19 in ((0, 0), (1, 0), (0, 1)):
            yield case((0,), [
                *pm_base,
                (g_pm + 14, bytes([1, g15, 0])),
                (g_pm + 19, bytes([g19])),
                (g_pm + 96, b"\xff" * 8),
                (w42.RET_MAP["osi_slot_400"], pack("<I", 0)),
                (w42.RET_MAP["pm_mesh_set_next_tbtt"], pack("<I", 0)),
            ])
        return
    if name == "pm_update_light_sleep_default_params":
        for a0 in (0, 20, 40, 80):
            yield case((a0,), [*pm_base])
        return
    node0 = arena + 0x1500
    node1 = arena + 0x1520
    alloc_buf = arena + 0x1600
    if name == "pm_get_connectionless_status":
        for head, data_p, g398, val in (
            (0, 0, 0, 0),
            (node0, 0, 0, 0),
            (node0, buf2, 0, 10),
            (node0, buf2, 20, 10),
            (node0, buf2, 12, 10),
        ):
            yield case((), [*pm_base, (g_pm + 356, pack("<I", head)), (node0, pack("<II", data_p, 0)), (g_pm + 398, pack("<H", g398)), (buf2, pack("<H", val))])
        return
    if name == "pm_beacon_timestamp_statistic":
        yield case((0,), [*pm_base])
        for lo, hi, bi, cnt in ((1000, 0, 102400, 1), (50000, 1, 102400, 5)):
            yield case((buf0,), [*pm_base, (buf0, pack("<II", lo, hi)), (g_pm + 52, pack("<I", bi)), (arena + 0x2300 + 4, pack("<I", cnt))])
        return
    if name == "pm_disable_beacon_monitor_timer":
        for g360, g468, g14 in ((0, 0, 0), (1, 1, 1), (1, 0, 0), (1, 0, 1)):
            yield case((g_pm,), [*pm_base, (g_pm + 360, bytes([g360])), (g_pm + 468, bytes([g468])), (g_pm + 14, bytes([g14]))])
        return
    if name == "pm_connectionless_wake_interval_timeout_process":
        for g14, g398, tbtt in ((0, 10, 0), (1, 10, 5000), (1, 10, 20000), (1, 10, 0xffffffff)):
            yield case((), [*pm_base, (g_pm + 14, bytes([g14])), (g_pm + 398, pack("<H", g398)), (w42.RET_MAP["hal_get_time_to_sta_next_tbtt"], pack("<I", tbtt))])
        return
    if name == "pm_mesh_set_next_tbtt":
        for mst, mrt, mps in ((0, 0, 0), (1, 1, 1), (1, 0, 0), (1, 0, 1)):
            yield case((), [*pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)), (g_pm + 11, b"\x02"), (g_pm + 52, pack("<I", 102400))])
        return
    if name == "pm_sleep_for":
        for mst, mrt, mps, g14, match in ((0, 0, 0, 0, 0), (0, 0, 0, 1, 1), (0, 0, 0, 1, 0), (1, 1, 1, 1, 1), (1, 0, 0, 1, 1), (1, 0, 1, 0, 1), (1, 0, 1, 0, 0),
                                          # not started but ps_type set; started with ps_type 0; root
                                          # with ps_type set: each must fall back to g_pm.started (0)
                                          (0, 0, 1, 0, 1), (1, 0, 0, 0, 1), (1, 1, 1, 0, 1), (1, 0, 0x100, 0, 1)):
            yield case((buf0,), [
                *pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])),
                (arena + 0x3be8, pack("<I", mps)), (g_pm + 14, bytes([g14])),
                (buf0, b"\x00" * 6 if match else b"\x11\x22\x33\x44\x55\x66"),
            ])
        return
    if name == "pm_local_tsf_process":
        for g_lo, g_hi, b_lo, b_hi in ((10, 1, 10, 2), (10, 2, 10, 1), (10, 1, 20, 1), (20, 1, 10, 1), (10, 1, 10, 1)):
            yield case((buf0,), [*pm_base, (g_pm + 104, pack("<II", g_lo, g_hi)), (buf0, pack("<II", b_lo, b_hi))])
        return
    if name == "pm_send_probe_start":
        for g289, g14, g16, cfg2 in ((0, 0, 0, 0), (0, 1, 0, 0), (0, 1, 0, 1), (0, 1, 1, 0), (2, 0, 0, 0)):
            yield case((), [*pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14])), (g_pm + 16, bytes([g16])), (g_pm_cfg + 2, bytes([cfg2]))])
        return
    if name == "pm_rx_data_process":
        for chk, g1, g26, a0, a1 in (
            (0, 0, 0, 0, 0), (1, 0, 0, 0, 0), (1, 2, 0, 0, 0),
            (1, 1, 0, 0, 0), (1, 1, 1, 0, 0), (1, 1, 1, 1, 0), (1, 1, 1, 0, 1), (1, 1, 1, 1, 1),
        ):
            yield case((a0, a1), [*pm_base, (w42.RET_MAP["pm_check_state"], pack("<I", chk)), (g_pm + 1, bytes([g1])), (g_pm + 26, bytes([g26]))])
        return
    if name == "pm_keep_alive_timeout_process":
        for g14, g15, g16, g488, g36, g1 in (
            (0, 0, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 0, 0), (1, 1, 0, 1, 0, 0), (1, 1, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 0), (1, 1, 0, 0, 1, 1),
        ):
            yield case((), [*pm_base, (g_pm + 14, bytes([g14, g15, g16])), (g_pm + 488, bytes([g488])), (g_pm + 36, pack("<I", g36)), (g_pm + 1, bytes([g1]))])
        return
    if name == "pm_handle_tbtt_interval":
        yield case((2, 0), [*pm_base, (g_pm + 52, pack("<I", 102400))])
        for a0, b2, b3, g11 in ((2, 0, 0, 1), (2, 1, 0, 1), (2, 0, 2, 2), (2, 3, 2, 2), (3, 1, 2, 2), (2, 1, 4, 4)):
            yield case((a0, buf1), [*pm_base, (buf1, bytes([0, 0, b2, b3])), (g_pm + 11, bytes([g11])), (g_pm + 52, pack("<I", 102400))])
        return
    if name == "pm_register_connectionless_wake_window":
        yield case((0,), [*pm_base])
        for b0v, alloc_r, head, g14, o400 in (
            (0, alloc_buf, 0, 0, 0),
            (10, 0, 0, 0, 0),
            (10, alloc_buf, 0, 0, 0),
            (10, alloc_buf, node0, 0, 1),
            (30, alloc_buf, node0, 1, 1),
        ):
            yield case((buf0,), [
                *pm_base, (buf0, pack("<H", b0v)), (buf2, pack("<H", 20)),
                (g_pm + 356, pack("<I", head)), (node0, pack("<II", buf2, 0)),
                (g_pm + 14, bytes([g14])), (w42.RET_MAP["osi_slot_360"], pack("<I", alloc_r)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
            ])
        return
    if name == "pm_unregister_connectionless_wake_window":
        yield case((0,), [*pm_base])
        for arg, head, g14, o400 in (
            (buf0, 0, 0, 0),
            (buf2, node0, 0, 1),
            (buf0, node0, 1, 0),
            (buf1, node0, 0, 0),
        ):
            yield case((arg,), [
                *pm_base, (g_pm + 356, pack("<I", head)),
                (node0, pack("<II", buf2, node1)), (node1, pack("<II", buf0, 0)),
                (g_pm + 14, bytes([g14])), (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
            ])
        return
    if name == "pm_enable_keep_alive_timer":
        for cfg52, cfg28, mst, mrt in ((1, 100, 0, 0), (0, 0, 0, 0), (0, 100, 0, 0), (0, 100, 1, 1), (0, 100, 1, 0)):
            yield case((), [*pm_base, (g_pm_cfg + 52, bytes([cfg52])), (g_pm_cfg + 28, pack("<I", cfg28)), (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt]))])
        return
    if name == "pm_wake_done":
        for g292, g14, g1, g289, g440 in (
            (0, 1, 1, 0, 0), (2, 1, 1, 0, 0), (1, 1, 1, 0, 0), (1, 1, 0, 0, 0), (1, 1, 1, 0, 1),
            (1, 0, 0, 2, 0), (2, 0, 0, 2, 0), (1, 0, 0, 1, 0), (1, 0, 0, 2, 1),
        ):
            yield case((), [*pm_base, (g_pm + 292, pack("<I", g292)), (g_pm + 14, bytes([g14])), (g_pm + 1, bytes([g1])), (g_pm + 289, bytes([g289])), (g_pm + 440, bytes([g440]))])
        return
    if name == "pm_allow_tx":
        import domain_label
        for mst, mrt, mps, g1, g2, a0 in (
            (0, 0, 0, 0, 0, 0), (0, 0, 0, 1, 0, 0), (0, 0, 0, 1, 1, 0),
            (1, 1, 1, 0, 0, 0), (1, 0, 0, 1, 1, 0),
            (1, 0, 1, 0, 0, 0), (1, 0, 1, 1, 0, 0), (1, 0, 1, 1, 1, 0), (1, 0, 1, 1, 0, 1), (1, 0, 1, 1, 1, 1),
        ):
            item = case((a0,), [*pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)), (g_pm + 1, bytes([g1, g2]))])
            # g_mesh_is_started set is in domain: ieee80211_mesh_quick_init stores 1 through its section
            # anchor (libpp gap audit, snowball 08; review 09's lemma M is withdrawn).
            yield item
        # g_mesh_is_root re-read at 0x32: 0 at 0x1e, 1 at 0x32 (verify.py read_seq). In domain
        # (coordinator, 2026-12-20; concurrency and app task priorities are in domain):
        # - esp_mesh_start disassociates the STA (esp_mesh_sta_disassoc, ieee80211_ioctl, waits), then
        #   esp_mesh_ie_init -> esp_wifi_vnd_mesh_init -> ieee80211_mesh_quick_init sets
        #   g_mesh_is_started = 1 before esp_mesh_nwk_task_init creates MNWK (priority 15), and MNWK
        #   sets is_nwk_running = 1 only when it first runs (mesh_nwk_task_main).
        # - Until then esp_mesh_set_parent / esp_mesh_set_type call mesh_set_parent / mesh_set_type
        #   in the caller's task, which store g_mesh_is_root non-zero for MESH_ROOT; esp_mesh.h:
        #   esp_mesh_set_parent "can be called at any time after mesh is configured". A caller at
        #   priority 23-24 preempts ppTask (ppProcessWaitingQueue -> pm_allow_tx) between the reads.
        # - g_mesh_init_ps_type = 1: esp_mesh_start copies esp_wifi_get_ps (WIFI_PS_MIN_MODEM; it
        #   rejects ps > 1 for a non-standalone STA).
        # - g_pm.state = 1 (DREAM): the STA re-associates in the window via public esp_wifi_connect
        #   (legal after esp_wifi_start); pm_start, then pm_dream / pm_go_to_sleep between beacons.
        # - Assumption: app tasks at priorities 16-22 stay runnable through the association and the
        #   first doze, so MNWK (15) has not yet run.
        # Outcome: pm_allow_tx returns pm->ifx != iface instead of 0 (benign).
        for g2, a0 in ((0, 0), (0, 1)):
            yield _targets.with_read_seq(
                case((a0,), [*pm_base, (arena + 0x3be4, bytes([1])), (arena + 0x367c, bytes([0])),
                             (arena + 0x3be8, pack("<I", 1)), (g_pm + 1, bytes([1, g2]))]),
                {arena + 0x367c: [0, 1]})
        return
    if name == "pm_beacon_monitor_tbtt_allowed":
        for dis, g360, g468, g14, g470, g471, bof_null, bof_ret in (
            (0, 0, 0, 1, 0, 2, 0, 0), (1, 1, 0, 1, 1, 2, 0, 0), (0, 1, 1, 1, 0, 2, 0, 0),
            (0, 1, 0, 0, 0, 2, 0, 0), (0, 1, 0, 1, 1, 2, 0, 0), (0, 1, 0, 1, 0, 2, 1, 0),
            (0, 1, 0, 1, 0, 2, 0, 1), (0, 1, 0, 1, 0, 2, 0, 0),
        ):
            bof_ov = [(bof_tbl + 12, pack("<I", 0))] if bof_null else []
            yield case((g_pm,), [
                *pm_base, *bof_ov, (w42.RET_MAP["pm_beacon_miss_exceeded_wakeup_disabled"], pack("<I", dis)),
                (g_pm + 360, bytes([g360])), (g_pm + 468, bytes([g468])), (g_pm + 14, bytes([g14])),
                (g_pm + 470, bytes([g470, g471])), (w42.RET_MAP["bof_slot_12"], pack("<I", bof_ret)),
            ])
        # pp-round4: wakeup disabled with every other check passing (monitor on, no
        # quick wake, started, tbtt_index != tbtt_period - 1, hook returning 0), so the
        # result is `tbtt_index < loss_threshold - 1`: threshold 5 (s16 at g_pm+0x186)
        # against index 3, 4, 5 and 6, and threshold 1 against index 0.
        for limit, missed in ((5, 3), (5, 4), (5, 5), (5, 6), (1, 0), (2, 0)):
            yield case((g_pm,), [
                *pm_base, (w42.RET_MAP["pm_beacon_miss_exceeded_wakeup_disabled"], pack("<I", 1)),
                (g_pm + 360, bytes([1])), (g_pm + 468, bytes([0])), (g_pm + 14, bytes([1])),
                (g_pm + 0x186, pack("<h", limit)),
                (g_pm + 470, bytes([missed, 10])), (w42.RET_MAP["bof_slot_12"], pack("<I", 0)),
            ])
        return
    if name == "pm_send_probe_stop":
        for g289, g14, g16, g288, g456, g27, idle in (
            (0, 0, 0, 0, 0, 0, 0), (2, 0, 0, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0, 0),
            (0, 1, 1, 1, 0, 0, 0), (0, 1, 1, 0, 1, 0, 0), (0, 1, 1, 0, 0, 1, 0),
            (0, 1, 1, 0, 0, 0, 1), (0, 1, 1, 0, 0, 0, 0),
        ):
            yield case((), [
                *pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14])), (g_pm + 16, bytes([g16])),
                (g_pm + 288, bytes([g288])), (g_pm + 456, bytes([g456])), (g_pm + 27, bytes([g27])),
                (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", idle)),
            ])
        return
    if name == "pm_connectionless_wake_window_timeout_process":
        for g289, g14, o400, g396, st_r in (
            (0, 0, 0, 0, 0), (2, 0, 0, 0, 0), (0, 1, 1, 0, 0), (0, 1, 0, 0, 0),
            (0, 1, 0, 1, 0), (0, 1, 0, 1, 1),
        ):
            yield case((), [
                *pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14])),
                (g_pm + 396, bytes([g396])), (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["pm_get_connectionless_status"], pack("<I", st_r)),
            ])
        return
    if name == "pm_enable_active_timer":
        for g36, mst, mrt, mps in ((0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 1, 1), (1, 1, 0, 0), (1, 1, 0, 1)):
            yield case((), [*pm_base, (g_pm + 36, pack("<I", g36)), (g_pm + 56, pack("<I", 50000)), (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps))])
        return
    if name == "pm_tx_null_data_done_quick_wake_process":
        for g468, a0, g19, g20, idle, g22 in (
            (0, 0, 0, 0, 0, 0), (1, 0, 1, 0, 0, 0), (1, 1, 1, 0, 0, 0),
            (1, 0, 0, 1, 0, 0), (1, 0, 0, 0, 1, 0), (1, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 0),
        ):
            yield case((a0,), [*pm_base, (g_pm + 468, bytes([g468])), (g_pm + 19, bytes([g19, g20])), (g_pm + 22, bytes([g22])), (w42.RET_MAP["ppCheckTxIdle"], pack("<I", idle))])
        return
    if name == "pm_noise_check":
        for g23, g36, g30 in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 2, 0), (1, 3, 0), (1, 1, 5)):
            yield case((), [*pm_base, (g_pm + 23, bytes([g23])), (g_pm + 36, pack("<I", g36)), (g_pm + 11, b"\x02"), (g_pm + 30, pack("<H", g30)), (g_pm + 34, pack("<H", 3)), (g_pm + 52, pack("<I", 102400))])
        # tbtt counts that separate the three periods (interval 3 / 2 / 1 for sleep
        # types 0 / 1 / 2 at 102400), beacon intervals at the 0x40000 dividend edges
        # (0x10000 divides 0x40000; 52429 divides 0x40001), a zero interval (DIV by
        # zero gives -1), a negative period (quotient 0), and noise floors 1 mod 4
        # for the (noise + 2) >> 2 rounding.
        for g36, bint, dtim, li, cnt, noise in (
            (0, 102400, 2, 3, 3, 0xffffff9d), (0, 102400, 2, 3, 4, 0xffffff9d),
            (1, 102400, 2, 3, 4, 0xffffff9d), (1, 102400, 2, 3, 3, 0xffffff9d),
            (2, 102400, 2, 3, 5, 0xffffff9d), (2, 102400, 2, 5, 5, 0xffffff9d),
            (3, 102400, 2, 3, 5, 0xffffffa1), (1, 102400, 3, 2, 2, 0xffffffa1),
            (0, 0x10000, 2, 3, 5, 0x00000065), (0, 0x10000, 2, 3, 4, 0x00000065),
            (0, 52429, 2, 3, 5, 0x00000065), (0, 52429, 2, 3, 6, 0x00000065),
            (0, 0, 2, 3, 5, 0x00000065), (0, 0, 2, 3, 0, 0x00000065),
            (0, 0x80000000, 2, 3, 5, 0x00000065), (0, 0x80000000, 2, 3, 0, 0x00000065),
            (2, 102400, 2, 3, 7, 0x00000001), (0, 307200, 2, 3, 7, 0x000000fd),
            (0, 1, 2, 3, 5, 0x00000065),  # divisor 1: interval 0x40001, remainder = count
        ):
            yield case((), [*pm_base, (g_pm + 23, b"\x01"), (g_pm + 36, pack("<I", g36)), (g_pm + 11, bytes([dtim])),
                            (g_pm + 30, pack("<H", cnt)), (g_pm + 34, pack("<H", li)), (g_pm + 52, pack("<I", bint)),
                            (w42.RET_MAP["rom_read_hw_noisefloor"], pack("<I", noise))])
        return
    if name == "pm_go_to_sleep":
        for chk, g1, mst, mrt, mps, g22 in (
            (0, 0, 0, 0, 0, 0), (1, 2, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0), (1, 0, 0, 0, 0, 1),
            (1, 0, 1, 1, 1, 0), (1, 0, 1, 0, 0, 0), (1, 0, 1, 0, 1, 0),
        ):
            yield case((), [*pm_base, (w42.RET_MAP["pm_check_state"], pack("<I", chk)), (g_pm + 1, bytes([g1])), (g_pm + 22, bytes([g22])), (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps))])
        return
    if name == "pm_tx_data_done_process":
        for a0, a1, a2, mst, o264, g480_lo, g480_hi, idle, g14, g1, chk, g26 in (
            (0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
            (1, 1, 1, 1, 500000, 10, 0, 0, 1, 1, 1, 0),
            (1, 0, 1, 1, 100, 10, 0, 0, 1, 0, 1, 1),
            (1, 0, 1, 0, 0xffffffff, 10, 0, 1, 1, 0, 1, 0),
            (1, 0, 1, 0, 100, 10, 1, 1, 1, 2, 1, 1),
        ):
            yield case((a0, a1, a2), [
                *pm_base, (arena + 0x3be4, bytes([mst])),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)), (g_pm + 480, pack("<II", g480_lo, g480_hi)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", idle)), (g_pm + 14, bytes([g14])),
                (g_pm + 1, bytes([g1])), (w42.RET_MAP["pm_check_state"], pack("<I", chk)),
                (g_pm + 26, bytes([g26])),
            ])
        # pp-round4: the keep-alive deadline. now - saved at 99,999, 100,000 and 100,001 us
        # (the strict `> 100000`), and a saved time with high word 1 against now = 2^32 + 55
        # (osi_slot_264's high word is 1 for low word 55), so the `hi << 32` shift and the
        # 64-bit subtraction decide whether the timer is re-armed.
        for o264, g480_lo, g480_hi in (
            (500000, 400001, 0), (500000, 400000, 0), (500000, 399999, 0),
            (55, 0, 1), (55, 0xfffe7997, 0), (55, 0xfffe7996, 0),
        ):
            yield case((1, 0, 1), [
                *pm_base, (arena + 0x3be4, bytes([0])),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)), (g_pm + 480, pack("<II", g480_lo, g480_hi)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", 1)), (g_pm + 14, bytes([1])),
                (g_pm + 1, bytes([1])), (w42.RET_MAP["pm_check_state"], pack("<I", 0)),
                (g_pm + 26, bytes([0])),
            ])
        return
    if name == "pm_off_channel":
        for g289, g14, g15, g1, o400, g22, cfg2, g21 in (
            (0, 0, 0, 0, 0, 0, 0, 0), (2, 0, 1, 0, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 0, 0, 0, 0, 0), (0, 1, 1, 0, 1, 1, 1, 0),
            (0, 1, 1, 1, 0, 0, 0, 0), (0, 1, 1, 1, 0, 0, 0, 1), (0, 1, 1, 1, 1, 0, 0, 1),
            (0, 1, 1, 2, 0, 0, 0, 0),
        ):
            yield case((), [
                *pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14, g15])),
                (g_pm + 1, bytes([g1])), (g_pm + 21, bytes([g21, g22])),
                (g_pm_cfg + 2, bytes([cfg2])), (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
            ])
        return
    if name == "pm_set_sleep_type":
        for a0, o400, g14, g36, g1 in (
            (0, 0, 0, 0, 0), (0, 1, 1, 1, 0), (1, 0, 1, 0, 0), (2, 0, 1, 0, 0), (3, 0, 1, 0, 0),
            (0, 0, 1, 1, 0), (0, 0, 1, 1, 1), (0, 0, 1, 2, 0), (0, 0, 1, 3, 0),
            (1, 1, 1, 1, 0), (2, 0, 1, 1, 0), (1, 0, 1, 2, 0),
        ):
            yield case((a0,), [*pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", o400)), (g_pm + 14, bytes([g14])), (g_pm + 36, pack("<I", g36)), (g_pm + 1, bytes([g1]))])
        return
    if name == "pm_beacon_monitor_tbtt_start":
        for bof_null, bof_ret, g44, g52, tsf, tbtt_t, g388, g390 in (
            (1, 0, 1000, 102400, 1000, 0, 0, 1),
            (0, 0, 1000, 102400, 1000, 1000, 0, 3),
            (0, 1, 1000, 102400, 5000, 1000, 1, 3),
            (0, 1, 1000, 102400, 500, 5000, 2, 3),
            (0, 0, 5000, 102400, 0xffffffff, 100, 0, 1),
        ):
            bof_ov = [(bof_tbl + 16, pack("<I", 0))] if bof_null else []
            yield case((g_pm,), [
                *pm_base, *bof_ov, (w42.RET_MAP["bof_slot_16"], pack("<I", bof_ret)),
                (g_pm + 44, pack("<I", g44)), (g_pm + 52, pack("<I", g52)),
                (g_pm + 386, b"\x02"), (g_pm + 388, pack("<HH", g388, g390)),
                (g_pm + 460, pack("<I", 2000)),
                (arena + 0x22e8, pack("<Q", tbtt_t)),
                (w42.RET_MAP["tsf_hal_get_time"], pack("<I", tsf)),
            ])
        return
    if name == "pm_beacon_monitor_timeout_process":
        for g360, g468, g14, g1, g387, g388, g390 in (
            (0, 0, 1, 1, 0, 0, 5), (1, 1, 1, 1, 0, 0, 5), (1, 0, 0, 1, 0, 0, 5),
            (1, 0, 1, 0, 0, 0, 5), (1, 0, 1, 1, 0, 0, 5), (1, 0, 1, 1, 0, 5, 5), (1, 0, 1, 1, 1, 2, 5),
        ):
            yield case((g_pm,), [*pm_base, (g_pm + 360, bytes([g360])), (g_pm + 468, bytes([g468])), (g_pm + 14, bytes([g14])), (g_pm + 1, bytes([g1])), (g_pm + 387, bytes([g387])), (g_pm + 388, pack("<HH", g388, g390))])
        return
    if name == "pm_is_in_wifi_slice_threshold":
        for o400, a0, a1, a2, g120, g124, g543, g568, g572 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 100, 0, 50, 200, 0, 0, 0, 0),
            (1, 100, 0, 50, 200, 1, 0, 0, 0),
            (1, 100, 2, 50, 200, 1, 0, 0, 0),
            (1, 300, 0, 50, 200, 0, 0, 0, 0),
            (1, 100, 0, 200, 200, 0, 0, 0, 0),
            (1, 100, 0, 50, 200, 0, 1, 50, 0),
            (1, 100, 0, 50, 200, 0, 1, 120, 0),
            (1, 100, 0, 50, 200, 0, 1, 200, 0),
            (1, 100, 0, 50, 200, 0, 1, 200, 1),
            (1, 100, 0, 50, 200, 0, 1, 50, 1),
        ):
            yield case((a0, a1, a2), [
                *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 120, pack("<II", g120, g124)), (g_pm + 543, bytes([g543])),
                (g_pm + 568, pack("<II", g568, g572)),
            ])
        # 64-bit edges of both deadlines: equal timestamps, borrow out of the low
        # word, time left exactly equal to the threshold, and nonzero words beside
        # each deadline (g_pm+116, +128, +0x234, +0x240) so a wrong word offset reads
        # a different value.
        for a0, a1, a2, g120, g124, g543, g568, g572 in (
            (100, 5, 0, 100, 5, 0, 0, 0),                 # now == deadline, threshold 0
            (100, 1, 50, 130, 1, 0, 0, 0),                # same high word, 30 left < 50
            (0xfffffff0, 1, 50, 0x10, 2, 0, 0, 0),        # borrow: 0x20 left < 50
            (100, 1, 50, 100, 2, 0, 0, 0),                # equal low words, high differs
            (100, 0, 50, 150, 0, 0, 0, 0),                # exactly threshold left
            (100, 0, 0, 1000, 0, 1, 100, 0),              # second deadline == now
            (100, 0, 50, 1000, 0, 1, 100, 1),             # second: equal low, high 1
            (100, 0, 0xffffffff, 100, 5, 1, 50, 1),       # second: borrow, huge threshold
            (100, 0, 50, 1000, 0, 1, 150, 0),             # second: exactly threshold left
            (100, 0, 50, 1000, 0, 1, 149, 0),
            (100, 3, 50, 200, 3, 1, 300, 0),              # second ignores the high input word
        ):
            yield case((a0, a1, a2), [
                *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (g_pm + 116, pack("<I", 0x77777777)), (g_pm + 128, pack("<I", 0x99999999)),
                (g_pm + 120, pack("<II", g120, g124)), (g_pm + 543, bytes([g543])),
                (g_pm + 0x234, pack("<I", 0x55555555)), (g_pm + 0x240, pack("<I", 0x33333333)),
                (g_pm + 568, pack("<II", g568, g572)),
            ])
        return
    if name == "pm_disconnected_sleep":
        for idle, g292, o400, g26, g289, g36, mst in (
            (1, 0, 0, 0, 2, 1, 0), (1, 0, 1, 0, 2, 1, 0), (1, 0, 1, 1, 2, 1, 0),
            (0, 1, 0, 0, 2, 1, 0), (0, 0, 0, 0, 2, 1, 0), (0, 0, 0, 0, 2, 1, 1),
            (0, 0, 1, 0, 2, 0, 0), (0, 0, 0, 0, 1, 2, 0),
        ):
            yield case((), [
                *pm_base, (w42.RET_MAP["ppCheckTxIdle"], pack("<I", idle)),
                (g_pm + 292, pack("<I", g292)), (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 26, bytes([g26])), (g_pm + 289, bytes([g289])), (g_pm + 36, pack("<I", g36)),
                (arena + 0x3be4, bytes([mst])),
            ])
        return
    if name == "pm_coex_tbtt_process":
        # Conservative label (C3 snowball 07; it can only under-count): the flash caller
        # pm_tbtt_process returns at 0x32 unless g_pm+14 (started) is set, so started == 0 on entry
        # is not shown in domain. g_pm+542 set IS in domain (DOMAINS.md): pm_off_channel holds it at 1
        # between 0x5a and 0xcc, and when it runs in the esp_timer task (cnx_obss_scan_timeout) a
        # TBTT event lets ppTask (priority 23) preempt it there and reach this body.
        import domain_label
        rows = (
            (0, 1, 1, 0, 1, 0, 0, 0, 200), (0, 1, 1, 0, 0, 0, 0, 0, 200), (0, 1, 1, 0, 0, 0, 0, 1, 200),
            (0, 1, 0, 0, 0, 0, 0, 1, 200), (0, 0, 1, 0, 0, 0, 0, 1, 200), (0, 1, 1, 1, 0, 0, 0, 1, 200),
            (0, 0, 0, 0, 0, 0, 0, 1, 200),
            (1, 0, 1, 0, 0, 0, 0, 0, 200), (1, 1, 1, 0, 1, 0, 0, 0, 200), (1, 1, 1, 0, 0, 0, 0, 0, 200),
            (1, 1, 0, 0, 0, 1, 1, 0, 200), (1, 1, 1, 1, 0, 1, 0, 0, 200), (1, 0, 1, 0, 0, 1, 1, 0, 0),
            (1, 1, 1, 0, 0, 1, 1, 0, 0),
            # In-domain witness for 0x9a (row 11 with +542 clear).
            (1, 1, 1, 0, 0, 1, 0, 0, 200),
        )
        for o400, g15, g14, g542, slp, g36, g27, idle, per in rows:
            item = case((1000, 0), [
                *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 14, bytes([g14, g15])), (g_pm + 542, bytes([g542])),
                (g_pm + 36, pack("<I", g36)), (g_pm + 27, bytes([g27])),
                (g_pm + 52, pack("<I", 102400)), (g_pm + 60, pack("<I", 50000)),
                (w42.RET_MAP["pm_is_sleeping"], pack("<I", slp)),
                (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", idle)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", per)),
            ])
            why = [w for w, bad in (("g_pm+14 (started) 0 on entry: not shown in domain", not g14),) if bad]
            yield (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        # on_channel (g_pm+15) changes between the 0x46 test and the 0x60 re-read (0x68): ppTask
        # waits in coex_schm_lock (pm_coex_schm_overall_period_get, 0x48) while the esp_timer task's
        # cnx_obss_scan_timeout -> pm_off_channel clears +15 (0xc8, started set). Concurrency is in
        # domain; assumes default task priorities (strength/DOMAINS.md, pm_coex_tbtt_process 0x68).
        yield _targets.with_read_seq(case((1000, 0), [
            *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
            (g_pm + 14, bytes([1, 1])), (g_pm + 542, bytes([0])),
            (g_pm + 36, pack("<I", 0)), (g_pm + 27, bytes([0])),
            (g_pm + 52, pack("<I", 102400)), (g_pm + 60, pack("<I", 50000)),
            (w42.RET_MAP["pm_is_sleeping"], pack("<I", 0)),
            (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", 0)),
            (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 200)),
        ]), {g_pm + 15: [1, 0]})
        # 64-bit deadline arithmetic on both coex paths (on_channel 0: lo + beacon
        # interval; on_channel 1: lo + period * interval): a nonzero hi word and a lo
        # whose top byte is set make the +4 word store observable; lo = 0 lands the sum
        # exactly on delta (no carry); lo near 2**32 carries into hi.
        for g15, lo, hi in ((0, 0, 0x01020304), (0, 0xfffe7000, 0x01020304), (0, 0xff000123, 0x7f),
                            (1, 0, 0x01020304), (1, 0xfffff000, 0x01020304), (1, 0xff000123, 0x7f)):
            yield case((lo, hi), [
                *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (g_pm + 14, bytes([1, g15])),
                (g_pm + 52, pack("<I", 102400)), (g_pm + 60, pack("<I", 50000)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 200)),
            ])
        return
    if name == "pm_coex_go_to_sleep":
        for g15, g16, o400, g404, a0, g1, g21, cfg0, g76, conn_idle, tx_idle, g289 in (
            (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 64, 0, 0, 0, 0, 0, 0, 0, 2),
            (1, 0, 1, 64, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 99, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 4, 0, 0, 0, 1, 0, 0, 0, 0),
            (1, 0, 1, 4, 1, 0, 0, 0, 1, 0, 0, 0),
            (1, 0, 1, 4, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 0, 1, 4, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 4, 0, 1, 1, 1, 0, 0, 0, 0),
            (1, 0, 1, 4, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 4, 0, 2, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 2),
            (1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            (1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2),
        ):
            yield case((a0,), [
                *pm_base, (g_pm + 15, bytes([g15, g16])), (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 404, pack("<I", g404)), (g_pm + 1, bytes([g1])), (g_pm + 21, bytes([g21])),
                (g_pm_cfg, bytes([cfg0])), (g_pm + 76, pack("<I", g76)), (g_pm + 289, bytes([g289])),
                (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", conn_idle)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", tx_idle)),
            ])
        # wifi_slice preset nonzero: only a nonzero request clears it (states 0, 4, 64).
        for g404, a0 in ((0, 0), (0, 3), (4, 0), (4, 1), (64, 0), (64, 0x100)):
            yield case((a0,), [
                *pm_base, (g_pm + 15, bytes([1, 0])), (g_pm + 26, b"\x05"),
                (w42.RET_MAP["osi_slot_400"], pack("<I", 1)),
                (g_pm + 404, pack("<I", g404)), (g_pm + 1, b"\x01"),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", 1)),
            ])
        return
    if name == "pm_scale_listen_interval":
        for li, bi, g11, g34, g36 in (
            (0, 102400, 1, 1, 0), (1, 102400, 3, 1, 0), (3, 102400, 2, 3, 2),
            (5, 102400, 2, 1, 2), (5, 102400, 2, 1, 1), (10, 102400, 3, 1, 2),
            (7, 102400, 4, 1, 2), (5, 102400, 7, 1, 2), (4, 102400, 7, 1, 2), (100, 102400, 3, 1, 2),
        ):
            yield case((), [
                *pm_base, (w42.RET_MAP["wifi_nvs_get_sta_listen_interval"], pack("<I", li)),
                (g_pm + 52, pack("<I", bi)), (g_pm + 11, bytes([g11])),
                (g_pm + 34, pack("<H", g34)), (g_pm + 36, pack("<I", g36)),
            ])
        # pp-round4: a zero target (listen interval 0, or 1 against a 200 TU beacon)
        # clamped to 1 with DTIM 3, where 0 would round to 3; DTIM 1 with targets 2 and
        # 3 (remainder 0); and listen interval 1112 against a 101 TU beacon, where
        # 1112 * 102400 / 103424 = 1100.99 (the 102400 scale factor shows).
        for li, bi, g11 in ((0, 102400, 3), (1, 204800, 3), (2, 102400, 1), (3, 102400, 1),
                            (1112, 103424, 1)):
            yield case((), [
                *pm_base, (w42.RET_MAP["wifi_nvs_get_sta_listen_interval"], pack("<I", li)),
                (g_pm + 52, pack("<I", bi)), (g_pm + 11, bytes([g11])),
                (g_pm + 34, pack("<H", 1)), (g_pm + 36, pack("<I", 2)),
            ])
        return
    if name == "pm_on_channel":
        for g289, g14, g15, g26, g288, g456, g27, idle, wake_r, g576 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (2, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 0, 0, 0, 0, 0, 0, 0), (0, 1, 0, 1, 1, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 1, 0, 0, 0, 1, 1), (0, 1, 0, 0, 0, 1, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, 1, 0, 0, 0), (0, 1, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((), [
                *pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14, g15])),
                (g_pm + 26, bytes([g26])), (g_pm + 288, bytes([g288])), (g_pm + 456, bytes([g456])),
                (g_pm + 27, bytes([g27])), (g_pm + 576, bytes([g576])),
                (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", idle)),
                (w42.RET_MAP["pm_go_to_wake"], pack("<I", wake_r)),
            ])
        return
    if name == "pm_rx_beacon_process":
        for g15, a1, a0_ptr, g28, b1, b4, b5, cfg40 in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, buf0, 0, 4, 0, 0, 0),
            (1, 0, buf0, 0, 4, 0, 0, 1),
            (1, 0, buf0, 8, 4, 4, 0, 0),
            (1, 0, buf0, 16, 4, 0, 0x01, 0),
            (1, 0, buf0, 64, 4, 0, 0x01, 0),
            (1, 0, buf0, 16, 10, 0, 0xff, 1),
        ):
            yield case((a0_ptr, a1), [
                *pm_base, (g_pm + 15, bytes([g15])), (g_pm + 28, pack("<H", g28)),
                (buf0, bytes([5, b1, 0, 0, b4, b5, 0xff, 0xff])),
                (g_pm_cfg + 40, bytes([cfg40])),
            ])
        # TIM parsing edges (pm_process_tim's a1, the multicast bit, is recorded for this
        # target): AID octet equal to the first and the last bitmap octet, one either side,
        # AID bit 7 and an AID with bit 14 set, offset bit plus multicast bit in bitmap
        # control, a DTIM period byte (+3) unlike bitmap control (+4), neighbours of
        # g_pm_cfg+40 set, and the tim == NULL path.
        for aid, bmc, tlen, bitmap, cfg40, nb, tim in (
            (0, 1, 4, b"\x00", 0, 0, 1),
            (0, 0, 4, b"\x00", 0, 1, 1),
            (0, 1, 4, b"\x00", 1, 0, 1),
            (0, 1, 4, b"\x00", 0, 1, 1),
            (0x4009, 0, 4, b"\x02", 0, 0, 1),
            (1, 0, 4, b"\x00", 0, 0, 1),
            (9, 0, 4, b"\x02", 0, 0, 1),
            (17, 2, 4, b"\x02", 0, 0, 1),
            (17, 3, 4, b"\x02", 0, 0, 1),
            (16, 2, 4, b"\xfe", 0, 0, 1),
            (8, 2, 4, b"\xff", 0, 0, 1),
            (25, 2, 5, b"\x00\x02", 0, 0, 1),
            (33, 2, 5, b"\xff\xff\xff", 0, 0, 1),
            (15, 0, 5, b"\x00\x80", 0, 0, 1),
            (14, 0, 5, b"\x00\x80", 0, 0, 1),
            (15, 0, 5, b"\x00\x40", 0, 0, 1),
            (13, 1, 5, b"\x00\x20", 0, 1, 1),
            (0, 1, 4, b"\x00", 0, 0, 0),
        ):
            tim_bytes = bytes([5, tlen, 0, 0xff, bmc]) + bitmap + b"\x00" * 4
            yield case((buf0 if tim else 0, 0), [
                *pm_base, (g_pm + 15, bytes([1])), (g_pm + 28, pack("<H", aid)),
                (buf0, tim_bytes),
                (g_pm_cfg + 39, bytes([nb, cfg40, nb])),
            ])
        return
    if name == "pm_go_to_wake":
        for g14, g15, g16, g488, g26, g1, a0, a1, mst, mrt, mps, g21, idle, thr in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 2, 1, 0, 1, 0, 1, 0, 0, 0),
            (1, 1, 0, 0, 1, 0, 1, 0, 1, 1, 1, 0, 0, 0),
            (1, 1, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0),
            (1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1),
        ):
            yield case((a0, a1), [
                *pm_base, (g_pm + 14, bytes([g14, g15, g16])), (g_pm + 488, bytes([g488])),
                (g_pm + 26, bytes([g26])), (g_pm + 1, bytes([g1])), (g_pm + 21, bytes([g21])),
                (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])), (arena + 0x3be8, pack("<I", mps)),
                (w42.RET_MAP["ppCheckTxConnTrafficIdle"], pack("<I", idle)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", thr)),
            ])
        return
    if name == "pm_update_by_connectionless_status":
        for g289, g14, g396, g398, st_r, o400 in (
            (0, 0, 0, 0, 0, 0), (2, 0, 1, 0, 0, 0), (0, 1, 0, 0, 0, 0), (0, 1, 1, 10, 0, 0),
            (0, 1, 0, 10, 0xfffffffe, 0), (0, 1, 1, 10, 0xffffffff, 0), (0, 1, 0, 10, 0xffffffff, 1),
            (0, 1, 1, 10, 20, 0), (0, 1, 0, 10, 20, 1),
        ):
            yield case((), [
                *pm_base, (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14])),
                (g_pm + 396, bytes([g396])), (g_pm + 398, pack("<H", g398)),
                (w42.RET_MAP["pm_get_connectionless_status"], pack("<I", st_r)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
            ])
        return
    if name == "pm_enable_beacon_monitor_timer":
        for bof16_null, bof16_r, bof12_null, bof12_r, g360, g468, g14, dis, g470, g471, g388, g390, allow, tsf, g44 in (
            (1, 0, 1, 0, 0, 0, 1, 0, 0, 2, 0, 5, 0, 1000, 1000),
            (1, 0, 1, 0, 0, 0, 1, 0, 2, 2, 0, 5, 0, 1000, 1000),
            (0, 0, 1, 0, 1, 1, 1, 0, 0, 2, 0, 5, 0, 1000, 1000),
            (0, 1, 1, 0, 1, 0, 0, 0, 0, 2, 0, 5, 0, 1000, 1000),
            (0, 1, 1, 0, 1, 0, 1, 1, 0, 2, 0, 5, 1, 1000, 500000),
            (0, 1, 1, 0, 1, 0, 1, 1, 0, 2, 5, 5, 0, 0xffffffff, 1000),
            (0, 1, 0, 1, 1, 0, 1, 0, 0, 2, 0, 5, 0, 50000, 1000),
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 0, 50000, 1000),
            (0, 1, 0, 0, 1, 0, 1, 0, 1, 2, 5, 5, 1, 50000, 1000),
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 1, 0xffffffff, 500000),
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 1, 0xfffffffe, 0),
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 1, 55, 0),
            # Non-TSF delay (both loss_timeout bytes << 10) reaching the timer arm:
            # use_tsf returning 0, and use_tsf NULL.
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 0, 1000, 1000),
            (1, 0, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 0, 1000, 1000),
            # Wakeup disabled with 3 of 5 misses: the miss counter is left alone.
            (0, 1, 0, 0, 1, 0, 1, 1, 0, 2, 3, 5, 0, 50000, 1000),
            # boundary == tsf: (tsf + ahead) % interval == ahead + offset, so no delay is added.
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 2, 0, 5, 0, 104400, 1000),
        ):
            bof_ov = []
            if bof16_null: bof_ov.append((bof_tbl + 16, pack("<I", 0)))
            if bof12_null: bof_ov.append((bof_tbl + 12, pack("<I", 0)))
            yield case((g_pm,), [
                *pm_base, *bof_ov,
                (w42.RET_MAP["bof_slot_16"], pack("<I", bof16_r)),
                (w42.RET_MAP["bof_slot_12"], pack("<I", bof12_r)),
                (g_pm + 360, bytes([g360])), (g_pm + 468, bytes([g468])), (g_pm + 14, bytes([g14])),
                (g_pm + 384, bytes([2, 3, 2, 1])), (g_pm + 388, pack("<HH", g388, g390)),
                (g_pm + 470, bytes([g470, g471])),
                (g_pm + 44, pack("<I", g44)), (g_pm + 52, pack("<I", 102400)), (g_pm + 460, pack("<I", 2000)),
                (w42.RET_MAP["pm_beacon_miss_exceeded_wakeup_disabled"], pack("<I", dis)),
                (w42.RET_MAP["pm_beacon_monitor_tbtt_allowed"], pack("<I", allow)),
                (w42.RET_MAP["hal_get_sta_tsf"], pack("<I", tsf)),
            ])
        return
    if name == "pm_sleep":
        for mst, mrt, mps, g17, g19, g20, g21, g22, g15, g16, g292, qidle, txidle, o400, g26, g469, mode, g543, o264, g568, g572 in (
            # Mesh path
            (1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 3, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 4, 0, 0, 0, 0),
            (1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0),
            # Non-mesh path
            (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 1, 100, 200, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 1, 300, 200, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 1, 100, 200, 1),
            (0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0xffffffff, 200, 0),
            (1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
        ):
            yield case((), [
                *pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])),
                (arena + 0x3be8, pack("<I", mps)),
                (g_pm + 15, bytes([g15, g16, g17])), (g_pm + 19, bytes([g19, g20, g21, g22])),
                (g_pm + 26, bytes([g26])), (g_pm + 292, pack("<I", g292)),
                (g_pm + 469, bytes([g469])), (g_pm + 543, bytes([g543])),
                (g_pm + 568, pack("<II", g568, g572)),
                (w42.RET_MAP["ppCheckTxQIdle"], pack("<I", qidle)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", txidle)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["esp_wifi_get_mode"], pack("<I", mode)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        # Sleep path with nonzero state, so the deadline compare, the time stores and
        # the g_pm_cnt accounting are observable. osi_slot_264 returns hi word 1 for
        # lo 55 and 0xffffffff. Counter words are distinct so a wrong offset shows.
        cnt_words = pack("<IIIIIIIIIIIIIIII", 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88,
                         0x99, 0xaa, 7, 0xbb, 0xcc, 0xdd, 0xfffffff0, 3)
        cnt_tail = pack("<IIII", 0x80000000, 9, 0xee, 0xff)
        for mst, mps, qidle, txidle, o400, g26, g543, o264, dl_lo, dl_hi, g234, wake, mode in (
            # non-mesh flags path: deadline compares against a 64-bit now (hi 1)
            (0, 0, 0, 1, 1, 1, 1, 55, 10, 1, 0, (0x60, 0), 0),          # equal hi, lo past -> sleep
            (0, 0, 0, 1, 1, 1, 1, 55, 55, 1, 0, (0x60, 0), 0),          # now == deadline -> sleep
            (0, 0, 0, 1, 1, 1, 1, 55, 56, 1, 0, (0x60, 0), 0),          # now < deadline -> stay
            (0, 0, 0, 1, 1, 1, 1, 55, 10, 2, 0, (0x60, 0), 0),          # hi below -> stay
            (0, 0, 0, 1, 1, 1, 1, 55, 0x01000000, 0, 5, (0x60, 0), 0),  # hi above; guard words nonzero
            (0, 0, 0, 1, 1, 1, 1, 0xffffffff, 0xfffffff0, 1, 0, (0x10, 2), 0),
            # direct sleep (flags 0) with wrapping deltas
            (0, 0, 0, 1, 1, 0, 0, 55, 0, 0, 0, (0x60, 0), 0),
            (0, 0, 0, 1, 1, 0, 0, 0xffffffff, 0, 0, 0, (0x12345678, 3), 0),
            (0, 0, 0, 0, 0, 0, 0, 300, 0, 0, 0, (0x100, 0), 0),
            # mesh: wifi_slice bit 0 decides; bit 1 alone sleeps
            (1, 1, 1, 0, 1, 1, 0, 55, 0, 0, 0, (0x60, 0), 3),
            (1, 1, 1, 0, 1, 2, 0, 55, 0, 0, 0, (0x60, 0), 3),
            (1, 1, 1, 0, 1, 3, 0, 55, 0, 0, 0, (0x60, 0), 7),
        ):
            yield case((), [
                *pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, b"\x00"),
                (arena + 0x3be8, pack("<I", mps)),
                (g_pm + 15, bytes([1, 0, 1])), (g_pm + 26, bytes([g26])),
                (g_pm + 0x80, pack("<II", 0xdead, 0xbeef)), (g_pm + 0x88, pack("<II", *wake)),
                (g_pm + 469, b"\x01"), (g_pm + 543, bytes([g543])),
                (g_pm + 0x234, pack("<I", g234)), (g_pm + 568, pack("<II", dl_lo, dl_hi)),
                (arena + 0x2300, cnt_words), (arena + 0x2340, cnt_tail),
                (w42.RET_MAP["ppCheckTxQIdle"], pack("<I", qidle)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", txidle)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["esp_wifi_get_mode"], pack("<I", mode)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
            ])
        return
    if name == "pm_tx_data_process":
        for mst, mrt, mps, a0, a1, g2, chk, g14, g1, thr, o264, g112, g116, g432, g436, g15, wake_r, g36 in (
            (1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 100, 200, 0, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 300, 200, 0, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 100, 200, 1, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0xffffffff, 200, 0, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 100, 200, 0, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 300, 200, 0, 200, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 100, 200, 0, 200, 1, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0xffffffff, 200, 0, 200, 0, 1, 0, 0),
            # g14=1, g1=1
            (0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 0, 0, 1, 1, 1, 1, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 1, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 1, 1, 1, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 100, 200, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 300, 200, 0, 0, 0, 1, 2, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 100, 200, 1, 0, 0, 1, 1, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 0xffffffff, 200, 0, 0, 0, 1, 0, 0),
            # g14=1, g1=2
            (0, 0, 0, 0, 0, 0, 1, 1, 2, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 0, 0, 1, 1, 2, 1, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 1, 2, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 2, 0, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 1, 2, 1, 100, 200, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 2, 1, 100, 200, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 2, 1, 300, 200, 0, 0, 0, 1, 2, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 2, 1, 100, 200, 1, 0, 0, 1, 1, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 2, 1, 0xffffffff, 200, 0, 0, 0, 1, 0, 0),
            # g14=1, g1=0 and g1=3
            (0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1),
            (0, 0, 0, 1, 0, 0, 1, 1, 3, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (0, 0, 0, 1, 1, 0, 1, 1, 3, 0, 0, 0, 0, 0, 0, 1, 0, 0),
        ):
            yield case((a0, a1), [
                *pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])),
                (arena + 0x3be8, pack("<I", mps)), (g_pm + 1, bytes([g1, 0 if g2 == 2 else (g2 if (mst or g2) else a0)])),
                (g_pm + 14, bytes([g14, g15])), (g_pm + 36, pack("<I", g36)),
                (g_pm + 112, pack("<II", g112, g116)), (g_pm + 432, pack("<II", g432, g436)),
                (w42.RET_MAP["pm_check_state"], pack("<I", chk)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", thr)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
                (w42.RET_MAP["pm_go_to_wake"], pack("<I", wake_r)),
            ])
        # Round 3: 64-bit deadlines. osi_slot_264 returns hi = 1 for lo 55, so `now` is
        # 2^32 + 55 and the high words of wifi_slice_end (+0x74) and coex_period_rest
        # (+0x1b4) decide the compares: end below, equal to and above now with high word 1,
        # on the not-started path (in slice / out of slice) and the started dream/sleep path.
        for g14, g1, thr, end, rest in (
            (0, 0, 1, (200, 1), (0, 0)), (0, 0, 1, (50, 1), (0, 0)), (0, 0, 1, (55, 1), (0, 0)),
            (0, 0, 0, (0, 0), (100, 1)), (0, 0, 0, (0, 0), (50, 1)), (0, 0, 0, (0, 0), (55, 1)),
            (0, 0, 0, (40, 0), (20, 1)),
            (1, 1, 1, (200, 1), (0, 0)), (1, 1, 1, (50, 1), (0, 0)), (1, 2, 1, (55, 1), (0, 0)),
            (1, 2, 1, (200, 1), (0, 0)),
        ):
            yield case((0, 1), [
                *pm_base, (g_pm + 1, bytes([g1, 0])), (g_pm + 14, bytes([g14, 1])),
                (g_pm + 112, pack("<II", *end)), (g_pm + 432, pack("<II", *rest)),
                (w42.RET_MAP["pm_check_state"], pack("<I", 1)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", thr)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", 55)),
                (w42.RET_MAP["pm_go_to_wake"], pack("<I", 0)),
            ])
        return
    if name == "pm_coex_separate_connectionless_window":
        # Conservative labels (C3 snowball 07 audit, strength/audit-C.md; they only under-count):
        # window_time (+424/+428) has hi word 0 (at most 65,535,000 us); window_start (+416/+420)
        # and interval_start (+408/+412) are not later than now; rest (+432/+436) has hi word 0.
        # slice_end 2^32 us or more ahead of now IS in domain (review 13: the
        # pm_coex_recalculate_wifi_time_slice store now - r + d wraps to ~2^64 early in uptime under
        # a peer beacon interval of 65535 and a peer TSF), so that label is gone. Now is osi slot
        # 264 (the stub's hi word is 1 only for lo 0xffffffff/0xfffffffe/55).
        import domain_label

        def now_of(lo):
            return ((1 if lo in (0xffffffff, 0xfffffffe, 55) else 0) << 32) | lo
        rows = (
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 2, 0, 1, 0, 100, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 1, 0, 100, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 0, 300, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 0, 100, 200, 1, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 0, 0xffffffff, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 1, 0, 100, 200, 0, 0, 0, 0, 0, 50, 0, 0, 0),
            # g398 != 0
            (1, 0, 1, 1, 10, 100, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 100, 200, 1, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 1, 10, 100, 200, 0, 0, 0, 0, 0, 500, 0, 100, 0),
            (1, 0, 1, 1, 10, 100, 200, 0, 0, 0, 0, 0, 50, 0, 100, 0),
            (1, 0, 1, 1, 10, 100, 200, 0, 0, 0, 0, 0, 50, 0, 500, 1),
            # o264 >= g112 -> 0x20a path
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 50000, 0, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 50000, 0, 50, 0, 500, 0),
            (1, 0, 1, 1, 10, 500, 200, 0, 0, 0, 0, 0, 10, 0, 10, 0),
            (1, 0, 1, 1, 0, 0, 100, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 300, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 400, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 1000, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 0, 50, 0, 50, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 1, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 100, 0, 200, 1, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 500, 0, 200, 0, 50, 0, 100, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 500, 0, 200, 0, 50, 0, 1000, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 1000, 0, 100, 0, 50, 0, 50000, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 1000, 0, 100, 0, 50, 0, 100, 0),
            (1, 0, 1, 0, 10, 300, 200, 0, 500, 0, 200, 0, 50, 0, 1000, 1),
            (1, 0, 1, 0, 10, 0xffffffff, 200, 0, 100, 0, 200, 0, 50, 0, 500, 1),
            # disconnected_state == 1 (the <= ENABLED edge) with started clear
            (1, 1, 0, 0, 0, 100, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            # awake: window start high word 1 (the +4 word of window_start)
            (1, 0, 1, 1, 10, 100, 200, 0, 0, 0, 0, 0, 50, 1, 500, 0),
            # interval 0: now == deadline, and now == deadline - 1 (remaining 1)
            (1, 0, 1, 0, 0, 200, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 0, 199, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            # interval set: now == deadline takes the interval/limit branch
            (1, 0, 1, 0, 10, 200, 200, 0, 0, 0, 0, 0, 50, 0, 500, 0),
            # interval 1 (+1000), now 300, deadline 200, rest 1100: limit 1000 and
            # next = interval_start + 700. gap = next - limit against window:
            (1, 0, 1, 0, 1, 300, 200, 0, 350, 0, 1100, 0, 0, 0, 100, 0),   # 2*50 == 100
            (1, 0, 1, 0, 1, 300, 200, 0, 330, 0, 1100, 0, 0, 0, 100, 0),   # 2*30 < 100 < 4*30
            (1, 0, 1, 0, 1, 300, 200, 0, 300, 0, 1100, 0, 0, 0, 1, 0),     # next == limit, window 1
            # In-domain witnesses (audit): now just below the 32-bit wrap with slice_end 0x200 us
            # ahead, on the window path and the interval path (0x100, 0x170); case 30 with
            # window_time hi 0 (0x174); a late interval (0x232); a stale slice (0x25a).
            (1, 0, 1, 0, 0, 0xffffff00, 0x100, 1, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 0xffffff00, 0x100, 1, 0, 0, 0, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 0xffffffff, 200, 0, 100, 0, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 1, 5000, 200, 0, 100, 0, 200, 0, 50, 0, 500, 0),
            (1, 0, 1, 0, 10, 5000, 200, 0, 100, 0, 200, 0, 50, 0, 500, 0),
            # Review 13's retail witness (0x190 taken): now = 8 s, slice_end = 0xfffffffffee688ec
            # as stored by pm_coex_recalculate_wifi_time_slice (TSF 60 s, beacon interval 65535,
            # phase0 50), with a wake interval and window set.
            (1, 0, 1, 0, 10, 8000000, 0xfee688ec, 0xffffffff, 0, 0, 0, 0, 50, 0, 500, 0),
        )
        for o400, g289, g14, g396, g398, o264, g112, g116, g408, g412, g432, g436, c32, c36, c40, c44 in rows:
            now = now_of(o264)
            why = [w for w, bad in (
                ("window_time hi word set", c44),
                ("window_start later than now", ((c36 << 32) | c32) > now),
                ("interval_start later than now", ((g412 << 32) | g408) > now),
                ("rest hi word set", g436)) if bad]
            item = case((), [
                *pm_base, (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (g_pm + 289, bytes([g289])), (g_pm + 14, bytes([g14])),
                (g_pm + 396, bytes([g396])), (g_pm + 398, pack("<H", g398)),
                (g_pm + 112, pack("<II", g112, g116)),
                (g_pm + 408, pack("<II", g408, g412)),
                (g_pm + 432, pack("<II", g432, g436)),
                (g_pm + 416, pack("<IIII", c32, c36, c40, c44)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", 200)),
                (w42.RET_MAP["osi_slot_440"], pack("<I", 0 if (o264 == 0 and g112 == 100) else 50)),
            ])
            yield (item[0], domain_label.label(item[1], "; ".join(why))) if why else item
        return
    if name == "pm_tx_null_data_done_process":
        vif_p, bss_p = arena + 0x1700, arena + 0x1800
        for mst, mrt, mps, a0, a1, a2, g9, g15, g16, g21, g22, g14, chk, g1, g488, has_vif, has_bss, bss820, g456, g26, qw, g468, g543, o400, g27, o264, g568, g572, thr in (
            (1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 2, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 20, 1, 0, 1, 0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 100, 200, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 300, 200, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 100, 200, 1, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0xffffffff, 200, 0, 0),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 2, 0, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((a0, a1, a2), [
                *pm_base, (arena + 0x3be4, bytes([mst])), (arena + 0x367c, bytes([mrt])),
                (arena + 0x3be8, pack("<I", mps)),
                (g_pm + 9, bytes([g9])), (g_pm + 14, bytes([g14, g15, g16])), (g_pm + 1, bytes([g1])),
                (g_pm + 21, bytes([g21, g22])), (g_pm + 26, bytes([g26, g27])),
                (g_pm + 456, bytes([g456])), (g_pm + 468, bytes([g468])),
                (g_pm + 488, bytes([g488])), (g_pm + 543, bytes([g543])),
                (g_pm + 568, pack("<II", g568, g572)),
                (ic + 16, pack("<I", vif_p if has_vif else 0)),
                (vif_p + 228, pack("<I", bss_p if has_bss else 0)),
                (bss_p + 820, bytes([bss820])),
                (w42.RET_MAP["pm_check_state"], pack("<I", chk)),
                (w42.RET_MAP["pm_tx_null_data_done_quick_wake_process"], pack("<I", qw)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", o264)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", thr)),
            ])
        # Round 3. Not mesh; pm_check_state 1 so nothing returns early.
        # (kind, status, ka, retries, on_channel, probing, wake_p, sleep_p, sending_ka,
        #  wifi_slice, state, tbtt_quick_wake, reserved_21f, now_lo, deadline (lo, hi))
        for (kind, status, ka, retries, onch, probing, wp, sp, ska, wsl, st, tqw, r21f,
             now, dl) in (
            # on_channel/probing both 0 and both 1 with no keep-alive: completed = 1
            # (the `&&` of the first test), for a sleep null and a wake null
            (1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 100, (0, 0)),
            (1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            # wake-null retries 14..17 on channel (the `> 15` limit)
            (0, 0, 0, 14, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 15, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 16, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 17, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            # quick-wake argument (status == 1) for status 1, 2 and 0 when completed
            (0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 2, 0, 16, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            (0, 0, 0, 16, 1, 0, 1, 0, 0, 1, 0, 0, 0, 100, (0, 0)),
            # keep-alive sent at a time whose high word is 1 (lo 55 and 0xfffffffe);
            # a wake null is pending, or the body returns before the keep-alive
            (0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 55, (0, 0)),
            (0, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0xfffffffe, (0, 0)),
            (1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 55, (0, 0)),
            # second sleep deadline with now = 2^32 + 55
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 55, (100, 1)),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 55, (10, 1)),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 55, (55, 1)),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 55, (0, 2)),
            (1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 55, (0xffffffff, 0)),
        ):
            yield case((kind, status, ka), [
                *pm_base,
                (g_pm + 1, bytes([st])), (g_pm + 9, bytes([retries])),
                (g_pm + 14, bytes([1, onch, probing])), (g_pm + 21, bytes([wp, sp])),
                (g_pm + 26, bytes([wsl, 0])),
                (g_pm + 468, bytes([tqw])), (g_pm + 488, bytes([ska])), (g_pm + 543, bytes([r21f])),
                (g_pm + 568, pack("<II", *dl)),
                (ic + 16, pack("<I", vif_p)), (vif_p + 228, pack("<I", bss_p)), (bss_p + 820, b"\x00"),
                (w42.RET_MAP["pm_check_state"], pack("<I", 1)),
                (w42.RET_MAP["pm_tx_null_data_done_quick_wake_process"], pack("<I", 1)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", now)),
                (w42.RET_MAP["pm_is_in_wifi_slice_threshold"], pack("<I", 1)),
            ])
        return
    if name == "pm_update_params":
        for g470, o400, g469, g44, g48, g68, o328, g13, g36 in (
            (0, 0, 0, 3000, 1500, 1, 1, 0, 0),
            (1, 0, 0, 0, 1500, 1, 2, 1, 0),
            (1, 0, 0, 3000, 0, 1, 1, 1, 1),
            (1, 1, 0, 3000, 1500, 1, 1, 1, 0),
            (1, 1, 1, 3000, 1500, 1, 2, 0, 0),
        ):
            yield case((), [
                *pm_base, (g_pm + 470, bytes([g470])), (g_pm + 469, bytes([g469])),
                (g_pm + 44, pack("<II", g44, g48)), (g_pm + 52, pack("<I", 102400)),
                (g_pm + 68, pack("<I", g68)), (g_pm + 13, bytes([g13])), (g_pm + 36, pack("<I", g36)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["osi_slot_328"], pack("<I", o328)),
            ])
        # pp-round4: the next-TBTT computation (tbtt_index 0) with a TSF 1000 us past a
        # 102400 boundary, so tsf +/- tbtt_ahead_time (3000) land in different beacon
        # periods; a TSF with high word 1 (low word 55, the shared stub's rule), and a
        # nonzero beacon_offset (g_pm+0x1cc) so its sign shows.
        for tsf_lo, boff in ((7 * 102400 + 1000, 0), (7 * 102400 + 1000, 500), (55, 0), (55, 700),
                             (0xffffffff, 102399)):
            yield case((), [
                *pm_base, (g_pm + 470, bytes([0])), (g_pm + 469, bytes([0])),
                (g_pm + 44, pack("<II", 3000, 1500)), (g_pm + 52, pack("<I", 102400)),
                (g_pm + 68, pack("<I", 1)), (g_pm + 13, bytes([0])), (g_pm + 36, pack("<I", 0)),
                (g_pm + 0x1cc, pack("<I", boff)),
                (w42.RET_MAP["hal_get_sta_tsf"], pack("<I", tsf_lo)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", 0)),
                (w42.RET_MAP["osi_slot_328"], pack("<I", 1)),
            ])
        return
    if name == "pm_coex_schm_process":
        yield case((), [*pm_base, (w42.RET_MAP["osi_slot_448"], pack("<I", 0))])
        for b0, b1, g404, idle, slp, g14, g15, g542 in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 1, 0, 0, 0, 0),
            (1, 1, 0, 0, 1, 1, 1, 0),
            (1, 1, 4, 0, 0, 1, 1, 0),
            (1, 1, 4, 0, 0, 1, 0, 0),
            (1, 1, 4, 0, 0, 1, 1, 1),
            (1, 1, 64, 0, 0, 1, 1, 0),
            (1, 2, 0, 0, 0, 1, 1, 0),
            (1, 2, 0, 0, 1, 0, 1, 0),
            (1, 3, 4, 1, 0, 1, 0, 0),
            (1, 3, 4, 0, 0, 1, 1, 1),
            (1, 4, 0, 0, 0, 1, 1, 0),
            (1, 4, 0, 0, 1, 1, 1, 0),
            (1, 7, 64, 1, 0, 0, 1, 0),
        ):
            yield case((), [
                *pm_base, (w42.RET_MAP["osi_slot_448"], pack("<I", buf1)),
                (buf1, bytes([b0, b1, 0, 0])), (g_pm + 404, pack("<I", g404)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", idle)),
                (w42.RET_MAP["pm_is_sleeping"], pack("<I", slp)),
                (g_pm + 14, bytes([g14, g15])), (g_pm + 542, bytes([g542])),
                (g_pm + 64, pack("<I", 10000)), (g_pm + 120, pack("<I", 50000)),
            ])
        # Nonzero slice length (osi 440 unit x osi 444 scale x schedule[0]; both slots
        # returned 0 above, so delta was 0) with a start time whose high word is 1
        # (osi_slot_264 returns hi = 1 for lo 55 / 0xfffffffe), so the 64-bit
        # wifi_slice_end, coex_period_rest and coex_slice_deadline words are visible;
        # spans below, equal to and above delta for the borrow word; coex_schm_status 1
        # against the ~64 mask.
        for b0, b1, g404, t264, unit, scale, per, g14, g15 in (
            (3, 2, 0, 55, 7, 100, 0, 1, 1), (3, 2, 1, 55, 7, 100, 0, 1, 1),
            (2, 2, 1, 0xfffffffe, 9, 50, 1, 1, 1), (2, 2, 0, 0xfffffffe, 9, 50, 10, 0, 1),
            (5, 1, 0, 55, 7, 100, 0, 1, 1), (5, 1, 0, 0xfffffffe, 7, 100, 0, 0, 1),
            (5, 3, 0, 55, 3, 1000, 2, 1, 0), (4, 7, 1, 0xffffffff, 1, 1000, 3, 1, 1),
            (1, 4, 0, 55, 7, 100, 0, 1, 1),
            (0, 2, 1, 55, 7, 100, 3, 1, 1),  # delta 0: remaining == span, no borrow
        ):
            yield case((), [
                *pm_base, (w42.RET_MAP["osi_slot_448"], pack("<I", buf1)),
                (buf1, bytes([b0, b1, 0, 0])), (g_pm + 404, pack("<I", g404)),
                (w42.RET_MAP["ppCheckTxIdle"], pack("<I", 1)),
                (w42.RET_MAP["osi_slot_264"], pack("<I", t264)),
                (w42.RET_MAP["osi_slot_440"], pack("<I", unit)),
                (w42.RET_MAP["osi_slot_444"], pack("<I", scale)),
                (w42.RET_MAP["pm_coex_schm_overall_period_get"], pack("<I", per)),
                (g_pm + 14, bytes([g14, g15])),
                (g_pm + 64, pack("<I", 10000)), (g_pm + 120, pack("<I", 50000)),
            ])
        return
    if name == "pm_update_next_tbtt":
        for g18, o400, g360, g468, g14, g15, g36, bof_null, bof12 in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 1, 1, 0, 0, 0),
            (1, 0, 1, 1, 1, 1, 1, 0, 0),
            (1, 0, 1, 0, 0, 1, 2, 0, 0),
            (1, 0, 1, 0, 1, 1, 2, 1, 0),
            (1, 0, 1, 0, 1, 1, 1, 0, 1),
            (1, 1, 1, 0, 1, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, 1, 0, 0, 0),
        ):
            bof_ov = [(bof_tbl + s, pack("<I", 0)) for s in (4, 12)] if bof_null else []
            yield case((1000, buf1, buf2), [
                *pm_base, *bof_ov, (g_pm + 18, bytes([g18])), (g_pm + 360, bytes([g360])),
                (g_pm + 468, bytes([g468])), (g_pm + 14, bytes([g14, g15])),
                (g_pm + 36, pack("<I", g36)), (g_pm + 52, pack("<I", 102400)),
                (g_pm + 11, b"\x02"), (g_pm + 34, pack("<H", 3)),
                (buf1, pack("<II", 50000, 0)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["bof_slot_12"], pack("<I", bof12)),
            ])
        # 64-bit timestamps with a nonzero high word, a nonzero beacon_offset
        # (+0x1cc) and a STA TSF whose high word is 1 (the stub returns hi = 1
        # for lo 0xffffffff, 0xfffffffe and 55), so both next_tbtt sums and
        # the hi/lo composition reach hal_set_sta_tbtt and g_pm.next_tbtt.
        for g36, o400, ts_lo, ts_hi, tsf_lo, boff in (
            (0, 0, 0x89abcdef, 0x00000005, 0xffffffff, 2000),
            (1, 0, 0xfffff000, 0x00000001, 55, 3000),
            (2, 1, 0x00001234, 0x80000000, 0xfffffffe, 70000),
            # STA TSF 10 us past a 102400 us boundary (hi 0): tsf + advance and
            # tsf - advance fall in different beacon periods.
            (0, 0, 0x89abcdef, 0x00000005, 102400 * 1000 + 10, 2000),
            (1, 0, 0x89abcdef, 0x00000005, 102400 * 7 + 10, 2000),
        ):
            yield case((1000, buf1, buf2), [
                *pm_base, (g_pm + 18, b"\x01"), (g_pm + 360, b"\x01"),
                (g_pm + 14, b"\x01\x01"),
                (g_pm + 36, pack("<I", g36)), (g_pm + 52, pack("<I", 102400)),
                (g_pm + 11, b"\x02"), (g_pm + 34, pack("<H", 3)),
                (g_pm + 0x1cc, pack("<I", boff)),
                (buf1, pack("<II", ts_lo, ts_hi)),
                (w42.RET_MAP["osi_slot_400"], pack("<I", o400)),
                (w42.RET_MAP["hal_get_sta_tsf"], pack("<I", tsf_lo)),
            ])
        return
    nargs = 0 if params == "void" else len(params.split(","))
    is_ptr = any(k in name for k in ("parse", "process_tim", "data_rx", "beacon_rx", "on_beacon", "txcb", "sleep_for", "set_tx_null", "register", "callback", "ready_cb",
                                      "get_tbtt_count", "save_tbtt_info", "beacon_monitor", "send_sleep_null_cb", "send_wake_null_cb", "beacon_loss_info_get", "local_tsf", "handle_tbtt_interval", "timestamp_statistic", "update_next_tbtt"))
    node0 = arena + 0x1500
    node1 = arena + 0x1520
    alloc_buf = arena + 0x1600
    if name == "pm_set_beacon_filter":
        # Elapsed MAC-clock time exactly at, and one past, g_pm_cfg +4
        # (beacon_filter_timeout, 1,000,000 us in the retail config).
        now = 0x00100000
        for elapsed in (1000000, 1000001):
            yield case((1,), [
                *pm_base,
                (arena + 0x890, pack("<I", now)),
                (g_pm + 40, pack("<I", (now - elapsed) & 0xffffffff)),
            ])
    # Canonical active-PM cases + diverse sweep
    for idx_c, (v0, v1, v2, v3, st, g_fill, m_st, m_rt, ret_v, wdev_f, cfg_mode) in enumerate((
        # Canonical active PM (g_pm[14]=1, g_pm[15]=1, g_pm[16]=0, g_pm[18]=0, g_pm[360]=1, g_pm[468]=0)
        (0, 0, 0, 0, 0, -100, 0, 0, 0, 0x00, 0),
        (1, 1, 1, 1, 1, -101, 1, 0, 1, 0x01, 1),
        (2, 2, 2, 0, 2, -102, 1, 1, 2, 0x00, 2),
        (3, 0, 4, 1, 3, -103, 0, 0, 0, 0xff, 0),
        (4, 1, 0, 0, 4, -104, 1, 0, 1, 0x01, 1),
        (5, 0, 1, 1, 0, -105, 1, 0, 100, 0x00, 2),
        (0, 1, 0, 0, 1, -106, 0, 0, 0xffffffff, 0xff, 0),
        (1, 0, 1, 0, 2, -107, 1, 1, 0, 0x01, 1),
        (0, 0, 0, 0, 0, -108, 1, 0, 1, 0x00, 2),
        (1, 1, 0, 1, 1, -109, 0, 0, 0, 0xff, 0),
        (2, 0, 1, 0, 2, -110, 1, 0, 3, 0x01, 1),
        (0, 2, 0, 1, 3, -111, 0, 1, 1, 0x00, 2),
        # Full-fill & edge-value cases
        (0, 0, 0, 0, 0, 0x00, 0, 0, 0, 0x00, 0),
        (1, 1, 1, 1, 1, 0x01, 1, 0, 1, 0x01, 1),
        (2, 2, 2, 0, 2, 0x02, 1, 1, 2, 0x00, 2),
        (3, 0, 4, 1, 3, 0x03, 0, 0, 0, 0xff, 0),
        (4, 1, 0, 0, 4, 0x04, 1, 0, 1, 0x01, 1),
        (5, 0, 1, 1, 5, 0x05, 1, 1, 3, 0x00, 2),
        (6, 2, 0, 1, 6, 0x00, 0, 0, 0xffffffff, 0xff, 0),
        (0, 1, 1, 0, 7, 0xff, 1, 0, 1, 0x01, 1),
        (1, 0, 0, 0, 0, 0xff, 0, 0, 0, 0x00, 3),
        (10, 10, 10, 0, 1, 0x08, 1, 0, 1000, 0x00, 0),
        (100, 50, 20, 1, 2, 0x10, 1, 1, 0, 0xff, 1),
        (0xffff, 0, 0, 0, 3, 0x20, 0, 0, 2, 0x01, 2),
        (0xffffffff, 0xffffffff, 0, 0, 4, 0x40, 1, 0, 0x7fffffff, 0x00, 0),
        (0, 0, 0, 0, 0, 0x80, 0, 0, 0, 0xff, 0),
        (1, 0, 1, 1, 1, -1, 1, 0, 0, 0x00, 3),
        (0, 1, 2, 0, 2, -2, 0, 0, 0xffffffff, 0x01, 0),
        (3, 3, 3, 0, 0, -3, 1, 1, 50000, 0x00, 1),
        (0, 0, 0, 0, 3, -4, 0, 0, 1, 0x00, 2),
        (1, 2, 3, 4, 1, -5, 1, 0, 0, 0xff, 0),
        (0, 0, 0, 0, 2, -6, 1, 0, 2, 0x01, 1),
    )):
        a0 = (g_pm if ("beacon_monitor" in name and idx_c % 2 == 1) else buf0) if is_ptr else v0
        a1 = buf1 if is_ptr else v1
        a2 = buf2 if is_ptr else v2
        raw_args = (a0, a1, a2, v3, buf2 if is_ptr else 0, buf1 if is_ptr else 0, buf0 if is_ptr else 0, 0)[:nargs]
        if name in ("pm_on_data_tx", "pm_on_data_tx_done"):
            # arity-crossarchive-01: their retail callers pass flags (ppMapTxQueue: the ifx bit
            # and 0/1; ppProcTxDone: three 0/1-or-byte flags), forwarded to pm_tx_data_process /
            # pm_tx_data_done_process. Case 0 of pm_on_data_tx_done takes the keep-alive path
            # (a0 and a2 set), which seqdiff's regression 32->33@759 replays.
            flags = (1 if idx_c % 4 != 3 else 0, (idx_c >> 1) & 1, 1 if idx_c % 3 != 2 else 0)
            raw_args = flags[:nargs] if name == "pm_on_data_tx_done" else (idx_c & 1, (idx_c >> 1) & 1)
        ret_writes = [(w42.RET_MAP[cb], pack("<I", ret_v)) for cb in w42.CALLBACKS if not cb.startswith(("__", "wifi_log"))]
        ret_writes.append((w42.RET_MAP["tsf_hal_get_tbtt_interval"], pack("<I", 102400 if ret_v else 0)))
        ret_writes.append((w42.RET_MAP["wifi_nvs_get_sta_listen_interval"], pack("<I", 3 if ret_v else 1)))
        ret_writes.append((w42.RET_MAP["osi_slot_448"], pack("<I", buf1 if ret_v else 0)))
        ret_writes.append((w42.RET_MAP["osi_slot_360"], pack("<I", alloc_buf if ret_v else 0)))
        if g_fill <= -100:
            k = -g_fill - 100
            gpm_bytes = bytearray(584)
            gpm_bytes[0] = st
            gpm_bytes[1] = k % 5
            gpm_bytes[11] = 1 + (k % 3)
            gpm_bytes[14] = 1
            gpm_bytes[15] = 1 if (k != 9) else 0
            gpm_bytes[16] = 1 if (k == 8) else 0
            gpm_bytes[18] = 1 if (k == 7) else 0
            gpm_bytes[20] = k & 1
            gpm_bytes[21] = (k >> 1) & 1
            gpm_bytes[22] = (k >> 2) & 1
            gpm_bytes[26:28] = pack("<H", 1 + (k % 3))
            gpm_bytes[28:30] = pack("<H", 1 + (k % 5))
            gpm_bytes[40:44] = pack("<I", 100000 if (k & 1) else 0)
            gpm_bytes[52:56] = pack("<I", 102400 if (k & 1) else 0)
            gpm_bytes[289] = k % 4
            gpm_bytes[360] = 1 if (k != 10) else 0
            gpm_bytes[398:400] = pack("<H", (k * 10) if (k & 1) else 0)
            gpm_bytes[468] = 1 if (k == 11) else 0
            gpm_bytes[470] = k % 3
            gpm_bytes[471] = 2
            gpm_bytes[540] = k & 1
            gpm_bytes[542] = k & 1
        elif g_fill >= 0:
            gpm_bytes = bytearray([g_fill] * 584)
            gpm_bytes[0] = st
            gpm_bytes[1] = idx_c % 5
        else:
            k = -g_fill
            gpm_bytes = bytearray(584)
            for i in range(584):
                if k <= 4:
                    gpm_bytes[i] = 1 if ((i + k) % (k + 1) == 0) else 0
                else:
                    gpm_bytes[i] = (i * 13 + k * 7) % 5
            gpm_bytes[0] = st
            gpm_bytes[1] = idx_c % 5
        cfg_bytes = bytearray(b"\x00" * 76) if cfg_mode == 3 else bytearray(pm_cfg_retail)
        if cfg_mode in (1, 2):
            cfg_bytes[60] = 1
            cfg_bytes[75] = cfg_mode
        elif cfg_mode == 0:
            cfg_bytes[75] = 0
        bof_override = [(bof_tbl + slot, pack("<I", 0)) for slot in range(0, 56, 4)] if (idx_c % 4 == 3) else []
        mqf_override = [(arena + 0x3b00 + 148, pack("<I", 0))] if (idx_c % 4 == 2) else []
        if name == "pbus_rx_dco_cal":
            ret_writes = [
                (addr, pack("<I", ((idx_c % 6) << 6) | (idx_c & 0x3f)) if addr == w43.RET_MAP["phyfun_slot_464"] else val)
                for addr, val in ret_writes
            ]
        yield case(raw_args, [
            *pm_base,
            *bof_override,
            *mqf_override,
            (g_pm, bytes(gpm_bytes)),
            (g_pm + 356, pack("<I", node0 if (idx_c % 3 != 0) else 0)),
            (node0, pack("<II", 0 if idx_c == 1 else buf2, node1 if (idx_c % 2 == 1) else 0)),
            (node1, pack("<II", buf0, 0)),
            (buf0, pack("<IIII", 10 if (idx_c % 2) else 0, 20, 30, 40)),
            (buf0 + 44, pack("<I", buf1)),
            (buf1, pack("<IIII", 0, ret_v & 0xffffffff, g_fill & 0xff, st)),
            (buf2, pack("<IIII", 5 if (idx_c % 3) else 25, 10, 0, 0)),
            (alloc_buf, b"\x00" * 64),
            (arena + 0x22d0, bytes([g_fill & 0xff]) * 20),
            (arena + 0x22e8, pack("<Q", 0x10000 if st & 1 else 0)),
            (arena + 0x22f0, pack("<III", w42.ADDR_MAP["cb_offchan_ready"] if st & 1 else 0, buf2, w42.ADDR_MAP["cb_tx_null"])),
            (arena + 0x2400, bytes([wdev_f]) * 56),
            (g_pm_cfg, bytes(cfg_bytes)),
            (arena + 0x367c, bytes([m_rt])),
            (arena + 0x3be4, bytes([m_st])),
            (arena + 0x3be8, bytes([st & 3])),
            *ret_writes,
        ])
    if name == "pm_on_data_rx":
        # After the generic pass: the frame-control byte's bit 0 against bit 1, and
        # arg3 bit 5 against its neighbours, with pm_sleep_for returning nonzero.
        for fc, a3 in ((0x01, 0x20), (0x02, 0x20), (0x03, 0x10), (0x01, 0x40), (0x00, 0x60),
                       (0x01, 0xffffffdf), (0x00, 0x30)):
            yield case((buf1, 9, buf0, a3), [
                *pm_base, (buf0, bytes([fc, 0xff])),
                (w42.RET_MAP["pm_sleep_for"], pack("<I", 1)),
            ])
    if name == "pm_allow_to_enable_bcn_filter":
        # After the generic pass: the MAC timer register (0x60035000, set through the
        # case overlay) minus g_pm+40 against g_pm_cfg+4, at, below and above the limit
        # and wrapped; neighbouring bytes of every field read are nonzero so a shifted
        # offset changes the result.
        base_t, limit = 0x11223344, 1000
        for elapsed, c2, p15, p16, p18 in (
            (limit, 1, 1, 0, 0), (limit - 1, 1, 1, 0, 0), (limit + 1, 1, 1, 0, 0),
            (5, 1, 1, 0, 0), (-1, 1, 1, 0, 0), (5, 0, 1, 0, 0), (5, 1, 0, 0, 0),
            (5, 1, 1, 1, 0), (5, 1, 1, 0, 1),
        ):
            pm_bytes = bytearray(range(0x80, 0x80 + 48))
            pm_bytes[14:20] = bytes([0, p15, p16, 1, p18, 1])
            pm_bytes[40:44] = pack("<I", base_t)
            cfg_bytes = bytes([0x5a, 0x5a, c2, 0x5a]) + pack("<I", limit) + bytes([0x5a, 0x5a])
            args, memory = case((), [*pm_base, (g_pm, bytes(pm_bytes)), (g_pm_cfg, cfg_bytes)])
            memory = CaseMemory(memory)
            memory.overlay = ((0x60034ffc, bytes([0xa5] * 4) + pack("<I", (base_t + elapsed) & 0xffffffff)
                               + bytes([0x77] * 4)),)
            yield args, memory
    if name == "pm_get_tbtt_count":
        # pp-round4, after the generic pass (whose cases leave g_pm.beacon_interval 0 in
        # 9 of 32, a divide by zero): real beacon intervals. g_pm+0x2c tbtt_ahead_time,
        # +0x34 beacon_interval, +0x1cc beacon_offset; hal_get_sta_tsf and
        # hal_tsf_get_tbttstart return the low word (high word 1 only for 55,
        # 0xfffffffe and 0xffffffff, the shared stub's rule); tsf_hal_get_tbtt_interval
        # stores the interval (wave42_callbacks, this target only; retail's callee writes
        # (MAC reg << 10) & 0x3fffc00 at index 0, so intervals are multiples of 1024). Covers period
        # 1 (interval below, at and just under twice the step), 3 and 10, a remainder
        # at 0 and step - 1, carries out of tsf + ahead and + offset, a TBTT start
        # after the shifted time (64-bit wrap), and the two outputs aliased.
        bi = 102400
        for tsf, start, interval, ahead, step, boff, alias in (
            (50_000_123, 10_240_000, 3 * bi, 2000, bi, 0, 0),
            (50_000_123, 10_240_000, 3 * bi + 1024, 2000, bi, 500, 0),
            (50_000_123, 10_240_000, bi, 2000, bi, 0, 0),
            (50_000_123, 10_240_000, bi - 1024, 2000, bi, 0, 0),
            (50_000_123, 10_240_000, 2 * bi - 1024, 2000, bi, 0, 0),
            (10 * bi - 2000, 0, 10 * bi, 2000, bi, 0, 0),
            (10 * bi - 2001, 0, 10 * bi, 2000, bi, 0, 0),
            (7 * bi + 13, 3 * bi + 13, 2 * bi, 0, bi, 0x5a5, 0),
            (55, 0x8000_0000, 3 * bi, 2000, bi, 0, 0),
            (0xffffffff, 0x4000_0000, 3 * bi, 2000, bi, 0, 0),
            (0xfffffffe, 55, 5 * 204800, 1, 204800, 0xfffffff0, 0),
            (1_000_000, 2_000_000, 3 * bi, 2000, bi, 0, 0),
            (123_456_789, 1000, 4 * 1024, 300, 1024, 7, 0),
            (50_000_123, 10_240_000, 3 * bi, 2000, bi, 0, 1),
        ):
            pm_bytes = bytearray((0x40 + i) & 0xff for i in range(0x1d4))
            pm_bytes[0x2c:0x30] = pack("<I", ahead)
            pm_bytes[0x34:0x38] = pack("<I", step)
            pm_bytes[0x1cc:0x1d0] = pack("<I", boff)
            yield case((buf0, buf0 if alias else buf1), [
                *pm_base,
                (g_pm, bytes(pm_bytes)),
                (buf0, pack("<II", 0xa5a5a5a5, 0x3c3c3c3c)),
                (buf1, pack("<II", 0x5a5a5a5a, 0xc3c3c3c3)),
                (w42.RET_MAP["hal_get_sta_tsf"], pack("<I", tsf)),
                (w42.RET_MAP["hal_tsf_get_tbttstart"], pack("<I", start)),
                (w42.RET_MAP["tsf_hal_get_tbtt_interval"], pack("<I", interval)),
            ])
    return
    return FALLTHROUGH
