# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave21', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave21_callbacks as w21
    osi = arena + 0x3000
    net_tbl = arena + 0x3200
    base_osi = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x848, pack("<I", net_tbl)),
        (osi + 84, pack("<I", w21.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w21.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w21.cb_addr("osi_free_cb"))),
        (osi + 224, pack("<I", w21.cb_addr("osi_timer_arm_cb"))),
        (osi + 228, pack("<I", w21.cb_addr("osi_timer_disarm_cb"))),
        (osi + 232, pack("<I", w21.cb_addr("osi_timer_done_cb"))),
        (osi + 236, pack("<I", w21.cb_addr("osi_timer_setfn_cb"))),
        (osi + 372, pack("<I", w21.cb_addr("osi_zalloc_cb"))),
        (net_tbl + 132, pack("<I", w21.cb_addr("net_132_cb"))),
        (net_tbl + 200, pack("<I", w21.cb_addr("net_200_cb"))),
    ]
    if name == "is_non_esp_oui":
        ie = arena + 0x1000
        for ln, oui in (
            (0, b"\x18\xfe\x34"), (3, b"\x18\xfe\x34"), (4, b"\x18\xfe\x34"),
            (3, b"\x00\x50\xf2"), (4, b"\x18\xfe\x35"),
            (5, b"\x00\x50\xf2"), (6, b"\x18\xfe\x34"),
        ):
            yield case((ie,), [(ie, bytes([0xdd, ln]) + oui + b"\x00")])
        return
    if name == "is_esp_manufacturer_oui":
        ie = arena + 0x1000
        for ln, payload in (
            (0, b"\x18\xfe\x34\xdd"), (3, b"\x18\xfe\x34\xdd"), (4, b"\x18\xfe\x34\xdd"),
            (4, b"\x18\xfe\x34\x02"), (5, b"\x18\xfe\x35\xdd"), (6, b"\x00\x50\xf2\x01"),
        ):
            yield case((ie,), [(ie, bytes([0xdd, ln]) + payload)])
        return
    if name == "ieee80211_is_action_category_robust":
        for cat in (-1, 0, 3, 4, 5, 7, 10, 15, 20, 22, 23, 127, 128):
            yield case((cat & 0xffffffff,), [])
        return
    if name == "ieee80211_hostapd_beacon_txcb":
        vap = arena + 0x1200
        bss = arena + 0x1400
        # TmpSTAAPCloseAP=0, mesh=0, with vap/bss/dtim combinations
        for vap_p, bss_p, dtim in product((0, vap), (0, bss), (0, 1)):
            yield case((), [
                *base_osi, (arena + 0x3600, bytes([3])), (arena + 0x3604, bytes([0])),
                (ic + 20, pack("<I", vap_p)), (ic + 116, pack("<I", 0)),
                (vap + 236, pack("<I", bss_p)), (arena + 0x3620, bytes([dtim])),
                (w21.TBTT_RET, pack("<I", 102400)),
            ])
        # TmpSTAAPCloseAP=0, mesh!=0 paths (g_mesh_init_ps_type, sta_conn, g_mesh_is_root, pm_is_open)
        for ps_t, sta_c, is_r, pm_o in (
            (0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 1, 0), (1, 1, 0, 0), (1, 1, 0, 1),
        ):
            yield case((), [
                *base_osi, (arena + 0x3600, bytes([1])), (arena + 0x3604, bytes([0])),
                (ic + 20, pack("<I", 0)), (ic + 116, pack("<I", 1)),
                (arena + 0x3be8, pack("<I", ps_t)), (arena + 0x367c, bytes([is_r])),
                (w21.STA_CONN_RET, pack("<I", sta_c)), (w21.PM_OPEN_RET, pack("<I", pm_o)),
                (w21.TBTT_RET, pack("<I", 50000)),
            ])
        # TmpSTAAPCloseAP!=0 paths (bit 1 of flag clear/set, net_200 NULL/non-NULL)
        for flg, cb200 in ((1, w21.cb_addr("net_200_cb")), (3, 0), (3, w21.cb_addr("net_200_cb"))):
            yield case((), [
                *base_osi, (arena + 0x3600, bytes([flg])), (arena + 0x3604, bytes([1])),
                (ic + 20, pack("<I", 0)), (net_tbl + 200, pack("<I", cb200)),
            ])
        return
    if name in ("ieee80211_hostap_send_beacon", "hostap_handle_timer", "ap_try_sa_query", "ap_sa_query_timeout"):
        for arg in (0, arena + 0x1000, 0x12345678):
            yield case((arg,), [])
        return
    if name == "free_mac_info":
        for ptr in (0, arena + 0x1000):
            yield case((ptr,), base_osi)
        return
    if name == "clear_mac_queue":
        n1, n2 = arena + 0x1200, arena + 0x1220
        # NULL lock
        yield case((0,), [*base_osi, (arena + 0x3678, pack("<I", 0))])
        # Empty list, 1-node list, 2-node list across list_type 0..3
        for ltype in (0, 1, 2, 3):
            lst = arena + 0x3648 + ltype * 12
            yield case((ltype,), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1000)),
                                  (lst, pack("<III", 0, lst, 0))])
        lst0 = arena + 0x3648
        yield case((0,), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1000)),
                          (lst0, pack("<III", n1, n1, 1)), (n1, pack("<I", 0))])
        yield case((0,), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1000)),
                          (lst0, pack("<III", n1, n2, 2)), (n1, pack("<I", n2)), (n2, pack("<I", 0))])
        return
    if name == "ieee80211_hostapd_ps_txcb":
        eb, inner, hdr, extra, node = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300, arena + 0x1400
        yield case((eb,), [(ic + 20, pack("<I", 0))])
        yield case((0,), [(ic + 20, pack("<I", arena + 0x1800))])
        for flags, nret in product((0, 1, 0x40000), (0, node)):
            yield case((eb,), [
                (ic + 20, pack("<I", arena + 0x1800)), (eb + 4, pack("<I", inner)),
                (eb + 44, pack("<I", extra)), (inner + 4, pack("<I", hdr)),
                (extra, pack("<I", flags)), (w21.NODE_SEARCH_RET, pack("<I", nret)),
                (w21.NODE_SEARCH_RET2, pack("<I", 0)), (w21.NODE_SEARCH_CNT, pack("<I", 0)),
            ])
        return
    if name == "cipher_type_map_public_to_internal":
        for c in list(range(14)) + [255]:
            yield case((c,), [])
        return
    if name == "ieee80211_free_beacon_eb":
        eb0, eb1, ex0, ex1 = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300
        yield case((), [(arena + 0x3624, bytes([0]))])
        for p0, f0, p1, f1 in (
            (0, 0, 0, 0),
            (eb0, 0x0, eb1, 0x800000),
            (eb0, 0x800000, eb1, 0x0),
            (eb0, 0x800005, 0, 0),
        ):
            yield case((), [
                (arena + 0x3624, bytes([1])),
                (arena + 0x3700, pack("<II", p0, p1)),
                (eb0 + 44, pack("<I", ex0)), (ex0, pack("<I", f0)),
                (eb1 + 44, pack("<I", ex1)), (ex1, pack("<I", f1)),
            ])
        return
    if name == "hostap_delete_ptk":
        for nvs_max, sup_max in ((0, 4), (2, 4), (6, 3)):
            yield case((), [(nvs + 1014, bytes([nvs_max])), (w21.MAX_SUP_RET, pack("<I", sup_max))])
        return
    if name == "hostap_deliver_data":
        eb, inner, pkt = arena + 0x1000, arena + 0x1100, arena + 0x1200
        ap_mac = b"\xaa\xbb\xcc\xdd\xee\x02"
        other_mac = b"\xaa\xbb\xcc\xdd\xee\x04"
        mcast_mac = b"\x01\x00\x5e\x00\x00\x01"
        # NULL eb with mesh=0 and mesh=1
        for mesh in (0, 1):
            yield case((0, 0), [(ic + 116, pack("<I", mesh))])
        # mesh=1, bit 0x10000 set, mesh_rxcb NULL and non-NULL
        for mcb in (0, w21.cb_addr("mesh_rxcb_fn")):
            yield case((0, eb), [
                (ic + 116, pack("<I", 1)), (arena + 0x3680, pack("<I", mcb)),
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 64)), (eb + 28, pack("<I", 0x10005)),
                (inner + 4, pack("<I", pkt)),
            ])
        # A low flags bit must not select the mesh-delivery path.
        yield case((0, eb), [
            (ic + 116, pack("<I", 1)), (ic + 520, ap_mac),
            (arena + 0x3680, pack("<I", w21.cb_addr("mesh_rxcb_fn"))),
            (arena + 0x3628, pack("<I", w21.cb_addr("ap_rxcb_fn"))),
            (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 64)), (eb + 28, pack("<I", 1)),
            (inner + 4, pack("<I", pkt)), (pkt, ap_mac),
        ])
        # A group destination is forwarded even when it equals the AP MAC.
        yield case((0, eb), [
            (ic + 116, pack("<I", 0)), (ic + 520, mcast_mac),
            (arena + 0x3628, pack("<I", w21.cb_addr("ap_rxcb_fn"))),
            (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 64)), (eb + 28, pack("<I", 0)),
            (inner + 4, pack("<I", pkt)), (pkt, mcast_mac),
        ])
        # mesh=1 with bit 0x10000 clear, and mesh=0; ap_rxcb NULL/non-NULL; dst mcast / ap_mac / other_mac
        for mesh, rxcb, dst in (
            (1, 0, ap_mac),
            (0, 0, ap_mac),
            (0, w21.cb_addr("ap_rxcb_fn"), mcast_mac),
            (0, w21.cb_addr("ap_rxcb_fn"), ap_mac),
            (0, w21.cb_addr("ap_rxcb_fn"), other_mac),
        ):
            yield case((0, eb), [
                (ic + 116, pack("<I", mesh)), (ic + 520, ap_mac),
                (arena + 0x3628, pack("<I", rxcb)),
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 64)), (eb + 28, pack("<I", 0)),
                (inner + 4, pack("<I", pkt)), (pkt, dst),
            ])
        return
    if name == "ieee80211_hostapd_data_txcb":
        eb, inner, hdr, extra, node = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300, arena + 0x1400
        yield case((eb,), [(ic + 20, pack("<I", 0)), (ic + 116, pack("<I", 1))])
        yield case((eb,), [(ic + 20, pack("<I", arena + 0x1800)), (ic + 116, pack("<I", 0))])
        yield case((0,), [(ic + 20, pack("<I", arena + 0x1800)), (ic + 116, pack("<I", 1))])
        for nret, n38, n12, status in (
            (0, 0, 0, 1),
            (node, 0, 0x20000, 1),
            (node, 0, 0, 0),
            (node, 0, 0, 1),
            (node, 0, 1, 1),
            (node, 1, 0x20000, 1),
        ):
            yield case((eb,), [
                (ic + 20, pack("<I", arena + 0x1800)), (ic + 116, pack("<I", 1)),
                (eb + 4, pack("<I", inner)), (eb + 44, pack("<I", extra)), (inner + 4, pack("<I", hdr)),
                (w21.NODE_SEARCH_RET, pack("<I", nret)),
                (w21.NODE_SEARCH_RET2, pack("<I", 0)), (w21.NODE_SEARCH_CNT, pack("<I", 0)),
                (node + 12, pack("<I", n12)), (node + 38, pack("<H", n38)),
                (extra + 19, bytes([status])), (arena + 0x890, pack("<I", 0x11223344)),
            ])
        return
    if name == "wifi_ap_reg_rxcb":
        # The callable fixture address lets a whole-member sequence register
        # the callback and consume it later through hostap_deliver_data.
        for fn in (0, 0x12345678, w21.cb_addr("ap_rxcb_fn")):
            yield case((fn,), [(arena + 0x3628, pack("<I", 0xdeadbeef))])
        return
    if name == "hostap_query_mac_in_list":
        mac = arena + 0x1000
        n1, n2 = arena + 0x1200, arena + 0x1220
        m_a, m_b = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        yield case((0, 0), base_osi)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", 0))])
        yield case((mac, 4), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080))])
        # Empty list, non-match, match at 2nd node
        lst = arena + 0x3648
        yield case((mac, 3), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (arena + 0x366c, pack("<III", n1, n1, 1)),
                              (n1, pack("<I", 0) + m_a)])
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", 0, lst, 0))])
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n1, 1)), (n1, pack("<I", 0) + m_b)])
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n1, 1)),
                              (n1, pack("<I", 0) + m_a[:5] + b"\x67")])
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n2, 2)),
                              (n1, pack("<I", n2) + m_b), (n2, pack("<I", 0) + m_a)])
        return
    if name == "hostap_add_in_mac_list":
        mac = arena + 0x1000
        alloc_node = arena + 0x1200
        m_a = b"\x11\x22\x33\x44\x55\x66"
        yield case((0, 0), base_osi)
        # ltype==0 and count >= 32 (full)
        yield case((mac, 0), [*base_osi, (arena + 0x3648 + 8, pack("<I", 32))])
        # already in list
        yield case((mac, 0), [*base_osi, (arena + 0x3648 + 8, pack("<I", 31)), (w21.QUERY_MAC_RET, pack("<I", 1))])
        # NULL lock
        yield case((mac, 1), [*base_osi, (w21.QUERY_MAC_RET, pack("<I", 0)), (arena + 0x3678, pack("<I", 0))])
        # zalloc NULL
        yield case((mac, 1), [*base_osi, (w21.QUERY_MAC_RET, pack("<I", 0)),
                              (arena + 0x3678, pack("<I", arena + 0x1080)), (w21.ZALLOC_RET, pack("<I", 0))])
        # ltype > 3 after zalloc
        yield case((mac, 4), [*base_osi, (w21.QUERY_MAC_RET, pack("<I", 0)),
                              (arena + 0x3678, pack("<I", arena + 0x1080)), (w21.ZALLOC_RET, pack("<I", alloc_node)),
                              (mac, m_a)])
        # Success on empty lists, including type 3 as the final valid selector.
        for ltype in (0, 1, 3):
            lst = arena + 0x3648 + ltype * 12
            yield case((mac, ltype), [
                *base_osi, (w21.QUERY_MAC_RET, pack("<I", 0)),
                (arena + 0x3678, pack("<I", arena + 0x1080)), (w21.ZALLOC_RET, pack("<I", alloc_node)),
                (mac, m_a), (lst, pack("<III", 0, lst, 0)),
            ])
        return
    if name == "hostap_del_mac_info_from_list":
        mac = arena + 0x1000
        n1, n2, n3 = arena + 0x1200, arena + 0x1220, arena + 0x1240
        m_a, m_b, m_c = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff", b"\x01\x02\x03\x04\x05\x06"
        lst = arena + 0x3648
        yield case((0, 0), base_osi)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", 0))])
        yield case((mac, 4), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080))])
        # Type 3 is the final valid list selector.
        yield case((mac, 3), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (arena + 0x366c, pack("<III", 0, arena + 0x366c, 0))])
        # Not found (empty list -> s4==s9==0)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", 0, lst, 0))])
        # One-byte tail mismatch: not found only after a full six-byte compare.
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n1, 1)),
                              (n1, pack("<I", 0) + m_a[:5] + b"\x67")])
        # Delete only node (head, next==NULL)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n1, 1)), (n1, pack("<I", 0) + m_a)])
        # Delete head when next!=NULL
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_a), (lst, pack("<III", n1, n2, 2)),
                              (n1, pack("<I", n2) + m_a), (n2, pack("<I", 0) + m_b)])
        # Delete middle node (non-head, next!=NULL, loop in .L271 iterates)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_b), (lst, pack("<III", n1, n3, 3)),
                              (n1, pack("<I", n2) + m_a), (n2, pack("<I", n3) + m_b), (n3, pack("<I", 0) + m_c)])
        # Delete tail node (non-head, next==NULL, loop in .L271 iterates 2x)
        yield case((mac, 0), [*base_osi, (arena + 0x3678, pack("<I", arena + 0x1080)),
                              (mac, m_c), (lst, pack("<III", n1, n3, 3)),
                              (n1, pack("<I", n2) + m_a), (n2, pack("<I", n3) + m_b), (n3, pack("<I", 0) + m_c)])
        return
    if name == "ap_rx_cb":
        for retv in (0, 1, 0xffffffff):
            yield case((0x1111, 0x2222, 0x3333), [
                *base_osi, (ic + 20, pack("<I", arena + 0x1800)), (w21.NET132_RET, pack("<I", retv)),
            ])
        return
    if name == "create_new_bss_for_sa_query_failed_sta":
        mac, vap, bss, node = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1400
        m_a = b"\x11\x22\x33\x44\x55\x66"
        for nret in (0, node):
            yield case((mac,), [
                *base_osi, (ic + 20, pack("<I", vap)), (vap + 236, pack("<I", bss)),
                (mac, m_a), (w21.NODE_ALLOC_RET, pack("<I", nret)),
                (node + 12, pack("<I", 0x100)),
                (arena + 0x890, pack("<I", 0x55667788)),
            ])
        return
    if name == "ap_sa_query_timeout_process":
        node = arena + 0x1400
        m_a = b"\x11\x22\x33\x44\x55\x66"
        for ex, sm, qm in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)):
            yield case((node,), [
                *base_osi, (node + 4, m_a), (node + 764, bytes([1])), (node + 768, pack("<I", 3)),
                (w21.NODE_EXIST_RET, pack("<I", ex)), (w21.SEND_MGMT_RET, pack("<I", sm)),
                (w21.QUERY_MAC_RET, pack("<I", qm)),
            ])
        return
    if name == "add_mic_ie_bip":
        eb, inner, hdr = arena + 0x1000, arena + 0x1100, arena + 0x1200
        # fc0 subtype: 0xc0 (deauth), 0xa0 (disassoc), 0xd0 (action, robust=0/1), 0x80 (beacon/other)
        for fc0, rob, kid, benc in (
            (0x80, 0, 4, 0),
            (0xc0, 0, 0xffff, 0),
            (0xc0, 0, 4, 0),
            (0xa0, 0, 4, 1),
            (0xd0, 0, 4, 0),
            (0xd0, 1, 4, 2),
        ):
            yield case((eb,), [
                (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)),
                (hdr, bytes([fc0]) + b"\x00" * 23 + bytes([0x0a])),
                (ic + 668, pack("<H", 0x1234)),
                (w21.ROBUST_CAT_RET, pack("<I", rob)),
                (w21.IGTK_KEYID_RET, pack("<I", kid)),
                (w21.BIP_ENC_RET, pack("<I", benc)),
            ])
        return
    if name == "wifi_softap_cur_max_ap_bss_num":
        for v in (0, 1, 4, 10, 255):
            yield case((), [(nvs + 1014, bytes([v]))])
        return
    if name == "ieee80211_hostap_attach":
        vap, bss, wpa_fn = arena + 0x1000, arena + 0x1400, arena + 0x1800
        eb0, eb1, in0, in1, ex0, ex1, buf = (
            arena + 0x1a00, arena + 0x1b00, arena + 0x1c00, arena + 0x1d00,
            arena + 0x1e00, arena + 0x1f00, arena + 0x2000,
        )
        # authmode: 0 (not in mask 732), 2 (in mask, vap=non-NULL), 10 (>9)
        # eb_alloc=0 (allocates 2 beacons, ex1 flags 0 and 0x40000), eb_alloc=1 (eb0=0 or eb1=0 or both non-0)
        for auth, eb_al, r0, r1, ex_flg in (
            (0, 0, eb0, eb1, 0),
            (2, 0, eb0, eb1, 0x40000),
            (9, 0, eb0, eb1, 1),
            (10, 1, 0, eb1, 0),
            (2, 1, eb0, 0, 0),
            (0, 1, eb0, eb1, 0),
        ):
            yield case((ic,), [
                *base_osi,
                (ic + 20, pack("<I", vap)), (vap + 236, pack("<I", bss)), (vap + 316, pack("<I", 0)),
                (vap + 164, pack("<I", 0)), (bss + 12, pack("<I", 0)),
                (ic + 436, pack("<I", wpa_fn)), (wpa_fn + 28, pack("<I", w21.cb_addr("wpa_28_cb"))),
                (w21.WPA28_RET, pack("<I", 0xdeadbeef)),
                (nvs + 1012, bytes([auth])),
                (arena + 0x3624, bytes([eb_al])),
                (arena + 0x3700, pack("<II", r0 if eb_al else 0, r1 if eb_al else 0)),
                (w21.BCN_ALLOC_CNT, pack("<I", 0)),
                (w21.BCN_ALLOC_RET0, pack("<I", r0)), (w21.BCN_ALLOC_RET1, pack("<I", r1)),
                (w21.BCN_TIM_PTR, pack("<I", buf + 80)),
                (eb0 + 4, pack("<I", in0)), (eb0 + 44, pack("<I", ex0)), (in0 + 4, pack("<I", buf)),
                (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", ex1)), (in1 + 4, pack("<I", buf)),
                (ex1, pack("<I", ex_flg)), (w21.TBTT_RET, pack("<I", 102400)),
            ])
        # Also cover auth in mask with g_ic[20]==0 -> branch at 0x4c!
        # Wait: 0x9a reads 316(s0) when s0==0 if g_ic[436]!=0, so only test s0!=0 unless safe.
        # Actually if s0==0 it would deref 316(0) in retail! So add 0x4c to assert_hangs if needed.
        return
    if name == "hostap_handle_timer_process":
        vap, node = arena + 0x1000, arena + 0x1400
        mesh_fn = arena + 0x3b00
        # A stale non-NULL node is rejected by the existence check before any
        # node field is dereferenced.
        yield case((1,), [*base_osi, (ic + 20, pack("<I", vap)), (w21.NODE_EXIST_RET, pack("<I", 0))])
        # node not existing
        yield case((node,), [*base_osi, (ic + 20, pack("<I", vap)), (w21.NODE_EXIST_RET, pack("<I", 0))])
        # node[765] != 0
        yield case((node,), [*base_osi, (ic + 20, pack("<I", vap)), (w21.NODE_EXIST_RET, pack("<I", 1)),
                             (node + 765, bytes([1]))])
        # Regular paths: (flags12, bss_idle818, vap552, mesh116, diff_us,
        #                 send_mgmt_ret, deauth_ret_override)
        for f12, idle, v552, mesh, diff, sm, sm2 in (
            (0, 0, 0, 0, 1000000, 1, 0),          # non-mesh, < timeout, !auth, diff <= 15s -> flushq(0xfa000)
            (0, 0, 0, 0, 20000000, 1, 0),         # non-mesh, < timeout, !auth, diff > 15s -> deauth + leave
            (0, 0, 0, 0, 20000000, 0, 0),         # same, send_mgmt returns 0 -> no leave
            (1, 0, 0, 0, 20000000, 1, 0),         # auth=1, idle=0, < timeout -> flushq(0xfa000)
            (1, 10, 0, 0, 20000000, 1, 0),        # auth=1, idle=10, vap552=0
            (1, 10, 1, 0, 20000000, 1, 0),        # auth=1, idle=10, vap552=1 -> timeout=10240ms, diff=20s >= timeout -> disassoc+deauth+leave
            (1, 10, 1, 0, 20000000, 0, 0),        # same, send_mgmt=0
            (0, 0, 0, 1, 1000000, 1, 0),          # mesh=1, < timeout -> flushq(0x4e2000)
            (0, 0, 0, 1, 20000000, 1, 0),         # mesh=1, >= timeout -> disassoc+deauth+leave
            (0, 0, 0, 0, 14999999, 1, 0),         # immediately below unauthenticated 15-second cutoff
            (0, 0, 0, 0, 15000000, 1, 0),         # exactly at unauthenticated cutoff
            (0, 0, 0, 0, 29999999, 1, 0),         # immediately below default inactivity timeout
            (0, 0, 0, 0, 30000000, 0, 1),         # exact timeout; disassoc fails while deauth succeeds
            (1, 1, 1, 0, 1000000, 1, 0),          # interval one must still override the default timeout
            (1, 40, 1, 0, 40000000, 1, 0),        # exact max-idle result, distinguishes /999
            (1, 42, 1, 0, 42000000, 1, 0),        # below 43-second result, distinguishes /1001
        ):
            yield case((node,), [
                *base_osi, (ic + 20, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (mesh_fn + 40, pack("<I", w21.cb_addr("mesh_40_cb"))), (w21.MESH40_RET, pack("<I", 5)),
                (vap + 550, pack("<HB", 30, v552)),
                (node + 4, b"\x11\x22\x33\x44\x55\x66"), (node + 12, pack("<I", f12)),
                (node + 38, pack("<H", 1)), (node + 336, pack("<I", 1000)),
                (node + 765, bytes([0])), (node + 818, pack("<H", idle)),
                (arena + 0x890, pack("<I", 1000 + diff)),
                (w21.NODE_EXIST_RET, pack("<I", 1)), (w21.SEND_MGMT_RET, pack("<I", sm)),
                (w21.SEND_MGMT_RET2, pack("<I", w21.SEND_MGMT_DEAUTH_ONE if sm2 else 0)),
            ])
        return
    if name == "hostap_auth_open":
        vap, bss, node, hdr = arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1800
        # vap[168] == 2 (shared key): vap[176]==0 and vap[176]!=0
        for chal in (0, arena + 0x1900):
            yield case((node, hdr, 0, 0, 1), [
                *base_osi, (node + 0, pack("<I", vap)), (vap + 168, bytes([2])), (vap + 176, pack("<I", chal)),
            ])
        # seq != 1 -> early return
        yield case((node, hdr, 0, 0, 2), [*base_osi, (node + 0, pack("<I", vap)), (vap + 168, bytes([0]))])
        # search==0, alloc==0 -> send_deauth_no_bss
        yield case((node, hdr, 0, 0, 1), [
            *base_osi, (node + 0, pack("<I", vap)), (vap + 168, bytes([0])), (vap + 236, pack("<I", bss)),
            (w21.NODE_SEARCH_RET, pack("<I", 0)), (w21.NODE_SEARCH_RET2, pack("<I", 0)),
            (w21.NODE_SEARCH_CNT, pack("<I", 0)), (w21.NODE_ALLOC_RET, pack("<I", 0)),
        ])
        # search!=0 (flags12=0 and 1), query_mac=1, and query_mac=0 (sm=0, sm=1 with add=0 and add=1)
        for sret, f12, qm, add_r, sm in (
            (0, 0, 1, 0, 0),
            (node, 0, 0, 0, 0),
            (node, 1, 0, 0, 1),
            (node, 1, 0, 1, 1),
        ):
            yield case((node, hdr, 0, 0, 1), [
                *base_osi, (node + 0, pack("<I", vap)), (vap + 168, bytes([0])), (vap + 236, pack("<I", bss)),
                (node + 4, b"\x11\x22\x33\x44\x55\x66"), (node + 12, pack("<I", f12 | 0x2000000)),
                (node + 38, pack("<H", 3)), (node + 761, bytes([5])),
                (hdr + 10, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (arena + 0x890, pack("<I", 0x12345678)),
                (w21.NODE_SEARCH_RET, pack("<I", sret)), (w21.NODE_SEARCH_RET2, pack("<I", 0)),
                (w21.NODE_SEARCH_CNT, pack("<I", 0)), (w21.NODE_ALLOC_RET, pack("<I", node)),
                (w21.QUERY_MAC_RET, pack("<I", qm)), (w21.ADD_MAC_RET, pack("<I", add_r)),
                (w21.SEND_MGMT_RET, pack("<I", sm)),
            ])
        return
    if name == "hostap_recv_ctl":
        vap, bss, node, eb, inner, hdr = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00,
        )
        ps_eb, ps_in, ps_hdr, ps_ex, nxt_eb = (
            arena + 0x1b00, arena + 0x1c00, arena + 0x1d00, arena + 0x1e00, arena + 0x1f00,
        )
        # subtype 128 (BAR), subtype 99 (ignored)
        yield case((node, eb, 128), [])
        yield case((node, eb, 99), [])
        # subtype 160 (PS-Poll), aid==0: node==bss, node!=bss (sm=0 and sm=1)
        yield case((bss, eb, 160), [
            (ic + 20, pack("<I", vap)), (vap + 236, pack("<I", bss)),
            (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)), (bss + 38, pack("<H", 0)),
        ])
        for sm in (0, 1):
            yield case((node, eb, 160), [
                (ic + 20, pack("<I", vap)), (vap + 236, pack("<I", bss)),
                (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)),
                (node + 38, pack("<H", 0)), (w21.SEND_MGMT_RET, pack("<I", sm)),
            ])
        # aid != 0: mismatch, match + psq empty (n268=0 and n268=1), match + psq non-empty (cnt=1/2, ex_flg=0/0x40000, at_home=0/1)
        for aid, hdr_aid, qhead, qcnt, n268, ex_flg, at_home in (
            (5, 6, 0, 0, 0, 0, 1),
            (5, 5, 0, 0, 0, 0, 1),
            (5, 5, 0, 0, 1, 0, 1),
            (5, 5, ps_eb, 1, 0, 0, 1),
            (5, 5, ps_eb, 2, 0, 0x40000, 0),
        ):
            yield case((node, eb, 160), [
                (ic + 20, pack("<I", vap)), (ic + 424, pack("<I", arena + 0x2200)),
                (vap + 236, pack("<I", bss)), (vap + 292, pack("<II", 5, 0)),
                (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)),
                (hdr + 2, pack("<H", hdr_aid)),
                (node + 38, pack("<H", aid)), (node + 264, pack("<II", qcnt, n268)),
                (node + 280, pack("<III", qhead, ps_eb, 3)),
                (ps_eb + 4, pack("<I", ps_in)), (ps_eb + 40, pack("<II", nxt_eb, ps_ex)),
                (ps_in + 4, pack("<I", ps_hdr)), (ps_ex, pack("<I", ex_flg)),
                (w21.AT_HOME_RET, pack("<I", at_home)),
            ])
        # Keep the two possible 802.11-header positions distinct while checking
        # the exact TX-descriptor prefix bit and the final-frame boundary.
        frame_seed = b"\x80\x01" + b"\xa5" * 6 + b"\x80\x02" + b"\x5a" * 6
        for qcnt, ex_flg in (
            (1, 1),
            (2, 1),
            (2, 0x40000),
        ):
            yield case((node, eb, 160), [
                (ic + 20, pack("<I", vap)), (ic + 424, pack("<I", arena + 0x2200)),
                (vap + 236, pack("<I", bss)), (vap + 292, pack("<II", 5, 0)),
                (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)),
                (hdr + 2, pack("<H", 5)),
                (node + 38, pack("<H", 5)), (node + 264, pack("<II", qcnt, 0)),
                (node + 280, pack("<III", ps_eb, ps_eb, 3)),
                (ps_eb + 4, pack("<I", ps_in)), (ps_eb + 40, pack("<II", nxt_eb, ps_ex)),
                (ps_in + 4, pack("<I", ps_hdr)), (ps_ex, pack("<I", ex_flg)),
                (ps_hdr, frame_seed), (w21.AT_HOME_RET, pack("<I", 1)),
            ])
        # C2-1: a PS-Poll with no node. Retail tests a0 at +0x30 and, for NULL, calls
        # wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_hostap.c", 3536) and spins (`j .` at
        # +0x58). The ASSERT_STOP marker has the wifi_log stub record the decoded report and
        # end the run at that self-jump (wave21_callbacks.assert_stop), so the case compares
        # the report, the stop, and an untouched arena instead of hanging.
        yield case((0, eb, 160), [
            (ic + 20, pack("<I", vap)), (vap + 236, pack("<I", bss)),
            (eb + 4, pack("<I", inner)), (inner + 4, pack("<I", hdr)), (hdr + 2, pack("<H", 5)),
            (w21.ASSERT_STOP, pack("<I", w21.ASSERT_STOP_MARK)),
        ])
        return
    if name == "wifi_softap_stop":
        vap, bss, wpa_fn, sta1, sta10, sta11 = (
            arena + 0x1000, arena + 0x1300, arena + 0x1400,
            arena + 0x1500, arena + 0x1700, arena + 0x1900,
        )
        # vap==0, vap[321]&1==0
        yield case((), [*base_osi, (ic + 20, pack("<I", 0))])
        yield case((), [*base_osi, (ic + 20, pack("<I", vap)), (vap + 321, bytes([0]))])
        # Active softap: nvs[1014]=12 (covers <=10 slot AND >10 slot, NULL & non-NULL), vap[316]==0 and !=0
        for priv in (0, arena + 0x2000):
            yield case((), [
                *base_osi, (ic + 20, pack("<I", vap)), (ic + 436, pack("<I", wpa_fn)),
                (ic + 460, pack("<IB", 0x55, 2)), (ic + 468, bytes([0x20])),
                (wpa_fn + 32, pack("<I", w21.cb_addr("wpa_32_cb"))),
                (vap + 236, pack("<I", bss)), (vap + 240, b"\x00" * 44), (vap + 240, pack("<I", sta1)),
                (vap + 316, pack("<I", priv)), (vap + 321, bytes([1])),
                (vap + 560, b"\x00" * 16), (vap + 560, pack("<I", sta11)),
                (nvs + 1014, bytes([12])),
            ])
        # Exact primary-table upper bound with the saved SoftAP 11b-mode bit clear.
        yield case((), [
            *base_osi, (ic + 20, pack("<I", vap)), (ic + 436, pack("<I", wpa_fn)),
            (ic + 460, pack("<IB", 0x55, 2)), (ic + 468, bytes([0])),
            (wpa_fn + 32, pack("<I", w21.cb_addr("wpa_32_cb"))),
            (vap + 236, pack("<I", bss)), (vap + 240, b"\x00" * 44),
            (vap + 276, pack("<I", sta10)),
            (vap + 316, pack("<I", 0)), (vap + 321, bytes([1])),
            (nvs + 1014, bytes([10])),
        ])
        return
    if name == "ap_try_sa_query_process":
        node = arena + 0x1400
        yield case((node,), [*base_osi, (w21.NODE_EXIST_RET, pack("<I", 0))])
        for cnt, random_value in ((0, None), (0, 65525), (1, None), (10, None)):
            writes = [
                *base_osi, (osi + 316, pack("<I", w21.cb_addr("osi_fill_random_cb"))),
                (node + 4, b"\x11\x22\x33\x44\x55\x66"),
                (node + 766, pack("<HI", 0x0005, cnt)),
                (w21.NODE_EXIST_RET, pack("<I", 1)),
            ]
            if random_value is not None:
                writes.extend((
                    (w21.FILL_RANDOM_VALUE, pack("<H", random_value)),
                    (w21.FILL_RANDOM_MARKER, pack("<I", w21.FILL_RANDOM_OVERRIDE)),
                ))
            yield case((node,), writes)
        return
    if name == "ieee80211_hostap_send_beacon_process":
        vap, bss, home_ch = arena + 0x1000, arena + 0x1300, arena + 0x1500
        eb0, eb1, in0, in1, ex0, ex1, buf = (
            arena + 0x1600, arena + 0x1700, arena + 0x1800, arena + 0x1900,
            arena + 0x1a00, arena + 0x1b00, arena + 0x1c00,
        )
        mesh_fn = arena + 0x3b00
        # 1) interface disabled
        yield case((), [*base_osi, (w21.IF_EN_RET, pack("<I", 0))])
        # 2) mesh=1, ps_type=0, mesh_16=1 -> early return
        yield case((), [
            *base_osi, (w21.IF_EN_RET, pack("<I", 1)), (ic + 116, pack("<I", 1)),
            (arena + 0x3be8, pack("<I", 0)),
            (mesh_fn + 16, pack("<I", w21.cb_addr("mesh_16_cb"))), (w21.MESH16_RET, pack("<I", 1)),
        ])
        # 3) mesh=1, ps_type=0, mesh_16=0, ic[532]=1, ic[20]=0 -> early return
        yield case((), [
            *base_osi, (w21.IF_EN_RET, pack("<I", 1)), (ic + 116, pack("<I", 1)),
            (arena + 0x3be8, pack("<I", 0)),
            (mesh_fn + 16, pack("<I", w21.cb_addr("mesh_16_cb"))), (w21.MESH16_RET, pack("<I", 0)),
            (ic + 20, pack("<I", 0)), (ic + 532, bytes([1])),
        ])
        # 4) Comprehensive paths covering mesh/ps/csa/realloc/dtim/ds_ie/home_ch/tx_pkt
        for (mesh, ps_t, sta_c, c532, c487, c488, bcn_ret, eb_flg, c536, tsf_lo,
             band, tim_off, ds_id, ds_len, at_home, tx_ret) in (
            # realloc fails -> bcn a f
            (1, 1, 1, 1, 0, 0, 0, 0, 0, 204800, 1, 10, 3, 1, 1, 0),
            # no realloc, eb is NULL -> bcn a f
            (1, 1, 0, 0, 0, 0, 0, 0, 0, 204800, 1, 10, 3, 1, 1, 0),
            # no realloc, eb has 0x800000 (not tx done)
            (0, 0, 0, 0, 1, 0, eb1, 0x800000, 0, 204800, 1, 10, 3, 1, 1, 0),
            # unrelated descriptor bit 0 must not select either ownership path
            (0, 0, 0, 1, 0, 0, eb1, 1, 0, 204800, 1, 10, 3, 1, 1, 1),
            # realloc succeeds, ex_flg=0x40000, mesh=1, c536=1, dtim=0, band=1, ds_ie valid, at_home=0
            (1, 0, 0, 1, 0, 0, eb1, 0x40000, 1, 204800, 1, 10, 3, 1, 0, 0),
            # realloc via c487=1 & c488=1, ex_flg=0, mesh=0, dtim!=0, band=3, at_home=1, tx_ret=1 (fail)
            (0, 0, 0, 0, 1, 1, eb1, 0, 0, 307200, 3, 10, 3, 1, 1, 1),
            # no realloc, mesh=0, band=2, tim_off=2 (<=2), at_home=1, tx_ret=0, c487=1, c488=1 -> decrements to 0 -> sets c532=1
            (0, 0, 0, 0, 1, 1, eb1, 0, 0, 307200, 2, 2, 3, 1, 1, 0),
            # no realloc, band=1, tim_off=10, ds_id!=3, c487=1, c488=2 -> decrements to 1 (!=0)
            (0, 0, 0, 0, 1, 2, eb1, 0, 0, 204800, 1, 10, 5, 1, 1, 0),
            # no realloc, band=1, tim_off=10, ds_id=3, ds_len!=1, c487=0 -> skips csa
            (0, 0, 0, 0, 0, 0, eb1, 0, 0, 204800, 1, 10, 3, 2, 1, 0),
            # no realloc, c487=1, c488=0 -> c488==0 exit
            (0, 0, 0, 0, 1, 0, eb1, 0, 0, 204800, 1, 10, 3, 1, 1, 0),
            # no realloc, mesh=1 -> s2==0 with ic[116]!=0 (covers 0x24e)
            (1, 0, 0, 0, 0, 0, eb1, 0, 0, 204800, 1, 10, 3, 1, 1, 0),
        ):
            bcn_idx = 0
            ds_pos = buf + (32 if (eb_flg & 0x40000) else 24) + max(0, tim_off - 3)
            yield case((), [
                *base_osi, (w21.IF_EN_RET, pack("<I", 1)),
                (ic + 20, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (ic + 430, bytes([1, 2, 3, 4])), (ic + 487, bytes([c487, c488])),
                (ic + 532, bytes([c532])), (ic + 536, bytes([c536, 0, 1])),
                (vap + 236, pack("<I", bss)), (bss + 206, pack("<H", 10)),
                (arena + 0x3be8, pack("<I", ps_t)),
                (mesh_fn + 16, pack("<I", w21.cb_addr("mesh_16_cb"))), (w21.MESH16_RET, pack("<I", 0)),
                (w21.STA_CONN_RET, pack("<I", sta_c)), (w21.DUTY_RET, pack("<I", 50)),
                (nvs + 1016, pack("<H", 100)), (nvs + 1339, bytes([3])),
                (arena + 0x3720, bytes([bcn_idx])),
                (arena + 0x3700, pack("<II", bcn_ret, bcn_ret)),
                (arena + 0x362c, bytes([tim_off])),
                (w21.BCN_ALLOC_CNT, pack("<I", 0)),
                (w21.BCN_ALLOC_RET0, pack("<I", bcn_ret)), (w21.BCN_ALLOC_RET1, pack("<I", bcn_ret)),
                (w21.BCN_TIM_PTR, pack("<I", buf + (32 if (eb_flg & 0x40000) else 24) + tim_off)),
                (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", ex1)),
                (in1 + 4, pack("<I", buf)), (ex1, pack("<I", eb_flg)),
                (ds_pos, bytes([ds_id, ds_len, 0])),
                (home_ch, bytes([6, 0])), (w21.HOME_CH_RET, pack("<I", home_ch)),
                (w21.TSF_LO_RET, pack("<I", tsf_lo)), (w21.BAND_RET, pack("<I", band)),
                (arena + 0x890, pack("<I", 0x11223344)),
                (w21.AT_HOME_RET, pack("<I", at_home)), (w21.TX_PKT_RET, pack("<I", tx_ret)),
                (w21.TBTT_RET, pack("<I", 102400)),
            ])
        # Aligned non-mesh rebuild with beacon slot 1, exact DTIM arithmetic,
        # and a DS IE beyond the timestamp fields written later in the frame.
        buf2 = arena + 0x1c04
        yield case((), [
            *base_osi, (w21.IF_EN_RET, pack("<I", 1)),
            (ic + 20, pack("<I", vap)), (ic + 116, pack("<I", 0)),
            (ic + 430, bytes([0, 2, 3, 4])), (ic + 487, bytes([0, 0])),
            (ic + 532, bytes([1])), (ic + 536, bytes([1, 0, 0])),
            (vap + 236, pack("<I", bss)), (bss + 206, pack("<H", 10)),
            (arena + 0x3be8, pack("<I", 0)),
            (mesh_fn + 16, pack("<I", w21.cb_addr("mesh_16_cb"))),
            (w21.MESH16_RET, pack("<I", 0)),
            (w21.STA_CONN_RET, pack("<I", 0)), (w21.DUTY_RET, pack("<I", 50)),
            (nvs + 1016, pack("<H", 199)), (nvs + 1339, bytes([3])),
            (arena + 0x3720, bytes([1])),
            (arena + 0x3700, pack("<II", eb1, eb1)),
            (arena + 0x362c, bytes([10])),
            (w21.BCN_ALLOC_CNT, pack("<I", 0)),
            (w21.BCN_ALLOC_RET0, pack("<I", eb1)),
            (w21.BCN_ALLOC_RET1, pack("<I", eb1)),
            (w21.BCN_TIM_PTR, pack("<I", buf2 + 34)),
            (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", ex1)),
            (in1 + 4, pack("<I", buf2)), (ex1, pack("<I", 0)),
            (buf2 + 31, bytes([3, 1, 0])),
            (home_ch, bytes([6, 0])), (w21.HOME_CH_RET, pack("<I", home_ch)),
            (w21.TSF_LO_RET, pack("<I", 307197)), (w21.BAND_RET, pack("<I", 2)),
            (arena + 0x890, pack("<I", 0x11223344)),
            (w21.AT_HOME_RET, pack("<I", 1)), (w21.TX_PKT_RET, pack("<I", 0)),
            (w21.TBTT_RET, pack("<I", 102400)),
        ])
        return
    if name == "wifi_softap_start":
        vap, sta_vap, bss = arena + 0x1000, arena + 0x1400, arena + 0x1800
        eb0, eb1, in0, in1, ex0, ex1, buf = (
            arena + 0x1600, arena + 0x1700, arena + 0x1800, arena + 0x1900,
            arena + 0x1a00, arena + 0x1b00, arena + 0x1c00,
        )
        # Successful starts enter the real ieee80211_hostap_attach sibling. Its
        # two beacon allocations need complete external descriptor chains.
        attach_writes = [
            (w21.BCN_ALLOC_CNT, pack("<I", 0)),
            (w21.BCN_ALLOC_RET0, pack("<I", eb0)),
            (w21.BCN_ALLOC_RET1, pack("<I", eb1)),
            (w21.BCN_TIM_PTR, pack("<I", buf + 34)),
            (eb0 + 4, pack("<I", in0)), (eb0 + 44, pack("<I", ex0)),
            (in0 + 4, pack("<I", buf)), (ex0, pack("<I", 0)),
            (eb1 + 4, pack("<I", in1)), (eb1 + 44, pack("<I", ex1)),
            (in1 + 4, pack("<I", buf)), (ex1, pack("<I", 0)),
            (w21.TBTT_RET, pack("<I", 102400)),
        ]
        # 1) vap == NULL -> 0x3007
        yield case((), [*base_osi, (ic + 20, pack("<I", 0))])
        # 2) vap[321] & 1 != 0 -> return 0
        yield case((), [*base_osi, (ic + 20, pack("<I", vap)), (vap + 321, bytes([1]))])
        # 3) beacon_send_start_flag & 1 != 0 -> set bit 1, return 0
        yield case((), [
            *base_osi, (ic + 20, pack("<I", vap)), (vap + 321, bytes([0])),
            (arena + 0x3600, bytes([1])),
        ])
        # 4) Comprehensive paths:
        # (ssid_len, nvs1020, sta_p, sta_state, band, ic674_675, ic666_667, mesh, ch, snd, nvs_set_r, nvs_com_r, bw40_r, mcfg64, nvs1342, nvs1344, nvs1012, sta_snd)
        for (slen, n1020, stp, stst, band, c674, c666, mesh, ch, snd, nset, ncom, bw40, m64, n1342, n1344, n1012, stsnd) in (
            # sta_p=0 (s5=1), band=1, ic674!=3, ch=14, mcfg64=0 -> full attach+start
            (0, 0x0, 0, 0, 1, 1, 2, 0, 14, 0, 0, 0, 1, 0, 0, 0, 0, 0),
            # sta_p!=0 (stst=1 -> s5=1), band=1, ic674=3, ic666=2, mesh=1, snd=1, ch=1 -> ch-1<=8 -> skip chm_set_snd_chan, nset!=0 -> early ret
            (5, 0x100, sta_vap, 1, 1, 3, 2, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0),
            # s5=1, band=1, mesh=1, snd=1, ch=11 -> ch-1>8 -> call chm_set_snd_chan, ncom!=0 -> early ret
            (5, 0x100, sta_vap, 1, 1, 3, 2, 1, 11, 1, 0, 1, 1, 0, 0, 0, 0, 0),
            # s5=1, band=1, mesh=1, snd=1, ch=6, nset=0, ncom=0 -> reaches 0x1b0 (.LC1 "40U")
            (5, 0x100, 0, 0, 1, 3, 2, 1, 6, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # Exact secondary-channel arithmetic boundaries: ch-1 is 7/8 and ch-5 is 8/9.
            (5, 0x100, 0, 0, 1, 3, 2, 1, 8, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x100, 0, 0, 1, 3, 2, 1, 9, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x100, 0, 0, 1, 3, 2, 1, 10, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x100, 0, 0, 1, 3, 2, 1, 13, 2, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x100, 0, 0, 1, 3, 2, 1, 14, 2, 0, 0, 1, 0, 0, 0, 0, 0),
            # s5=1, band=2 (5G), mesh=1, snd=2, ch=6 -> ch-5<=8, .LC2, bw40=0 -> log 20MHz, m64=256, n1342=0
            (5, 0x100, 0, 0, 2, 3, 2, 1, 6, 2, 0, 0, 0, 256, 0, 1, 2, 0),
            # s5=1, band=1, mesh=1, snd=0 (neither 1 nor 2 -> call chm_set_snd_chan), bw40=1, m64=256, n1342=10, n1344=0
            (5, 0x100, 0, 0, 1, 3, 2, 1, 6, 0, 0, 0, 1, 256, 10, 0, 2, 0),
            # s5=1, band=1, mesh=0, snd=1, m64=256, n1342=10, n1344=1, n1012=2
            (5, 0x0, 0, 0, 1, 3, 2, 0, 6, 1, 0, 0, 1, 256, 10, 1, 2, 0),
            # s5=1, band=1, mesh=0, snd=2
            (5, 0x0, 0, 0, 1, 3, 2, 0, 6, 2, 0, 0, 1, 0, 0, 0, 0, 0),
            # s5=1, band=2, mesh=0, snd=1 and snd=2; also ic675!=3 and ic667!=2
            (5, 0x0, 0, 0, 2, 3, 2, 0, 36, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x0, 0, 0, 2, 3, 2, 0, 36, 2, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x0, 0, 0, 2, 1, 2, 0, 36, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x0, 0, 0, 2, 3, 1, 0, 36, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # s5=0 (sta_p!=0, stst=2): .L342 paths!
            # band=1, ic674!=3
            (5, 0x0, sta_vap, 2, 1, 1, 2, 0, 6, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # band=2, ic675!=3
            (5, 0x0, sta_vap, 2, 2, 1, 2, 0, 36, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # band=2, ic675=3, ic667!=2
            (5, 0x0, sta_vap, 2, 2, 3, 1, 0, 36, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # band=1, ic674=3, ic666=2, sta_snd!=0 -> copy sta_snd
            (5, 0x0, sta_vap, 2, 1, 3, 2, 0, 6, 1, 0, 0, 1, 0, 0, 0, 0, 1),
            # band=1, ic674=3, ic666=2, sta_snd=0, mesh=0 -> chm_set_snd_chan
            (5, 0x0, sta_vap, 2, 1, 3, 2, 0, 6, 1, 0, 0, 1, 0, 0, 0, 0, 0),
            # band=1, sta_snd=0, mesh=1, snd=1, ch=1 (<=8), nset=1
            (5, 0x0, sta_vap, 2, 1, 3, 2, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0),
            # band=1, sta_snd=0, mesh=1, snd=1, ch=11 (>8), ncom=1
            (5, 0x0, sta_vap, 2, 1, 3, 2, 1, 11, 1, 0, 1, 1, 0, 0, 0, 0, 0),
            # band=2, sta_snd=0, mesh=1, snd=2, ch=6 (<=8), .LC2
            (5, 0x0, sta_vap, 2, 2, 3, 2, 1, 6, 2, 0, 0, 1, 0, 0, 0, 0, 0),
            # band=1, sta_snd=0, mesh=1, snd=0 (neither 1 nor 2), .LC1 vs .LC2
            (5, 0x0, sta_vap, 2, 1, 3, 2, 1, 6, 0, 0, 0, 1, 0, 0, 0, 0, 0),
            (5, 0x0, sta_vap, 2, 1, 3, 2, 1, 6, 1, 0, 0, 1, 0, 0, 0, 0, 0),
        ):
            yield case((), [
                *base_osi,
                *attach_writes,
                (ic + 16, pack("<II", stp, vap)),
                (ic + 116, pack("<I", mesh)),
                (ic + 464, bytes([2, 0, 0, 0, 0x20])),
                (ic + 533, bytes([0])),
                (ic + 666, bytes([c666, c666])), (ic + 674, bytes([c674, c674])),
                (vap + 236, pack("<I", bss)), (vap + 321, bytes([0])),
                (sta_vap + 152, pack("<I", stst)), (sta_vap + 322, bytes([ch, stsnd])),
                (arena + 0x3600, bytes([0])),
                (arena + 0x3740 + 64, pack("<I", m64)),
                (nvs + 872, pack("<I", slen)),
                (nvs + 1011, bytes([ch, n1012])),
                (nvs + 1016, pack("<H", 100)),
                (nvs + 1020, pack("<I", (n1020 & ~0xff) | snd)),
                (nvs + 1335, bytes([snd, ch])),
                (nvs + 1342, pack("<HB", n1342, n1344)),
                (w21.BAND_RET, pack("<I", band)),
                (w21.NVS_GET_RET, pack("<I", nvs)),
                (w21.NVS_SET_RET, pack("<I", nset)),
                (w21.NVS_COMMIT_RET, pack("<I", ncom)),
                (w21.BW40_RET, pack("<I", bw40)),
            ])
        # Keep the two bands' channel, secondary-offset, PHY mode and PHY BW
        # fields distinct so every band-index selection is independently visible.
        # The 2.4 GHz case also isolates the SSID, beacon divisor, 11b-mode and
        # protected BSS Max Idle boundaries on an ordinary successful start.
        for band, modes, bws, slen, bcn, vif_flags, features, idle, pro_keep, auth in (
            (1, (3, 1), (2, 1), 1, 198, 0, 256, 10, 1, 1),
            (2, (1, 3), (1, 2), 5, 100, 0x20, 0, 0, 0, 0),
        ):
            yield case((), [
                *base_osi,
                *attach_writes,
                (ic + 16, pack("<II", 0, vap)),
                (ic + 116, pack("<I", 0)),
                (ic + 464, bytes([2, 0, 0, 0, vif_flags])),
                (ic + 533, bytes([0])),
                (ic + 666, bytes(bws)), (ic + 674, bytes(modes)),
                (vap + 236, pack("<I", bss)), (vap + 321, bytes([0])),
                (arena + 0x3600, bytes([0])),
                (arena + 0x3740 + 64, pack("<I", features)),
                (nvs + 872, pack("<I", slen)),
                (nvs + 1011, bytes([6, auth])),
                (nvs + 1016, pack("<H", bcn)),
                (nvs + 1020, pack("<I", 1)),
                (nvs + 1335, bytes([2, 36])),
                (nvs + 1342, pack("<HB", idle, pro_keep)),
                (w21.BAND_RET, pack("<I", band)),
                (w21.NVS_GET_RET, pack("<I", nvs)),
                (w21.NVS_SET_RET, pack("<I", 0)),
                (w21.NVS_COMMIT_RET, pack("<I", 0)),
                (w21.BW40_RET, pack("<I", 1)),
            ])
        return
    if name == "hostap_input":
        vap, bss, node, eb, inner, hdr, extra, rxhdr, wpa_fn = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1800,
            arena + 0x1900, arena + 0x1a00, arena + 0x1b00, arena + 0x1c00, arena + 0x1d00,
        )
        ap_mac = b"\xaa\xbb\xcc\xdd\xee\x02"
        bcast = b"\xff\xff\xff\xff\xff\xff"
        other = b"\x10\x22\x33\x44\x55\x66"
        mcast = b"\x01\x00\x5e\x00\x00\x01"
        def mk_case(vap_p=vap, ex_flg=0, rx_len=40, rx47=0, fc0=0x08, fc1=0x01,
                    addr1=ap_mac, addr2=other, addr3=ap_mac, seq=0x0100, prev_seq=None, body=b"\x00"*16,
                    nret1=node, nret2=bss, node_in=node, mesh=0, tid=0,
                    n12=0x01, n36=0, n38=1, n246=1, n763=0, n818=0, n820=0, n310=0,
                    vap164=0x10, vap316=arena+0x1e00, wpa_p=wpa_fn, nvs1012=0,
                    reord=0, cdec=arena+0x1f00, dec=eb, amsdu=eb, sm=1, m336=0,
                    extra_writes=()):
            frm = bytes([fc0, fc1, 0, 0]) + addr1 + addr2 + addr3 + pack("<H", seq) + body
            pseq = seq if prev_seq is None else prev_seq
            return case((vap_p, eb, -50, 11, node_in), [
                *base_osi,
                (arena + 0x3d20, bcast), (arena + 0x3f40 + 4, pack("<I", 8)),
                (ic + 16, pack("<II", arena + 0x1080, vap)), (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<I", wpa_p)), (wpa_fn + 48, pack("<I", w21.cb_addr("wpa_48_cb"))),
                (vap + 164, pack("<I", vap164)), (vap + 236, pack("<I", bss)), (vap + 316, pack("<I", vap316)),
                (bss + 38, pack("<H", n38)), (bss + 263, bytes([n246])),
                (eb + 4, pack("<I", inner)), (eb + 16, pack("<I", rxhdr)),
                (eb + 20, pack("<HH", 24, 30)), (eb + 44, pack("<I", extra)),
                (inner + 4, pack("<I", hdr)), (extra, pack("<I", ex_flg)),
                (rxhdr + 28, pack("<I", 0x80000000)), (rxhdr + 44, pack("<I", rx_len | (rx47 << 24))),
                (hdr, frm),
                (node + 12, pack("<I", n12)), (node + 36, bytes([n36, 0])), (node + 38, pack("<H", n38)),
                (node + 210 + 2 * tid, pack("<H", pseq)), (node + 246 + tid, bytes([n246])),
                (node + 304, pack("<I", 0x1234)), (node + 310, bytes([n310])),
                (node + 336, pack("<II", m336, m336)), (node + 763, bytes([n763])),
                (node + 818, pack("<HB", n818, n820)),
                (nvs + 1012, bytes([nvs1012])),
                (arena + 0x890, pack("<I", 200000)),
                (w21.NODE_SEARCH_CNT, pack("<I", 0)),
                (w21.NODE_SEARCH_RET, pack("<I", nret1)), (w21.NODE_SEARCH_RET2, pack("<I", nret2)),
                (w21.GETTID_RET, pack("<I", tid)), (w21.REORDER_RET, pack("<I", reord)),
                (w21.DECAP_CRYPTO_RET, pack("<I", cdec)), (w21.DECAP_RET, pack("<I", dec)),
                (w21.DECAP_AMSDU_RET, pack("<I", amsdu)), (w21.SEND_MGMT_RET, pack("<I", sm)),
                *extra_writes,
            ])
        # Early exits: vap=0, rx_len<=15, version!=0
        yield mk_case(vap_p=0)
        yield mk_case(rx_len=15)
        yield mk_case(fc0=0x09)
        # ex_flg & 32 (A-MPDU fast path): 4-addr QoS+HTC protected=0, protected=1 (privacy=0, privacy=1 cdec=0, cdec!=0), eapol/amsdu/deliver
        eapol_hdr = b"\x00"*12 + b"\x88\x8e" + b"\x00"*4
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x83, body=b"\x00"*6 + b"\x80" + b"\x00"*9, dec=0) # 4-addr QoS HTC, decap=0
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, vap164=0) # protected, privacy=0
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, cdec=0) # protected, cdec=0
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, n12=0, n36=1, body=eapol_hdr) # unauth, n36=1, non-eapol (hdr[12..13] != 0x888e)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, n12=0, n36=0, dec=eb, body=b"\x00"*16)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, n12=0, n36=1, dec=eb, body=b"\x00"*16)
        # For EAPOL check: after decap(eb), a2 = eb->4->4 = hdr! Put 0x88, 0x8e at hdr+12 (i.e. addr2[2..3] = \x88\x8e!)
        eap_a2 = b"\x11\x22\x88\x8e\x55\x66"
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, addr2=eap_a2, n12=0, n36=1, wpa_p=wpa_fn)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, addr2=eap_a2, n12=0, n36=1, wpa_p=0)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, addr2=eap_a2, n12=1, vap316=arena+0x1e00, wpa_p=wpa_fn)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, addr2=eap_a2, n12=1, vap316=arena+0x1e00, wpa_p=0)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, addr2=eap_a2, n12=1, vap316=0)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x01, n12=1, nvs1012=1) # unencrypted + nvs1012!=0 -> drop
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x01, n12=1, body=b"\x80" + b"\x00"*15, amsdu=0) # QoS AMSDU bit set, amsdu=0
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x01, n12=1, body=b"\x80" + b"\x00"*15, amsdu=eb) # QoS AMSDU bit set, amsdu!=0 -> deliver
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x01, n12=1, nvs1012=0) # plain data -> deliver
        # Normal path (ex_flg=0):
        # Protected mgmt: subtype 0xc0, 0xa0, 0x00 (drop)
        yield mk_case(fc0=0x00, fc1=0x40) # protected assoc -> drop
        yield mk_case(fc0=0xc0, fc1=0x40, rx_len=20) # protected deauth, len<=23 -> drop
        yield mk_case(fc0=0xa0, fc1=0x40, nret1=0, nret2=bss) # protected disassoc
        # Protected ctrl -> clears protected bit; protected data with fc0&0x70==0x40 (null data) -> clears protected bit; 4-addr mcast -> rfid_locp_recv
        yield mk_case(fc0=0xa4, fc1=0x40, nret1=node) # protected ctrl (type=4)
        yield mk_case(fc0=0x48, fc1=0x43, addr1=mcast) # protected null data, 4-addr mcast -> rfid_locp_recv
        yield mk_case(fc0=0x08, fc1=0x43, addr1=ap_mac, nret1=0, nret2=0) # data, search=0, bcast search=0
        yield mk_case(fc0=0x08, fc1=0x01, nret1=0, nret2=bss) # data, search=0, bcast search!=0 -> send_deauth_no_bss
        # Ctrl search=0: BAR (0x84), PS-Poll (0xa4), other (0xb4); rx47=1/245; addr3 mismatch
        yield mk_case(fc0=0x84, fc1=0x00, nret1=0, nret2=0)
        yield mk_case(fc0=0xa4, fc1=0x00, nret1=0, nret2=bss)
        yield mk_case(fc0=0xb4, fc1=0x00, nret1=0, rx47=1)
        yield mk_case(fc0=0xb4, fc1=0x00, nret1=0, rx47=245, addr1=other)
        yield mk_case(fc0=0x40, fc1=0x00, nret1=0, nret2=bss, addr3=other) # probe req skips bssid check
        yield mk_case(fc0=0x00, fc1=0x00, nret1=0, nret2=bss, addr3=bcast) # bcast bssid ok
        yield mk_case(fc0=0x00, fc1=0x00, nret1=0, nret2=0, addr3=ap_mac) # bcast search=0 -> drop
        # Search!=0 paths: rx47=1/245, mcast addr1, n818!=0 (fc1&64 / n820), ctrl non-pspoll, rssi update (diff<=100000 vs >100000), auth subtype 0xb0
        yield mk_case(fc0=0x08, fc1=0x01, rx47=1)
        yield mk_case(fc0=0x08, fc1=0x01, rx47=245, addr1=mcast)
        yield mk_case(fc0=0x08, fc1=0x01, n818=10, n820=1)
        yield mk_case(fc0=0x08, fc1=0x41, n818=10, n820=1)
        yield mk_case(fc0=0x84, fc1=0x00, n818=10, n820=0) # ctrl BAR, n818!=0 -> skip rssi
        yield mk_case(fc0=0xa4, fc1=0x00, n818=10, n820=0, m336=150000) # ctrl PS-Poll, diff<=100000
        yield mk_case(fc0=0xb0, fc1=0x00, nret1=node, n310=0) # auth mgmt, n310=0 -> sp+12=0
        yield mk_case(fc0=0xb0, fc1=0x00, nret1=bss, n310=0) # auth mgmt, node==bss
        yield mk_case(fc0=0xb0, fc1=0x00, nret1=node, n310=1, n246=0) # auth mgmt, n310=1
        # Duplicate retry check (.L859) & non-dup & seq match
        yield mk_case(fc0=0x00, fc1=0x08, n246=0, tid=17) # retry + seq match -> drop
        yield mk_case(fc0=0x00, fc1=0x08, n246=0, seq=0x0200, prev_seq=0x0100, tid=17) # retry + seq mismatch -> pass
        # Mgmt action (0xd0): unencrypted & encrypted, category 126/127, short len, Espressif OUI match/mismatch
        yield mk_case(fc0=0xd0, fc1=0x00, body=bytes([127, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, body=bytes([127, 0x00, 0x50, 0xf2]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, body=bytes([126, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, rx_len=28, body=bytes([127, 0x18, 0xfe, 0x34])) # short action -> drop
        yield mk_case(fc0=0xd0, fc1=0x40, body=b"\x00"*8 + bytes([127, 0x18, 0xfe, 0x34]) + b"\x00"*4) # protected action
        # Mgmt subtype 0x00 with fc1=0x00: 4-addr/QoS/HTC in .L883, len<=23, mcast addr2, protected auth decap
        yield mk_case(fc0=0x80, fc1=0x83, mesh=1) # mgmt with 4-addr+HTC+mesh
        yield mk_case(fc0=0x00, fc1=0x00, addr2=mcast) # mcast addr2 -> drop
        yield mk_case(fc0=0xb0, fc1=0x40, n763=0, vap164=0) # protected auth, privacy=0 -> drop
        yield mk_case(fc0=0xb0, fc1=0x40, n763=0, vap164=0x10, cdec=0) # protected auth, cdec=0 -> drop
        yield mk_case(fc0=0xb0, fc1=0x40, n763=0, vap164=0x10, cdec=arena+0x1f00) # protected auth, cdec!=0 -> clear bit 6 -> hostap_recv_mgmt
        yield mk_case(fc0=0xb0, fc1=0x40, n763=1) # n763!=0 -> hostap_recv_mgmt
        yield mk_case(fc0=0x00, fc1=0x00, nret1=node, addr3=other) # addr3 mismatch -> drop
        # Data path (.L862): 4-addr/QoS/HTC, rx_len<hdrlen, s7!=1, aid==0 (node==bss / node!=bss sm=0/1), pwrsave toggle, reorder!=0, fc0=0xc8 (QoS null)
        yield mk_case(fc0=0xc8, fc1=0x01, n12=0x11, reord=1) # QoS null, pwrsave toggle, reorder!=0
        yield mk_case(fc0=0x88, fc1=0x83, rx_len=24) # data len < hdrlen
        yield mk_case(fc0=0x08, fc1=0x02) # s7!=1
        yield mk_case(fc0=0x08, fc1=0x01, n38=0, nret1=bss) # aid==0, node==bss
        yield mk_case(fc0=0x08, fc1=0x01, n38=0, nret1=node, sm=0) # aid==0, node!=bss, sm=0
        yield mk_case(fc0=0x08, fc1=0x01, n38=0, nret1=node, sm=1) # aid==0, node!=bss, sm=1
        # Type=12 (invalid type) -> .L850 bnez s1 -> drop; also protected type=12 (0x75a) & data s7=0 (0x75e)
        yield mk_case(fc0=0x0c, fc1=0x00)
        yield mk_case(fc0=0x0c, fc1=0x40)
        yield mk_case(fc0=0x08, fc1=0x00)
        # Probe req (0x2a0, 0x2de), plain mgmt (0x4b6, 0x4bc, 0x4c2), protected deauth (0x4c8), action non-126/127 (0x338), dup/non-retry (0x510, 0x51a)
        yield mk_case(fc0=0x40, fc1=0x00, addr3=ap_mac)
        yield mk_case(fc0=0x00, fc1=0x00, addr2=other, addr3=ap_mac, n246=0, tid=17)
        yield mk_case(fc0=0x00, fc1=0x00, addr2=other, addr3=ap_mac, nret1=0, nret2=bss, n246=0, tid=17)
        yield mk_case(fc0=0xc0, fc1=0x40, n763=0)
        yield mk_case(fc0=0xc0, fc1=0x40, n763=1)
        yield mk_case(fc0=0xd0, fc1=0x00, body=bytes([5, 0, 0, 0]) + b"\x00"*12)

        # Descriptor and length boundaries: the A-MPDU shortcut is bit 5,
        # receive length is the low 12 bits, and 16/23/24 are distinct edges.
        yield mk_case(ex_flg=1, fc0=0x08, fc1=0x01)
        yield mk_case(rx_len=16, fc0=0x00, fc1=0x00)
        yield mk_case(rx_len=23, fc0=0x00, fc1=0x00)
        yield mk_case(rx_len=24, fc0=0x00, fc1=0x00)
        yield mk_case(rx_len=41, fc0=0x08, fc1=0x01)

        # The receive-status byte accepts only 0 and 245.  Exercise both
        # neighbors with and without an existing station node.
        for status in (244, 246):
            yield mk_case(fc0=0xb4, fc1=0x00, nret1=0, nret2=bss, rx47=status)
            yield mk_case(fc0=0x08, fc1=0x01, nret1=node, rx47=status)
        yield mk_case(fc0=0xb4, fc1=0x00, nret1=0, nret2=bss, rx47=1,
                      extra_writes=[(rxhdr + 46, b"\xf5"), (rxhdr + 48, b"\xf5")])
        yield mk_case(fc0=0x08, fc1=0x01, nret1=node, rx47=1,
                      extra_writes=[(rxhdr + 46, b"\xf5"), (rxhdr + 48, b"\xf5")])

        # RSSI rate-control refresh is strictly more than 100000 timer ticks.
        yield mk_case(fc0=0x08, fc1=0x01, m336=100000)
        yield mk_case(fc0=0x08, fc1=0x01, m336=99999)

        # Management frames clear auth_pending except Authentication itself.
        # Retry/sequence matches expose the auth-specific duplicate exception,
        # the interface-node comparison, and the no-node check_duplicate=0 path.
        yield mk_case(fc0=0x00, fc1=0x00, n310=1, tid=17)
        yield mk_case(fc0=0xb0, fc1=0x08, nret1=node, n310=0, n246=0, tid=17)
        yield mk_case(fc0=0xb0, fc1=0x08, nret1=node, n310=0, n246=0, tid=17,
                      extra_writes=[(vap - 236, pack("<I", node))])
        yield mk_case(fc0=0xb0, fc1=0x08, nret1=node, n310=1, n246=0, tid=17)
        yield mk_case(fc0=0x00, fc1=0x08, nret1=0, nret2=bss, n246=0, tid=17,
                      extra_writes=[(bss + 210 + 2 * 17, pack("<H", 0x0100)),
                                    (bss + 246 + 17, b"\x00")])
        yield mk_case(fc0=0x00, fc1=0x01, nret1=node, n246=0, tid=17)

        # Address comparisons are six bytes.  Each frame differs only in the
        # last byte from broadcast or the local AP address.
        near_bcast = b"\xff\xff\xff\xff\xff\xfe"
        near_ap = b"\xaa\xbb\xcc\xdd\xee\x03"
        yield mk_case(fc0=0x00, fc1=0x00, addr3=near_bcast, nret1=0, nret2=bss)
        yield mk_case(fc0=0x00, fc1=0x00, addr3=near_ap, nret1=0, nret2=bss)
        yield mk_case(fc0=0x00, fc1=0x00, addr3=near_ap, nret1=node)
        yield mk_case(fc0=0x00, fc1=0x00, addr3=near_bcast, nret1=node)
        yield mk_case(fc0=0x40, fc1=0x00, addr3=other, nret1=0, nret2=bss,
                      extra_writes=[(vap + 304, b"\x5a")])
        yield mk_case(fc0=0x40, fc1=0x00, addr3=other, nret1=node,
                      extra_writes=[(vap + 304, b"\x5a")])

        # Vendor action category, body-size, and OUI boundaries.  A fourth
        # byte after the three-byte OUI is deliberately nonzero.
        yield mk_case(fc0=0xd0, fc1=0x00,
                      body=bytes([125, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, rx_len=28,
                      body=bytes([125, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, rx_len=28,
                      body=bytes([126, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00,
                      body=bytes([127, 0x18, 0xfe, 0x00]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00,
                      body=bytes([127, 0x18, 0xfe, 0x34, 1]) + b"\x00"*11)
        yield mk_case(fc0=0xd0, fc1=0x00, rx_len=31,
                      body=bytes([127, 0x18, 0xfe, 0x34]) + b"\x00"*12)
        yield mk_case(fc0=0xd0, fc1=0x00, rx_len=32,
                      body=bytes([127, 0x18, 0xfe, 0x34]) + b"\x00"*12)

        # Exact data header length, four-address QoS-byte position, and the
        # A-MSDU-present bit.  Keep decapsulation successful so each value is
        # consumed rather than hidden behind the earlier NULL return.
        yield mk_case(fc0=0x88, fc1=0x81, rx_len=30, dec=eb, n12=1,
                      body=b"\x80" + b"\x00"*15, amsdu=0)
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x03, dec=eb, n12=1,
                      body=b"\x00"*6 + b"\x80" + b"\x00"*9, amsdu=0)
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x03, dec=eb, n12=1,
                      body=b"\x00"*5 + b"\x80\x00\x00" + b"\x00"*8)
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x03, dec=eb, n12=1,
                      body=b"\x00"*7 + b"\x80" + b"\x00"*8)
        yield mk_case(ex_flg=32, fc0=0x88, fc1=0x03, dec=eb, n12=1,
                      body=b"\x00"*6 + b"\x01" + b"\x00"*9, amsdu=0)
        yield mk_case(fc0=0x08, fc1=0x01, n12=0)
        yield mk_case(ex_flg=32, fc0=0x08, fc1=0x41, vap164=1, n12=1)

        # The OUI-length controls must also make the skipped sequence update
        # visible on the selected node, not just on the broadcast node.
        yield mk_case(fc0=0xd0, fc1=0x00,
                      body=bytes([127, 0x18, 0xfe, 0x34, 1]) + b"\x00"*11,
                      extra_writes=[(node + 210 + 2 * 17, pack("<H", 0x7777)),
                                    (node + 246 + 17, b"\x01")])

        # Make the antenna metadata load's byte alignment visible even when
        # the node arena contains a nonzero sentinel beforehand.
        yield mk_case(fc0=0x00, fc1=0x00, extra_writes=[
            (rxhdr + 28, pack("<II", 0x80000000, 0)), (node + 696, b"\x55"),
        ])
        return
    if name == "hostap_recv_mgmt":
        vap, bss, node, eb, inner, hdr, extra, wpa_fn, iav_k, ie_buf = (
            arena + 0x1000, arena + 0x1280, arena + 0x1500, arena + 0x1900,
            arena + 0x1980, arena + 0x1a00, arena + 0x1d00, arena + 0x1d40,
            arena + 0x1e00, arena + 0x1f00,
        )
        mesh_fn = arena + 0x3b00
        ap_mac = b"\xaa\xbb\xcc\xdd\xee\x02"
        bcast = b"\xff\xff\xff\xff\xff\xff"
        sta_mac = b"\x11\x22\x33\x44\x55\x66"
        misc_nvs = arena + 0x2000
        def mk_mgmt(sub=0x40, fc1=0x00, addr1=ap_mac, addr2=sta_mac, addr3=ap_mac,
                    body=b"", node_p=node, vap152=5, vap164=0x2000, vap168=0, vap176=0,
                    vap322=6, vap324=0x1000000, vap553=1, vap556=1, vap558=1,
                    ic28=0, ic116=0, ic156=0, ic200=0, ic672=1, ic684=1, ic692=0,
                    n12=0x01, n38=1, n348=0x4000, n762=1, n763=1, n764=0, n932=1, n950=1,
                    nvs1012=0, nvs1013=0, nvs1348=0, nvs1349=0, misc8=2,
                    nret1=node, nret2=bss, nalloc=node, find_ie=0, m_assoc=0,
                    iav=0, hwdecr=0, off_in=0, off_rx=0, ccmp_r=0, espnow_r=0,
                    m8=0, m32=0, m36=0, m76=0, m104=0, emfr=0, nesp=0, ic692r=0,
                    evmask=0, wpa80_p=w21.cb_addr("wpa_80_cb"), wpa80_r=0,
                    qm=0, addm=0, sm=1, htop=1, srates=48, lronly=0, rob=0,
                    sta_same=0, b_len=None, extra_writes=()):
            frm = bytes([sub, fc1, 0, 0]) + addr1 + addr2 + addr3 + b"\x00\x00" + body
            eb_len = len(body) if b_len is None else b_len
            return case((node_p, eb, sub, -45, 11), [
                *base_osi,
                (arena + 0x3d20, bcast), (arena + 0x3f40 + 4, pack("<II", 8, 8)),
                (arena + 0x84c, pack("<I", misc_nvs)), (misc_nvs + 8, pack("<I", misc8)),
                (ic + 16, pack("<II", vap if sta_same else arena + 0x1080, vap)),
                (ic + 28, pack("<I", ic28)), (ic + 116, pack("<I", ic116)),
                (ic + 156, pack("<I", ic156)), (ic + 200, pack("<II", ic200, 0x1111)),
                (ic + 436, pack("<I", wpa_fn)), (ic + 672, bytes([ic672])),
                (ic + 684, pack("<I", ic684)), (ic + 692, pack("<II", ic692, 0x2222)),
                (wpa_fn + 80, pack("<I", wpa80_p)),
                (mesh_fn + 8, pack("<I", w21.cb_addr("mesh_8_cb"))),
                (mesh_fn + 24, pack("<I", w21.cb_addr("mesh_24_cb"))),
                (mesh_fn + 32, pack("<I", w21.cb_addr("mesh_32_cb"))),
                (mesh_fn + 36, pack("<I", w21.cb_addr("mesh_36_cb"))),
                (mesh_fn + 76, pack("<I", w21.cb_addr("mesh_76_cb"))),
                (mesh_fn + 104, pack("<I", w21.cb_addr("mesh_104_cb"))),
                (vap + 152, pack("<I", vap152)), (vap + 164, pack("<IB", vap164, vap168)),
                (vap + 176, pack("<I", vap176)), (vap + 236, pack("<I", bss)),
                (vap + 322, bytes([vap322, 0])), (vap + 324, pack("<I", vap324)),
                (vap + 553, bytes([vap553, 0, 0, vap556, 0, vap558])),
                (bss + 0, pack("<I", vap)), (bss + 762, bytes([n762])),
                (node + 0, pack("<I", vap)), (node + 4, sta_mac), (node + 12, pack("<I", n12)),
                (node + 38, pack("<H", n38)), (node + 308, bytes([0])),
                (node + 348, pack("<H", n348)), (node + 762, bytes([n762, n763, n764])),
                (node + 932, bytes([n932])), (node + 950, bytes([n950])),
                (node + 968, pack("<IB", 0, 0)),
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", eb_len)), (eb + 44, pack("<I", extra)),
                (inner + 4, pack("<I", hdr)), (extra + 4, pack("<IB", 0x5566, 6)), (hdr, frm),
                (nvs + 872, pack("<I", 4) + b"TEST"), (nvs + 1012, bytes([nvs1012, nvs1013])),
                (nvs + 1348, bytes([nvs1348, nvs1349])),
                (iav_k + 185, bytes([0])), (arena + 0x890, pack("<I", 0x12345678)),
                (w21.NODE_SEARCH_CNT, pack("<I", 0)),
                (w21.NODE_SEARCH_RET, pack("<I", nret1)), (w21.NODE_SEARCH_RET2, pack("<I", nret2)),
                (w21.NODE_ALLOC_RET, pack("<I", nalloc)), (w21.FIND_IE_RET, pack("<I", find_ie)),
                (w21.MESH_ASSOC_RET, pack("<I", m_assoc)), (w21.IAV_KEY_RET, pack("<I", iav)),
                (w21.HWDECR_RET, pack("<I", hwdecr)), (w21.OFFCHAN_IN_RET, pack("<I", off_in)),
                (w21.OFFCHAN_RX_RET, pack("<I", off_rx)), (w21.CCMP_DEC_RET, pack("<I", ccmp_r)),
                (w21.ESPNOW_DEC_RET, pack("<I", espnow_r)),
                (w21.MESH8_RET, pack("<I", m8)), (w21.MESH32_RET, pack("<I", m32)),
                (w21.MESH36_RET, pack("<I", m36)), (w21.MESH76_RET, pack("<I", m76)),
                (w21.MESH104_RET, pack("<I", m104)), (w21.ESP_MFR_RET, pack("<I", emfr)),
                (w21.NON_ESP_RET, pack("<I", nesp)), (w21.IC692_RET, pack("<I", ic692r)),
                (w21.EV_MASK_RET, pack("<I", evmask)), (w21.WPA80_RET, pack("<I", wpa80_r)),
                (w21.QUERY_MAC_RET, pack("<I", qm)), (w21.ADD_MAC_RET, pack("<I", addm)),
                (w21.SEND_MGMT_RET, pack("<I", sm)), (w21.HT_OP_RET, pack("<I", htop)),
                (w21.SETUP_RATES_RET, pack("<I", srates)), (w21.LR_ONLY_RET, pack("<I", lronly)),
                (w21.ROBUST_CAT_RET, pack("<I", rob)),
                *extra_writes,
            ])
        # 1) Unknown subtypes, Beacon (0x80), ProbeResp (0x50)
        yield mk_mgmt(sub=0x10)
        yield mk_mgmt(sub=0x60)
        yield mk_mgmt(sub=0xe0)
        yield mk_mgmt(sub=0x50, ic28=0)
        yield mk_mgmt(sub=0x50, ic28=1)
        yield mk_mgmt(sub=0x50, ic28=0x80)
        yield mk_mgmt(sub=0x80, ic28=0)
        yield mk_mgmt(sub=0x90, sta_same=1)
        # 2) Probe Req (0x40): vap152!=5, IE loop (truncated, SSID, rates, ext_rates, DS, vendor mesh/esp/non-esp, other), validations, hidden, event_mask, mesh probe filter, 11b-only rates
        yield mk_mgmt(sub=0x40, vap152=1)
        yield mk_mgmt(sub=0x40, body=b"\x00\x05AB") # truncated IE
        # Full valid Probe Req with SSID="TEST", rates(11b), DS(ch=6), vendor(mesh/esp/non-esp), other IE(99)
        ies_base = b"\x00\x04TEST" + b"\x01\x02\x82\x84" + b"\x03\x01\x06" + b"\x63\x01\x00"
        yield mk_mgmt(sub=0x40, body=ies_base + b"\x32\x01\x0c", evmask=0) # ext_rates present, evmask=0
        yield mk_mgmt(sub=0x40, body=ies_base, evmask=1) # no ext_rates, all 11b rates -> a2=1
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST\x01\x02\x82\x24") # rate > 22 -> a2=0
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST\x01\x02\x82\x06") # rate bit not in 0x400814 -> a2=0
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST") # missing rates
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST\x01\x10" + b"\x02"*16) # rates > 15
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST\x01\x08" + b"\x02"*8 + b"\x32\x09" + b"\x02"*9) # rates+xrates > 15
        yield mk_mgmt(sub=0x40, body=b"\x01\x02\x82\x84") # missing SSID
        yield mk_mgmt(sub=0x40, body=b"\x00\x21" + b"A"*33 + b"\x01\x02\x82\x84") # SSID > 32
        yield mk_mgmt(sub=0x40, body=b"\x00\x04TEST\x01\x02\x82\x84\x03\x01\x0b") # DS chan mismatch
        yield mk_mgmt(sub=0x40, body=b"\x00\x00\x01\x02\x82\x84", nvs1013=1) # hidden + wildcard SSID -> drop
        yield mk_mgmt(sub=0x40, body=b"\x00\x03BAD\x01\x02\x82\x84", nvs1013=1) # SSID len mismatch
        yield mk_mgmt(sub=0x40, body=b"\x00\x04BAD!\x01\x02\x82\x84", nvs1013=1) # SSID bytes mismatch
        yield mk_mgmt(sub=0x40, body=b"\x00\x00\x01\x02\x82\x84", ic28=0x8000000) # ic28&0x8000000 + wildcard -> drop
        # Vendor IE in Probe Req: mesh (m76=0/1, m8=0/1, m36=0/1, addr3=bcast/other), esp_mfr (ic156=0/cb), non_esp (ic200=0/cb, ic692=0/cb, ic692r=0/1)
        vnd = b"\xdd\x0a\x18\xfe\x34\xdd\x00\x00\x00\x00\x00\x00"
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, ic116=1, m76=1, m8=0, m36=0, addr3=bcast)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, ic116=1, m76=1, m8=0, m36=0, addr3=ap_mac)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, ic116=1, m76=1, m8=0, m36=1)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, ic116=1, m76=1, m8=1)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, ic116=1, m76=0, emfr=1, ic156=w21.cb_addr("ic_156_cb"))
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, emfr=1, ic156=0)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, nesp=1, ic200=w21.cb_addr("ic_200_cb"), ic692=w21.cb_addr("ic_692_cb"), ic692r=1)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, nesp=1, ic200=0, ic692=w21.cb_addr("ic_692_cb"), ic692r=0)
        yield mk_mgmt(sub=0x40, body=ies_base + vnd, nesp=0)
        # 3) Auth (0xb0): vap152!=5, bssid!=ap_mac, len<=5, ic28&0x4000000, alg=0 (mesh/non-mesh/open), alg=3 (SAE), alg=2 (ignored)
        yield mk_mgmt(sub=0xb0, vap152=1)
        yield mk_mgmt(sub=0xb0, addr3=bcast)
        yield mk_mgmt(sub=0xb0, body=b"\x00"*4)
        yield mk_mgmt(sub=0xb0, body=b"\x00"*6, ic28=0x4000000)
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 2, 1, 0)) # alg=2 ignored
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\x00\x00", ic116=1, n762=0) # alg=0, mesh=1, non-vendor, n762=0
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\x00\x00", ic116=1, n762=1) # alg=0, mesh=1, n762=1 -> auth_open
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\xdd\x04\x18\xfe\x34\x01", m_assoc=1, ic116=0) # mesh assoc when mesh=0 -> deauth 105
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\xdd\x04\x18\xfe\x34\x01", m_assoc=0, ic116=0) # non-mesh open -> auth_open
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\xdd\x04\x18\xfe\x34\x01", m_assoc=1, ic116=1, m8=1) # mesh_8!=0 -> deauth 107
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\xdd\x04\x18\xfe\x34\x01", m_assoc=1, ic116=1, m8=0, m32=12) # mesh_32!=0 -> deauth 12
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0) + b"\xdd\x04\x18\xfe\x34\x01", m_assoc=1, ic116=1, m8=0, m32=0) # mesh_32==0 -> auth_open
        # SAE (alg=3): dup retry (fc1=8, nret1=0/node, n932=1/2), vap168=1/2 (vap176=0/non-0), authmode check, search=0 (seq=2, alloc=0/non-0), search!=0 (seq=1/2, n12&1=0/1), wpa80=0/cb (ret=0/1), seq=3
        sae1 = pack("<HHH", 3, 1, 0) + b"\x01\x02"
        sae2 = pack("<HHH", 3, 2, 0) + b"\x01\x02"
        sae3 = pack("<HHH", 3, 3, 0) + b"\x01\x02"
        yield mk_mgmt(sub=0xb0, fc1=0x08, body=sae1, nret1=node, n932=1) # dup SAE
        yield mk_mgmt(sub=0xb0, fc1=0x08, body=sae1, nret1=0, vap168=1, vap176=0)
        yield mk_mgmt(sub=0xb0, fc1=0x08, body=sae1, nret1=node, n932=2, vap168=2, vap176=arena+0x2100)
        yield mk_mgmt(sub=0xb0, body=sae1, nvs1012=0, nvs1348=0) # wrong authmode
        yield mk_mgmt(sub=0xb0, body=sae1, nvs1012=0, nvs1348=1, nret1=0, nalloc=0) # wpa3 compat, alloc=0
        yield mk_mgmt(sub=0xb0, body=sae2, nvs1012=6, nret1=0) # search=0, seq=2 -> drop
        yield mk_mgmt(sub=0xb0, body=sae1, nvs1012=6, nret1=0, nalloc=node, wpa80_p=0) # alloc!=0, seq=1, wpa80=0
        yield mk_mgmt(sub=0xb0, body=sae1, nvs1012=6, nret1=node, n12=1, wpa80_r=1) # reauth, wpa80!=0 -> leave
        yield mk_mgmt(sub=0xb0, body=sae1, nvs1012=6, nret1=node, n12=0, wpa80_r=0) # n12&1==0, wpa80=0
        yield mk_mgmt(sub=0xb0, body=sae2, nvs1012=6, nret1=node, wpa80_p=0) # seq=2, wpa80=0
        yield mk_mgmt(sub=0xb0, body=sae2, nvs1012=6, nret1=node, wpa80_r=0) # seq=2, wpa80 ok
        yield mk_mgmt(sub=0xb0, body=sae3, nvs1012=6, nret1=node) # seq=3 -> drop
        # 4) Assoc (0x00) & Reassoc (0x20):
        # Setup SSID IE in ie_buf for find_ie
        ie_ok = b"\x00\x04TEST"
        yield mk_mgmt(sub=0x00, vap152=1)
        yield mk_mgmt(sub=0x00, addr3=bcast)
        yield mk_mgmt(sub=0x00, body=b"\x00"*2) # len<=3
        yield mk_mgmt(sub=0x20, body=b"\x00"*8) # reassoc len<=9
        yield mk_mgmt(sub=0x00, body=b"\x00"*8, find_ie=0) # no SSID IE
        # SSID len>32, len==0, len!=4, bytes!=TEST
        for bad_ie in (b"\x00\x21" + b"A"*33, b"\x00\x03BAD", b"\x00\x04BAD!"):
            yield mk_mgmt(sub=0x00, body=b"\x00"*8, find_ie=ie_buf, extra_writes=[(ie_buf, bad_ie)])
        # search==0 on assoc (deauth 9) vs reassoc (continues!)
        yield mk_mgmt(sub=0x00, body=b"\x00"*8, find_ie=ie_buf, nret1=0, extra_writes=[(ie_buf, b"\x00\x00")])
        # n12 & 0x2000000 (processing other assoc req)
        yield mk_mgmt(sub=0x00, body=b"\x00"*8, find_ie=ie_buf, n12=0x2000000, extra_writes=[(ie_buf, ie_ok)])
        # Already connected with PMF (n12&0x1000001==1): n764=0 (qm=0 sm=0/1 addm=0/1, qm=1) & n764=1 (qm=0 sm=0/1 addm=0/1, qm=1)
        for n764_v, qm_v, addm_v, sm_v in (
            (0, 0, 0, 1), (0, 0, 1, 1), (0, 0, 0, 0), (0, 1, 0, 0),
            (1, 0, 0, 1), (1, 0, 1, 1), (1, 0, 0, 0), (1, 1, 0, 0),
        ):
            yield mk_mgmt(sub=0x00, body=b"\x00"*8, find_ie=ie_buf, n12=1, n763=1, n38=1,
                          n764=n764_v, qm=qm_v, addm=addm_v, sm=sm_v, extra_writes=[(ie_buf, ie_ok)])
        # .L799 cleanup path (n12 & 0x1000001 == 0x1000001): n348&0x4000 (vap558=1/2, vap324=0/0x1000000), n12&64 (0/64), n950=0/1, vap556=0/1, htop=0/1
        for n348_v, v558, v324, n12_v, n950_v, v556, htop_v in (
            (0x4000, 1, 0x1000000, 0x1000041, 0, 0, 1),
            (0x4000, 2, 0, 0x1000001, 1, 1, 0),
            (0x4000, 1, 0, 0x1000001, 1, 0, 0),
            (0, 1, 0, 0x1000001, 0, 0, 0),
        ):
            yield mk_mgmt(sub=0x00, body=b"\x00"*4, find_ie=ie_buf, n12=n12_v, n763=1, n38=1,
                          n348=n348_v, vap558=v558, vap324=v324, n950=n950_v, vap556=v556, htop=htop_v,
                          extra_writes=[(ie_buf, ie_ok)])
        # Assoc/Reassoc IE loop + tail:
        rsn_ok = b"\x30\x04\x01\x00\x00\x00"
        rsn_big = b"\x30\x40" + b"\x00"*64
        ht_ok = b"\x2d\x1a" + b"\x00"*26
        ht_short = b"\x2d\x04\x00\x00\x00\x00"
        rates_ok = b"\x01\x02\x82\x84"
        xrates_ok = b"\x32\x01\x0c"
        idle_ok = b"\x5a\x03\x10\x00\x00"
        idle_short = b"\x5a\x02\x10\x00"
        ie244 = b"\xf4\x02\xaa\xbb"
        ext_dh_ok = b"\xff\x23\x20" + b"\x11"*34
        ext_dh_short = b"\xff\x04\x20\x00\x00\x00"
        ext_unk = b"\xff\x02\x21\x00"
        ext_zero = b"\xff\x00"
        wpa_ok = b"\xdd\x04\x00\x50\xf2\x01"
        wpa_big = b"\xdd\x40\x00\x50\xf2\x01" + b"\x00"*60
        vnd_2c = b"\xdd\x04\x50\x6f\x9a\x2c"
        wmm_ok = b"\xdd\x07\x00\x50\xf2\x02\x00\x01\x00"
        wmm_bad = b"\xdd\x07\x00\x50\xf2\x02\x01\x01\x00"
        wps_ok = b"\xdd\x04\x00\x50\xf2\x04"
        wps_big = b"\xdd\x40\x00\x50\xf2\x04" + b"\x00"*60
        lr_ie = b"\xdd\x06\x18\xfe\x34\x07\x00\x00"
        vnd_short = b"\xdd\x02\x18\xfe"
        vnd_other = b"\xdd\x08\x18\xfe\x34\xdd\x00\x00\x00\x00"
        # Full assoc with HT + WMM + RSN + DH + LR + idle + 244 + OWE authmode=9
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok + xrates_ok + ht_ok + rsn_ok + idle_ok + ie244 + ext_dh_ok + wmm_ok + vnd_2c + lr_ie,
                      find_ie=ie_buf, n763=0, nvs1012=9, nvs1349=1, ic28=32, srates=48, htop=1, extra_writes=[(ie_buf, ie_ok)])
        # Reassoc (sub=0x20, offset 34) with no HT (n950=0), OWE missing DH, lronly=1, vap164=0 (clear bit 1)
        yield mk_mgmt(sub=0x20, body=b"\x00"*10 + rates_ok + rsn_ok + ext_dh_short + ext_unk + ext_zero + idle_short + wpa_ok + wps_ok + b"\x63\x01\x00",
                      find_ie=ie_buf, n763=0, n950=0, nvs1012=9, nvs1349=1, vap164=0, lronly=1, htop=0, extra_writes=[(ie_buf, ie_ok)])
        # OWE missing RSN, n950=1, node==bss, srates<0, srates<=47 with ic28&32, ht_short, rsn_big, wpa_big, wps_big
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok + rsn_big + wpa_big + wps_big + wmm_bad + vnd_short,
                      find_ie=ie_buf, n763=0, nvs1012=9, nvs1349=1, n950=1, extra_writes=[(ie_buf, ie_ok)])
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, find_ie=ie_buf, n763=0, nvs1012=9, nvs1349=1, extra_writes=[(ie_buf, ie_ok)])
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, find_ie=ie_buf, n763=0, nvs1012=9, nvs1349=0, extra_writes=[(ie_buf, ie_ok)])
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, node_p=bss, find_ie=ie_buf, n763=0, srates=40, ic28=32, extra_writes=[(ie_buf, ie_ok)])
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, node_p=bss, find_ie=ie_buf, n763=0, srates=0xffffffff, extra_writes=[(ie_buf, ie_ok)])
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok + ht_short, find_ie=ie_buf, n763=0, extra_writes=[(ie_buf, ie_ok)])
        # Assoc rates/xrates validation failures & truncated IE
        for bad_body in (
            b"\x00"*4 + b"\x01\x05AB",
            b"\x00"*4,
            b"\x00"*4 + b"\x01\x10" + b"\x02"*16,
            b"\x00"*4 + b"\x01\x08" + b"\x02"*8 + b"\x32\x09" + b"\x02"*9,
        ):
            yield mk_mgmt(sub=0x00, body=bad_body, find_ie=ie_buf, n763=0, extra_writes=[(ie_buf, ie_ok)])
        # Assoc vendor IE: mesh (m8=0/1, m76=0/1, m104=0/1, m32=0/12 sm=0/1), esp_mfr (ic156=0/cb), non_esp (ic200=0/cb, ic692=0/cb, ic692r=0/1), misc8!=2, ic684=0
        for (m_on, m8v, m76v, m104v, m32v, smv, emv, i156, nev, i200, i692, i692r, m8nvs, i684) in (
            (1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 1, 12, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 1, 1, w21.cb_addr("ic_156_cb"), 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 1, 0, 0, 1, w21.cb_addr("ic_200_cb"), w21.cb_addr("ic_692_cb"), 1, 0, 0),
            (0, 0, 0, 0, 0, 1, 0, 0, 1, 0, w21.cb_addr("ic_692_cb"), 0, 0, 0),
            (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 2, 1),
        ):
            yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok + vnd_other, find_ie=ie_buf, n763=0,
                          ic116=m_on, m8=m8v, m76=m76v, m104=m104v, m32=m32v, sm=smv,
                          emfr=emv, ic156=i156, nesp=nev, ic200=i200, ic692=i692, ic692r=i692r,
                          misc8=m8nvs, ic684=i684, extra_writes=[(ie_buf, ie_ok)])
        # 5) Deauth (0xc0) & Disassoc (0xa0): vap152!=5, addr1!=ap_mac, PMF (unprotected drop, protected ccmp ok/fail, n12&1==0, n763==0), short len, ic672=0/1
        yield mk_mgmt(sub=0xc0, vap152=1)
        yield mk_mgmt(sub=0xc0, addr1=bcast)
        yield mk_mgmt(sub=0xc0, fc1=0x00, body=b"\x03\x00", n763=1, n12=1) # unprotected PMF -> drop
        yield mk_mgmt(sub=0xc0, fc1=0x40, body=b"\x03\x00", n763=1, n12=1, ccmp_r=1) # ccmp fail -> drop
        yield mk_mgmt(sub=0xc0, fc1=0x40, body=b"\x03\x00", n763=1, n12=1, ccmp_r=0, ic672=1) # ccmp ok + ic672=1 -> send_deauth_no_bss
        yield mk_mgmt(sub=0xc0, fc1=0x40, body=b"\x03\x00", n763=1, n12=1, ccmp_r=0, ic672=0) # ccmp ok + ic672=0
        yield mk_mgmt(sub=0xa0, fc1=0x00, body=b"\x03\x00", n763=1, n12=0) # n12&1==0 -> s3=0
        yield mk_mgmt(sub=0xa0, fc1=0x00, body=b"\x03", n763=0) # len<=1 -> drop
        yield mk_mgmt(sub=0xa0, fc1=0x00, body=b"\x03\x00", n763=0, b_len=2) # normal disassoc
        # Also vap != g_ic[20] on deauth
        yield mk_mgmt(sub=0xc0, body=b"\x03\x00", n763=1, extra_writes=[(ic + 20, pack("<I", arena + 0x1080))])
        # 6) Action (0xd0): unprotected (rob=0, rob=1 node==bss, rob=1 n763=0, rob=1 n763=1),
        #    protected (fc1&3!=0, iav=0, key_idx mismatch, hwdecr=1, hwdecr=0 espnow ok/fail, ccmp n763=0/n12=0/ccmp ok/fail),
        #    offchan_in_progress=0/1 (offchan_rx=0/1)
        yield mk_mgmt(sub=0xd0, fc1=0x00, body=b"\x05\x00", rob=0, off_in=0)
        yield mk_mgmt(sub=0xd0, fc1=0x00, body=b"\x05\x00", rob=1, node_p=bss)
        yield mk_mgmt(sub=0xd0, fc1=0x00, body=b"\x05\x00", rob=1, n763=0, off_in=1, off_rx=0)
        yield mk_mgmt(sub=0xd0, fc1=0x00, body=b"\x05\x00", rob=1, n763=0, off_in=1, off_rx=1)
        yield mk_mgmt(sub=0xd0, fc1=0x00, body=b"\x05\x00", rob=1, n763=1)
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\x00\x00\x00", iav=iav_k, hwdecr=1)
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\x00\x00\x00", iav=iav_k, hwdecr=0, espnow_r=0)
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\x00\x00\x00", iav=iav_k, hwdecr=0, espnow_r=1)
        yield mk_mgmt(sub=0xd0, fc1=0x41, body=b"\x00\x00\x00\x00", iav=iav_k, n763=0) # fc1&3!=0, n763=0
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\x00", iav=0, n763=1, n12=0) # iav=0, n12=0
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\xc0", iav=iav_k, n763=1, n12=1, ccmp_r=0) # key_idx mismatch -> ccmp ok
        yield mk_mgmt(sub=0xd0, fc1=0x40, body=b"\x00\x00\x00\xc0", iav=iav_k, n763=1, n12=1, ccmp_r=1) # ccmp fail
        # Extra edge cases for remaining branches in hostap_recv_mgmt
        yield mk_mgmt(sub=0x90) # 0x1ca
        yield mk_mgmt(sub=0xb0, body=pack("<HHH", 0, 1, 0)) # 0x222 (len<=7)
        yield mk_mgmt(sub=0x40, body=ies_base + b"\x02\x01\x00" + vnd, nesp=1, ic200=0, ic692=0, ic28=0x8000000) # 0x42c, 0x4c4, 0x4ee
        yield mk_mgmt(sub=0x20, body=b"\x00"*10 + rates_ok, find_ie=ie_buf, nret1=0, n763=0, extra_writes=[(ie_buf, ie_ok)]) # 0x170
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, find_ie=ie_buf, n763=1, n38=0, extra_writes=[(ie_buf, ie_ok)]) # 0x930
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, find_ie=ie_buf, n763=1, n38=1, n12=0, extra_writes=[(ie_buf, ie_ok)]) # 0xa46
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok + b"\x14\x01\x00\x37\x01\x00" + vnd_other + rsn_ok,
                      find_ie=ie_buf, n763=0, nesp=1, ic200=0, ic692=0, nvs1012=9, nvs1349=1,
                      extra_writes=[(ie_buf, ie_ok), (node + 968, pack("<IB", arena + 0x2100, 0))]) # 0xc32, 0xc90, 0xf14, 0x10a8
        yield mk_mgmt(sub=0x00, body=b"\x00"*4 + rates_ok, node_p=bss, find_ie=ie_buf, n763=0, srates=48, extra_writes=[(ie_buf, ie_ok)]) # 0x1026
        return
    return FALLTHROUGH
