# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave24', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave24_callbacks as w24
    from cases import NVS_PTR
    s_init = arena + 0x3400
    resp_ctx = arena + 0x3410
    t1_off = arena + 0x3420
    menu = arena + 0x3740
    nvs_ptr = NVS_PTR
    nvs_buf = arena + 0x2000
    if name == "ftm_burst_dur_to_usec":
        for v in (0, 1, 2, 3, 5, 10, 11, 12, 15, 255):
            yield case((v,), [])
        return
    if name in ("ieee80211_ftm_measurement_txcb",):
        for arg in (0, arena + 0x1000):
            yield case((arg,), [])
        return
    if name in ("ftm_session_timeout", "ftm_send_msmt_pkt", "ftm_request_timeout", "ftm_send_request"):
        for arg in (0, 1, arena + 0x1234):
            yield case((arg,), [])
        return
    if name == "ftm_is_supported":
        for flags in (0, 1, 2, 4, 8, 12, 0xffffffff):
            yield case((), [(menu + 64, pack("<I", flags))])
        return
    if name == "ftm_is_initiator_supported":
        for flags in (0, 1, 2, 4, 8, 12, 0xffffffff):
            yield case((), [(menu + 64, pack("<I", flags))])
        return
    if name == "ftm_is_responder_supported":
        for flags, nvs_b in product((0, 4, 8, 12), (0, 1, 7)):
            yield case((), [
                (menu + 64, pack("<I", flags)),
                (nvs_ptr, pack("<I", nvs_buf)),
                (nvs_buf + 1024, bytes([nvs_b])),
            ])
        return
    if name == "ftm_get_resp_session_for_peer":
        mac = arena + 0x1000
        s0, s1, s2 = arena + 0x1100, arena + 0x1200, arena + 0x1300
        m0 = b"\x11\x22\x33\x44\x55\x66"
        m1 = b"\x11\x22\x33\x44\x55\x77"
        m2 = b"\xaa\xbb\xcc\xdd\xee\xff"
        for slots, target in (
            ((0, 0, 0), m0),
            ((s0, 0, 0), m0),
            ((s0, s1, s2), m1),
            ((0, s1, s2), m2),
            ((s0, s1, s2), b"\x00" * 6),
        ):
            yield case((mac,), [
                (mac, target),
                (resp_ctx, pack("<III", *slots)),
                (s0, m0), (s1, m1), (s2, m2),
            ])
        return
    if name == "ftm_get_resp_session_by_cookie":
        s0, s1, s2 = arena + 0x1100, arena + 0x1200, arena + 0x1300
        for slots, cookie in (
            ((0, 0, 0), 42),
            ((s0, 0, 0), 100),
            ((s0, s1, s2), 200),
            ((0, s1, s2), 300),
            ((s0, s1, s2), 999),
        ):
            yield case((cookie,), [
                (resp_ctx, pack("<III", *slots)),
                (s0 + 8, pack("<I", 100)),
                (s1 + 8, pack("<I", 200)),
                (s2 + 8, pack("<I", 300)),
            ])
        return
    if name == "ftm_responder_on_peer_leave":
        mac = arena + 0x1000
        for found in (0, arena + 0x1200):
            yield case((mac,), [
                (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (w24.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", found)),
            ])
        return
    if name == "ieee80211_ftm_sess_timeout_process":
        for found in (0, arena + 0x1200):
            yield case((0x12345678,), [
                (w24.RET_MAP["ftm_get_resp_session_by_cookie"], pack("<I", found)),
            ])
        return
    if name == "ftm_responder_set_offset":
        for off in (0, 15, 30, 100, -15, -100, 1000):
            yield case((off & 0xffffffff,), [(t1_off, pack("<I", 0xdeadbeef))])
        return
    if name == "ftm_get_estimated_dist":
        for v in (0, 1, 10, 100, 10000):
            yield case((v,), [])
        return
    if name == "ieee80211_ftm_request_txcb":
        eb = arena + 0x1000
        buf = arena + 0x1100
        frm = arena + 0x1200
        sess = arena + 0x1300
        for b0, init_p, state, b26 in (
            (0xd0, sess, 1, 0),   # triggers abort(6)
            (0xd0, sess, 2, 0),   # triggers abort(6)
            (0xd0, sess, 1, 1),   # b26 != 0 -> no abort
            (0xd0, sess, 0, 0),   # state == 0 -> no abort
            (0xd0, 0, 1, 0),      # s_ftm_initiator == NULL -> no abort
            (0xd4, sess, 1, 0),   # (b0 & 12) != 0 -> no abort
            (0xc0, sess, 1, 0),   # (b0 & 240) != 208 -> no abort
        ):
            yield case((eb,), [
                (eb + 4, pack("<I", buf)),
                (buf + 4, pack("<I", frm)),
                (frm, bytes([b0])),
                (frm + 26, bytes([b26])),
                (s_init, pack("<I", init_p)),
                (sess + 16, pack("<I", state)),
            ])
        return
    if name == "ftm_initiator_on_disconnect":
        for init_p in (0, arena + 0x1300):
            yield case((), [(s_init, pack("<I", init_p))])
        return
    if name == "ftm_initiator_offchan_negotiate_sess":
        sess = arena + 0x1300
        for init_p, neg_ret in ((0, 0), (sess, 0), (sess, 1), (sess, 0xffffffff)):
            yield case((), [
                (s_init, pack("<I", init_p)),
                (w24.RET_MAP["ftm_initiator_negotiate_session"], pack("<I", neg_ret)),
            ])
        return
    if name == "ftm_initiator_end_session_local":
        sess = arena + 0x1300
        ni = arena + 0x1400
        for init_p, state in ((0, 0), (sess, 0), (sess, 1), (sess, 2), (sess, 3)):
            yield case((), [
                (s_init, pack("<I", init_p)),
                (sess + 12, pack("<I", ni)),
                (sess + 16, pack("<I", state)),
            ])
        return
    if name == "ieee80211_ftm_detach":
        yield case((), [])
        return
    # Wave 24b: 20 medium FTM functions
    osi_tbl = arena + 0x3200
    osi_writes = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 176, pack("<I", w24.cb_addr("osi_free_cb"))),
        (osi_tbl + 224, pack("<I", w24.cb_addr("osi_timer_arm_cb"))),
        (osi_tbl + 228, pack("<I", w24.cb_addr("osi_timer_disarm_cb"))),
        (osi_tbl + 232, pack("<I", w24.cb_addr("osi_timer_done_cb"))),
        (osi_tbl + 236, pack("<I", w24.cb_addr("osi_timer_setfn_cb"))),
        (osi_tbl + 240, pack("<I", w24.cb_addr("osi_timer_arm_cb"))),
        (osi_tbl + 372, pack("<I", w24.cb_addr("osi_zalloc_cb"))),
    ]
    rep_data = arena + 0x3430
    rep_num = arena + 0x3438
    if name == "ftm_record_t2t3_cb":
        sess = arena + 0x1100
        entries = arena + 0x1400
        for init_p, tok, ent_p, flg, st, first_tok, max_e, rssi in (
            (0, 1, entries, 0, 2, 0, 4, -50),
            (sess, 0, entries, 0, 2, 0, 4, -50),
            (sess, 1, 0, 0, 2, 0, 4, -50),
            (sess, 1, entries, 0, 1, 0, 4, -50),
            (sess, 5, entries, 0, 2, 0, 4, -40),      # first_tok==0 -> sets first_tok=5, idx=0
            (sess, 7, entries, 1, 0, 5, 4, -45),      # flg!=0, idx=2 < 4
            (sess, 9, entries, 1, 0, 5, 4, 127),      # idx=4 >= 4 -> wifi_log
            (sess, 6, entries, 0, 2, 5, 4, 127),      # rssi==127 -> skip sb rssi
        ):
            yield case((0, tok, 0x1234, 0, 0x5678, 0, rssi & 0xff), [
                (s_init, pack("<I", init_p)),
                (sess, bytes([flg])),
                (sess + 16, pack("<I", st)),
                (sess + 38, bytes([first_tok])),
                (sess + 48, pack("<I", max_e)),
                (sess + 76, pack("<I", 100)),
                (sess + 84, pack("<I", ent_p)),
            ])
        return
    if name == "ftm_add_resp_session":
        sess = arena + 0x1100
        s0, s1, s2 = arena + 0x1200, arena + 0x1300, arena + 0x1400
        for slots, asap, dup in (
            ((0, 0, 0), 0, 0),
            ((s0, 0, 0), 0, 0),
            ((s0, s1, 0), 0, 0),
            ((s0, s1, s2), 0, 0),       # full -> -1
            ((s0, 0, 0), 1, 0),         # asap && active slot -> -1
            ((0, 0, 0), 1, 0),          # asap && empty -> ok
            ((0, 0, 0), 0, 2),          # dup first call (loads 1), ok second call (loads 0)
            ((0, 0, 0), 0, arena + 0x1500), # duplicate cookie both times -> -1
        ):
            yield case((sess,), [
                (resp_ctx, pack("<III", *slots)),
                (sess + 67, bytes([asap])),
                (w24.RET_MAP["ic_get_random"], pack("<I", 0xdead1234)),
                (w24.RET_MAP["ftm_get_resp_session_by_cookie"], pack("<I", dup)),
            ])
        return
    if name == "ftm_free_resp_session":
        s0, s1, s2, sx = arena + 0x1200, arena + 0x1300, arena + 0x1400, arena + 0x1500
        for target in (s0, s1, s2, sx):
            yield case((target,), [
                *osi_writes,
                (resp_ctx, pack("<III", s0, s1, s2)),
                (target + 8, pack("<II", 0x1111, 0x2222)),
            ])
        return
    if name == "ftm_record_t1t4_cb":
        mac = arena + 0x1000
        sess = arena + 0x1200
        for found, tok, t1_lo, t1_hi, off, comp, t4_lo, t4_hi in (
            (0, 1, 100, 0, 0, 250, 3000, 0),
            (sess, 0, 100, 0, 0, 250, 3000, 0),
            (sess, 5, 0, 0, 0, 250, 3000, 0),
            (sess, 5, 1000, 0, 0, 250, 3000, 0),
            (sess, 6, 2000, 1, 500, 250, 3000, 0),
            (sess, 7, 2000, 0, -500, 250, 3000, 0),
            (sess, 8, 1, 0, 1563, 0, 2, 0),   # t1_adj == t4 (lo and hi equal)
            (sess, 9, 1, 0, 1563, 0, 2, 2),   # lo equal (3125), hi differs!
            (sess, 10, 2000, 0, 1, 250, 3000, 0),  # smallest non-zero offset is applied
            (sess, 11, 2000, 1, 0, 250, 3000, 1),  # no offset: the first t1 store, high word included, stands
        ):
            yield case((mac, tok, t1_lo, t1_hi, t4_lo, t4_hi, 0xfe), [
                (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (w24.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", found)),
                (sess + 120, pack("<I", comp)),
                (t1_off, pack("<i", off)),
            ])
        return
    if name == "ftm_set_t1t4_cb":
        import wave7_callbacks as w7
        eb = arena + 0x1000
        buf = arena + 0x1100
        frm = arena + 0x1200
        txinfo = arena + 0x1300
        sess = arena + 0x1400
        for txflags, found, tok, mmio_now, sess_ts, eb_len, b46, asap, b65, t1, t4 in (
            (0, 0, 0, 20000, 0, 60, 1, 0, 5, 100, 200),
            (0, sess, 5, 20000, 5000, 60, 1, 0, 5, 100, 200),      # expired initial resp -> free
            (0, sess, 5, 10000, 5000, 60, 1, 0, 5, 100, 200),      # not expired
            (0, sess, 5, 20000, 5000, 30, 1, 0, 5, 100, 200),      # len <= 34
            (0, sess, 5, 20000, 5000, 60, 2, 0, 5, 100, 200),      # (b46&3)!=1
            (0x40000, sess, 0, 0, 0, 60, 0, 0, 5, 0x112233445566, 0x778899aabbcc), # enc + tok==0 + asap==0
            (0, sess, 0, 0, 0, 60, 0, 1, 5, 0x112233445566, 0x778899aabbcc),        # tok==0 + asap==1
            (0, sess, 0, 0, 0, 60, 0, 0, 8, 0x112233445566, 0x778899aabbcc),        # b65 == 4+5-1 (wrap to 0)
            (0, sess, 0, 0, 0, 60, 0, 0, 5, 0, 0x778899aabbcc),    # t1==0
            (0, sess, 0, 0, 0, 60, 0, 0, 5, 0x112233445566, 0),    # t4==0
            (0, sess, 1, 0, 0, 60, 0, 0, 5, 100, 200),             # tok==1 -> skip
            (0, sess, 5, 15000, 5000, 60, 1, 0, 5, 100, 200),      # elapsed == 10000: still fresh
            (0, sess, 5, 15001, 5000, 60, 1, 0, 5, 100, 200),      # elapsed == 10001: stale
            (0, sess, 5, 20000, 5000, 34, 1, 0, 5, 100, 200),      # 10-byte body: kept
            (0, sess, 5, 20000, 5000, 35, 1, 0, 5, 100, 200),      # 11-byte body: stale
            (0, sess, 5, 20000, 5000, 23, 1, 0, 5, 100, 200),      # len < 24 wraps: stale
            (0, sess, 5, 20000, 5000, 60, 0xfd, 0, 5, 100, 200),   # status bit 7 kept, bits 2-6 replaced
            (0, sess, 0, 0, 0, 60, 0, 1, 7, 0x112233445566, 0x778899aabbcc),  # asap: b65 == 4+4-1
            (0, sess, 0, 0, 0, 60, 0, 0, 5, 0x5566, 0x778899aabbcc),          # t1 high word zero
            (0, sess, 0, 0, 0, 60, 0, 0, 5, 0x112233445566, 0xaabbcc),        # t4 high word zero
        ):
            base = frm + (8 if (txflags & 0x40000) else 0)
            yield case((eb,), [
                (eb + 4, pack("<I", buf)),
                (eb + 22, pack("<H", eb_len)),
                (eb + 44, pack("<I", txinfo)),
                (buf + 4, pack("<I", frm)),
                (txinfo, pack("<I", txflags)),
                (base + 4, b"\x11\x22\x33\x44\x55\x66"),
                (base + 26, bytes([tok])),
                (base + 46, bytes([b46])),
                (arena + 0x890, pack("<I", mmio_now)),
                (w24.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", found)),
                (sess + 28, bytes([4])),
                (sess + 48, pack("<QQ", t1, t4)),
                (sess + 65, bytes([b65, 4, asap])),
                (sess + 68, pack("<I", sess_ts)),
            ])
        return
    if name == "ftm_responder_cleanup":
        s0, s1, s2 = arena + 0x1200, arena + 0x1300, arena + 0x1400
        for slots in ((0, 0, 0), (s0, 0, s2), (s0, s1, s2)):
            yield case((), [
                *osi_writes,
                (resp_ctx, pack("<III", *slots)),
                (s0 + 8, pack("<I", 1)), (s1 + 8, pack("<I", 2)), (s2 + 8, pack("<I", 3)),
            ])
        return
    if name == "ftm_resp_get_burst_slot":
        out = arena + 0x1000
        s0, s1, s2 = arena + 0x1200, arena + 0x1300, arena + 0x1400
        for slots, m0, m1, m2 in (
            ((0, 0, 0), 0, 0, 0),
            ((s0, 0, 0), 1, 0, 0),
            ((s0, s1, 0), 1, 2, 0),
            ((s0, s1, s2), 1, 2, 4),
        ):
            yield case((out,), [
                (out, bytes([0xff])),
                (resp_ctx, pack("<III", *slots)),
                (s0 + 45, bytes([m0])), (s1 + 45, bytes([m1])), (s2 + 45, bytes([m2])),
            ])
        return
    if name == "ftm_resp_get_burst_inst_delay":
        sess = arena + 0x1200
        for slot_mask, bcn_int, tsf_lo, tsf_hi in (
            (1, 100, 50000, 0),
            (2, 100, 50000, 0),
            (4, 100, 50000, 0),
            (0, 100, 50000, 0),
            (2, 200, 0xffffffff, 1),
        ):
            yield case((sess, tsf_lo, tsf_hi), [
                (nvs_ptr, pack("<I", nvs_buf)),
                (nvs_buf + 1016, pack("<H", bcn_int)),
                (sess + 45, bytes([slot_mask])),
            ])
        return
    if name == "ieee80211_tx_ftm_msmt_process":
        sess = arena + 0x1200
        ni = arena + 0x1400
        for found, ni_p, rem, per_b, bursts in (
            (0, ni, 3, 3, 2),
            (sess, 0, 3, 3, 2),
            (sess, ni, 3, 3, 2),    # rem==per_b, rem-1=2 > 0 -> rearm
            (sess, ni, 2, 3, 2),    # rem!=per_b, rem-1=1 > 0 -> rearm
            (sess, ni, 1, 3, 2),    # rem-1==0, bursts=2 -> dec bursts
            (sess, ni, 1, 3, 0),    # rem-1==0, bursts=0 -> no dec
            (sess, ni, 0x80000000, 3, 2),  # rem-1 == INT32_MAX still re-arms
            (sess, ni, 0, 3, 2),    # rem-1 wraps negative -> burst over
        ):
            yield case((0x99,), [
                *osi_writes,
                (w24.RET_MAP["ftm_get_resp_session_by_cookie"], pack("<I", found)),
                (sess + 12, pack("<I", ni_p)),
                (sess + 16, pack("<I", 5000)),
                (sess + 20, pack("<I", rem)),
                (sess + 24, pack("<I", bursts)),
                (sess + 32, pack("<I", per_b)),
            ])
        return
    if name == "ftm_create_responder_session":
        st_out = arena + 0x1000
        mac = arena + 0x1010
        para = arena + 0x1040
        alloc_buf = arena + 0x1500
        for zret, para_ret, add_ret in (
            (0, 0, 0),
            (alloc_buf, 1, 0),
            (alloc_buf, 0, -1),
            (alloc_buf, 0, 0),
        ):
            yield case((st_out, mac, para), [
                *osi_writes,
                (st_out, bytes([0xff])),
                (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (w24.RET_MAP["osi_zalloc_cb"], pack("<I", zret)),
                (w24.RET_MAP["ftm_resp_allocate_para"], pack("<i", para_ret)),
                (w24.RET_MAP["ftm_add_resp_session"], pack("<i", add_ret)),
                (w24.RET_MAP["chm_get_home_channel"], pack("<I", arena + 0x1600)),
                (w24.RET_MAP["ftm_get_phy_comp"], pack("<i", 1234)),
                (alloc_buf + 24, pack("<I", 3)),
                (alloc_buf + 32, pack("<I", 4)),
                (alloc_buf + 116, bytes([1])),
            ])
        return
    if name == "ftm_initiator_post_event":
        sess = arena + 0x1200
        for status, valid_cnt, rtt in ((0, 4, 200), (0, 0, 200), (1, 4, 200), (6, 4, 200)):
            yield case((status,), [
                (s_init, pack("<I", sess)),
                (sess + 3, b"\x11\x22\x33\x44\x55\x66"),
                (sess + 52, pack("<I", rtt)),
                (sess + 80, bytes([valid_cnt])),
            ])
        return
    if name == "ftm_initiator_session_end":
        from cases import IC
        sess = arena + 0x1200
        sta = arena + 0x1300
        for init_p, offch, sta_p, bss_p in (
            (0, 0, sta, arena + 0x1400),
            (sess, 1, sta, arena + 0x1400),
            (sess, 0, 0, 0),
            (sess, 0, sta, 0),
            (sess, 0, sta, arena + 0x1400),
        ):
            yield case((), [
                *osi_writes,
                (s_init, pack("<I", init_p)),
                (sess + 1, bytes([offch])),
                (IC + 16, pack("<I", sta_p)),
                (sta + 228, pack("<I", bss_p)),
            ])
        return
    if name == "ftm_initiator_session_abort":
        from cases import IC
        sess = arena + 0x1200
        sta = arena + 0x1300
        for init_p, offch, sta_p, bss_p, status in (
            (0, 0, sta, arena + 0x1400, 3),
            (sess, 1, sta, arena + 0x1400, 4),
            (sess, 0, 0, 0, 5),
            (sess, 0, sta, 0, 6),
            (sess, 0, sta, arena + 0x1400, 6),
        ):
            yield case((status,), [
                *osi_writes,
                (s_init, pack("<I", init_p)),
                (sess + 1, bytes([offch])),
                (IC + 16, pack("<I", sta_p)),
                (sta + 228, pack("<I", bss_p)),
            ])
        return
    if name == "ftm_initiator_negotiate_session":
        sess = arena + 0x1200
        ni = arena + 0x1300
        yield case((sess,), [
            *osi_writes,
            (s_init, pack("<I", sess)),
            (sess + 12, pack("<I", ni)),
            (sess + 16, pack("<I", 0)),
            (sess + 36, bytes([2])),
        ])
        return
    if name == "ftm_initiator_start_session":
        from cases import IC
        sess = arena + 0x1200
        ch_cur = arena + 0x1300
        for offch, ch, band, bw670, bw671, snd, dur in (
            (0, 6, 1, 2, 1, 0, 4000),
            (1, 6, 1, 1, 1, 0, 4000),
            (1, 6, 1, 2, 1, 1, 4000),
            (1, 6, 1, 2, 1, 2, 4000),
            (1, 6, 1, 2, 1, 0, 4000),
            (1, 36, 2, 1, 2, 1, 4000),
            (1, 36, 2, 1, 1, 0, 4000),
            (1, 0, 1, 2, 1, 1, 4000),    # secondary above: ch0 wraps, not HT40
            (1, 1, 1, 2, 1, 1, 4000),    # secondary above: lowest HT40 channel
            (1, 9, 1, 2, 1, 1, 4000),    # secondary above: highest HT40 channel
            (1, 10, 1, 2, 1, 1, 4000),   # secondary above: ch10 not HT40
            (1, 4, 1, 2, 1, 2, 4000),    # secondary below: ch4 not HT40
            (1, 5, 1, 2, 1, 2, 4000),    # secondary below: lowest HT40 channel
            (1, 13, 1, 2, 1, 2, 4000),   # secondary below: highest HT40 channel
            (1, 14, 1, 2, 1, 2, 4000),   # secondary below: ch14 not HT40
            (1, 6, 1, 2, 1, 0, 9990),    # dwell 9990 us -> 9 + 30 ms
        ):
            yield case((sess,), [
                (sess + 1, bytes([offch, ch])),
                (sess + 24, bytes([5])),
                (sess + 38, bytes([9])),
                (sess + 72, bytes([1])),
                (IC + 670, bytes([bw670, bw671])),
                (ch_cur, bytes([ch, 0])),
                (w24.RET_MAP["chm_get_current_channel"], pack("<I", ch_cur)),
                (w24.RET_MAP["chm_get_band_from_chan"], pack("<I", band)),
                (w24.RET_MAP["chm_set_snd_chan_val"], pack("<I", snd)),
                (w24.RET_MAP["ftm_get_phy_comp"], pack("<i", 777)),
                (w24.RET_MAP["ftm_burst_dur_to_usec"], pack("<I", dur)),
                (w24.RET_MAP["ftm_initiator_negotiate_session"], pack("<I", 0)),
                (w24.RET_MAP["offchan_roc_req"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_ftm_req_timeout_process":
        sess = arena + 0x1200
        for init_p, state, rem_b, offch, tries, start_ret in (
            (0, 0, 0, 0, 0, 0),
            (sess, 2, 0, 0, 0, 0),      # state==2, rem_b==0 -> end
            (sess, 2, 1, 0, 0, 0),      # state==2, rem_b!=0 -> noop
            (sess, 0, 0, 0, 0, 0),      # state==0 -> noop
            (sess, 1, 0, 1, 0, 0),      # state==1, offch!=0 -> abort(3)
            (sess, 1, 0, 0, 3, 0),      # state==1, tries>2 -> abort(3)
            (sess, 1, 0, 0, 1, 0),      # state==1, retry ok
            (sess, 1, 0, 0, 2, 1),      # state==1, retry fail -> abort(4)
        ):
            yield case((), [
                (s_init, pack("<I", init_p)),
                (sess + 1, bytes([offch])),
                (sess + 16, pack("<I", state)),
                (sess + 32, pack("<I", rem_b)),
                (sess + 36, bytes([tries])),
                (w24.RET_MAP["ftm_initiator_start_session"], pack("<I", start_ret)),
            ])
        return
    if name == "ftm_initiator_cleanup":
        sess = arena + 0x1200
        rep = arena + 0x1400
        for init_p, rep_p in ((0, 0), (sess, 0), (0, rep), (sess, rep)):
            yield case((), [
                *osi_writes,
                (s_init, pack("<I", init_p)),
                (rep_data, pack("<I", rep_p)),
            ])
        return
    if name == "ftm_initiator_get_report_local":
        dst = arena + 0x1200
        src = arena + 0x1400
        for dst_p, req_n, src_p, avail_n in (
            (0, 0, 0, 0),
            (0, 0, src, 2),
            (dst, 0, src, 2),
            (dst, 2, 0, 2),
            (dst, 2, src, 3),
            (dst, 5, src, 2),
        ):
            yield case((dst_p, req_n), [
                *osi_writes,
                (rep_data, pack("<I", src_p)),
                (rep_num, bytes([avail_n])),
                (src, bytes(range(1, 97))),
            ])
        return
    if name == "ftm_validate_initiator_config":
        cfg = arena + 0x1000
        for frm_cnt, burst_p, sta_conn, mac, chan, in_range in (
            (0, 2, 1, b"\x00"*6, 6, 1),        # valid (frm_cnt==0)
            (8, 2, 1, b"\x00"*6, 6, 1),        # valid (8)
            (16, 2, 1, b"\x00"*6, 6, 1),       # valid (16)
            (24, 2, 1, b"\x00"*6, 6, 1),       # valid (24)
            (32, 2, 1, b"\x00"*6, 6, 1),       # valid (32)
            (64, 2, 1, b"\x00"*6, 6, 1),       # valid (64)
            (7, 2, 1, b"\x00"*6, 6, 1),        # invalid frm_cnt -> 258
            (12, 2, 1, b"\x00"*6, 6, 1),       # invalid frm_cnt -> 258
            (40, 2, 1, b"\x00"*6, 6, 1),       # invalid frm_cnt -> 258
            (8, 1, 1, b"\x00"*6, 6, 1),        # burst_p==1 -> 258
            (8, 256, 1, b"\x00"*6, 6, 1),      # burst_p>255 -> 258
            (8, 2, 0, b"\x00"*6, 6, 1),        # !conn && zero mac -> 262
            (8, 2, 0, b"\x11\x22\x33\x44\x55\x66", 6, 1), # !conn && nonzero mac -> ok
            (8, 2, 1, b"\x00"*6, 14, 0),       # chan out of range -> 258
        ):
            yield case((cfg,), [
                (cfg, mac + bytes([chan, frm_cnt]) + pack("<H", burst_p)),
                (w24.RET_MAP["ieee80211_sta_is_connected"], pack("<I", sta_conn)),
                (w24.RET_MAP["ieee80211_regdomain_chan_in_range"], pack("<I", in_range)),
            ])
        return
    if name == "ieee80211_ftm_attach":
        yield case((), [])
        return
    # Wave 24c: Final 11 large FTM functions
    if name == "ftm_get_phy_comp":
        ch = arena + 0x1000
        comp_writes = [(arena + 0x3800 + i * 4, pack("<i", 1000 + i * 100)) for i in range(24)]
        for role in (0, 1):
            for bw40 in (0, 1):
                for conn in (0, 1):
                    for ch_num, snd in ((6, 0), (6, 1), (10, 0), (10, 1), (11, 1), (6, 2), (11, 2), (13, 0)):
                        yield case((role, ch, bw40), [
                            *comp_writes,
                            (ch, bytes([ch_num, snd])),
                            (w24.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                            (w24.RET_MAP["cnx_is_any_node_connected"], pack("<I", conn)),
                        ])
        # Appended (cases above unchanged): the HT40 pairing limits. Secondary
        # above is paired for primaries 1..9, secondary below for 5..13.
        for role, conn in ((0, 0), (1, 1)):
            for ch_num, snd in ((1, 1), (9, 1), (5, 2), (13, 2)):
                yield case((role, ch, 0), [
                    *comp_writes,
                    (ch, bytes([ch_num, snd])),
                    (w24.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                    (w24.RET_MAP["cnx_is_any_node_connected"], pack("<I", conn)),
                ])
        return
    if name == "public_send_action_ftm_req":
        ni = arena + 0x1000
        sess = arena + 0x1200
        eb = arena + 0x1400
        eb_buf = arena + 0x1500
        frm_mem = arena + 0x1600
        txinfo = arena + 0x1700
        for trig, get_ret, txflags, dur, bw40, post_ret in (
            (0, 0, 0, 0, 0, 0),         # getmgtframe fail -> 257
            (0, eb, 0, 0, 0, 0),        # initial, dur==0 (default 9), bw40==0 (8)
            (0, eb, 0x40000, 5, 1, 0),  # initial, encrypted (+8), dur==5, bw40==1 (11)
            (1, eb, 0, 0, 0, 0),        # trigger==1
            (2, eb, 0, 0, 0, -1),       # stop (trig==2) + post fail -> -1
        ):
            yield case((ni, 4, 32, trig), [
                (s_init, pack("<I", sess)),
                (sess, bytes([1])),
                (sess + 20, pack("<H", 0x0102)),
                (sess + 24, pack("<I", dur)),
                (sess + 56, pack("<II", 2, 8)),
                (sess + 72, bytes([bw40])),
                (ni + 206, pack("<H", 5)),
                (eb + 4, pack("<I", eb_buf)),
                (eb + 44, pack("<I", txinfo)),
                (eb_buf + 4, pack("<I", frm_mem)),
                (txinfo, pack("<I", txflags)),
                (arena + 0x3480, b"\xff" * 6),
                (arena + 0x890, pack("<I", 0x12345678)),
                (w24.RET_MAP["ieee80211_getmgtframe"], pack("<I", get_ret)),
                (w24.RET_MAP["getmgtframe_frm_ptr"], pack("<I", frm_mem + 24)),
                (w24.RET_MAP["ic_get_default_sched"], pack("<I", 0x55)),
                (w24.RET_MAP["ieee80211_post_hmac_tx"], pack("<i", post_ret)),
            ])
        return
    if name == "public_send_action_ftm_resp":
        from cases import IC
        ni = arena + 0x1000
        arg = arena + 0x1100
        sess = arena + 0x1200
        eb = arena + 0x1400
        eb_buf = arena + 0x1500
        frm_mem = arena + 0x1600
        txinfo = arena + 0x1700
        sta = arena + 0x1800
        for sess_p, is_init, incl_tsf, asap, status, txflags, get_ret, bw40, post_ret, *extra in (
            (sess, 1, 1, 1, 0, 0, 0, 0, 0),          # getmgtframe fail -> 257
            (sess, 1, 1, 1, 0, 0, eb, 1, 0),         # initial + asap=1 + tsf + bw40=1
            (sess, 1, 1, 0, 0, 0x40000, eb, 0, 0),   # initial + asap=0 (delay + timer_arm) + enc
            (sess, 0, 0, 0, 0, 0, eb, 0, 0),         # non-initial, non-asap, no tsf
            (sess, 0, 1, 1, 0, 0, eb, 0, -1),        # non-initial, asap=1, tsf, post fail
            (0, 1, 0, 0, 2, 0, eb, 0, 0),            # sess==NULL, status=2
            (0, 1, 0, 0, 3, 0x20000000, eb, 0, 0),   # sess==NULL, status=3, txflags bit 29 set
            # non-ASAP initial with every TSF byte, the partial-TSF high byte, a burst
            # period high byte and a 5000.999 ms start; HT40 without descriptor bit 29
            (sess, 1, 1, 0, 0, 0, eb, 1, 0, (0x12345678, 0), (0x12345678 + 5000999, 0), 0x0203),
            # non-ASAP initial (so the body itself sets no 0x30000000) with HT40 accepted:
            # descriptor bit 29 alone selects the HT40 rate, a different bit (the 0x40000
            # prefix flag) does not
            (sess, 1, 0, 0, 0, 0x20000000, eb, 1, 0),
            (sess, 1, 0, 0, 0, 0x40000, eb, 1, 0),
        ):
            tsf, start, period = extra if extra else ((50000, 0), (150000, 0), 2)
            yield case((ni, 4, 33, arg), [
                *osi_writes,
                (IC + 16, pack("<I", sta)),
                (ni, pack("<I", sta if is_init else sta + 4)),
                (ni + 206, pack("<H", 7)),
                (arg, pack("<I", sess_p) + b"\x11\x22\x33\x44\x55\x66" + bytes([is_init, incl_tsf, status, 5])),
                (sess, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (sess + 32, pack("<I", 4)),
                (sess + 36, pack("<H", period) + bytes([3])),
                (sess + 40, pack("<I", 9)),
                (sess + 44, bytes([10])),
                (sess + 67, bytes([asap])),
                (sess + 72, bytes([5, 9])),
                (sess + 116, bytes([bw40])),
                (eb + 4, pack("<I", eb_buf)),
                (eb + 44, pack("<I", txinfo)),
                (eb_buf + 4, pack("<I", frm_mem)),
                (txinfo, pack("<I", txflags)),
                (arena + 0x3480, b"\xff" * 6),
                (arena + 0x890, pack("<I", 0x12345678)),
                (w24.RET_MAP["ieee80211_getmgtframe"], pack("<I", get_ret)),
                (w24.RET_MAP["getmgtframe_frm_ptr"], pack("<I", frm_mem + 24)),
                (w24.RET_MAP["hal_get_tsf_time_lo"], pack("<I", tsf[0])),
                (w24.RET_MAP["hal_get_tsf_time_hi"], pack("<I", tsf[1])),
                (w24.RET_MAP["ftm_resp_get_burst_inst_delay"], pack("<I", start[0])),
                (w24.RET_MAP["ftm_resp_get_burst_inst_delay_hi"], pack("<I", start[1])),
                (w24.RET_MAP["ic_get_default_sched"], pack("<I", 0x44)),
                (w24.RET_MAP["ieee80211_post_hmac_tx"], pack("<i", post_ret)),
            ])
        return
    if name == "ftm_resp_allocate_para":
        sess = arena + 0x1100
        para = arena + 0x1200
        ch = arena + 0x1300
        for b1, b2, b5, b6, b7, b8, dur_us, ch_n, ch_s in (
            (0xff, 10, 0x44, 11 << 2, 0, 0, 10000, 6, 1),   # exp=15->2, dur=15->9, per=8, b2=10, ok, bw40 ch6 snd=1
            (0x52, 10, 0x40, 11 << 2, 2, 0, 100, 6, 1),     # dur_us < per*b2*100 -> -1
            (0x52, 0, 0x40, 11 << 2, 2, 0, 10000, 6, 2),    # b2==0, div ok, ch6 snd=2 (valid 5..13)
            (0x52, 0, 0x40, 11 << 2, 2, 0, 100, 6, 2),      # b2==0, div==0 -> -1
            (0x52, 10, 0x00, 11 << 2, 2, 0, 100000, 11, 1), # per==0, b2!=0, >31 clamp, ch11 snd=1 (>9 -> fallback)
            (0x52, 10, 0x00, 11 << 2, 2, 0, 4000, 0, 1),    # per==0, b2!=0, <=31, ch0 snd=1
            (0x52, 0, 0x00, 11 << 2, 2, 0, 10000, 4, 2),    # per==0, b2==0, ok, ch4 snd=2 (<=4 -> fallback)
            (0x52, 0, 0x00, 11 << 2, 2, 0, 10000, 14, 2),   # per==0, b2==0, ok, ch14 snd=2 (>13 -> fallback)
            (0x52, 0, 0x00, 11 << 2, 2, 0, 100, 14, 2),     # per==0, b2==0, div==0 -> -1
            (0x52, 10, 0x40, 8 << 2, 2, 0, 10000, 6, 0),    # bw!=11,12
            (0x52, 10, 0x40, 8 << 2, 0x34, 0x12, 8000, 6, 0),  # per*b2*100 == dur: accepted; period high byte
            (0x52, 0, 0x40, 8 << 2, 2, 0, 16000, 6, 0),     # b2==0: 16000 / (8*200) == 10
            (0x52, 0, 0x40, 8 << 2, 2, 0, 1599, 6, 0),      # b2==0: 1599 / 1600 == 0 -> -1
            (0x52, 10, 0x00, 8 << 2, 2, 0, 62000, 6, 0),    # per==0, b2!=0: 31 per burst, no clamp
            (0x52, 10, 0x00, 8 << 2, 2, 0, 64000, 6, 0),    # per==0, b2!=0: 32 clamps to 31
            (0x52, 0, 0x00, 8 << 2, 2, 0, 8000, 6, 0),      # per==0, b2==0: 8000 / 800 == 10
            (0x52, 0, 0x00, 8 << 2, 2, 0, 7990, 6, 0),      # per==0, b2==0: 7990 / 800 == 9
            (0x52, 10, 0x40, 11 << 2, 2, 0, 10000, 9, 1),   # bw40: ch9 snd=1 (highest above)
            (0x52, 10, 0x40, 11 << 2, 2, 0, 10000, 10, 1),  # bw40: ch10 snd=1 -> fallback
            (0x52, 10, 0x40, 11 << 2, 2, 0, 10000, 5, 2),   # bw40: ch5 snd=2 (lowest below)
            (0x52, 10, 0x40, 11 << 2, 2, 0, 10000, 13, 2),  # bw40: ch13 snd=2 (highest below)
            (0x52, 10, 0x40, 12 << 2, 2, 0, 10000, 6, 1),   # format 12 is also 40 MHz
            (0x52, 10, 0x40, 13 << 2, 2, 0, 10000, 6, 1),   # format 13 is not
        ):
            yield case((sess, para), [
                (para, bytes([0, b1, b2, 0, 0, b5, b6, b7, b8])),
                (ch, bytes([ch_n, ch_s])),
                (w24.RET_MAP["ftm_burst_dur_to_usec"], pack("<I", dur_us)),
                (w24.RET_MAP["chm_get_home_channel"], pack("<I", ch)),
            ])
        return
    if name == "ftm_send_initial_resp":
        ni = arena + 0x1000
        mac = arena + 0x1300
        para = arena + 0x1320
        sess = arena + 0x1400
        for conn, st, asap, dur_us, b_per in (
            (1, 0, 0, 0, 0),             # connecting -> status 515
            (0, 0, 0, 0, 0),             # create st==0 -> return
            (0, 2, 0, 0, 0),             # create st==2 -> send_action
            (0, 3, 0, 0, 0),             # create st==3 -> delay=2 + send_action
            (0, 1, 0, 10000, 2),         # st==1, asap=0
            (0, 1, 4, 500000, 2),        # st==1, asap=1, dur/1000 > b_per*100
            (0, 1, 4, 10000, 5),         # st==1, asap=1, b_per*100 >= dur/1000
        ):
            yield case((ni, mac, para), [
                *osi_writes,
                (ni + 680, pack("<I", 0x9988)),
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (para + 5, bytes([asap])),
                (sess + 8, pack("<I", 0x777)),
                (sess + 16, pack("<I", 5000)),
                (sess + 20, pack("<I", 4)),
                (sess + 36, pack("<H", b_per)),
                (sess + 40, bytes([9])),
                (w24.RET_MAP["cnx_is_any_node_connecting"], pack("<I", conn)),
                (w24.RET_MAP["ftm_create_responder_session"], pack("<I", sess if st == 1 else 0)),
                (w24.RET_MAP["ftm_create_responder_session_st"], pack("<I", st)),
                (w24.RET_MAP["ftm_burst_dur_to_usec"], pack("<I", dur_us)),
            ])
        return
    if name == "public_recv_action_ftm_req":
        ni = arena + 0x1000
        hdr = arena + 0x1100
        frm = arena + 0x1200
        sess = arena + 0x1400
        for supp, body, found, trig, bursts in (
            (0, b"\x04\x20\x01", 0, 1, 1),
            (1, b"\x04\x20\x01\xce\x09" + b"\x00"*9, 0, 1, 1),          # IE 206, no existing sess
            (1, b"\x04\x20\x01\xce\x09" + b"\x00"*9, sess, 1, 1),       # IE 206, existing sess -> free
            (1, b"\x04\x20\x01\x26\x01\x00\xdd\x01\x00\xff\x01\x00\xe6\x01\x00\x55\x01\x00\xce\x09", 0, 1, 1), # IE 38, 221, 255, 230, 0x55, truncated 206
            (1, b"\x04\x20\x01", 0, 1, 1),                              # no IE 206, found==0
            (1, b"\x04\x20\x00", sess, 0, 1),                           # no IE 206, trig==0 -> free
            (1, b"\x04\x20\x01", sess, 1, 2),                           # no IE 206, trig==1, bursts=2
            (1, b"\x04\x20\x01", sess, 1, 0),                           # no IE 206, trig==1, bursts=0
            (1, b"\x04\x20\x01\xdd\x01\xff", 0, 1, 1),                  # IE length is ie[1], not ie[2]
            (1, b"\x04\x20\x01\xdd\x02\x00", 0, 1, 1),                  # IE one byte short -> invalid
            (1, b"\x04\x20\x01\xdd", 0, 1, 1),                          # one trailing byte ends the scan quietly
        ):
            yield case((ni, hdr, frm, frm + len(body)), [
                *osi_writes,
                (hdr + 10, b"\x11\x22\x33\x44\x55\x66"),
                (frm, body),
                (sess + 8, pack("<I", 0x555)),
                (sess + 16, pack("<I", 4000)),
                (sess + 24, pack("<I", bursts)),
                (sess + 32, pack("<I", 8)),
                (sess + 36, pack("<H", 2)),
                (w24.RET_MAP["ftm_is_responder_supported"], pack("<I", supp)),
                (w24.RET_MAP["ftm_get_resp_session_for_peer"], pack("<I", found)),
            ])
        return
    if name == "ftm_parse_data":
        sess = arena + 0x1100
        entries = arena + 0x1400
        old_rep = arena + 0x1800
        def mk_ent(t1, t2, t3, t4, rssi=-40):
            return pack("<BBHxxxxQQQQxxxxxxxx", 1, rssi & 0xff, 0, t1, t2, t3, t4)
        # Build cases covering all validation branches + negative avg RTT + zero valid + valid
        # Entry 0: t1=0 (invalid), Entry 1: t2=0, Entry 2: t3=0, Entry 3: t4=0,
        # Entry 4: t4<t1 (hi), Entry 5: t4<t1 (lo), Entry 6: t3<t2 (diff>12496), Entry 7: t3<t2 (diff<=12496, valid)
        # Entry 8: rtt < -25000, Entry 9: rtt > 10000000, Entry 10: valid positive, Entry 11: valid negative (-1000)
        bad_ents = (
            mk_ent(0, 100, 200, 500)
            + mk_ent(100, 0, 200, 500)
            + mk_ent(100, 200, 0, 500)
            + mk_ent(100, 200, 300, 0)
            + mk_ent(1 << 33, 200, 300, 100)
            + mk_ent(500, 200, 300, 400)
            + mk_ent(100, 20000, 5000, 500)
            + mk_ent(100, 5000, 4000, 500)
            + mk_ent(100, 100, 30000, 200)       # rtt = (200-100) - (30000-100) = -29800 < -25000
            + mk_ent(100, 100, 200, 20000000)    # rtt > 10000000
            + mk_ent(100, 200, 300, (1 << 32) + 500)        # t4_hi > t1_hi, rtt_hi > 0
            + mk_ent(100, 200, (1 << 32) + 300, (1 << 32) + 500) # t3_hi > t2_hi
            + mk_ent(100, (1 << 33) + 200, 300, (1 << 33) + 500) # t2 - t3 > 2^32
            + mk_ent(100, 100, (1 << 34) + 200, 500)        # rtt_hi < -1
        )
        good_pos = mk_ent(1000, 2000, 2500, 4500) # rtt = 3500 - 500 = 3000
        good_neg = mk_ent(1000, 2000, 3500, 1500) # rtt = 500 - 1500 = -1000 (valid >= -25000)
        edge_ents = (
            mk_ent(100, 200, 300, 100)           # t4 == t1: accepted
            + mk_ent(1, 200, 300, 1)             # t4 == 1 == t1: accepted
            + mk_ent(100, 32596, 20100, 500)     # t2 - t3 == 12496: accepted (t2 + t3 > 12496)
            + mk_ent(100, 32597, 20100, 500)     # t2 - t3 == 12497: rejected
            + mk_ent(100, 32600, 20100, 500)     # t2 - t3 == 12500: rejected
            + mk_ent(100, 200, 300, 10000200)    # rtt == 10000000: accepted
            + mk_ent(100, 200, 300, 10000201)    # rtt == 10000001: rejected
            + mk_ent(100, 100, 25092, 100)       # rtt == -24992: accepted
            + mk_ent(100, 100, 25093, 100)       # rtt == -24993: rejected
            + mk_ent(100, 100, 25100, 100)       # rtt == -25000: rejected
        )
        ns_ent = mk_ent(1000, 2000, 2010, 11000)  # rtt = 9990 pSec: 9 nSec
        for ent_p, n_ent, cnt80, prev_rep, data in (
            (0, 0, 0, 0, b""),
            (entries, 1, 0, 0, good_pos),
            (entries, 15, 2, old_rep, bad_ents),
            (entries, 2, 1, 0, mk_ent(0, 100, 200, 500)),   # cnt80!=0, valid_cnt==0
            (entries, 2, 1, 0, good_pos),
            (entries, 2, 1, old_rep, good_neg),
            (entries, 11, 1, 0, edge_ents),
            (entries, 2, 1, 0, ns_ent),
        ):
            yield case((), [
                *osi_writes,
                (s_init, pack("<I", sess)),
                (sess + 48, pack("<I", n_ent)),
                (sess + 80, bytes([cnt80])),
                (sess + 84, pack("<I", ent_p)),
                (rep_data, pack("<I", prev_rep)),
                (entries, data),
            ])
        return
    if name == "ieee80211_send_ftmr_process":
        sess = arena + 0x1100
        ni = arena + 0x1200
        for init_p, arg_p, st, ni_p, rem_b in (
            (0, sess, 2, ni, 2),
            (sess, sess + 4, 2, ni, 2),
            (sess, sess, 1, ni, 2),
            (sess, sess, 2, 0, 2),
            (sess, sess, 2, ni, 2),   # rem_b-1 == 1 -> arm ftmr_timer
            (sess, sess, 2, ni, 1),   # rem_b-1 == 0 -> arm ftm_req_expiry_timer
        ):
            yield case((arg_p,), [
                *osi_writes,
                (s_init, pack("<I", init_p)),
                (sess + 12, pack("<I", ni_p)),
                (sess + 16, pack("<I", st)),
                (sess + 20, pack("<I", 3)),
                (sess + 28, pack("<I", 8000)),
                (sess + 32, pack("<I", rem_b)),
            ])
        return
    if name == "ftm_initiator_process_resp":
        sess = arena + 0x1100
        para = arena + 0x1200
        ch = arena + 0x1300
        old_ent = arena + 0x1400
        new_ent = arena + 0x1500
        for bw40, p_bw, p_tsf, tsf_in, p_b5, b_exp, b_per, zret, asap, dur_us, *extra in (
            (1, 8 << 2, 0, 0, 0x40, 0, 2, 0, 1, 1000),            # zalloc fail -> 257, bw40 reset, tsf==0
            (1, 11 << 2, 500, 100 << 10, 0x40, 0, 2, new_ent, 1, 1000), # asap=1, b_exp=0 (arm expiry)
            (0, 8 << 2, 100, 500 << 10, 0x44, 1, 2, new_ent, 1, 500000), # asap=1, b_exp=1, dur>b_per*1e5, wrap tsf
            (0, 8 << 2, 100, 500 << 10, 0x44, 1, 5, new_ent, 1, 1000),   # asap=1, b_exp=1, dur<=b_per*1e5
            (0, 8 << 2, 100, 500 << 10, 0x44, 1, 400, new_ent, 1, 1000), # delay > 30s -> -1
            (0, 8 << 2, 500, 100 << 10, 0x44, 0, 2, new_ent, 1, 1000),   # p_b5&4, diff<=0xf7ff
            (0, 8 << 2, 100, 500 << 10, 0x40, 0, 2, new_ent, 0, 1000),   # !(p_b5&4), diff>0xf7ff
            (0, 8 << 2, 500, 100 << 10, 0x40, 0, 2, new_ent, 0, 1000),   # asap=0, normal delay
            (1, 12 << 2, 0, 0, 0x40, 0, 2, new_ent, 0, 1000),            # format 12 keeps HT40
            (1, 13 << 2, 0, 0, 0x40, 0, 2, new_ent, 0, 1000),            # format 13 drops HT40
            (0, 8 << 2, 0xf7ff, 0, 0x40, 0, 2, new_ent, 0, 1000),        # start delta 0xf7ff: delay taken
            (0, 8 << 2, 0xf800, 0, 0x40, 0, 2, new_ent, 0, 1000),        # start delta 0xf800: ignored
            (0, 8 << 2, 0xf7ff, 0, 0x44, 0, 2, new_ent, 1, 1000),        # ASAP delta 0xf7ff: no offset
            (0, 8 << 2, 0xf800, 0, 0x44, 0, 2, new_ent, 1, 1000),        # ASAP delta 0xf800: offset taken
            (0, 8 << 2, 100, 500 << 10, 0x44, 1, 5, new_ent, 1, 500000), # period * 100000 == duration: kept
            (0, 8 << 2, 100, 500 << 10, 0x44, 1, 5, new_ent, 1, 500001), # one above: period 2
            (0, 8 << 2, 0, 0, 0x44, 1, 3, new_ent, 1, 1000, 300000),     # offset == delay: not subtracted
            (0, 8 << 2, 0, 0, 0x44, 1, 300, new_ent, 1, 1000),           # delay == 30 s: accepted
            (0, 8 << 2, 0, 0, 0x44, 1, 301, new_ent, 1, 1000, 99999),    # delay 30000001 us: too high
        ):
            tsf_offset = extra[0] if extra else 0
            yield case((para, tsf_in), [
                *osi_writes,
                (s_init, pack("<I", sess)),
                (sess, bytes([asap])),
                (sess + 3, b"\x11\x22\x33\x44\x55\x66"),
                (sess + 56, pack("<II", b_exp, 8)),
                (sess + 64, pack("<II", 50000, tsf_offset)),
                (sess + 72, bytes([bw40])),
                (sess + 84, pack("<I", old_ent if asap else 0)),
                (para, bytes([0, 0x52, 0]) + pack("<H", p_tsf) + bytes([p_b5, p_bw]) + pack("<H", b_per)),
                (ch, bytes([6, 0])),
                (w24.RET_MAP["chm_get_current_channel"], pack("<I", ch)),
                (w24.RET_MAP["ftm_get_phy_comp"], pack("<i", 333)),
                (w24.RET_MAP["osi_zalloc_cb"], pack("<I", zret)),
                (w24.RET_MAP["ftm_burst_dur_to_usec"], pack("<I", dur_us)),
            ])
        return
    if name == "public_recv_action_ftm_resp":
        ni = arena + 0x1000
        hdr = arena + 0x1100
        frm = arena + 0x1200
        sess = arena + 0x1400
        ents = arena + 0x1500
        def mk_ftm_frm(tok, ftok, ies=b""):
            return bytes([4, 33, tok, ftok]) + b"\x01\x02\x03\x04\x05\x06" + b"\x11\x12\x13\x14\x15\x16" + b"\x00"*4 + ies
        ie_206_ok = bytes([206, 9, 1, 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3 = bytes([206, 9, 3 | (2 << 2), 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_0 = bytes([206, 9, 3, 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_5 = bytes([206, 9, 3 | (5 << 2), 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st2 = bytes([206, 9, 2, 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_1 = bytes([206, 9, 3 | (1 << 2), 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_3 = bytes([206, 9, 3 | (3 << 2), 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_4 = bytes([206, 9, 3 | (4 << 2), 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_st3_33 = bytes([206, 9, 3 | (1 << 2) | 0x80, 0x52, 0, 0, 0, 0x44, 0, 0, 0])
        ie_206_asap = bytes([206, 9, 0, 0x57, 0, 0, 0, 0x04, 0, 0, 0])
        ie_206_noasap = bytes([206, 9, 0, 0x57, 0, 0, 0, 0xfb, 0, 0, 0])
        ie_tsf = bytes([255, 5, 9, 0x11, 0x22, 0x33, 0x44])
        ie_misc = bytes([221, 1, 0, 39, 1, 0, 255, 1, 5, 230, 1, 0, 88, 1, 0, 206, 9]) # misc + >221 + unknown + truncated
        for init_p, st, asap, b_exp, f_tok, cnt80, proc_ret, ent_p, dup_b, body in (
            (0, 0, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0)),
            (sess, 0, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0)),
            (sess, 2, 1, 0, 0, 0, 0, ents, 0, mk_ftm_frm(0, 0)),                  # tok==0 -> end
            (sess, 2, 0, 0, 5, 2, 0, ents, 0, mk_ftm_frm(6, 5, ie_misc)),         # asap==0, st==2, cnt80+1==3 -> end
            (sess, 2, 1, 0, 5, 0, 0, ents, 0, mk_ftm_frm(6, 5)),                  # normal record, cnt80+1!=3
            (sess, 2, 1, 0, 5, 0, 0, ents, 1, mk_ftm_frm(6, 5)),                  # duplicate entry
            (sess, 2, 1, 0, 5, 0, 0, ents, 0, mk_ftm_frm(6, 15)),                 # idx >= 4
            (sess, 2, 1, 0, 5, 0, 0, 0, 0, mk_ftm_frm(6, 5)),                     # ents == 0
            (sess, 1, 0, 1, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_ok + ie_tsf)),  # state==1, st==1, proc_ret==0
            (sess, 1, 0, 0, 0, 0, -1, ents, 0, mk_ftm_frm(1, 0, ie_206_ok)),      # state==1, st==1, proc_ret==-1 -> abort(4)
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0)),                  # state==1, no IE 206
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3)),      # state==1, st==3, val=2 -> retry timer
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_0)),    # state==1, st==3, val=0 -> abort(2)
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_5)),    # state==1, st==3, val=5 -> abort(2)
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st2)),      # state==1, st==2 -> abort(2)
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_1)),    # state==1, st==3, val=1 -> retry timer
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_3)),    # state==1, st==3, val=3 -> retry timer
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_4)),    # state==1, st==3, val=4 -> abort(2)
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_st3_33)),   # state==1, st==3, val=1 + bit 7 -> retry timer
            (sess, 1, 0, 1, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_asap)),     # ASAP bit only -> asap=1, exponent copied
            (sess, 1, 0, 1, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, ie_206_noasap)),   # other bits, ASAP clear -> asap=0
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, b"\xdd")),         # one trailing byte ends the walk quietly
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, b"\xdd\x02\x00")), # element one byte short -> invalid
            (sess, 1, 0, 0, 0, 0, 0, ents, 0, mk_ftm_frm(1, 0, b"\xdd\x01\xff")), # length is ie[1]
            (sess, 2, 1, 0, 5, 0, 0, ents, 0, mk_ftm_frm(6, 9)),                  # idx == 4 == count: ignored
            (sess, 2, 1, 0, 5, 0, 0, ents, 0, mk_ftm_frm(6, 8)),                  # idx == 3: last entry stored
            (sess, 1, 1, 0, 5, 0, 0, ents, 0, mk_ftm_frm(6, 5)),                  # negotiating but ASAP: record
        ):
            yield case((ni, hdr, frm, frm + len(body)), [
                *osi_writes,
                (s_init, pack("<I", init_p)),
                (sess, bytes([asap])),
                (sess + 16, pack("<I", st)),
                (sess + 38, bytes([f_tok])),
                (sess + 48, pack("<I", 4)),
                (sess + 56, pack("<I", b_exp)),
                (sess + 80, bytes([cnt80])),
                (sess + 84, pack("<I", ent_p)),
                (ents, bytes([dup_b])),
                (frm, body),
                (w24.RET_MAP["ftm_initiator_process_resp"], pack("<i", proc_ret)),
            ])
        return
    if name == "ftm_start_initiator_local":
        from cases import IC
        cfg = arena + 0x1000
        sta = arena + 0x1100
        bss = arena + 0x1300
        ni = arena + 0x1400
        sess = arena + 0x1500
        ch = arena + 0x1600
        old_rep = arena + 0x1700
        old_init = arena + 0x1740
        for sta_p, zret, frm_cnt, conn, mac, cfg_ch, bss_ch, nvs_mode, ch_snd, band, bw670, snd_val, start_ret, *extra in (
            (0, sess, 8, 1, b"\x00"*6, 6, 6, 1, 0, 1, 1, 0, 0),             # sta==NULL -> -1
            (sta, 0, 8, 1, b"\x00"*6, 6, 6, 1, 0, 1, 1, 0, 0),              # zalloc fail -> 257
            (sta, sess, 7, 1, b"\x00"*6, 6, 6, 1, 0, 1, 1, 0, 0),           # invalid frm_cnt <= 24 -> 258
            (sta, sess, 40, 1, b"\x00"*6, 6, 6, 1, 0, 1, 1, 0, 0),          # invalid frm_cnt > 24 -> 258
            (sta, sess, 0, 1, b"\x00"*6, 6, 6, 1, 1, 1, 1, 0, 0),           # conn, zero mac, ch6 snd=1
            (sta, sess, 8, 1, b"\x00"*6, 11, 11, 1, 1, 1, 1, 0, 0),         # conn, zero mac, ch11 snd=1 (out of 1..9)
            (sta, sess, 8, 1, b"\x00"*6, 6, 6, 1, 0, 1, 1, 0, 0),           # conn, zero mac, snd=0
            (sta, sess, 8, 1, b"\x11\x22\x33\x44\x55\x66", 6, 6, 1, 2, 1, 1, 0, 0), # conn, match bss mac, snd=2
            (sta, sess, 16, 1, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 1, 1, 1, 0, 0), # conn, other mac, same ch6 snd=1
            (sta, sess, 16, 1, b"\xaa\xbb\xcc\xdd\xee\xff", 11, 11, 1, 1, 1, 1, 0, 0), # conn, other mac, same ch11 snd=1
            (sta, sess, 16, 1, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 2, 1, 1, 0, 0), # conn, other mac, same ch6 snd=2
            (sta, sess, 16, 1, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 1, 0, 0), # conn, other mac, same ch6 snd=0
            (sta, sess, 24, 1, b"\xaa\xbb\xcc\xdd\xee\xff", 11, 6, 1, 0, 1, 1, 0, 0), # conn, other mac, diff ch (offchan)
            (sta, sess, 32, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 3, 1, 1, 1, 0, 0),  # !conn, nvs=3, same ch6 snd=1
            (sta, sess, 32, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 11, 11, 3, 1, 1, 1, 0, 0), # !conn, nvs=3, same ch11 snd=1
            (sta, sess, 32, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 3, 2, 1, 1, 0, 0),  # !conn, nvs=3, same ch6 snd=2
            (sta, sess, 32, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 3, 0, 1, 1, 0, 0),  # !conn, nvs=3, same ch6 snd=0
            (sta, sess, 64, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 11, 6, 3, 2, 1, 1, 0, -1), # !conn, nvs=3, diff ch, start fail
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 1, 0, 0),   # !conn, nvs=1, bw!=2
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 2, 1, 0),   # !conn, nvs=1, band=1, bw=2, snd=1
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 2, 2, 2, 0),   # !conn, nvs=1, band=2, bw=2, snd=2
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 2, 2, 0, 0),   # !conn, nvs=1, band=2, bw=2, snd=0
            (sta, sess, 24, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 1, 0, 0),  # frm 24: exponent 2, 6 per burst
            (sta, sess, 64, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 1, 0, 0),  # frm 64: exponent 3, 8 per burst
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 1, 1, 0, 1, 0x1234),  # bw!=40 with a secondary: ignored; period high byte
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 1, 2, 1, 0, 1),  # 2.4 GHz uses sta_phybw[0] (40)
            (sta, sess, 8, 0, b"\xaa\xbb\xcc\xdd\xee\xff", 6, 6, 1, 0, 2, 1, 1, 0, 2),  # 5 GHz uses sta_phybw[1] (40)
            (sta, sess, 16, 1, b"\x12\x22\x33\x44\x55\x66", 6, 6, 1, 1, 1, 1, 0, 0),  # conn, mac one above the BSSID: other peer
        ):
            bw671 = extra[0] if extra else bw670
            period = extra[1] if len(extra) > 1 else 2
            yield case((cfg,), [
                *osi_writes,
                (IC + 16, pack("<I", sta_p)),
                (IC + 670, bytes([bw670, bw671])),
                (sta + 156, b"\x11\x22\x33\x44\x55\x66"),
                (sta + 228, pack("<II", bss, ni)),
                (bss + 171, bytes([bss_ch, ch_snd])),
                (cfg, mac + bytes([cfg_ch, frm_cnt]) + pack("<H", period)),
                (nvs_ptr, pack("<I", nvs_buf)),
                (nvs_buf, bytes([nvs_mode])),
                (ch, bytes([bss_ch, ch_snd])),
                (rep_data, pack("<I", old_rep if frm_cnt == 0 else 0)),
                (s_init, pack("<I", old_init if frm_cnt == 0 else 0)),
                (w24.RET_MAP["osi_zalloc_cb"], pack("<I", zret)),
                (w24.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                (w24.RET_MAP["chm_get_home_channel"], pack("<I", ch)),
                (w24.RET_MAP["chm_get_band_from_chan"], pack("<I", band)),
                (w24.RET_MAP["chm_set_snd_chan_val"], pack("<I", snd_val)),
                (w24.RET_MAP["ftm_initiator_start_session"], pack("<i", start_ret)),
            ])
        return
    return FALLTHROUGH
