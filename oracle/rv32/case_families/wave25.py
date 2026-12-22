# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave25', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave25_callbacks as w25
    from cases import IC
    osi_tbl = arena + 0x3200
    osi_writes = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 176, pack("<I", w25.cb_addr("osi_free_cb"))),
        (osi_tbl + 224, pack("<I", w25.cb_addr("osi_timer_arm_cb"))),
        (osi_tbl + 228, pack("<I", w25.cb_addr("osi_timer_disarm_cb"))),
        (osi_tbl + 232, pack("<I", w25.cb_addr("osi_timer_done_cb"))),
        (osi_tbl + 236, pack("<I", w25.cb_addr("osi_timer_setfn_cb"))),
        (osi_tbl + 240, pack("<I", w25.cb_addr("osi_timer_arm_cb"))),
        (osi_tbl + 372, pack("<I", w25.cb_addr("osi_zalloc_cb"))),
        (osi_tbl + 416, pack("<I", w25.cb_addr("osi_cb416"))),
    ]
    hmac_cnt = arena + 0x3380
    net_funcs_ptr = arena + 0x848
    net_funcs_tbl = arena + 0x3500
    if name == "addba_stop_timeout":
        yield case((arena + 0x1000,), [*osi_writes])
        return
    if name in ("ieee80211_ampdu_timeout", "addba_timeout"):
        for arg in (0, arena + 0x1000):
            yield case((arg,), [])
        return
    if name == "addba_get_rap_from_private":
        priv = arena + 0x1000
        out = arena + 0x1400
        target = arena + 0x1500
        other = arena + 0x1600
        yield case((0, target, out), [(out, pack("<I", 0xdeadbeef))])
        yield case((priv, 0, out), [(out, pack("<I", 0xdeadbeef))])
        for hit in (-1, 0, 3, 7):
            writes = [(out, pack("<I", 0xdeadbeef)), (priv + 616, b"\x00" * 32)]
            for i in range(8):
                node = arena + 0x1800 + i * 64
                if i == hit:
                    writes.append((priv + 616 + 4 * i, pack("<I", node)))
                    writes.append((node + 28, pack("<I", target)))
                elif i % 2 == 1:
                    writes.append((priv + 616 + 4 * i, pack("<I", node)))
                    writes.append((node + 28, pack("<I", other)))
            yield case((priv, target, out), writes)
        return
    if name == "ieee80211_ampdu_stop_age_timer":
        for active in (0, 1):
            yield case((), [*osi_writes, (IC + 583, bytes([active]))])
        return
    if name == "ampdu_free_rx_ba_index":
        for idx in (0, 3, 7, 8, 255):
            yield case((idx,), [(IC + 470, b"\x01" * 8)])
        return
    if name == "ieee80211_cal_tx_pps":
        ni = arena + 0x1000
        for tid, ts_prev, now, cnt in (
            (0, 0, 50000, 3),
            (1, 10000, 50000, 5),      # diff=40000 <= 100000
            (2, 10000, 200000, 7),     # diff=190000 > 100000 -> update pps
        ):
            off = tid * 12
            yield case((ni, tid), [
                (arena + 0x890, pack("<I", now)),
                (ni + off + 484, pack("<III", ts_prev, cnt, 99)),
            ])
        return
    if name == "addba_timeout_process":
        tap = arena + 0x1000
        yield case((0,), [])
        yield case((tap,), [(tap + 44, pack("<H", 0x00ff)), (tap + 76, bytes([5]))])
        return
    if name == "ieee80211_ampdu_stop":
        ni = arena + 0x1000
        tap = arena + 0x1100
        for flags in (0x0020, 0x0024, 0x0004):
            yield case((ni, tap, 37), [
                (tap + 44, pack("<H", flags)),
                (tap + 47, bytes([3])),
            ])
        return
    if name == "ampdu_dispatch_movement":
        rap = arena + 0x1000
        ring = arena + 0x1200
        for qlen, win, off, slots in (
            (0, 4, 0, (0, 0, 0, 0)),
            (2, 4, 0, (0, 0x1111, 0, 0x2222)),
            (1, 4, 1, (0, 0, 0x3333, 0x4444)),
            (2, 4, 1, (0, 0, 0x3333, 0)),
        ):
            yield case((rap, off), [
                (rap + 8, pack("<H", qlen)),
                (rap + 14, pack("<H", win)),
                (rap + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
            ])
        return
    if name == "ieee80211_process_bar_info":
        ni = arena + 0x1000
        rap = arena + 0x1400
        for tid, rap_p, flags, win_start, bar_seq in (
            (8, rap, 4, 10, 20),       # tid > 7
            (2, 0, 4, 10, 20),         # rap == NULL
            (2, rap, 0, 10, 20),       # !(flags & 4)
            (2, rap, 4, 10, 10),       # win_start == bar_seq
            (2, rap, 4, 100, 50),      # behind (bit 11 set)
            (2, rap, 4, 10, 20),       # ahead -> calls ampdu_dispatch_upto
            (7, rap, 4, 10, 20),       # tid==7 boundary -> calls ampdu_dispatch_upto
            (2, rap, 4, 2048, 0),      # exact half-space boundary -> behind
            (2, rap, 4, 2049, 0),      # one past half-space -> ahead by 2047
        ):
            yield case((ni, tid << 12, bar_seq << 4), [
                (ni + (tid + 152) * 4 + 8, pack("<I", rap_p)),
                (rap, pack("<I", flags)),
                (rap + 12, pack("<H", win_start)),
            ])
        return
    if name == "ieee80211_ht_node_cleanup":
        ni = arena + 0x1000
        yield case((0,), [])
        yield case((ni,), [
            (ni + 12, pack("<I", 0xff)),
            (ni + 348, pack("<H", 0x1234)),
        ])
        return
    if name in ("ieee80211_add_htcap", "ieee80211_add_htcap_vendor", "ieee80211_add_htinfo"):
        frm = arena + 0x1000
        ni = arena + 0x1100
        key = "ieee80211_add_htinfo_body" if "htinfo" in name else "ieee80211_add_htcap_body"
        yield case((frm, ni), [
            (w25.RET_MAP[key], pack("<I", frm + 28)),
        ])
        return
    if name == "ht_action_output":
        ni = arena + 0x1000
        eb = arena + 0x1100
        yield case((ni, eb), [
            (w25.RET_MAP["ieee80211_mgmt_output"], pack("<I", 0)),
        ])
        return
    if name == "ampdu_dispatch":
        ni = arena + 0x1000
        eb = arena + 0x1100
        rxinfo = arena + 0x1200
        sta = arena + 0x1300
        ap = arena + 0x1400
        for vap in (sta, ap):
            yield case((ni, eb), [
                (ni, pack("<I", vap)),
                (IC + 16, pack("<I", sta)),
                (eb + 44, pack("<I", rxinfo)),
                (rxinfo, pack("<I", 0x10)),
                (net_funcs_ptr, pack("<I", net_funcs_tbl)),
                (net_funcs_tbl + 132, pack("<I", w25.cb_addr("net80211_hostap_input_cb"))),
            ])
        return
    if name == "ampdu_dispatch_as_many_as_possible":
        rap = arena + 0x1000
        ni = arena + 0x1100
        ring = arena + 0x1200
        eb1, eb2 = arena + 0x1300, arena + 0x1400
        for win, slots in (
            (0, (0, 0, 0, 0)),
            (4, (0, 0, 0, 0)),
            (4, (0, eb1, 0, 0)),
            (3, (0, eb1, eb2, 0)),
        ):
            yield case((rap, ni), [
                (rap + 4, pack("<I", 500)),
                (rap + 8, pack("<H", 3)),
                (rap + 12, pack("<HH", 4094, win)),
                (rap + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
                (eb1 + 22, pack("<H", 100)),
                (eb2 + 22, pack("<H", 150)),
            ])
        # Make the window-size halfword distinct from both adjacent candidate
        # offsets while dispatching two valid queued frames.
        yield case((rap, ni), [
            (rap - 14, pack("<H", 0)),
            (rap + 4, pack("<I", 220)),
            (rap + 8, pack("<H", 2)),
            (rap + 12, pack("<HHI", 4094, 3, 0)),
            (rap + 24, pack("<I", ring)),
            (ring, pack("<IIII", 0, eb1, eb2, 0)),
            (eb1 + 22, pack("<H", 100)),
            (eb2 + 22, pack("<H", 120)),
        ])
        return
    if name == "ampdu_dispatch_all":
        ni = arena + 0x1000
        rap = arena + 0x1100
        ring = arena + 0x1200
        eb1, eb2 = arena + 0x1300, arena + 0x1400
        for win, qlen, slots in (
            (0, 0, (0, 0, 0, 0)),
            (4, 0, (0, 0, 0, 0)),
            (4, 1, (0, eb1, 0, 0)),
            (4, 2, (eb1, 0, eb2, 0)),
        ):
            yield case((ni, rap), [
                (rap + 4, pack("<I", 500)),
                (rap + 8, pack("<H", qlen)),
                (rap + 12, pack("<HH", 4095, win)),
                (rap + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
                (eb1 + 22, pack("<H", 100)),
                (eb2 + 22, pack("<H", 150)),
            ])
        return
    if name == "ampdu_dispatch_upto":
        ni = arena + 0x1000
        rap = arena + 0x1100
        ring = arena + 0x1200
        eb1 = arena + 0x1300
        for win, start, upto, slots in (
            (0, 10, 15, (0, 0, 0, 0)),
            (4, 10, 12, (eb1, 0, 0, 0)),
            (4, 10, 10, (0, 0, 0, 0)),
            (2, 10, 20, (eb1, 0, 0, 0)),
            (4, 4094, 2, (0, eb1, 0, 0)),
        ):
            yield case((ni, rap, upto), [
                (rap + 4, pack("<I", 500)),
                (rap + 8, pack("<H", 2)),
                (rap + 12, pack("<HH", start, win)),
                (rap + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
                (eb1 + 22, pack("<H", 100)),
                (hmac_cnt + 54, pack("<H", 5)),
            ])
        # Exact half-sequence-space boundaries before dispatch and after one
        # occupied slot has advanced the reorder window.
        for win, start, upto, qbytes, qlen, slots in (
            (1, 10, 2057, 0, 0, (0, 0, 0, 0)),
            (1, 10, 2058, 0, 0, (0, 0, 0, 0)),
            (1, 10, 2058, 100, 1, (eb1, 0, 0, 0)),
            (1, 10, 2059, 100, 1, (eb1, 0, 0, 0)),
        ):
            yield case((ni, rap, upto), [
                (rap + 4, pack("<I", qbytes)),
                (rap + 8, pack("<H", qlen)),
                (rap + 12, pack("<HH", start, win)),
                (rap + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
                (eb1 + 22, pack("<H", 100)),
                (hmac_cnt + 54, pack("<H", 5)),
            ])
        return
    if name == "ieee80211_ampdu_reorder":
        ni = arena + 0x1000
        eb = arena + 0x1400
        buf = arena + 0x1500
        frm = arena + 0x1600
        rxinfo = arena + 0x1700
        rap = arena + 0x1800
        ring = arena + 0x1900
        for b0, b1, b4, seq, frag, qos, rap_p, rflags, rxfl, win_s, win_sz, qlen, slot_val in (
            (0x08, 0, 0, 10, 0, 0, rap, 4, 0, 10, 8, 0, 0),       # not QoS data (0x88)
            (0x88, 3, 0, 10, 0, 8, rap, 4, 0, 10, 8, 0, 0),       # 4-addr + tid>=8 -> recycle
            (0x88, 0, 0, 10, 0, 2, 0, 4, 0, 10, 8, 0, 0),         # rap==NULL
            (0x88, 0, 0, 10, 0, 2, rap, 0, 0, 10, 8, 0, 0),       # !(rflags&4)
            (0x88, 0, 0, 10, 1, 2, rap, 4, 0, 10, 8, 0, 0),       # frag!=0 -> recycle
            (0x88, 4, 0, 10, 0, 2, rap, 4, 0, 10, 8, 0, 0),       # more_frag -> recycle
            (0x88, 0, 1, 10, 0, 2, rap, 4, 0, 10, 8, 0, 0),       # multicast -> multicast fn
            (0x88, 0, 0, 10, 0, 2, rap, 4, 0, 10, 8, 0, 0),       # in-order, qlen==0 -> fast pass
            (0x88, 0, 0, 10, 0, 2, rap, 4, 0, 10, 8, 1, 0),       # in-order, qlen>0 -> dispatch + as_many
            (0x88, 0, 0, 12, 0, 2, rap, 4, 0, 10, 8, 0, 0),       # out-of-order, empty slot, qlen==0 -> start_age_timer
            (0x88, 0, 0, 12, 0, 2, rap, 4, 0, 10, 8, 1, 0),       # out-of-order, empty slot, qlen>0
            (0x88, 0, 0, 12, 0, 2, rap, 4, 0, 10, 8, 1, 0x1111),  # duplicate -> recycle
            (0x88, 0, 0, 25, 0, 2, rap, 4, 0, 10, 8, 0, 0),       # beyond window -> dispatch_upto
            (0x88, 0, 0, 5, 0, 2, rap, 0x44, 0x10, 10, 8, 0, 0),  # old seq, rxfl&16 & rflags&64 -> reset_rx_ba (0x210 taken)
            (0x88, 0, 0, 2, 0, 2, rap, 0x44, 0x10, 10, 8, 0, 0),  # old seq < start_old -> reset_rx_ba (0x210 not taken)
            (0x88, 0, 0, 5, 0, 2, rap, 0x44, 0x00, 10, 8, 0, 0),  # old seq, !(rxfl&16) & rflags&64 -> dispatch_all + set win_s=seq
            (0x88, 0, 0, 5, 0, 2, rap, 0x04, 0x10, 10, 8, 0, 0),  # old seq, drop (hmac_cnt[56]++)
            (0x88, 0, 0, 5, 0, 2, rap, 0x04, 0x00, 10, 8, 0, 0),  # old seq, !(rflags&64) -> drop
        ):
            tid = qos & 7
            qos_off = 30 if (b1 & 3) == 3 else 24
            yield case((ni, eb), [
                (ni + (tid + 152) * 4 + 8, pack("<I", rap_p)),
                (eb + 4, pack("<I", buf)),
                (eb + 22, pack("<H", 100)),
                (eb + 44, pack("<I", rxinfo)),
                (buf + 4, pack("<I", frm)),
                (rxinfo, pack("<I", rxfl)),
                (frm, bytes([b0, b1, 0, 0, b4])),
                (frm + 22, pack("<H", (seq << 4) | frag)),
                (frm + qos_off, bytes([qos])),
                (rap, pack("<IIHHHH", rflags, 200, qlen, 5, win_s, win_sz)),
                (rap + 20, pack("<II", 0, ring)),
                (rap + 32, bytes([1])),
                (ring + ((seq - win_s) & 7) * 4, pack("<I", slot_val)),
            ])
        # Mutation-guided cases: fields the cases above leave at values that
        # hide an off-by-one or a wrong mask.
        def mk_reorder(b1=0, seq=10, qos=2, qos31=0, rflags=4, rxfl=0, win_s=10, win_sz=8,
                       qlen=0, bytes4=200, initial=5, counter=0x11223344):
            tid = qos & 7
            qos_off = 30 if (b1 & 3) == 3 else 24
            return case((ni, eb), [
                (ni + (tid + 152) * 4 + 8, pack("<I", rap)),
                (eb + 4, pack("<I", buf)),
                (eb + 22, pack("<H", 100)),
                (eb + 44, pack("<I", rxinfo)),
                (buf + 4, pack("<I", frm)),
                (rxinfo, pack("<I", rxfl)),
                (frm, bytes([0x88, b1, 0, 0, 0])),
                (frm + 22, pack("<H", seq << 4)),
                (frm + qos_off, bytes([qos])),
                (frm + 31, bytes([qos31])),
                (rap, pack("<IIHHHH", rflags, bytes4, qlen, initial, win_s, win_sz)),
                (rap + 20, pack("<II", counter, ring)),
                (rap + 32, bytes([1])),
                (ring, bytes(36)),                     # empty reorder slots 0..8
            ])
        yield mk_reorder(b1=3, qos=2, qos31=9)                 # 4-addr, valid tid at [30]; [31] would be invalid
        yield mk_reorder(qos=1)                                # tid 1: masks 15 and 8 must keep bit 0
        yield mk_reorder(rflags=1)                             # BA flags lack bit 2 (only bit 0) -> 0
        yield mk_reorder(b1=1)                                 # ToDS only: fc1&4 clear, not a fragment
        yield mk_reorder(seq=5, rflags=0x44, rxfl=0x01)        # rx flag bit 0 only: no reset, dispatch_all
        yield mk_reorder(seq=5, rflags=0x05, rxfl=0x10)        # BA bit 0 without bit 6: drop, no reset
        yield mk_reorder(seq=5, rflags=0x45, rxfl=0x10)        # reset clears only bit 6 (bit 0 kept)
        yield mk_reorder(seq=5, rflags=0x05, rxfl=0x00)        # BA bit 0 without bit 6, no rx flag: drop
        yield mk_reorder(bytes4=0x010000c8)                    # in-order, qlen 0, byte below qlen nonzero
        yield mk_reorder(seq=12, bytes4=0x010000c8)            # out-of-order, qlen 0, byte below qlen nonzero
        yield mk_reorder(seq=26)                               # beyond window, odd dispatch_upto target
        yield mk_reorder(seq=18)                               # delta == window: beyond, not stored
        yield mk_reorder(seq=5, rflags=0x44, rxfl=0x10, initial=0x806)  # reset: seq-initial = -0x801, not wrapped
        yield mk_reorder(seq=5, rflags=0x44, rxfl=0x10, initial=4)      # reset: seq-initial = 1, low bit only
        return
    if name == "ampdu_tx_stop":
        ni = arena + 0x1000
        tap = arena + 0x1400
        sta, ap, nan, other = arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800
        for tid, tap_p, vap in (
            (8, tap, sta),
            (7, 0, sta),
            (7, tap, sta),
            (2, tap, ap),
            (2, tap, nan),
            (2, tap, other),
        ):
            yield case((ni, tid), [
                *osi_writes,
                (ni, pack("<I", vap)),
                (ni + 38, bytes([5])),
                (ni + 580 + tid * 4, pack("<I", tap_p)),
                (tap + 47, bytes([tid & 7])),
                (IC + 16, pack("<I", sta)),
                (IC + 20, pack("<I", ap)),
                (IC + 660, pack("<I", nan)),
            ])
        return
    if name == "ampdu_rx_stop":
        ni = arena + 0x1000
        rap = arena + 0x1400
        ring = arena + 0x1500
        eb1, eb2 = arena + 0x1600, arena + 0x1700
        for tid, rap_p, win, qlen, ring_p, slots in (
            (8, rap, 4, 0, ring, (0, 0, 0, 0)),
            (7, 0, 4, 0, ring, (0, 0, 0, 0)),
            (7, rap, 0, 0, 0, (0, 0, 0, 0)),
            (2, rap, 4, 1, ring, (0, eb1, 0, 0)),
            (2, rap, 4, 2, ring, (eb1, 0, eb2, 0)),
            (2, rap, 4, 3, ring, (eb1, 0, 0, 0)),
        ):
            yield case((ni, tid), [
                *osi_writes,
                (ni + 616 + tid * 4, pack("<I", rap_p)),
                (ni + 648, pack("<H", 0xffff)),
                (rap, pack("<IIHH", 0xff, 500, qlen, 0)),
                (rap + 14, pack("<H", win)),
                (rap + 24, pack("<I", ring_p)),
                (rap + 32, bytes([3])),
                (ring, pack("<IIII", *slots)),
                (eb1 + 22, pack("<H", 100)),
                (eb2 + 22, pack("<H", 120)),
            ])
        return
    if name == "ht_recv_action_ba_delba":
        ni = arena + 0x1000
        wh = arena + 0x1100
        frm = arena + 0x1200
        for init_bit, tid, reason in ((0, 3, 37), (1, 5, 37), (0, 3, 0x1234)):
            param = (tid << 12) | (init_bit << 11)
            yield case((ni, wh, frm, frm + 6), [
                (frm, pack("<BBHH", 3, 2, param, reason)),
            ])
        return
    if name == "ampdu_alloc_rx_ba_index":
        sta, ap, other = arena + 0x1000, arena + 0x1100, arena + 0x1200
        for vap, used in (
            (other, b"\x00" * 8),
            (sta, b"\x00\x00" + b"\x00" * 6),
            (sta, b"\x01\x01" + b"\x00" * 6),
            (ap, b"\x01\x01\x01\x00" + b"\x00" * 4),
            (ap, b"\x01" * 7 + b"\x00"),
            (ap, b"\x01" * 8),
        ):
            yield case((vap,), [
                (IC + 16, pack("<I", sta)),
                (IC + 20, pack("<I", ap)),
                (IC + 470, used),
            ])
        # Exact STA/AP allocation bounds and the byte immediately beyond the
        # eight-entry shared index table.
        for vap, used, tail in (
            (sta, b"\x01" + b"\x00" * 7, None),
            (ap, b"\x01" + b"\x00" * 7, None),
            (ap, b"\x01" * 8, 0),
        ):
            writes = [
                (IC + 16, pack("<I", sta)),
                (IC + 20, pack("<I", ap)),
                (IC + 470, used),
            ]
            if tail is not None:
                writes.append((IC + 478, bytes([tail])))
            yield case((vap,), writes)
        return
    if name == "ieee80211_ht_deattach":
        sta, ap = arena + 0x1000, arena + 0x1200
        for vap, mask in ((sta, 0), (sta, 1), (sta, 3), (ap, 2), (ap, 3)):
            yield case((vap,), [
                *osi_writes,
                (vap + 324, pack("<I", 0x1234)),
                (vap + 328, pack("<H", 0x5678)),
                (vap + 332, pack("<I", 0x9abc)),
                (IC + 16, pack("<I", sta)),
                (IC + 584, bytes([mask])),
            ])
        return
    if name == "ieee80211_ampdu_start_age_timer":
        for active in (0, 1):
            yield case((300000,), [
                *osi_writes,
                (IC + 583, bytes([active])),
                (IC + 584, bytes([1])),
            ])
        return
    if name == "ieee80211_ampdu_age_all":
        sta, ap = arena + 0x1000, arena + 0x1400
        ni_sta, ni_ap1, ni_ap2 = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for sta_p, ap_p, bm, age_sta, age_1, age_2 in (
            (0, 0, 0, 0x927c0, 0x927c0, 0x927c0),
            (sta, 0, 0, 50000, 0x927c0, 0x927c0),
            (sta, ap, 0, 200000, 0x927c0, 0x927c0),
            (sta, ap, (1 << 1) | (1 << 12), 200000, 150000, 300000),
            (0, ap, (1 << 2), 0x927c0, 50000, 0x927c0),
        ):
            yield case((), [
                (IC + 16, pack("<I", sta_p)),
                (IC + 20, pack("<I", ap_p)),
                (sta + 228, pack("<I", ni_sta)),
                (ap + 280, pack("<I", bm)),
                (ap + (1 + 56) * 4 + 12, pack("<I", ni_ap1)),
                (ap + (2 + 56) * 4 + 12, pack("<I", ni_ap1)),
                (ap + (12 + 129) * 4, pack("<I", ni_ap2)),
                (ni_sta, pack("<I", age_sta)),
                (ni_ap1, pack("<I", age_1)),
                (ni_ap2, pack("<I", age_2)),
            ])
        return
    if name == "ampdu_process_multicast_address_qos_frame":
        rap = arena + 0x1000
        ring = arena + 0x1200
        for win_s, win_sz, qlen, seq, nonnull_idxs in (
            (10, 8, 0, 12, ()),          # inside window -> return
            (10, 8, 0, 5, ()),           # behind (bit 11 set) -> return
            (10, 8, 0, 20, ()),          # diff=10 < 2*win(16) -> restore
            (10, 8, 0, 30, ()),          # diff=20 >= 16, qlen==0 -> restore
            (10, 40, 2, 100, (1, 35)),   # diff=90 >= 80, qlen!=0, both low (<32) and high (>=32) bits
            (10, 8, 1, 30, ()),          # qlen!=0, no non-null slots
            (10, 8, 0, 18, ()),          # delta == window
            (10, 8, 0, 17, ()),          # delta == window - 1
            (10, 7, 0, 17, ()),          # exact +4096 and 12-bit-mask distinction
            (10, 8, 0, 19, ()),          # low bit distinguishes the 2048 mask
            (10, 8, 0, 2058, ()),        # delta == 2048
            (10, 8, 1, 22, (0,)),        # below 2*window with a queued frame
            (10, 8, 1, 26, (0,)),        # delta == 2*window
            (10, 33, 2, 76, (31, 32)),   # exact low/high bitmap split
        ):
            writes = [
                (rap + 8, pack("<H", qlen)),
                (rap + 12, pack("<HH", win_s, win_sz)),
                (rap + 24, pack("<I", ring)),
                (rap + 32, bytes([2])),
                (ring, b"\x00" * 160),
            ]
            for idx in nonnull_idxs:
                writes.append((ring + idx * 4, pack("<I", 0x12340000 + idx)))
            yield case((rap, seq), writes)
        return
    if name == "ieee80211_recv_bar":
        ni = arena + 0x1000
        eb = arena + 0x1100
        buf = arena + 0x1200
        frm = arena + 0x1300
        yield case((ni, eb), [
            (eb + 4, pack("<I", buf)),
            (buf + 4, pack("<I", frm)),
            (frm + 16, pack("<HH", 0x2004, 0x0140)),
        ])
        return
    if name == "ieee80211_ht_node_init":
        ni = arena + 0x1000
        vap = arena + 0x1200
        for nflags, vflags, opmode, ic510 in (
            (0x40, 0x0, 0, 0),
            (0x00, 0x00100000, 0, 1),
            (0x00, 0x00100000, 0, 0),
            (0x00, 0x00500000, 1, 1),
        ):
            yield case((ni,), [
                (ni, pack("<I", vap)),
                (ni + 12, pack("<I", nflags)),
                (vap + 312, pack("<I", opmode)),
                (vap + 324, pack("<I", vflags)),
                (IC + 510, bytes([ic510])),
            ])
        return
    if name == "ieee80211_has_ht40_bss":
        from cases import NVS_PTR
        nvs = arena + 0x2000
        sta, ap = arena + 0x1000, arena + 0x1400
        ni_sta, ni_ap1, ni_ap2 = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for mode, sta_p, ni_p, s_bw, s_ch, ap_p, max_conn, a1_aid, a1_bw, a1_ch, a2_bw, a2_ch in (
            (0, sta, ni_sta, 1, 6, 0, 0, 0, 0, 0, 0, 0),       # mode 0 -> 0
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),               # STA mode, sta==NULL
            (1, sta, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),             # STA mode, ni==NULL
            (1, sta, ni_sta, 1, 9, 0, 0, 0, 0, 0, 0, 0),        # STA HT40+ ch9 (boundary 9-1=8) -> 1
            (1, sta, ni_sta, 1, 11, 0, 0, 0, 0, 0, 0, 0),       # STA HT40+ ch11 (out of 1..9) -> 0
            (1, sta, ni_sta, 2, 6, 0, 0, 0, 0, 0, 0, 0),        # STA HT40- ch6 -> 1
            (1, sta, ni_sta, 0, 6, 0, 0, 0, 0, 0, 0, 0),        # STA HT20 -> 0
            (2, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0),               # AP mode, ap==NULL
            (2, 0, 0, 0, 0, ap, 12, 0, 1, 6, 2, 6),             # AP: aid==0 skipped, slot 12 HT40- ch6 -> 1
            (2, 0, 0, 0, 0, ap, 12, 1, 1, 6, 0, 6),             # AP: slot 1 HT40+ ch6 -> 1
            (2, 0, 0, 0, 0, ap, 12, 1, 0, 6, 1, 11),            # AP: none valid -> 0
            (3, sta, ni_sta, 0, 6, ap, 12, 1, 1, 6, 0, 6),      # APSTA: STA HT20, AP slot 1 HT40+ -> 1
            (3, sta, ni_sta, 1, 6, ap, 12, 0, 0, 6, 0, 6),      # APSTA: STA HT40+ -> 1
            (4, sta, ni_sta, 1, 6, ap, 12, 1, 1, 6, 0, 6),      # NAN mode: neither side -> 0
        ):
            yield case((), [
                (NVS_PTR, pack("<I", nvs)),
                (nvs, bytes([mode])),
                (nvs + 1014, bytes([max_conn])),
                (IC + 16, pack("<I", sta_p)),
                (IC + 20, pack("<I", ap_p)),
                (sta + 228, pack("<I", ni_p)),
                (ni_sta + 171, bytes([s_ch, s_bw])),
                (ap, b"\x00" * 600),
                (ap + (1 + 56) * 4 + 12, pack("<I", ni_ap1)),
                (ap + (12 + 129) * 4, pack("<I", ni_ap2)),
                (ni_ap1 + 38, pack("<H", a1_aid)),
                (ni_ap1 + 171, bytes([a1_ch, a1_bw])),
                (ni_ap2 + 38, pack("<H", 2)),
                (ni_ap2 + 171, bytes([a2_ch, a2_bw])),
            ])
        return
    if name == "ieee80211_ht_updatehtcap":
        ni = arena + 0x1000
        vap = arena + 0x1200
        ie = arena + 0x1400
        for vflags, htcap in (
            (0x0, 0x4000),
            (0x01000000, 0x4000),
            (0x01000000, 0x0002),
            (0x01000000, 0x0000),
        ):
            yield case((ni, ie), [
                (ni, pack("<I", vap)),
                (ni + 171, bytes([6, 1])),
                (ni + 348, pack("<H", htcap)),
                (vap + 323, bytes([2])),
                (vap + 324, pack("<I", vflags)),
                (vap + 558, bytes([0])),
                (w25.RET_MAP["chm_get_current_band"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_add_htinfo_vendor":
        frm = arena + 0x1000
        ni = arena + 0x1100
        yield case((frm, ni), [
            (w25.RET_MAP["ieee80211_add_htinfo_body"], pack("<I", frm + 28)),
        ])
        return
    if name == "ht_send_action_ba_delba":
        ni = arena + 0x1000
        eb = arena + 0x1200
        rxinfo = arena + 0x1300
        args_p = arena + 0x1400
        for ret_eb, pmf, reason in ((0, 0, 37), (eb, 0, 37), (eb, 1, 37), (eb, 0, 0x1234)):
            yield case((ni, 3, 2, args_p), [
                (ni + 763, bytes([pmf])),
                (eb + 44, pack("<I", rxinfo)),
                (rxinfo, pack("<I", 0)),
                (args_p, pack("<HHH", 3, 0x0800, reason)),
                (w25.RET_MAP["ieee80211_get_robustmgtframe"], pack("<I", ret_eb)),
                (w25.RET_MAP["ht_action_output"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_decap1":
        eb = arena + 0x1000
        buf = arena + 0x1100
        data = arena + 0x1200
        out_len = arena + 0x1400
        for l20, l22 in ((10, 11), (10, 20)):
            yield case((eb, out_len), [
                (eb + 4, pack("<I", buf)),
                (eb + 20, pack("<HH", l20, l22)),
                (buf + 4, pack("<I", data)),
                (data, bytes(range(32))),
                (out_len, pack("<I", 0)),
            ])
        return
    if name == "hostap_ht_operation_update":
        vap = arena + 0x1000
        for cur, non_ht in ((0, 0), (0, 2), (3, 0), (3, 2)):
            yield case((vap,), [
                (vap + 420, bytes([cur])),
                (vap + 556, pack("<H", non_ht)),
            ])
        # An overlapping-BSS report in the high byte alone still selects
        # mixed protection mode.
        yield case((vap,), [
            (vap + 420, bytes([0])),
            (vap + 556, bytes([0, 1])),
        ])
        return
    if name == "addba_response_txcb":
        eb = arena + 0x1000
        buf = arena + 0x1100
        frm = arena + 0x1200
        txinfo = arena + 0x1300
        sta, ap, ni, rap = arena + 0x1400, arena + 0x1500, arena + 0x1600, arena + 0x1800
        yield case((0,), [])
        for is_ap, vap_p, ni_p, mac_eq, rap_out, tid_ret, rflags, r37 in (
            (0, 0, 0, 1, 0, 0, 0, 0),            # STA vap NULL
            (0, sta, 0, 1, 0, 0, 0, 0),          # STA ni NULL
            (0, sta, ni, 0, 0, 0, 0, 0),         # STA mac mismatch
            (0, sta, ni, 1, 0, -1, 0, 0),        # rap NULL (no slot: retail returns -1 and leaves *rap NULL)
            (0, sta, ni, 1, rap, -1, 2, 0),      # tid == -1
            (0, sta, ni, 1, rap, 3, 0, 0),       # !(rflags & 2)
            (0, sta, ni, 1, rap, 3, 2, 1),       # r37 != 0
            (0, sta, ni, 1, rap, 3, 2, 0),       # STA full success -> ic_add_rx_ba
            (1, 0, 0, 1, 0, 0, 0, 0),            # AP vap NULL
            (1, ap, 0, 1, 0, 0, 0, 0),           # AP cnx_node_search NULL
            (1, ap, ni, 1, rap, 4, 2, 0),        # AP full success -> ic_add_rx_ba
        ):
            mac_a = b"\x11\x22\x33\x44\x55\x66"
            mac_b = mac_a if mac_eq else b"\xaa\xbb\xcc\xdd\xee\xff"
            yield case((eb,), [
                (eb + 4, pack("<I", buf)),
                (eb + 44, pack("<I", txinfo)),
                (buf + 4, pack("<I", frm)),
                (frm + 4, mac_a),
                (txinfo + 16, pack("<I", (1 << 19) if is_ap else 0)),
                (txinfo + 19, bytes([9])),
                (IC + 16, pack("<I", vap_p if not is_ap else 0)),
                (IC + 20, pack("<I", vap_p if is_ap else 0)),
                (sta + 228, pack("<I", ni_p)),
                (ni + 4, mac_b),
                (rap, pack("<I", rflags)),
                (rap + 12, pack("<H", 123)),
                (rap + 32, bytes([2])),
                (rap + 37, bytes([r37])),
                (w25.RET_MAP["cnx_node_search"], pack("<I", ni_p)),
                (w25.RET_MAP["addba_get_rap_from_private"], pack("<i", tid_ret)),
                (w25.RET_MAP["addba_get_rap_out"], pack("<I", rap_out)),
                # Value audit (hook-audit2): retail addba_get_rap_from_private(ni, eb, &rap) returns slot
                # i with *rap = ni->rx_ba[i] (ni+616+4i) whose +28 is eb; make the state agree.
                *([(rap + 28, pack("<I", eb)), (ni + 616 + 4 * tid_ret, pack("<I", rap))]
                  if rap_out and 0 <= tid_ret < 8 and ni_p else []),
            ])
        return
    if name == "ht_recv_action_ba_addba_response":
        ni = arena + 0x1000
        wh = arena + 0x1100
        frm = arena + 0x1200
        tap = arena + 0x1400
        sta, ap, nan, other = arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800
        menu = arena + 0x3740
        for tap_p, tflags, tok_exp, tok_got, status, param, m8, m12, vap, nflags in (
            (0, 0, 1, 1, 0, (2 << 2), 0, 0, sta, 0),                     # tap NULL
            (tap, 0, 1, 1, 0, (2 << 2), 0, 0, sta, 0),                   # !(tflags&2)
            (tap, 2, 1, 2, 37, (2 << 2), 0, 0, sta, 0),                  # token mismatch, status==37
            (tap, 2, 1, 2, 1, (2 << 2), 0, 0, sta, 0),                   # token mismatch, status!=37
            (tap, 3, 1, 1, 0, (2 << 2) | 0, 0, 0, sta, 0),               # policy mismatch
            (tap, 2, 1, 1, 1, (2 << 2), 0, 0, sta, 0),                   # status != 0
            (tap, 2, 1, 1, 0, (2 << 2) | (0 << 6), 1, 0, sta, 0),        # win==0, m8!=0, sta
            (tap, 2, 1, 1, 0, (2 << 2) | (80 << 6), 0, 4, ap, 0),        # win>64, m12<=5, ap
            (tap, 2, 1, 1, 0, (2 << 2) | (16 << 6), 0, 10, nan, 0x00080000), # win=16 > m12/2=5, nan, amsdu=0
            (tap, 2, 1, 1, 0, (2 << 2) | (4 << 6) | 1, 0, 20, other, 0x00080000), # win=4 <= m12/2=10, other, amsdu=1
            (tap, 3, 1, 1, 0, (1 << 2) | (1 << 1) | (4 << 6), 1, 0, sta, 0), # TID1 immediate policy
            (tap, 3, 1, 1, 0, (2 << 2) | (1 << 1) | (4 << 6), 1, 0, sta, 0), # TID2 immediate policy
            (tap, 2, 1, 1, 0x100, (2 << 2) | (4 << 6), 1, 0, sta, 0),     # status high byte is nonzero
            (tap, 2, 1, 1, 0, (2 << 2) | (65 << 6) | 1, 1, 0, sta, 0),   # window 65 clamps; AMSDU needs node capability
            (tap, 2, 1, 1, 0, (2 << 2) | (3 << 6), 0, 5, sta, 0),        # static count 5 leaves window 3
            (tap, 2, 1, 1, 0, (2 << 2) | (4 << 6), 0, 6, sta, 0),        # static count 6 halves to 3
            (tap, 2, 1, 1, 0, (2 << 2) | (3 << 6), 0, 8, sta, 0),        # half 4 vs third 2 around window 3
        ):
            yield case((ni, wh, frm, frm + 9), [
                (ni, pack("<I", vap)),
                (ni + 12, pack("<I", nflags)),
                (ni + 38, bytes([7])),
                (ni + 580 + ((param >> 2) & 15) * 4, pack("<I", tap_p)),
                (tap + 44, pack("<H", tflags)),
                (tap + 48, bytes([tok_exp])),
                (tap + 76, bytes([1])),
                (frm, pack("<BBBHH", 3, 1, tok_got, status, param)),
                (menu + 8, pack("<II", m8, m12)),
                (IC + 16, pack("<I", sta)),
                (IC + 20, pack("<I", ap)),
                (IC + 660, pack("<I", nan)),
            ])
        return
    if name == "ieee80211_add_htcap_body":
        frm = arena + 0x1000
        ni = arena + 0x1100
        vap = arena + 0x1200
        for v324, v312, v328, n350, v332, nrx, ntx in (
            (0x00000000, 1, 0x1f, 0x1f, 0x00000000, 1, 1),                # no 40MHz, v312!=0, nrx==ntx
            (0x01000000, 0, 0x02, 0x1f, 0x00400000, 1, 2),                # 40MHz, v328<n350, bit22, nrx!=ntx, no bit23
            (0x05000000, 0, 0x1f, 0x01, 0x00a00000, 2, 2),                # sgi20, n350<v328, bit21, nrx=2
            (0x0d000000, 0, 0x05, 0x05, 0x00a00000, 3, 4),                # sgi40+40MHz, bit21, nrx=3, ntx=4, bit23
            (0x08000000, 0, 0x05, 0x05, 0x00200000, 1, 1),                # sgi40 without 40MHz, bit21, nrx=1, ntx=1
        ):
            yield case((frm, ni), [
                (ni, pack("<I", vap)),
                (ni + 350, bytes([n350])),
                (vap + 312, pack("<I", v312)),
                (vap + 324, pack("<I", v324)),
                (vap + 328, pack("<H", v328)),
                (vap + 332, pack("<IH", v332, 0x1234)),
                (vap + 338, bytes([nrx, ntx])),
            ])
        # Each tuple: v324 flags, v312, v328 (local A-MPDU params), n350 (peer), v332 (caps
        # word: low half = HT capability info, bits 21/22/23 = MCS options), nrx, ntx, noise.
        # The output buffer starts dirty so every written byte (and memset's length) shows.
        # noise=1 makes the word at vap-332 all ones (a wrong-base load of the caps word).
        for v324, v312, v328, n350, v332, nrx, ntx, noise in (
            (0x00000001, 0, 0x0003, 0x01, 0x0000ffff, 2, 2, 1),   # no flags: caps bits 1/5/6 cleared; bit21 clear, nrx>=2
            (0x0d000001, 0, 0x0001, 0x03, 0x00e0ffff, 1, 4, 0),   # all flags; local factor; nrx=1 ntx=4 bit21/22/23
            (0x08000000, 0, 0x0003, 0x03, 0x00400001, 2, 3, 0),   # sgi40 w/o 40MHz, caps bit0 only; bit22 w/o bit24
            (0x04000001, 0, 0x0010, 0x07, 0x00200003, 3, 3, 0),   # sgi20 only; caps bit1 cleared; nrx=ntx=3 bit21
            (0x01000001, 0, 0x002c, 0x24, 0x00200101, 2, 4, 0),   # 40MHz w/o sgi; density equal-compare; nrx=2 ntx=4 bit21
            (0x09000001, 0, 0x000c, 0x24, 0x0080fe01, 1, 3, 0),   # 40MHz+sgi40; peer density; bit23 only; nrx=1 ntx=3
            (0x01000001, 0, 0x0030, 0x34, 0x00000001, 2, 1, 0),   # density equal (local); bit22/23 clear, nrx!=ntx
            (0x01000000, 0, 0x0074, 0xe8, 0x00600800, 3, 2, 0),   # mixed high bits; bit21+22; nrx=3 ntx=2
            (0x0c000000, 0, 0x005e, 0x9b, 0x00a07f00, 4, 4, 0),   # sgi20+sgi40 w/o 40MHz
            (0x01000000, 0, 0x00ff, 0xff, 0x00a00000, 4, 1, 0),   # all-ones params; bit21+23
            (0x01000000, 0, 0x0140, 0x5c, 0x00000000, 1, 1, 0),   # local bit8 set; peer bits 2..6
            (0x01000000, 1, 0x0003, 0x03, 0x0000ffff, 2, 3, 0),   # v312!=0: factor/density zero
            (0x00000001, 0, 0x002c, 0x44, 0x00400000, 1, 1, 0),   # density compare uses local>>2; bit22 w/o bit24 (bit0 set)
        ):
            yield case((frm, ni), [
                (frm, b"\xa5" * 32),
                *([(vap - 332, b"\xff" * 4)] if noise else []),
                (ni, pack("<I", vap)),
                (ni + 350, bytes([n350])),
                (vap + 312, pack("<I", v312)),
                (vap + 324, pack("<I", v324)),
                (vap + 328, pack("<H", v328)),
                (vap + 332, pack("<IH", v332, 0xa55a)),
                (vap + 338, bytes([nrx, ntx])),
            ])
        return
    if name == "ieee80211_ht_attach":
        sta, ap = arena + 0x1000, arena + 0x1200
        menu = arena + 0x3740
        for m0, stbc, band, vap, bw_byte, bw_ok, m28, m32, m76, ic584 in (
            (10, 0, 1, sta, 1, 0, 0, 0, 0, 0),    # m0->13<=15 (s2=0), stbc=0, band=1, sta, bw=1->no40
            (20, 1, 1, ap, 2, 1, 1, 1, 1, 0),     # m0->28<=31 (s2=1), stbc=1, band=1, ap, bw=2, ok=1, all menu on, ic584=0
            (40, 1, 0, sta, 2, 0, 1, 0, 0, 1),    # m0->58<=63 (s2=2), band=0, sta, bw=2, ok=0, ic584=1
            (60, 0, 0, ap, 2, 1, 0, 1, 0, 0),     # m0->88>63 (s2=3), band=0, ap, bw=2, ok=1
        ):
            yield case((vap,), [
                *osi_writes,
                (menu, pack("<I", m0)),
                (menu + 28, pack("<II", m28, m32)),
                (menu + 76, pack("<I", m76)),
                (arena + 0x34a0, bytes([stbc])),
                (IC + 16, pack("<I", sta)),
                (IC + 584, bytes([ic584])),
                (IC + 666, bytes([bw_byte, bw_byte, 0, 0, bw_byte, bw_byte])),
                (w25.RET_MAP["chm_get_current_band"], pack("<I", band)),
                (w25.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", bw_ok)),
            ])
        def mk_attach(vap=sta, band=1, bw=(2, 2, 2, 2), m0=10, m28=1, m32=0, m76=0, stbc=0, ic584=0):
            # bw = (ap_phybw[0], ap_phybw[1], sta_phybw[0], sta_phybw[1]) at IC+0x29a/0x29b/0x29e/0x29f
            return case((vap,), [
                *osi_writes,
                (menu, pack("<I", m0)),
                (menu + 28, pack("<II", m28, m32)),
                (menu + 76, pack("<I", m76)),
                (arena + 0x34a0, bytes([stbc])),
                (IC + 16, pack("<I", sta)),
                (IC + 584, bytes([ic584])),
                (IC + 666, bytes([bw[0], bw[1], 0, 0, bw[2], bw[3]])),
                (w25.RET_MAP["chm_get_current_band"], pack("<I", band)),
                (w25.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", 1)),
            ])
        # Bandwidth byte selection: only the byte chosen by (vif, band) differs from the rest.
        for vap_p, band, idx in ((sta, 1, 2), (sta, 0, 3), (ap, 1, 0), (ap, 0, 1), (sta, 2, 3), (ap, 2, 1)):
            for sel, other in ((1, 2), (2, 1)):
                bw = [other] * 4
                bw[idx] = sel
                yield mk_attach(vap=vap_p, band=band, bw=tuple(bw))
        # Reorder-window class boundaries: window = (u8)((int32)((n - 1) * 3) / 2).
        for m0 in (11, 12, 22, 23, 43, 44, 193, 1, 0, 1431655606):
            # 11->15, 12->16, 22->31, 23->33, 43->63, 44->64, 193->288&255=32,
            # 1->0, 0->-1 (255), 1431655606 -> -481/2=-240 (16; unsigned halving would give 15)
            yield mk_attach(m0=m0)
        return
    if name == "ampdu_rx_start":
        ni = arena + 0x1000
        vap = arena + 0x1200
        rap = arena + 0x1400
        ring = arena + 0x1500
        menu = arena + 0x3740
        for ba_idx, z1, z2, win_req in (
            (-1, rap, ring, 8),
            (2, 0, ring, 8),
            (2, rap, 0, 8),
            (2, rap, ring, 0),
            (2, rap, ring, 4),
            (2, rap, ring, 32),
        ):
            param = (3 << 2) | (win_req << 6)
            yield case((ni, param, 100 << 4, 5), [
                *osi_writes,
                (ni, pack("<I", vap)),
                (ni + 648, pack("<H", 0)),
                (menu + 48, pack("<I", 16)),
                (w25.RET_MAP["ampdu_alloc_rx_ba_index"], pack("<i", ba_idx)),
                (w25.RET_MAP["osi_zalloc_cb"], pack("<I", z1)),
                (w25.RET_MAP["osi_zalloc_cb2"], pack("<I", z2)),
            ])
        return
    if name == "ht_recv_action_ba_addba_request":
        ni = arena + 0x1000
        wh = arena + 0x1100
        frm = arena + 0x1200
        sta, ap, rap = arena + 0x1300, arena + 0x1400, arena + 0x1500
        menu = arena + 0x3740
        for tid, rap_p, rflags, vap, v324, s1_ret, s2_ret, bm648, win_req in (
            (8, 0, 0, sta, 0x00200000, 0, 0, 0, 8),          # tid>=8 -> return 0
            (2, rap, 2, sta, 0x00200000, 0, 0, 0, 8),        # rap->flags & 2 -> return 0
            (2, 0, 0, sta, 0x0, 0, 0, 0, 8),                # !(v324 & 0x00200000) -> reject
            (2, rap, 0, sta, 0x00200000, 0, 0, 0, 0),        # win_req==0, success
            (2, rap, 0, ap, 0x00200000, 1, 0, 0, 4),         # ap, fail -> reject (win<=menu)
            (2, rap, 0, sta, 0x00200000, 1, 0, 0, 32),       # sta, tid!=0, fail -> reject (win>menu)
            (1, rap, 0, sta, 0x00200000, 0, 0, 0, 8),        # valid odd TID must remain TID 1
            (0, rap, 0, sta, 0x00200000, 1, 0, 0, 8),        # sta, tid==0, bm==0, retry ok
            (0, rap, 0, sta, 0x00200000, 1, 1, 0x05, 8),     # sta, tid==0, bm=bit0|bit2, retry fail
        ):
            param = (tid << 2) | (win_req << 6)
            yield case((ni, wh, frm, frm + 9), [
                (ni, pack("<I", vap)),
                (ni + 616 + (tid & 7) * 4, pack("<I", rap_p)),
                (ni + 648, pack("<H", bm648)),
                (vap + 324, pack("<I", v324)),
                (rap, pack("<I", rflags)),
                (frm, pack("<BBBHHH", 3, 0, 7, param, 0, 10 << 4)),
                (IC + 16, pack("<I", sta)),
                (menu + 48, pack("<I", 16)),
                (w25.RET_MAP["ampdu_rx_start"], pack("<I", s1_ret)),
                (w25.RET_MAP["ampdu_rx_start_2"], pack("<I", s2_ret)),
            ])
        return
    if name == "ieee80211_ampdu_request":
        ni = arena + 0x1000
        tap = arena + 0x1400
        for tap_p, z_ret, tflags, nflags, retry in (
            (0, 0, 0, 0, 0),
            (0, tap, 0, 0x00080000, 0),
            (tap, 0, 0x0018, 0, 3),
        ):
            yield case((ni, 2), [
                *osi_writes,
                (arena + 0x890, pack("<I", 12345)),
                (arena + 0x34a4, pack("<I", 5)),
                (ni + 12, pack("<I", nflags)),
                (ni + (2 + 80) * 2 + 14, pack("<H", 0x123)),
                (ni + 580 + 2 * 4, pack("<I", tap_p)),
                (tap + 44, pack("<H", tflags)),
                (tap + 76, bytes([retry])),
                (w25.RET_MAP["osi_zalloc_cb"], pack("<I", z_ret)),
            ])
        # Existing BA state at other TIDs (TID bits 0-2 reach the 0x3c field mask), the
        # last two dialog tokens of the 1..63 cycle, a node flag word without the HT
        # 0x80000 bit but with bit 0, TX-state bit 0 without bit 3, and retry counts 1/2
        # around the >2 long-timeout bound.  Distinct per-TID sequence numbers.
        for tid, token, nflags, tflags, retry in (
            (5, 62, 0x00000001, 0x0001, 2),
            (7, 63, 0x00080001, 0x0011, 1),
            (0, 61, 0x00000000, 0x0000, 2),
        ):
            yield case((ni, tid), [
                *osi_writes,
                (arena + 0x890, pack("<I", 12345)),
                (arena + 0x34a4, pack("<I", token)),
                (ni + 12, pack("<I", nflags)),
                (ni + 174, b"".join(pack("<H", 0x101 * (t + 1) + 0x10) for t in range(8))),
                (ni + 580 + tid * 4, pack("<I", tap)),
                (tap + 44, pack("<H", tflags)),
                (tap + 76, bytes([retry])),
                (w25.RET_MAP["osi_zalloc_cb"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_ampdu_age_bss":
        ni = arena + 0x1000
        out = arena + 0x1400
        rap1, rap2 = arena + 0x1500, arena + 0x1600
        ring = arena + 0x1700
        eb1, eb2 = arena + 0x1800, arena + 0x1900
        rx1, rx2 = arena + 0x1a00, arena + 0x1b00
        yield case((0, out), [])
        for bm, r1_p, q1, r2_p, q2, slots, t1, t2, now, start, wnd in (
            (0, 0, 0, 0, 0, (0, 0, 0, 0), 0, 0, 500000, 10, 4),
            (0x01, 0, 0, 0, 0, (0, 0, 0, 0), 0, 0, 500000, 10, 4),                           # rap NULL -> wifi_log
            (0x01, rap1, 0, 0, 0, (0, 0, 0, 0), 0, 0, 500000, 10, 4),                        # qlen==0
            (0x01, rap1, 1, 0, 0, (0, 0, 0, eb1), 100000, 0, 500000, 10, 4),                 # expired -> dispatch_upto
            (0x03, rap1, 2, rap2, 3, (0, eb1, 0, eb2), 450000, 480000, 500000, 10, 4),       # unexpired: 250000 < 280000
            (0x01, rap1, 2, 0, 0, (0, eb1, 0, eb2), 480000, 450000, 500000, 10, 4),          # unexpired: 280000 >= 250000 -> bge taken
            (0x01, rap1, 1, 0, 0, (0, eb1, 0, eb2), 480000, 450000, 500000, 10, 4),          # hits qlen==0 break
            (0x01, rap1, 1, 0, 0, (0, 0, eb1, 0), 200000, 0, 500000, 10, 3),                 # exact zero -> dispatch seq 13
            (0x01, rap1, 1, 0, 0, (0, 0, eb1, 0), 200001, 0, 500000, 10, 3),                 # delay one -> next_age 1
            (0x01, rap1, 2, 0, 0, (0, 0, eb2, eb1), 200100, 200050, 500000, 10, 4),          # two frames -> minimum age 50
        ):
            yield case((ni, out), [
                (arena + 0x890, pack("<I", now)),
                (ni + 648, pack("<H", bm)),
                (ni + 616, pack("<II", r1_p, r2_p)),
                (rap1 + 8, pack("<HHHH", q1, 0, start, wnd)),
                (rap1 + 24, pack("<I", ring)),
                (rap2 + 8, pack("<HHHH", q2, 0, start, wnd)),
                (rap2 + 24, pack("<I", ring)),
                (ring, pack("<IIII", *slots)),
                (eb1 + 44, pack("<I", rx1)),
                (eb2 + 44, pack("<I", rx2)),
                (rx1 + 4, pack("<I", t1)),
                (rx2 + 4, pack("<I", t2)),
            ])
        return
    if name == "ieee80211_parse_htcap":
        ni = arena + 0x1000
        vap = arena + 0x1200
        ie = arena + 0x1400
        for tag, ic510, vap_p, v324, htcap, mcs0 in (
            (221, 0, vap, 0x0d000000, 0x0062, 0xff),   # vendor IE, sgi20+sgi40+40MHz, bit7 set (mcs0>128)
            (45, 1, vap, 0x00000000, 0x0000, 0x80),    # std IE, ic510==1, mcs0==128 (<=128 -> 754=1), bit7 set, no sgi
            (45, 0, vap, 0x01000000, 0x0002, 0x80),    # std IE, ic510==0, 40MHz, no sgi40
            (45, 0, vap, 0x01000000, 0x0000, 0x80),    # std IE, ic510==0, 40MHz, !(htcap&2) -> 0xfc not taken
            (45, 0, 0, 0x00000000, 0x0000, 0x80),      # vap==NULL
            (45, 0, vap, 0x00000000, 0x0060, 0x40),    # bit6 set (i=1 != 0), sgi bits in htcap but not vap
            (45, 0, vap, 0x00000000, 0x0000, 0x00),    # mcs0==0 -> loop exhausts -> 0
            (45, 0, vap, 0x04000000, 0x0020, 0x80),    # sgi20 on, 20MHz, bit7 set -> 144
        ):
            body = (b"\xdd\x1e\x00\x90\x4c\x33" if tag == 221 else b"\x2d\x1a") + pack("<HBB", htcap, 0x1b, mcs0) + b"\x00" * 24
            yield case((ni, ie), [
                (ni, pack("<I", vap_p)),
                (ni + 12, pack("<I", 0)),
                (vap + 324, pack("<I", v324)),
                (IC + 510, bytes([ic510])),
                (ie, body),
            ])
        # Preset node flags (+0xc) and sig_n (+0x2f2), a nonzero HT-cap high byte, and the
        # i==0 SGI20/SGI40 selection: owner USEHT40 (vap+324 bit24) and cap CHWIDTH40 (bit1).
        for tag, ic510, v324, htcap, ampdu, mcs0, nflags in (
            (45, 0, 0x00000000, 0x1b0c, 0x03, 0x01, 0x00018000),  # high cap byte, SGI bits cleared, only bit0 -> rates[15]
            (45, 0, 0x00000000, 0x0000, 0x1b, 0x80, 0x00008000),  # preset SGI20 must be cleared -> 130, not 144
            (45, 0, 0x09000000, 0x0042, 0x1b, 0x81, 0x00000000),  # USEHT40 + CHWIDTH40 + SGI40 -> 144; mcs 129 leaves sig_n
            (45, 0, 0x09000000, 0x0040, 0x1b, 0x80, 0x00000000),  # USEHT40, no CHWIDTH40: sgi20 tested -> 130
            (45, 0, 0x08000000, 0x0042, 0x1b, 0x80, 0x00000000),  # CHWIDTH40, no USEHT40: sgi20 tested -> 130
            (221, 0, 0x04000000, 0x8c4d, 0x17, 0x10, 0x00000000),  # vendor IE, high cap byte, bit4 (i=3) -> 78
        ):
            body = (b"\xdd\x1e\x00\x90\x4c\x33" if tag == 221 else b"\x2d\x1a") + pack("<HBB", htcap, ampdu, mcs0) + b"\x00" * 24
            yield case((ni, ie), [
                (ni, pack("<I", vap)),
                (ni + 12, pack("<I", nflags)),
                (ni + 0x2f2, b"\x00"),
                (vap + 324, pack("<I", v324)),
                (IC + 510, bytes([ic510])),
                (ie, body),
            ])
        return
    if name == "ieee80211_update_channel":
        from cases import NVS_PTR
        nvs = arena + 0x2000
        sta, ap = arena + 0x1000, arena + 0x1400
        ni_sta, ni_ap1, ni_ap2 = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        ch_arg = arena + 0x1b00
        home_ch = arena + 0x1c00
        scan_st = arena + 0x3580
        def mk_uc(arg_p=ch_arg, arg_ch=(6, 1), home=(1, 0), sta_p=sta, ap_p=ap,
                  s_ni=ni_sta, s_conn=1, s_ch=(6, 1), ap_ch=(6, 1), ic674=3,
                  valid40=1, has40=1, scan_act=0, max_c=12,
                  a1=(1, 6, 1, 2), a2=(2, 6, 2, 2)):
            return case((arg_p,), [
                *osi_writes,
                (NVS_PTR, pack("<I", nvs)),
                (nvs + 1011, bytes([0, 0, 0, max_c])),
                (IC + 16, pack("<II", sta_p, ap_p)),
                (IC + 674, bytes([ic674])),
                (scan_st + 70, bytes([scan_act])),
                (ch_arg, bytes(arg_ch)),
                (home_ch, bytes(home)),
                (sta + 152, pack("<I", s_conn)),
                (sta + 228, pack("<I", s_ni)),
                (sta + 322, bytes(s_ch)),
                (ni_sta + 171, bytes(s_ch)),
                (ap, b"\x00" * 600),
                (ap + 322, bytes(ap_ch)),
                (ap + 240, pack("<I", ni_ap1)),
                (ap + 240 + 11 * 4 + 280, pack("<I", ni_ap2)),
                (ni_ap1 + 38, pack("<H", a1[0])),
                (ni_ap1 + 171, bytes([a1[1], a1[2]])),
                (ni_ap1 + 348, pack("<H", a1[3])),
                (ni_ap1 + 350, bytes([0x1b])),
                (ni_ap2 + 38, pack("<H", a2[0])),
                (ni_ap2 + 171, bytes([a2[1], a2[2]])),
                (ni_ap2 + 348, pack("<H", a2[3])),
                (ni_ap2 + 350, bytes([0x1b])),
                (w25.RET_MAP["chm_get_home_channel"], pack("<I", home_ch)),
                (w25.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", valid40)),
                (w25.RET_MAP["ieee80211_has_ht40_bss"], pack("<I", has40)),
                (w25.RET_MAP["ieee80211_phy_type_get"], pack("<I", 3)),
            ])
        yield mk_uc(arg_p=0, sta_p=0, ap_p=0)                                        # both NULL -> return
        yield mk_uc(arg_ch=(6, 1), valid40=0, ap_p=0, home=(6, 0), has40=0)          # invalid40, no ap, same home
        yield mk_uc(arg_p=0, sta_p=0, ap_p=ap, ap_ch=(6, 1), has40=1, scan_act=1)    # ap only, HT40+, scan active
        yield mk_uc(arg_p=0, s_ni=0, ap_p=ap, ap_ch=(6, 2), has40=1, a1=(0, 6, 0, 0), a2=(2, 6, 0, 2)) # s_ni NULL, HT40-
        yield mk_uc(arg_p=0, s_conn=0, ap_p=ap, ap_ch=(11, 1), has40=1)              # s_conn==0, ch11 invalid HT40+
        yield mk_uc(arg_ch=(14, 0), ap_ch=(6, 1), ic674=3, valid40=1, has40=0)       # switch to ch14 (deattach)
        yield mk_uc(arg_ch=(6, 1), ap_ch=(14, 0), ic674=3, valid40=1, has40=1, a1=(1, 6, 1, 2), a2=(2, 11, 2, 0)) # leave ch14 (attach, bw!=0)
        yield mk_uc(arg_ch=(6, 0), ap_ch=(14, 0), ic674=1, valid40=1, has40=1)       # leave ch14 ic674==1
        yield mk_uc(arg_ch=(6, 0), ap_ch=(14, 1), ic674=2, valid40=1, has40=1)       # leave ch14 ic674==2, arg_bw==0 -> chm_set_snd_chan
        yield mk_uc(arg_ch=(6, 1), ap_ch=(6, 1), valid40=1, has40=1)                 # same ch, same bw
        yield mk_uc(arg_ch=(6, 0), ap_ch=(6, 0), valid40=1, has40=0, ap_p=ap, sta_p=0) # same ch, ap_bw==0
        yield mk_uc(arg_ch=(6, 0), ap_ch=(6, 1), valid40=1, has40=0)                 # same ch, arg_bw==0, ap_bw!=0
        yield mk_uc(arg_ch=(6, 2), ap_ch=(6, 1), valid40=1, has40=0, a1=(1, 6, 0, 2), a2=(2, 6, 2, 2)) # bw change, has40=0, arg HT40-
        yield mk_uc(arg_ch=(6, 1), ap_ch=(11, 0), valid40=0, has40=0, a1=(1, 6, 1, 0), a2=(2, 6, 2, 0)) # ap_bw==0, valid40==0 -> clear sta bw
        yield mk_uc(arg_ch=(11, 1), ap_p=0, sta_p=sta, s_ni=0, has40=0)              # ap NULL, arg HT40+ ch11 out of range
        yield mk_uc(arg_ch=(2, 2), ap_p=0, sta_p=sta, has40=0)                       # ap NULL, arg HT40- ch2 out of range
        yield mk_uc(arg_ch=(6, 0), ap_p=0, sta_p=sta, has40=1, home=(6, 1))          # ap NULL, has40=1 -> sta ni bw
        yield mk_uc(arg_ch=(6, 0), ap_p=ap, ap_ch=(6, 0), has40=1, sta_p=0)          # ap_bw==0, sta NULL
        yield mk_uc(arg_ch=(6, 2), ap_p=ap, ap_ch=(6, 0), has40=1, a1=(1, 6, 1, 2), a2=(2, 11, 1, 2)) # loop2: downgrade HT40+ when ap_bw==0
        yield mk_uc(arg_ch=(6, 2), ap_p=ap, ap_ch=(6, 0), has40=1, a1=(1, 6, 2, 2), a2=(2, 6, 0, 2)) # loop2: downgrade HT40- when ap_bw==0
        yield mk_uc(arg_ch=(6, 2), ap_p=ap, ap_ch=(6, 2), has40=1, a1=(1, 6, 0, 2), a2=(2, 2, 0, 2)) # loop2: upgrade to HT40-
        yield mk_uc(arg_ch=(11, 1), ap_p=ap, ap_ch=(11, 1), has40=1, a1=(1, 11, 0, 2), a2=(2, 11, 0, 0)) # loop2: ch11 HT40+ out of range
        yield mk_uc(arg_ch=(2, 2), ap_p=ap, ap_ch=(2, 2), has40=1, a1=(1, 2, 0, 2), a2=(2, 2, 0, 0)) # loop2: ch2 HT40- out of range
        yield mk_uc(arg_ch=(6, 0), ap_p=ap, ap_ch=(6, 0), valid40=0, has40=0, a1=(1, 11, 1, 0), a2=(2, 2, 2, 0)) # loop1: ap_bw==0, ch out of range
        yield mk_uc(arg_p=0, ap_p=0, sta_p=sta, s_ni=0, has40=1, home=(6, 0))        # 0x90, 0x38c, 0x398, 0x3c2
        yield mk_uc(arg_p=0, ap_p=0, sta_p=sta, has40=0, home=(6, 1))                # 0x454, 0x3c2
        yield mk_uc(arg_p=0, ap_p=ap, sta_p=sta, s_conn=1, s_ch=(8, 1), ap_ch=(6, 1), a1=(0, 6, 0, 0), a2=(2, 6, 0, 0)) # 0xdc, 0x244, 0x2a8
        yield mk_uc(arg_ch=(11, 1), ap_p=ap, ap_ch=(6, 1), valid40=1, has40=0, a1=(1, 11, 1, 2), a2=(2, 11, 2, 2)) # 0x2c6
        yield mk_uc(arg_ch=(8, 0), ap_p=ap, ap_ch=(6, 0), valid40=1, has40=0, a1=(1, 8, 0, 0), a2=(2, 8, 0, 0))   # 0x2b4
        # No HT40 BSS: a requested HT40+ channel that fits (6 above) is adopted as is.
        yield mk_uc(arg_ch=(6, 1), ap_p=ap, ap_ch=(6, 1), valid40=1, has40=0, home=(6, 0))
        yield mk_uc(arg_ch=(6, 1), ap_p=0, sta_p=sta, valid40=1, has40=0, home=(1, 0))
        # Coexistence callback secondary: STA-only with no request (primary 0) while
        # the joined HT40 BSS has a secondary, and an AP on channel 1 HT40+.
        yield mk_uc(arg_p=0, ap_p=0, sta_p=sta, has40=1, home=(6, 0))
        yield mk_uc(arg_p=0, ap_p=ap, sta_p=0, ap_ch=(1, 1), has40=1, home=(6, 0), a1=(0, 1, 0, 0), a2=(0, 1, 0, 0))
        return
    if name == "public_recv_action_ht2040_coex":
        ni = arena + 0x1000
        wh = arena + 0x1100
        frm = arena + 0x1200
        ap = arena + 0x1400
        found = arena + 0x1500
        home = arena + 0x1600
        def mk_coex(ap_p=ap, band=1, ic666=2, ic667=2, v324=0, body=b"\x04\x00\x48\x01\x00",
                    cnx_p=found, f_flags=1, home_ch=(6, 1), extra=()):
            return case((ni, wh, frm, frm + len(body)), [
                *extra,
                (IC + 20, pack("<I", ap_p)),
                (IC + 666, bytes([ic666, ic667])),
                (ap + 324, pack("<I", v324)),
                (ap + 322, bytes([6, 1])),
                (found + 12, pack("<I", f_flags)),
                (home, bytes(home_ch)),
                (frm, body),
                (w25.RET_MAP["chm_get_current_band"], pack("<I", band)),
                (w25.RET_MAP["cnx_node_search"], pack("<I", cnx_p)),
                (w25.RET_MAP["chm_get_home_channel"], pack("<I", home)),
            ])
        yield mk_coex(ap_p=0)                                                               # ap NULL -> -1
        yield mk_coex(band=1, ic666=1)                                                      # band1 bw!=2
        yield mk_coex(band=1, ic666=2, v324=0x01000000)                                     # band1 v324 bit24 set
        yield mk_coex(band=1, ic666=2, v324=0)                                              # band1 v324 bit24 clear -> 0x54 taken
        yield mk_coex(band=2, ic667=1)                                                      # band2 bw!=2
        yield mk_coex(band=2, ic667=2, v324=0x01000000)                                     # band2 v324 bit24 set
        yield mk_coex(band=2, ic667=2, v324=0, body=b"\x04\x00\x48\x01")                    # len<=4
        yield mk_coex(band=0, body=b"\x04\x00\x49\x01\x00")                                 # tag!=72
        yield mk_coex(band=0, body=b"\x04\x00\x48\x00\x00")                                 # len==0
        yield mk_coex(band=0, body=b"\x04\x00\x48\x05\x00")                                 # ie_len+3 >= total
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x04", cnx_p=0)                        # bit2, cnx NULL
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x04", f_flags=0)                      # bit2, !(flags&1)
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x06", f_flags=1)                      # bit2+bit1, valid
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x4a\x01\x01")                     # trailing tag!=73
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x00\x01")                     # tag 73 len==0
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x05\x01\x02")                 # tag 73 truncated
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x05\x51\x06\x01\x08\x0e", home_ch=(6, 1))  # HT40+ ch6: eq(6), <lo(1), in(8), >hi(14)
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x04", home_ch=(6, 2))  # HT40- ch6: in(4)
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x08", home_ch=(11, 1)) # HT40+ ch11 (>9 -> -4 branch)
        # Single-flag coexistence fields: each flag alone must request 20 MHz.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x04", f_flags=1)                      # bit2 only, associated
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x02")                                 # bit1 only
        # Coex IE truncation boundary: body_size == coex_len + 3 is truncated, +4 is not.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x02\x00")                                 # 5 <= 2+3 -> truncated
        yield mk_coex(band=0, body=b"\x04\x00\x48\x02\x00\x00")                             # 6 > 2+3 -> proceeds
        # Channel-report loop entry: remaining == 2 stops, remaining == 3 enters.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x01")                         # remaining 2
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x01\x51")                     # remaining 3, len 1, no channels
        # Report truncation boundary len == remaining - 1; the byte past the end is an in-range channel.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51",
                      extra=[(frm + 8, bytes([8, 8]))])                                         # len 2, remaining 3 -> truncated
        # Channel list length is len - 1: the byte after the list (next IE tag 8) is an in-range channel.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x01\x08")
        # Second channel report after one with no hit: ie advances by len + 2.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x01\x49\x02\x51\x08")
        # Range edges around center: HT40+ ch6 -> center 8, intolerant range 3..13, one channel each.
        for ch in (2, 3, 13, 14):
            yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51" + bytes([ch]), home_ch=(6, 1))
        # HT40- ch6 -> center 4 (range -1..9): ch11 would be in range only if treated as HT40+.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x0b", home_ch=(6, 2))
        # HT40+ primary 9 (last +4 primary): center 11, range 6..16; ch14 in, ch4 would be in only as -4.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x0e", home_ch=(9, 1))
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x04", home_ch=(9, 1))
        # HT40+ primary 10 (first -4 primary): center 8, range 3..13; ch14 out, ch3 in.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x0e", home_ch=(10, 1))
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x03", home_ch=(10, 1))
        # HT40+ ch11 -> center 9, range 4..14: both edges.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x04", home_ch=(11, 1))
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x0e", home_ch=(11, 1))
        # Two out-of-range channels after an in-range operating class (8): only ie[3..] are channels.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x03\x08\x01\x02")
        # HT40- primary 1: (1 + -3) / 2 truncates toward zero to -1, range -6..4; ch5 out.
        yield mk_coex(band=0, body=b"\x04\x00\x48\x01\x00\x49\x02\x51\x05", home_ch=(1, 2))
        return
    if name == "ieee80211_ht_updateparams":
        ni = arena + 0x1000
        vap = arena + 0x1200
        htcap = arena + 0x1400
        htinfo = arena + 0x1500
        home = arena + 0x1600
        for v332, n348, tag, info_b3, v324, n172, bss_eq, h_bw in (
            (0x0, 0x0, 61, 0x00, 0x0, 0, 0, 1),               # a5==0, h_bw==1 -> 0x15c taken
            (0xc, 0x0, 221, 0x05, 0x01000000, 0, 1, 0),       # smps=0, vendor, 40MHz HT40+, bss_eq, h_bw!=1
            (0xc, 0x4, 61, 0x0f, 0x21000000, 1, 1, 2),        # smps=4, HT40-, rifs on, bss_eq, h_bw==2
            (0xc, 0xc, 61, 0x0c, 0x01000000, 2, 0, 0),        # smps=12, HT20 (352=0), rifs off, !bss_eq
            (0xc, 0x4, 61, 0x04, 0x00000000, 0, 0, 0),        # info_b3&4 but !(v324&0x01000000)
        ):
            ibody = (b"\xdd\x1a\x00\x90\x4c\x34" if tag == 221 else b"\x3d\x16") + bytes([6, info_b3, 0x01, 0x00, 0x7f]) + b"\x00" * 18
            yield case((ni, htcap, htinfo), [
                (ni, pack("<I", vap)),
                (ni + 12, pack("<I", 0)),
                (ni + 171, bytes([6, n172])),
                (ni + 348, pack("<H", n348)),
                (vap + 228, pack("<I", ni if bss_eq else 0)),
                (vap + 324, pack("<I", v324)),
                (vap + 332, pack("<I", v332)),
                (htinfo, ibody),
                (home, bytes([6, h_bw])),
                (w25.RET_MAP["chm_get_home_channel"], pack("<I", home)),
            ])
        # Every word below is written explicitly (the arena starts random): the starting node
        # flags, all of vap+324..331 and the bytes beside ni+172, so that each mask, bit test
        # and field offset in the body changes the observed node or the call stream.
        for v332, n348, info_b3, b6, v324, v328, flags0, n171_173, bss_eq in (
            (0x0, 0x0, 0x00, 0x7f, 0x00000000, 0, 0xffffffff, (6, 0, 0x55), 0),  # no smps; rifs clear from all-ones
            (0x4, 0x0, 0x00, 0x85, 0x00000000, 0, 0xffffffff, (6, 0, 0x55), 0),  # v332 bit2 only, smps 0 from all-ones; b6 bit7
            (0x8, 0x8, 0x00, 0x7f, 0x00000000, 0, 0xffffffff, (6, 0, 0x55), 0),  # v332 bit3 only, smps 8 -> clear 0x3000
            (0x1, 0x0, 0x00, 0x7f, 0x00000000, 0, 0x00000000, (6, 0, 0x55), 0),  # v332 bit0 only: smps block skipped
            (0xc, 0x1, 0x00, 0x7f, 0x00000000, 0, 0x00000000, (6, 0, 0x55), 0),  # n348 bit0 only: smps 0
            (0xc, 0x5, 0x00, 0x7f, 0x00000000, 0, 0x00000000, (6, 0, 0x55), 0),  # n348=5: smps 4
            (0x0, 0x0, 0x01, 0x7f, 0x21000000, 0, 0x00000000, (6, 0, 0x55), 1),  # offset 1, no bit2/bit3: secondary 0
            (0x0, 0x0, 0x05, 0x7f, 0x00000000, 0, 0x00000000, (6, 0, 0x55), 1),  # bit2 + offset 1, v324 clear
            (0x0, 0x0, 0x0d, 0x7f, 0x00000001, 0, 0xffffffff, (6, 0, 0x55), 1),  # bit2+bit3, v324 bit0 only
            (0x0, 0x0, 0x05, 0x7f, 0x01000000, 0, 0x00000000, (6, 0, 0x55), 1),  # bit2, v324 bit24, vap+328 zero
            (0x0, 0x0, 0x04, 0x7f, 0x21000000, 0, 0x00000000, (6, 0, 0x55), 1),  # bit2 only, offset 0, rifs off
            (0x0, 0x0, 0x05, 0x7f, 0x01000000, 0, 0x00000000, (6, 1, 0x55), 1),  # ni[172] already 1: no update
            (0x0, 0x0, 0x00, 0x7f, 0x00000000, 0, 0x00000000, (1, 0, 0x55), 1),  # ni[172] == 0 == secondary, ni[171]=1
        ):
            ibody = b"\x3d\x16" + bytes([6, info_b3, 0x01, 0x00, b6]) + b"\x00" * 18
            yield case((ni, htcap, htinfo), [
                (ni, pack("<I", vap)),
                (ni + 12, pack("<I", flags0)),
                (ni + 171, bytes(n171_173)),
                (ni + 348, pack("<H", n348)),
                (vap + 228, pack("<I", ni if bss_eq else 0)),
                (vap + 324, pack("<II", v324, v328)),
                (vap + 332, pack("<I", v332)),
                (htinfo, ibody),
                (home, bytes([6, 1])),
                (w25.RET_MAP["chm_get_home_channel"], pack("<I", home)),
            ])
        return
    if name == "ieee80211_add_htinfo_body":
        frm = arena + 0x1000
        ni = arena + 0x1100
        vap = arena + 0x1200
        home = arena + 0x1400
        for ch, bw, v324, rates in (
            (6, 1, 0x20000000, (0x80, 0xff, 0x02, 0x87)),   # HT40+ ch6, rifs, rates: basic0, 0xff(skip), non-basic, basic7
            (11, 1, 0x00000000, ()),                         # HT40+ ch11 (out of range)
            (6, 2, 0x00000000, (0x85,)),                     # HT40- ch6
            (2, 2, 0x00000000, ()),                          # HT40- ch2 (out of range)
            (6, 0, 0x00000000, ()),                          # HT20
            (9, 1, 0x00000000, ()),                          # HT40+ ch9: upper bound (ch-1==8)
            (10, 1, 0x00000000, ()),                         # HT40+ ch10: just past the upper bound
            (8, 1, 0x00000000, ()),                          # HT40+ ch8: in range (catches ch+1)
            (0, 1, 0x00000000, ()),                          # HT40+ ch0: ch-1 wraps below the range
            (13, 2, 0x00000000, ()),                         # HT40- ch13: upper bound (ch-5==8)
            (14, 2, 0x00000000, ()),                         # HT40- ch14: just past the upper bound
            (5, 2, 0x00000000, ()),                          # HT40- ch5: lower bound (ch-5==0)
            (4, 2, 0x00000000, ()),                          # HT40- ch4: just below the lower bound
            (6, 0, 0x24000000, (0x01, 0x8c, 0x94, 0x7f)),    # HT20, bits 29+26 (only 29 maps to the flag); non-basic odd rate, basic idx 12 and 20, non-basic 127
        ):
            yield case((frm, ni), [
                (ni, pack("<I", vap)),
                (vap + 322, bytes([ch, bw])),
                (vap + 324, pack("<I", v324)),
                (vap + 420, bytes([3, len(rates), *rates])),
                (home, bytes([ch, bw])),
                (w25.RET_MAP["chm_get_home_channel"], pack("<I", home)),
            ])
        return
    if name == "ht_send_action_ba_addba":
        ni = arena + 0x1000
        eb = arena + 0x1200
        txinfo = arena + 0x1300
        rap = arena + 0x1400
        args_p = arena + 0x1500
        for act, ret_eb, pmf, rap_p in (
            (0, 0, 0, 0),        # req, alloc fail
            (1, 0, 0, 0),        # resp, alloc fail -> ampdu_rx_stop
            (0, eb, 0, 0),       # req, success, pmf=0
            (1, eb, 1, rap),     # resp, success, pmf=1, rap!=NULL
            (1, eb, 0, 0),       # resp, success, pmf=0, rap==NULL
        ):
            yield case((ni, 3, act, args_p), [
                (ni + 616 + 3 * 4, pack("<I", rap_p)),
                (ni + 763, bytes([pmf])),
                (eb + 44, pack("<I", txinfo)),
                (txinfo, pack("<I", 0)),
                (txinfo + 20, pack("<I", 0)),
                (args_p, pack("<HHHHH", 7, 0, (3 << 2) | (16 << 6), 0, 100 << 4)),
                (w25.RET_MAP["ieee80211_get_robustmgtframe"], pack("<I", ret_eb)),
                (w25.RET_MAP["ht_action_output"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_decap_amsdu":
        sta, ap = arena + 0x1000, arena + 0x1100
        eb, buf, data = arena + 0x1200, arena + 0x1300, arena + 0x1400
        new_eb, new_buf, new_data, new_rx = arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800
        sta_cb_slot, ap_cb_slot = arena + 0x3600, arena + 0x3628
        for vap, decap_ret, alloc_ret, sta_cb, ap_cb, da, eb_len, sub_len in (
            (sta, 0, 0, 0, 0, b"\x00"*6, 40, 20),                                           # decap1 returns NULL
            (sta, eb, 0, 0, 0, b"\x00"*6, 40, 20),                                          # alloc returns NULL
            (sta, eb, new_eb, 0, 0, b"\x00"*6, 40, 20),                                     # sta, sta_rxcb==NULL, stops
            (sta, eb, new_eb, w25.cb_addr("sta_rxcb_fn"), 0, b"\x00"*6, 70, 22),            # sta, sta_rxcb!=NULL, loops once
            (ap, eb, new_eb, 0, 0, b"\x00"*6, 40, 20),                                      # ap, ap_rxcb==NULL
            (ap, eb, new_eb, 0, w25.cb_addr("ap_rxcb_fn"), b"\x01\x00\x00\x00\x00\x00", 40, 20), # ap, multicast -> output
            (ap, eb, new_eb, 0, w25.cb_addr("ap_rxcb_fn"), b"\xaa\xbb\xcc\xdd\xee\xff", 40, 20), # ap, unicast==ap_mac -> no output
            (ap, eb, new_eb, 0, w25.cb_addr("ap_rxcb_fn"), b"\x12\x34\x56\x78\x9a\xbc", 40, 20), # ap, unicast!=ap_mac -> output
            # Appended (cases above unchanged): remaining exactly 21 (stops) and 22
            # (continues); odd and multiple-of-four subframe lengths for both
            # 4-byte roundings; a DA that differs from ap_mac only in its last byte.
            # (The decap1 stub always returns the same subframe length, so each
            # case keeps that length no larger than the bytes remaining.)
            (sta, eb, new_eb, w25.cb_addr("sta_rxcb_fn"), 0, b"\x00"*6, 55, 20),
            (sta, eb, new_eb, w25.cb_addr("sta_rxcb_fn"), 0, b"\x00"*6, 56, 20),
            (sta, eb, new_eb, w25.cb_addr("sta_rxcb_fn"), 0, b"\x00"*6, 70, 21),
            (sta, eb, new_eb, w25.cb_addr("sta_rxcb_fn"), 0, b"\x00"*6, 70, 20),
            (ap, eb, new_eb, 0, w25.cb_addr("ap_rxcb_fn"), b"\xaa\xbb\xcc\xdd\xee\x00", 40, 20), # ap, DA != ap_mac in byte 5 -> output
        ):
            yield case((vap, eb), [
                (IC + 16, pack("<I", sta)),
                (IC + 520, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (sta_cb_slot, pack("<I", sta_cb)),
                (ap_cb_slot, pack("<I", ap_cb)),
                (eb + 4, pack("<I", buf)),
                (eb + 22, pack("<H", eb_len)),
                (buf + 4, pack("<I", data)),
                (data + 14, da + b"\x11" * 60),
                (new_eb + 4, pack("<I", new_buf)),
                (new_eb + 44, pack("<I", new_rx)),
                (new_buf + 4, pack("<I", new_data)),
                (new_rx, pack("<I", 0)),
                (w25.RET_MAP["ieee80211_decap1"], pack("<I", decap_ret)),
                (w25.RET_MAP["decap1_len"], pack("<I", sub_len)),
                (w25.RET_MAP["ic_ebuf_alloc"], pack("<I", alloc_ret)),
            ])
        return
    return FALLTHROUGH
