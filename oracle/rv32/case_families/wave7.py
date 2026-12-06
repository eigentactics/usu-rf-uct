# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave7', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    ap_vap = arena + 0x1000
    bss = arena + 0x1400
    ni = arena + 0x1800
    eb1 = arena + 0x2000
    eb2 = arena + 0x2100
    eb3 = arena + 0x2200
    cb1 = arena + 0x2300
    cb2 = arena + 0x2340
    in1 = arena + 0x2380
    in2 = arena + 0x23c0
    hdr1 = arena + 0x2400
    hdr2 = arena + 0x2480
    stailq_head = arena + 0x2600
    base = [(ic + 20, pack("<I", ap_vap)), (ap_vap + 236, pack("<I", bss))]
    if name == "ieee80211_psq_init":
        psq = arena + 0x1600
        yield case((psq,), [(psq, b"\xa5" * 44)])
        return
    if name == "ieee80211_gpsq_init":
        gpsq = arena + 0x1600
        mc = arena + 0x3740
        for flag in (0, 1):
            yield case((gpsq,), [(gpsq, b"\x5a" * 24), (mc + 8, pack("<III", flag, 16, 26))])
        # Odd counts at the wifi_menuconfig_init range edges (static 1..64, dynamic
        # 1..128): the halved count keeps bit 0 out of the stored total.
        for flag, static, dynamic in ((0, 25, 26), (0, 1, 26), (0, 64, 127), (1, 16, 127), (1, 25, 1), (1, 63, 128)):
            yield case((gpsq,), [(gpsq, b"\x5a" * 24), (mc + 8, pack("<III", flag, static, dynamic))])
        return
    if name == "ieee80211_psq_cleanup":
        yield case((), [])
        return
    if name == "ieee80211_psq_find_max_bss":
        # limit == 0 (loop skipped)
        yield case((), [*base, (nvs + 1014, bytes([0]))])
        # limit == 12 (hits both i <= 10 and i > 10 tables, NULL slots, ties and new maxima)
        n1, n2, n3, n4 = arena + 0x1600, arena + 0x1800, arena + 0x1a00, arena + 0x1c00
        writes = [
            *base,
            (nvs + 1014, bytes([12])),
            (ap_vap + 240, b"\x00" * 40),
            (ap_vap + 560, b"\x00" * 16),
            (ap_vap + 240 + 4 * 0, pack("<I", n1)),  # i=1 -> cnt=3
            (ap_vap + 240 + 4 * 3, pack("<I", n2)),  # i=4 -> cnt=7
            (ap_vap + 240 + 4 * 9, pack("<I", n3)),  # i=10 -> cnt=7 (tie)
            (ap_vap + 520 + 4 * 10, pack("<I", n4)), # i=11 -> cnt=11 (max)
            (n1 + 264, pack("<i", 3)),
            (n2 + 264, pack("<i", 7)),
            (n3 + 264, pack("<i", 7)),
            (n4 + 264, pack("<i", 11)),
        ]
        yield case((), writes)
        # verifier-audit-02 R3: the maximum is tied and nothing larger follows, so the
        # first deepest node must win (retail +0x34 `bge a2,a1` skips the update on
        # equality). limit 10 (within a C3 SoftAP's max_connection, ESP_WIFI_MAX_CONN_NUM
        # 15) keeps to the i <= 10 table. An associated station with an empty queue
        # (depth 0) comes first, so `>=` would also pick it over NULL.
        writes = [
            *base,
            (nvs + 1014, bytes([10])),
            (ap_vap + 240, b"\x00" * 40),
            (ap_vap + 240 + 4 * 1, pack("<I", n1)),  # i=2 -> cnt=0
            (ap_vap + 240 + 4 * 3, pack("<I", n2)),  # i=4 -> cnt=3
            (ap_vap + 240 + 4 * 5, pack("<I", n3)),  # i=6 -> cnt=7 (first maximum)
            (ap_vap + 240 + 4 * 8, pack("<I", n4)),  # i=9 -> cnt=7 (tie, nothing larger)
            (n1 + 264, pack("<i", 0)),
            (n2 + 264, pack("<i", 3)),
            (n3 + 264, pack("<i", 7)),
            (n4 + 264, pack("<i", 7)),
        ]
        yield case((), writes)
        return
    if name == "ieee80211_set_tim":
        for target_ni, aid, init_bit, set_val in product((bss, ni), (0, 7, 8, 25), (0, 1), (0, 1)):
            byte_idx = (aid >> 3) & 0x7ff
            bit = aid & 7
            yield case((target_ni, set_val), [
                *base,
                (target_ni + 38, pack("<H", aid)),
                (ic + 430, bytes([0xfe | init_bit])),
                (ic + 431 + byte_idx, bytes([init_bit << bit])),
            ])
        # verifier-audit-02 R2: the byte also holds other stations' pending-traffic
        # bits. Retail reads the byte (+0x24), ORs or AND-NOTs the node's mask (+0x48,
        # +0x64) and stores it back (+0x4a, +0x66), so neighbour bits must survive.
        # A station node at AIDs 1, 7 and 8 (the C3 SoftAP associates AIDs 1..15)
        # shares its byte with other associated AIDs; the BSS node (AID 0) shares
        # byte 0 with AIDs 1 and 2.
        for target_ni, aid, others in ((ni, 1, (2, 5)), (ni, 7, (1, 3, 6)), (ni, 8, (9, 10)), (bss, 0, (1, 2))):
            byte_idx = (aid >> 3) & 0x7ff
            bit = aid & 7
            neighbours = sum(1 << (o & 7) for o in others)
            for init_bit, set_val in product((0, 1), (0, 1)):
                yield case((target_ni, set_val), [
                    *base,
                    (target_ni + 38, pack("<H", aid)),
                    (ic + 430, bytes([0xfe | init_bit])),
                    (ic + 431 + byte_idx, bytes([neighbours | (init_bit << bit)])),
                ])
        return
    if name == "ieee80211_psq_take_head":
        psq = arena + 0x1600
        # Empty
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 0, 0, 10, 0, 0, 0, 0)), (ap_vap + 292, pack("<I", 5))])
        # Single element
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 1, 0, 10, 0, eb1, eb1, 1)), (ap_vap + 292, pack("<I", 5))])
        # Two elements
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 2, 0, 10, 0, eb1, eb2, 2)),
                            (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", 0)), (ap_vap + 292, pack("<I", 5))])
        return
    if name == "ieee80211_psq_take_tail":
        psq = arena + 0x1600
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 0, 0, 10, 0, 0, 0, 0)), (ap_vap + 292, pack("<I", 5))])
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 1, 0, 10, 0, eb1, eb1, 1)), (ap_vap + 292, pack("<I", 5))])
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 2, 0, 10, 0, eb1, eb2, 2)),
                            (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", 0)), (ap_vap + 292, pack("<I", 5))])
        yield case((psq,), [*base, (psq, pack("<IIIIIII", 3, 0, 10, 0, eb1, eb3, 3)),
                            (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", eb3)), (eb3 + 40, pack("<I", 0)),
                            (ap_vap + 292, pack("<I", 5))])
        return
    if name == "ieee80211_psq_drop_one_pkt":
        for ret_eb, (qlen, sent) in product((0, eb1), ((0, 0), (1, 0), (0, 1))):
            yield case((ni,), [
                *base,
                (arena + 0x880, pack("<I", ret_eb)),
                (ni + 264, pack("<IIII", qlen, sent, 10, 4)),
                (ap_vap + 300, pack("<I", 9)),
                (arena + 0x3800 + 52, pack("<H", 12)),
            ])
        return
    if name == "ieee80211_psq_send_one_pkt":
        for ret_eb, at_home in product((0, eb1), (0, 1)):
            yield case((ni,), [
                *base,
                (arena + 0x880, pack("<I", ret_eb)),
                (arena + 0x884, pack("<I", at_home)),
                (ic + 424, pack("<I", stailq_head)),
                (stailq_head, pack("<I", 0)),
                (eb1 + 40, pack("<I", 0xdeadbeef)),
                (ni + 268, pack("<I", 2)),
                (ap_vap + 296, pack("<I", 7)),
                (arena + 0x3800 + 50, pack("<H", 3)),
            ])
        return
    if name == "ieee80211_psq_is_buff_pkt":
        yield case((), [*base, (ap_vap + 288, pack("<II", 10, 3))])
        for max_ret, (bss_q, ni_q) in product((0, ni), ((5, 2), (2, 5))):
            yield case((), [
                *base,
                (ap_vap + 288, pack("<II", 10, 10)),
                (arena + 0x888, pack("<I", max_ret)),
                (bss + 264, pack("<I", bss_q)),
                (ni + 264, pack("<I", ni_q)),
            ])
        return
    if name == "ieee80211_pwrsave":
        for is_buff, tail_ptr, qlen in product((0, 1), (0, eb2), (0, 1)):
            yield case((ni, eb1), [
                *base,
                (arena + 0x88c, pack("<I", is_buff)),
                (ni + 264, pack("<IIIIIII", qlen, 0, 10, 3, eb2 if tail_ptr else 0, tail_ptr, qlen)),
                (eb1 + 40, pack("<I", 0x11111111)),
                (eb2 + 40, pack("<I", 0)),
                (ap_vap + 292, pack("<III", 4, 0, 8)),
            ])
        return
    if name == "pwrsave_flushq":
        # NULL ni
        yield case((0, 0), [*base])
        # Empty queue
        yield case((ni, 0), [*base, (ni + 264, pack("<I", 3)), (ni + 280, pack("<I", 0))])
        # 2-element queue across age=0 (at_home 0/1), age=1, and age=100 (first expires, second stops loop)
        def q2_writes(at_home, f1, f2, ts1, ts2, mmio_now):
            return [
                *base,
                (arena + 0x884, pack("<I", at_home)),
                (arena + 0x890, pack("<I", mmio_now)),
                (ic + 424, pack("<I", stailq_head)),
                (stailq_head, pack("<I", 0)),
                (ni + 264, pack("<IIIIIII", 2, 1, 10, 4, eb1, eb2, 2)),
                (ap_vap + 292, pack("<III", 5, 2, 3)),
                (eb1 + 4, pack("<I", in1)), (eb1 + 40, pack("<II", eb2, cb1)),
                (eb2 + 4, pack("<I", in2)), (eb2 + 40, pack("<II", 0, cb2)),
                (in1 + 4, pack("<I", hdr1)), (in2 + 4, pack("<I", hdr2)),
                (cb1 + 0, pack("<I", f1)), (cb1 + 24, pack("<I", ts1)),
                (cb2 + 0, pack("<I", f2)), (cb2 + 24, pack("<I", ts2)),
                (hdr1, bytes([0x08, 0x01] + [0] * 14)),
                (hdr2, bytes([0x08, 0x02] + [0] * 14)),
            ]
        yield case((ni, 0), q2_writes(1, 0x40000, 0, 0, 0, 0))
        yield case((ni, 0), q2_writes(0, 0, 0x40000, 0, 0, 0))
        yield case((ni, 1), q2_writes(1, 0, 0, 0, 0, 0))
        yield case((ni, 100), q2_writes(1, 0, 0, 20, 100, 150))
        return
    if name == "ieee80211_node_pwrsave":
        for ps_cnt in (-1, 0):
            yield case((ni, 1), [*base, (ni + 12, pack("<I", 0x03)), (bss + 12, pack("<I", 0x01)), (ap_vap + 284, pack("<i", ps_cnt))])
        for ps_cnt, qlen in product((1, 2), (0, 3)):
            yield case((ni, 0), [*base, (ni + 12, pack("<I", 0x13)), (bss + 12, pack("<I", 0x11)),
                                 (ap_vap + 284, pack("<i", ps_cnt)), (ni + 264, pack("<I", qlen))])
        return
    if name == "ieee80211_pwrsave_node_cleanup":
        for flags, ps_cnt in product((0x01, 0x11), (1, 2)):
            yield case((ni,), [*base, (ni + 12, pack("<I", flags)), (bss + 12, pack("<I", 0x11)), (ap_vap + 284, pack("<i", ps_cnt))])
        return
    if name == "ieee80211_pwrsave_txcb":
        for target_ni, sent, qlen, cb19 in product((bss, ni), (0, 1, 2), (0, 1), (0, 1)):
            yield case((target_ni, eb1), [
                *base,
                (arena + 0x890, pack("<I", 0x12345678)),
                (target_ni + 264, pack("<II", qlen, sent)),
                (target_ni + 336, pack("<I", 0)),
                (ap_vap + 296, pack("<I", 5)),
                (eb1 + 44, pack("<I", cb1)),
                (cb1 + 19, bytes([cb19])),
            ])
        return
    if name == "ieee80211_is_bufferable_mmpdu":
        for flags, fc0 in product((0, 0x40000), (0x04, 0x80, 0xa0, 0xc0)):
            off = 8 if (flags & 0x40000) else 0
            yield case((eb1,), [
                (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", cb1)),
                (in1 + 4, pack("<I", hdr1)), (cb1, pack("<I", flags)),
                (hdr1 + off, bytes([fc0, 0])),
            ])
        for flags, (cat0, cat1) in product((0, 1, 0x40000, 0x40001), ((3, 1), (8, 0), (8, 1))):
            off = 8 if (flags & 0x40000) else 0
            cat_off = 24 + (8 if (flags & 1) else 0)
            yield case((eb1,), [
                (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", cb1)),
                (in1 + 4, pack("<I", hdr1)), (cb1, pack("<I", flags)),
                (hdr1 + off, bytes([0xd0, 0])),
                (hdr1 + off + cat_off, bytes([cat0, cat1])),
            ])
        return
    return FALLTHROUGH
