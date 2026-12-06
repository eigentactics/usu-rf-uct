# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave18', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave18_callbacks as w18
    osi = arena + 0x1c00
    g_ctx = arena + 0x3d40
    g_opid = arena + 0x3d60
    g_life = arena + 0x3d64
    g_txin = arena + 0x3d68
    g_seq = arena + 0x3d6c
    g_mt = arena + 0x3d80
    chm = arena + 0x1d00
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", 0x12340000)),
        (arena + 0x828, pack("<I", chm)),
        (arena + 0x3d20, b"\xff" * 6),
        (osi + 84, pack("<I", w18.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w18.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w18.cb_addr("osi_free_cb"))),
        (osi + 228, pack("<I", w18.cb_addr("osi_timer_disarm_cb"))),
        (osi + 320, pack("<I", w18.cb_addr("osi_gettime_cb"))),
        (osi + 372, pack("<I", w18.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "offchan_in_progress":
        for v in (0, 1, 0x0100, 0x0101):
            yield case((), [(g_ctx, pack("<H", v))])
        return
    if name == "offchan_tx_in_progress":
        for v in (0, 1):
            yield case((), [(g_ctx, bytes([v, 1 - v]))])
        return
    if name == "offchan_roc_in_progress":
        for v in (0, 1):
            yield case((), [(g_ctx, bytes([1 - v, v]))])
        return
    if name == "offchan_trigger_in_progress":
        for inprog, ctx24, arg in ((0, 1, 1), (1, 1, 1), (1, 1, 2)):
            yield case((arg,), [(w18.OFFCHAN_INPROG_RET, pack("<i", inprog)), (g_ctx + 24, bytes([ctx24]))])
        return
    if name == "offchan_recv_action":
        yield case((1, 2, 3, 4), [(g_ctx + 4, pack("<I", 0))])
        yield case((1, 2, 3, 4), [(g_ctx + 4, pack("<I", w18.cb_addr("recv_action_cb"))), (w18.RECV_ACTION_CB_RET, pack("<i", 7))])
        return
    if name == "offchan_send_action_tx_status":
        yield case((0, 9), [(g_ctx, bytes([0]))])
        for st in (0, 5):
            yield case((st, 9), [(g_ctx, bytes([1, 0, 6, 0]) + pack("<I", 0x11223344) + b"\x00" * 4 + bytes([7]))])
        return
    if name == "roc_op_end":
        for wait, same_ch, rxp, trig, cb_p, st in (
            (0, 0, 10, 2, 0, 0),
            (1, 1, 13, 0, w18.cb_addr("roc_done_cb"), 0),
            (0, 0, 13, 1, w18.cb_addr("roc_done_cb"), 4),
            (0, 1, 10, 1, 0, 0),
            (0, 1, 10, 1, 0, 4),
        ):
            yield case((0, st), [
                *osi_base,
                (w18.PM_WAITING_RET, pack("<i", wait)),
                (ic + 688, bytes([rxp])),
                (g_ctx + 2, bytes([6])), (g_ctx + 4, pack("<I", 0xdeadbeef)),
                (g_ctx + 12, bytes([9])), (g_ctx + 16, pack("<I", cb_p)),
                (g_ctx + 24, bytes([trig, 0, 5, same_ch])),
            ])
        return
    if name == "roc_sess_handler":
        sess = arena + 0x1000
        for ev, sess_p, start_r, cb_p, same_ch in (
            (2, 0, 0, 0, 0),
            (2, sess, 0, 0, 0),
            (0, sess, 0, 0, 0),
            (1, sess, -1, w18.cb_addr("roc_done_cb"), 0),
            (0, sess, -1, 0, 1),
        ):
            yield case((sess_p, ev), [
                *osi_base,
                (sess, bytes([6, 0, 0, 0]) + pack("<III", 100, 0x1111, 2)),
                (w18.CHM_START_RET, pack("<i", start_r)),
                (g_ctx + 2, bytes([6])), (g_ctx + 4, pack("<I", 0x2222)),
                (g_ctx + 12, bytes([3])), (g_ctx + 16, pack("<I", cb_p)),
                (g_ctx + 27, bytes([same_ch])),
            ])
        return
    if name == "roc_op_start":
        vap = arena + 0x1000
        for vap_p, recov, bss_p, conn, trig, ftm_r in (
            (vap, 1, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0),
            (vap, 0, 0, 0, 2, 0),
            (vap, 0, arena + 0x1400, 0, 2, -1),
            (vap, 0, arena + 0x1400, 1, 0, 0),
        ):
            yield case((), [
                *osi_base,
                (ic + 16, pack("<I", vap_p)),
                (vap + 148, bytes([recov])),
                (vap + 228, pack("<I", bss_p)),
                (w18.STA_CONN_RET, pack("<i", conn)),
                (g_ctx + 24, bytes([trig])),
                (w18.FTM_NEG_RET, pack("<i", ftm_r)),
            ])
        return
    if name == "offchan_txop_start":
        req, vap, bss, ni, eb, inner, cb, hdr, key, cip, peer, frm = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1800,
            arena + 0x2000, arena + 0x2080, arena + 0x2100, arena + 0x2200,
            arena + 0x2400, arena + 0x2500, arena + 0x2600, arena + 0x2700,
        )
        mac_a = b"\x02\x11\x22\x33\x44\x55"
        mac_m = b"\x03\x11\x22\x33\x44\x55"
        mac_b = b"\x02\xaa\xbb\xcc\xdd\xee"
        base_tx = [
            *osi_base,
            (req, b"\x00" * 64),
            (g_ctx + 24, bytes([0])),
            (w18.STA_CONN_RET, pack("<i", 0)),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap)),
            (vap + 148, bytes([0])), (vap + 228, pack("<I", bss)),
            (vap + 232, pack("<I", ni)), (vap + 236, pack("<I", ni)),
            (bss + 4, mac_a), (bss + 308, bytes([1])), (bss + 763, bytes([1])),
            (ni + 4, mac_b), (ni + 308, bytes([1])), (ni + 763, bytes([0])),
            (ic + (1 + 80) * 4, pack("<I", key)), (key + 160, pack("<I", cip)),
            (eb + 4, pack("<I", inner)), (eb + 44, pack("<I", cb)),
            (inner + 4, pack("<I", hdr)), (cb, pack("<I", 0)),
            (peer + 9, bytes([0])), (peer + 10, mac_a), (peer + 24, pack("<I", 0)),
            (w18.MGT_FRM_VAL, pack("<I", frm)),
            (w18.MGT_EB_RET, pack("<I", eb)),
            (w18.ROBUST_MGT_RET, pack("<I", eb)),
            (w18.CONSTRUCT_EB_VAL, pack("<I", eb)),
            (w18.CONSTRUCT_RET, pack("<i", 0)),
            (g_seq, pack("<H", 1)),
        ]
        # 1. probe recovery -> cancel
        yield case((req,), [*base_tx, (vap + 148, bytes([1]))])
        # 2. vap==NULL, trigger==1 (espnow): peer NULL; peer ok & construct fail; peer ok & construct ok (eb!=0 & eb==0)
        yield case((req,), [*base_tx, (ic + 16, pack("<I", 0)), (g_ctx + 24, bytes([1])), (w18.MT_PEER_RET, pack("<I", 0))])
        yield case((req,), [*base_tx, (ic + 16, pack("<I", 0)), (g_ctx + 24, bytes([1])), (w18.MT_PEER_RET, pack("<I", peer)), (w18.CONSTRUCT_RET, pack("<i", -1)), (w18.CONSTRUCT_EB_VAL, pack("<I", 0))])
        yield case((req,), [*base_tx, (ic + 16, pack("<I", 0)), (g_ctx + 24, bytes([1])), (w18.MT_PEER_RET, pack("<I", peer)), (g_mt + 52, pack("<I", 1))])
        # 3. sta connected disarms timer, ifx=0 vap==NULL -> unlock & cancel
        yield case((req,), [*base_tx, (ic + 16, pack("<I", 0)), (req, bytes([0]))])
        # 4. ifx=2 -> unlock & cancel
        yield case((req,), [*base_tx, (req, bytes([2]))])
        # 5. ifx=1 ap_vap==NULL -> unlock & cancel
        yield case((req,), [*base_tx, (ic + 20, pack("<I", 0)), (req, bytes([1]))])
        # 6. ifx=1 node_search found vs NULL (fallback vap+236)
        yield case((req,), [*base_tx, (req, bytes([1, 0, 0, 0]) + mac_a + b"\x00" * 18 + bytes([1]) + b"\x00" * 15 + pack("<I", 8) + b"\x00\x01\x02\x03\x04\x05\x06\x07"), (w18.NODE_SEARCH_RET, pack("<I", ni)), (w18.STA_CONN_RET, pack("<i", 1))])
        yield case((req,), [*base_tx, (req, bytes([1, 0, 0, 0]) + mac_a + b"\x00" * 27 + mac_b + pack("<I", 0)), (w18.NODE_SEARCH_RET, pack("<I", 0))])
        # 7. ifx=0, bss==NULL -> fallback ni; ni==NULL -> uses s_global_offchan_seq!
        yield case((req,), [*base_tx, (vap + 228, pack("<I", 0)), (vap + 232, pack("<I", 0)), (req, bytes([0, 0, 0, 0]) + mac_m + b"\x00" * 34 + pack("<I", 4) + b"\x04\x01\x02\x03")])
        # 8. ifx=0, bss matches mac_a, robust categories: 0 (<=3, robust), 4 (bitmask=1, non-robust), 5 (bitmask=0, robust), 23 (>22 !=127, robust), 127 (non-robust), multicast (non-robust)
        for cat, da, cip_p, rob_eb, mgt_eb, cb0 in (
            (0, mac_a, cip, eb, eb, 0x40000),      # robust ok + cb0&0x40000
            (0, mac_a, cip, 0, eb, 0),             # robust alloc NULL
            (5, mac_a, 0, eb, eb, 0),              # robust cat=5, key->cip==NULL -> getmgtframe
            (23, mac_a, cip, eb, eb, 0),           # cat=23 (>22 !=127) -> robust
            (127, mac_a, cip, eb, 0, 0),           # cat=127 -> getmgtframe NULL
            (4, mac_a, cip, eb, eb, 0),            # cat=4 (in non-robust mask) -> getmgtframe
            (0, mac_m, cip, eb, eb, 0),            # multicast DA -> non-robust
        ):
            yield case((req,), [
                *base_tx,
                (key + 160, pack("<I", cip_p)), (cb, pack("<I", cb0)),
                (w18.ROBUST_MGT_RET, pack("<I", rob_eb)), (w18.MGT_EB_RET, pack("<I", mgt_eb)),
                (req, bytes([0, 0, 0, 0]) + da + b"\x00" * 34 + pack("<I", 4) + bytes([cat, 1, 2, 3])),
            ])
        # 9. bss mac mismatch -> fallback ni (which has pmf=1), memcmp fail in L67 + multicast DA with pmf=1
        yield case((req,), [
            *base_tx, (ni + 763, bytes([1])),
            (req, bytes([0, 0, 0, 0]) + mac_m + b"\x00" * 34 + pack("<I", 4) + bytes([0, 1, 2, 3])),
        ])
        yield case((req,), [
            *base_tx, (ni + 763, bytes([1])),
            (req, bytes([0, 0, 0, 0]) + mac_a + b"\x00" * 34 + pack("<I", 4) + bytes([0, 1, 2, 3])),
            (bss + 4, mac_b), (ni + 4, mac_b),
        ])
        # 10. key==NULL on robust path
        yield case((req,), [
            *base_tx, (ic + (1 + 80) * 4, pack("<I", 0)),
            (req, bytes([0, 0, 0, 0]) + mac_a + b"\x00" * 34 + pack("<I", 4) + bytes([0, 1, 2, 3])),
        ])
        # 11. PMF decision boundaries with a real cipher, so robust changes the frame:
        # category 5 (in 4..22, mask bit clear -> robust), 22 (last masked category,
        # excluded), 36 (above 22: robust even though bit 36 & 31 of the mask is set),
        # and lengths 0 (no body: never robust) and 1 (a one-byte body is copied).
        def req_body(da, length, data, ifx=0):
            return bytes([ifx, 0, 0, 0]) + da + b"\x00" * 34 + pack("<I", length) + data
        for cat in (5, 22, 36):
            yield case((req,), [*base_tx, (req, req_body(mac_a, 4, bytes([cat, 1, 2, 3])))])
        for length in (0, 1):
            yield case((req,), [*base_tx, (req, req_body(mac_a, length, bytes([0, 0x5a, 0x5b, 0x5c])))])
        # 12. the associated BSS without PMF; a destination matching the BSS MAC in its first
        # five bytes only (falls back to the PMF broadcast node); and that node's MAC itself
        # matching the destination in five bytes only (never robust).
        yield case((req,), [*base_tx, (bss + 763, bytes([0])), (req, req_body(mac_a, 4, bytes([0, 1, 2, 3])))])
        mac_a5 = mac_a[:5] + b"\x56"
        yield case((req,), [*base_tx, (ni + 763, bytes([1])), (req, req_body(mac_a5, 4, bytes([0, 1, 2, 3])))])
        yield case((req,), [*base_tx, (ni + 763, bytes([1])), (bss + 4, mac_b), (ni + 4, mac_a5),
                            (req, req_body(mac_a, 4, bytes([0, 1, 2, 3])))])
        # 12b. an explicit A3 BSSID that is zero except its last byte (02:00:00:00:00:01,
        # a unicast address), so all six bytes decide between it and broadcast.
        yield case((req,), [*base_tx, (req, req_body(mac_a, 4, bytes([127, 1, 2, 3]))),
                            (req + 0x25, b"\x00\x00\x00\x00\x00\x01")])
        # 13. ESP-NOW with g_mt's enable word zero but nonzero neighbouring words (and a
        # nonzero offchan-context word 52 bytes below), so only the +52 word decides.
        yield case((req,), [*base_tx, (ic + 16, pack("<I", 0)), (g_ctx + 24, bytes([1])),
                            (w18.MT_PEER_RET, pack("<I", peer)),
                            (g_mt + 48, pack("<III", 0x01010101, 0, 0x01010101)),
                            (g_mt - 52, pack("<I", 1))])
        return
    if name == "offchan_txop_end":
        home, eb1, eb2, eb3, cb1, cb2, cb3, arg_p = (
            arena + 0x1000, arena + 0x1200, arena + 0x1280, arena + 0x1300,
            arena + 0x1400, arena + 0x1440, arena + 0x1480, arena + 0x1500,
        )
        base_e = [
            *osi_base, (home, bytes([6])), (w18.CHM_HOME_RET, pack("<I", home)),
            (g_txin, bytes([1])), (g_life, pack("<I", 99)), (g_ctx + 8, bytes([5])),
        ]
        # Empty queue, wait=0, same_ch=0, status=0/4/1, arg=0/arg_p
        for wait, same_ch, st, ap in ((0, 0, 0, 0), (1, 1, 4, arg_p), (0, 1, 1, arg_p)):
            yield case((ap, st), [*base_e, (w18.PM_WAITING_RET, pack("<i", wait)), (g_ctx + 27, bytes([same_ch])), (ic + 420, pack("<II", 0, ic + 420))])
        # 1-elem queue matching 0x10000 (head==tail -> resets tail)
        yield case((0, 0), [*base_e, (ic + 420, pack("<II", eb1, eb1 + 40)), (eb1 + 40, pack("<II", 0, cb1)), (cb1, pack("<I", 0x10000))])
        # 3-elem queue: eb1 no-flag, eb2 no-flag, eb3 flag (tail, traverses 2 hops!)
        yield case((0, 0), [
            *base_e,
            (ic + 420, pack("<II", eb1, eb3 + 40)),
            (eb1 + 40, pack("<II", eb2, cb1)), (cb1, pack("<I", 0)),
            (eb2 + 40, pack("<II", eb3, cb2)), (cb2, pack("<I", 0)),
            (eb3 + 40, pack("<II", 0, cb3)), (cb3, pack("<I", 0x10000)),
        ])
        # 3-elem queue: eb1 no-flag, eb2 flag (middle), eb3 flag (tail!)
        yield case((0, 0), [
            *base_e,
            (ic + 420, pack("<II", eb1, eb3 + 40)),
            (eb1 + 40, pack("<II", eb2, cb1)), (cb1, pack("<I", 0)),
            (eb2 + 40, pack("<II", eb3, cb2)), (cb2, pack("<I", 0x10000)),
            (eb3 + 40, pack("<II", 0, cb3)), (cb3, pack("<I", 0x10000)),
        ])
        # 2-elem queue: eb1 flag (head, next!=0), eb2 no-flag
        yield case((0, 0), [
            *base_e,
            (ic + 420, pack("<II", eb1, eb2 + 40)),
            (eb1 + 40, pack("<II", eb2, cb1)), (cb1, pack("<I", 0x10000)),
            (eb2 + 40, pack("<II", 0, cb2)), (cb2, pack("<I", 0)),
        ])
        return
    if name == "offchan_action_tx_sess_handler":
        sess = arena + 0x1000
        for sp, ev, sr in ((0, 2, 0), (sess, 2, 0), (sess, 0, 0), (sess, 1, -1)):
            yield case((sp, ev), [
                *osi_base, (sess, pack("<I", 0x5555) + bytes([6, 0, 0, 0]) + pack("<II", 50, 1)),
                (w18.CHM_START_RET, pack("<i", sr)),
            ])
        return
    if name == "offchan_roc_req":
        req, vap, cur, zbuf = arena + 0x1000, arena + 0x1200, arena + 0x1300, arena + 0x1400
        base_r = [
            *osi_base, (ic + 16, pack("<I", vap)), (cur, bytes([6])),
            (w18.CHM_CURR_RET, pack("<I", cur)), (w18.CHECK_CHAN_RET, pack("<i", 1)),
            (w18.CHM_ACQ_RET, pack("<i", 0)),
            (w18.ZALLOC_RET, pack("<I", zbuf)), (w18.ZALLOC_COUNT, pack("<I", 0)),
            (nvs, bytes([1])), (vap + 320, bytes([0])),
        ]
        def mk_req(ifx, op, ch, sec, wt, bcast):
            return pack("<II", ifx, op) + bytes([ch, 0, 0, 0]) + pack("<IIII", sec, wt, 0x1111, 0) + pack("<I", 0x2222) + bytes([bcast])
        # op=3 (unknown); op=0 cancel (matching & non-matching roc_op_end)
        yield case((req, 0), [*base_r, (req, mk_req(0, 3, 6, 0, 100, 0))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 0, 6, 0, 100, 0)), (chm + 28, pack("<I", 0))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 0, 6, 0, 100, 0)), (chm + 28, pack("<I", w18.cb_addr("roc_op_end")))])
        # bad chan; wt=0; bcast+APSTA (nvs[0]==3) vs bcast+STA
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 0)), (w18.CHECK_CHAN_RET, pack("<i", 0))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 0, 0))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 1)), (nvs, bytes([3]))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 1)), (nvs, bytes([1]))])
        # sta connecting (op=1, ifx=0, vap!=0, vap[320]==1); op=2 skips check; ifx=1 skips; vap==0 skips
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 0)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 2, 6, 0, 100, 0)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_r, (req, mk_req(1, 1, 6, 0, 100, 0)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 0)), (ic + 16, pack("<I", 0))])
        # chm_acquire_lock fail; zalloc NULL
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 0)), (w18.CHM_ACQ_RET, pack("<i", -1))])
        yield case((req, 0), [*base_r, (req, mk_req(0, 1, 6, 0, 100, 0)), (w18.ZALLOC_RET, pack("<I", 0))])
        # different channel: pm_defer returns 0, 1, 2
        for dr in (0, 1, 2):
            yield case((req, 0), [*base_r, (req, mk_req(0, 1, 11, 0, 100, 0)), (w18.PM_DEFER_RET, pack("<i", dr))])
        return
    if name == "offchan_action_tx_req":
        req, vap, cur, z1, z2 = arena + 0x1000, arena + 0x1200, arena + 0x1300, arena + 0x1400, arena + 0x1500
        base_a = [
            *osi_base, (ic + 16, pack("<I", vap)), (cur, bytes([6])),
            (w18.CHM_CURR_RET, pack("<I", cur)), (w18.CHECK_CHAN_RET, pack("<i", 1)),
            (w18.CHM_ACQ_RET, pack("<i", 0)),
            (w18.ZALLOC_RET, pack("<I", z1)), (w18.ZALLOC_RET2, pack("<I", z2)),
            (w18.ZALLOC_COUNT, pack("<I", 0)), (vap + 320, bytes([0])),
        ]
        def mk_areq(ifx, op, ch, sec, wt):
            return pack("<I", ifx) + b"\x02\x11\x22\x33\x44\x55\x00\x00" + pack("<I", op) + bytes([ch, 0, 0, 0]) + pack("<II", sec, wt) + b"\x00" * 16 + pack("<I", 4) + b"ABCD"
        yield case((req, 0), [*base_a, (req, mk_areq(0, 3, 6, 0, 100))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 0, 6, 0, 100)), (chm + 28, pack("<I", 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 0, 6, 0, 100)), (chm + 28, pack("<I", w18.cb_addr("offchan_txop_end")))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (w18.CHECK_CHAN_RET, pack("<i", 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 2, 6, 0, 100)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_a, (req, mk_areq(1, 1, 6, 0, 100)), (vap + 320, bytes([1]))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (ic + 16, pack("<I", 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (w18.ZALLOC_RET, pack("<I", 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (w18.ZALLOC_RET2, pack("<I", 0))])
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100)), (w18.CHM_ACQ_RET, pack("<i", -1))])
        # same channel vs different channel with pm_defer 0, 1, 2, 3
        yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 6, 0, 100))])
        for dr in (0, 1, 2, 3):
            yield case((req, 0), [*base_a, (req, mk_areq(0, 1, 11, 0, 100)), (w18.PM_DEFER_RET, pack("<i", dr))])
        return
    return
    return FALLTHROUGH
