# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave23', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave23_callbacks as w23
    chm = arena + 0x1000
    vap = arena + 0x1200
    priv = arena + 0x1400
    rap = arena + 0x1800
    osi = arena + 0x1c00
    if name == "chm_is_at_home_channel":
        for c0, c1 in ((6, 6), (6, 11), (1, 1), (14, 1)):
            yield case((), [(arena + 0x828, pack("<I", chm)), (chm + 80, bytes([c0, 0, c1]))])
        return
    if name == "ieee80211_probe_send":
        for vap_p, priv_p in ((0, 0), (vap, 0), (vap, priv)):
            yield case((), [(ic + 16, pack("<I", vap_p)), (vap + 228, pack("<I", priv_p))])
        return
    if name == "ieee80211_send_beacon":
        for ap_p in (0, vap):
            yield case((), [(ic + 20, pack("<I", ap_p))])
        return
    if name == "esp_test_sta_create_addba":
        for vap_p, priv_p, rap_p, rap44, aret in (
            (0, 0, 0, 0, 0),
            (vap, 0, 0, 0, 0),
            (vap, priv, rap, 4, 0),
            (vap, priv, rap, 0, 0),
            (vap, priv, 0, 0, -1),
        ):
            tid = 3
            yield case((tid,), [
                (ic + 16, pack("<I", vap_p)), (vap + 228, pack("<I", priv_p)),
                (priv + (tid + 144) * 4 + 4, pack("<I", rap_p)),
                (rap + 44, pack("<H", rap44)),
                (w23.AMPDU_REQ_RET, pack("<i", aret)),
            ])
        return
    if name == "esp_test_ap_create_addba":
        mac = arena + 0x1000
        for ap_p, node_p, rap_p, rap44, aret in (
            (0, 0, 0, 0, 0),
            (vap, 0, 0, 0, 0),
            (vap, priv, rap, 4, 0),
            (vap, priv, rap, 0, 0),
            (vap, priv, 0, 0, -1),
        ):
            tid = 2
            yield case((mac, tid), [
                (mac, b"\x10\x22\x33\x44\x55\x66"),
                (ic + 20, pack("<I", ap_p)),
                (w23.NODE_SEARCH_RET, pack("<I", node_p)),
                (priv + (tid + 144) * 4 + 4, pack("<I", rap_p)),
                (rap + 44, pack("<H", rap44)),
                (w23.AMPDU_REQ_RET, pack("<i", aret)),
            ])
        return
    if name == "dbg_hmac_statis_dump":
        for f in (0, 1, 2, 3):
            yield case((f,), [])
        return
    if name == "dbg_hmac_rxtx_statis_dump":
        yield case((), [(arena + 0x3380, bytes(range(64)))])
        return
    if name == "wifi_log":
        fmt = arena + 0x1000
        for osi_p, writev_p, g_lvl, lvl in (
            (0, 0, 5, 3),
            (osi, 0, 5, 3),
            (osi, w23.cb_addr("osi_log_writev_cb"), 2, 3),
            (osi, w23.cb_addr("osi_log_writev_cb"), 5, 1),
            (osi, w23.cb_addr("osi_log_writev_cb"), 5, 4),
        ):
            yield case((1, 8, lvl, fmt, 0x1234, 0x5678), [
                (fmt, b"val=%d %x\x00"),
                (arena + 0x840, pack("<I", osi_p)),
                (arena + 0x3360, pack("<I", g_lvl)),
                (osi + 332, pack("<I", w23.cb_addr("osi_log_write_cb"))),
                (osi + 336, pack("<I", writev_p)),
                (osi + 340, pack("<I", w23.cb_addr("osi_log_ts_cb"))),
                (w23.LOG_TS_RET, pack("<I", 98765)),
            ])
        return
    return FALLTHROUGH
