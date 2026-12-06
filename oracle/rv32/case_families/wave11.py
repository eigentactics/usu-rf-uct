# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave11', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    sta_vap = arena + 0x1000
    ap_vap = arena + 0x1400
    bss = arena + 0x1800
    ni = arena + 0x1c00
    eb = arena + 0x2000
    cb = arena + 0x2100
    frm = arena + 0x2200
    osi = arena + 0x2400
    lock = arena + 0x2600
    n8 = arena + 0x2700
    osi_writes = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", lock)),
        (arena + 0x848, pack("<I", n8)),
        (osi + 84, pack("<I", wave11_callbacks.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", wave11_callbacks.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", wave11_callbacks.cb_addr("osi_free_cb"))),
        (osi + 228, pack("<I", wave11_callbacks.cb_addr("osi_timer_disarm_cb"))),
        (osi + 232, pack("<I", wave11_callbacks.cb_addr("osi_timer_done_cb"))),
        (osi + 372, pack("<I", wave11_callbacks.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "ieee80211_send_sa_query":
        # alloc fail
        yield case((ni, 0, 0x1234), [(arena + 0x8c8, pack("<I", 0))])
        # alloc ok across action (0, 1) and mgmt_output return (0, -1)
        for act, out_ret in product((0, 1), (0, 0xffffffff)):
            yield case((ni, act, 0x1234), [
                (arena + 0x8c8, pack("<I", eb)),
                (arena + 0x8cc, pack("<I", frm)),
                (arena + 0x8d0, pack("<I", out_ret)),
                (eb + 44, pack("<I", cb)), (cb, pack("<I", 0x10)),
                (frm, b"\x00" * 8),
            ])
        return
    if name in ("ieee80211_send_sa_query_resp", "ieee80211_send_sa_query_req"):
        arg = arena + 0x2300
        for pmf, flags in ((0, 1), (1, 0), (1, 1)):
            yield case((ni, 8, 0, arg), [(ni + 763, bytes([pmf])), (ni + 12, pack("<I", flags)), (arg, pack("<H", 0x4321))])
        return
    if name == "ieee80211_recv_sa_query_req":
        for pmf, flags in ((0, 1), (1, 0), (1, 1)):
            yield case((ni, eb, frm, frm + 4), [(ni + 763, bytes([pmf])), (ni + 12, pack("<I", flags)), (frm, bytes([8, 0, 0x34, 0x12]))])
        return
    if name == "ieee80211_recv_sa_query_resp":
        # pmf==0, flags&1==0, started==0
        yield case((ni, eb, frm, frm + 4), [*osi_writes, (ni + 763, bytes([0])), (ni + 12, pack("<I", 1))])
        yield case((ni, eb, frm, frm + 4), [*osi_writes, (ni + 763, bytes([1])), (ni + 12, pack("<I", 0))])
        yield case((ni, eb, frm, frm + 4), [*osi_writes, (ni + 763, bytes([1])), (ni + 12, pack("<I", 1)), (ni + 764, bytes([0]))])
        # started==1: IDs below/above/in the accepted window, both MAC-list
        # outcomes, a nonzero high transaction-ID byte, and exact boundaries
        # for delta==0, signed-delta overflow, and id==last_id.
        for tid, last_id, count, qmac in (
            (0x0001, 0x0012, 5, 0),
            (0x0020, 0x0012, 5, 0),
            (0x0010, 0x0012, 5, 0),
            (0x0010, 0x0012, 5, 1),
            (0x1232, 0x1234, 5, 0),
            (0x000e, 0x0012, 5, 0),
            (0x0010, 0x0012, 0x80000001, 0),
            (0x0012, 0x0012, 1, 0),
        ):
            yield case((ni, eb, frm, frm + 4), [
                *osi_writes,
                (arena + 0x8d4, pack("<I", qmac)),
                (ni + 4, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])),
                (ni + 12, pack("<I", 1)),
                (ni + 763, bytes([1, 1])),
                (ni + 766, pack("<HI", last_id, count)),
                (frm, pack("<BBH", 8, 1, tid)),
            ])
        return
    if name == "band2str":
        for b in (0, 1, 2, 5):
            yield case((b,), [])
        return
    if name == "ieee80211_ifattach":
        # Cover sta/ap NULL vs non-NULL, phy_init ok vs fail, phymode 1 vs 3
        for s, a, p_sta, p_ap, m_sta, m_ap in (
            (0, 0, 0, 0, 1, 1),
            (sta_vap, 0, 1, 0, 3, 1),
            (sta_vap, ap_vap, 0, 1, 3, 3),
            (sta_vap, ap_vap, 0, 0, 1, 1),
            (sta_vap, ap_vap, 0, 0, 3, 3),
        ):
            yield case((), [
                (ic + 16, pack("<II", s, a)),
                (ic + 674, bytes([m_ap, 0, m_sta])),
                (arena + 0x8d8, pack("<II", p_sta, p_ap)),
            ])
        return
    if name == "ieee80211_ifdetach":
        yield case((), [])
        return
    if name == "wifi_destroy_softap":
        yield case((), [*osi_writes, (ic + 20, pack("<I", 0))])
        for pm in (1, 3):
            yield case((), [*osi_writes, (ic + 20, pack("<I", ap_vap)), (ap_vap + 236, pack("<I", bss)), (ap_vap + 340, bytes([pm]))])
        return
    if name == "wifi_destroy_sta":
        yield case((), [*osi_writes, (ic + 16, pack("<I", 0))])
        for pm in (1, 3):
            yield case((), [*osi_writes, (ic + 16, pack("<I", sta_vap)), (sta_vap + 232, pack("<I", bss)), (sta_vap + 340, bytes([pm]))])
        return
    if name == "wifi_create_softap":
        # Already exists
        yield case((), [*osi_writes, (ic + 20, pack("<I", ap_vap))])
        # zalloc(580) fail
        yield case((), [*osi_writes, (ic + 20, pack("<I", 0)), (arena + 0x8c0, pack("<II", 0, bss))])
        # zalloc(1008) fail
        yield case((), [*osi_writes, (ic + 20, pack("<I", 0)), (arena + 0x8c0, pack("<II", ap_vap, 0)),
                        (nvs + 1018, bytes([3, 1])), (nvs + 1346, pack("<H", 0x1234)), (arena + 0x8e0, pack("<I", 1))])
        # Both succeed across band (1, 2) and phymode (1, 3)
        for band, pm in product((1, 2), (1, 3)):
            yield case((), [
                *osi_writes,
                (ic + 20, pack("<I", 0)),
                (ic + 675, bytes([pm])),
                (arena + 0x8c0, pack("<II", ap_vap, bss)),
                (arena + 0x8e0, pack("<I", band)),
                (nvs + 1018, bytes([pm, 1])),
                (nvs + 1346, pack("<H", 0x1234)),
            ])
        return
    if name == "wifi_create_sta":
        yield case((), [*osi_writes, (ic + 16, pack("<I", sta_vap))])
        yield case((), [*osi_writes, (ic + 16, pack("<I", 0)), (arena + 0x8c0, pack("<II", 0, bss))])
        yield case((), [*osi_writes, (ic + 16, pack("<I", 0)), (arena + 0x8c0, pack("<II", sta_vap, 0)),
                        (nvs + 156, bytes([3, 1])), (nvs + 1190, pack("<H", 0x5678)), (arena + 0x8e0, pack("<I", 1))])
        for band, pm in product((1, 2), (1, 3)):
            yield case((), [
                *osi_writes,
                (ic + 16, pack("<I", 0)),
                (ic + 677, bytes([pm])),
                (arena + 0x8c0, pack("<II", sta_vap, bss)),
                (arena + 0x8e0, pack("<I", band)),
                (nvs + 156, bytes([pm, 1])),
                (nvs + 1190, pack("<H", 0x5678)),
            ])
        return
    if name == "wifi_mode_set":
        c_ap = wave11_callbacks.cb_addr("n8_create_softap_cb")
        d_ap = wave11_callbacks.cb_addr("n8_destroy_softap_cb")
        for mode, sta_ret, ap_fn, d_fn, ap_ret in (
            (4, 0, c_ap, d_ap, 0),      # invalid mode -> 258
            (0, 0, c_ap, 0, 0),         # NULL mode, destroy_softap==NULL
            (0, 0, c_ap, d_ap, 0),      # NULL mode, destroy_softap!=NULL
            (1, 257, c_ap, d_ap, 0),    # STA mode, create_sta fails
            (1, 0, c_ap, 0, 0),         # STA mode, destroy_softap==NULL
            (1, 0, c_ap, d_ap, 0),      # STA mode, destroy_softap!=NULL
            (2, 0, 0, d_ap, 0),         # AP mode, create_softap==NULL
            (2, 0, c_ap, d_ap, 257),    # AP mode, create_softap fails
            (2, 0, c_ap, d_ap, 0),      # AP mode, success
            (3, 0, c_ap, d_ap, 0),      # APSTA mode, success
        ):
            yield case((mode,), [
                *osi_writes,
                (arena + 0x8e4, pack("<II", sta_ret, ap_ret)),
                (n8 + 192, pack("<II", ap_fn, d_fn)),
                (ic + 520, bytes(range(12))),
            ])
        return
    return FALLTHROUGH
