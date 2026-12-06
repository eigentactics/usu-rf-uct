# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave9', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    msg = arena + 0x1000
    vap = arena + 0x1400
    bss = arena + 0x1800
    osi = arena + 0x1c00
    buf = arena + 0x2000
    tbl = arena + 0x3c00
    osi_writes = [
        (arena + 0x840, pack("<I", osi)),
        (osi + 176, pack("<I", wave9_callbacks.cb_addr("osi_free_cb"))),
        (osi + 360, pack("<I", wave9_callbacks.cb_addr("osi_malloc_cb"))),
    ]
    if name in (
        "ieee80211_timer_connect", "ieee80211_ampdu_age_handle", "ieee80211_addba",
        "ieee80211_chm_dwell", "ieee80211_ftm_sess_timeout", "ieee80211_ftm_req_timeout",
        "ieee80211_tx_ftm_msmt", "ieee80211_send_ftmr",
    ):
        yield case((msg,), [(msg, pack("<II", 5, 0x12345678))])
        return
    if name == "ieee80211_csa":
        for flag in (0, 1):
            yield case((msg,), [(ic + 487, bytes([flag])), (msg, pack("<II", 3, 0x12345678))])
        return
    if name in ("ieee80211_ap_try_sa_query", "ieee80211_ap_sa_query_timeout",
                "ieee80211_hostap_handle", "ieee80211_send_beacon"):
        for vptr in (0, vap):
            yield case((msg,), [(ic + 20, pack("<I", vptr)), (msg, pack("<II", 9, 0x22334455))])
        return
    if name in (
        "ieee80211_sta_reset_rmac", "ieee80211_send_wake_null", "ieee80211_cnx_connect_next_ap",
        "ieee80211_sta_retry_assoc", "ieee80211_sta_sa_query_timeout", "ieee80211_sta_try_sa_query",
        "ieee80211_assoc", "ieee80211_auth", "ieee80211_handshake",
        "ieee80211_scan_enter_op_chan", "ieee80211_scan_inter_chan",
    ):
        for vptr in (0, vap):
            yield case((msg,), [(ic + 16, pack("<I", vptr)), (msg, pack("<II", 2, 0x33445566))])
        return
    if name in ("ieee80211_beacon", "ieee80211_probe_send"):
        yield case((msg,), [(ic + 16, pack("<I", 0)), (msg, pack("<II", 5, 0x44556677))])
        yield case((msg,), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", 0)), (msg, pack("<II", 5, 0x44556677))])
        yield case((msg,), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (msg, pack("<II", 5, 0x44556677))])
        return
    ids = (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 24, 23, 16, 17, 18, 19, 20, 21, 22, 25, 26, 27, 0)
    if name in ("ieee80211_register_ftm_timer", "ieee80211_register_hostap_timer"):
        raw = b"".join(pack("<II", tid, 0) for tid in ids)
        yield case((), [(tbl, raw)])
        return
    if name == "ieee80211_timer_do_process":
        cb = wave9_callbacks.cb_addr("timer_handler_cb")
        raw = b"".join(pack("<II", tid, 0 if tid == 2 else cb) for tid in ids)
        yield case((0,), [*osi_writes, (tbl, raw)])
        for tid in (3, 2, 24, 7, 30):
            yield case((msg,), [*osi_writes, (tbl, raw), (msg, pack("<II", tid, 0x55667788))])
        return
    if name == "ieee80211_timer_process":
        # lock fail
        yield case((0x11, 5, 0x99887766), [*osi_writes, (arena + 0x8a4, pack("<I", 2))])
        # uninit state (!= 3)
        yield case((0x11, 5, 0x99887766), [*osi_writes, (arena + 0x8a4, pack("<I", 0)), (arena + 0x8a8, pack("<I", 1))])
        # malloc NULL
        yield case((0x11, 5, 0x99887766), [*osi_writes, (arena + 0x8a4, pack("<I", 0)), (arena + 0x8a8, pack("<I", 3)),
                                          (arena + 0x8a0, pack("<I", 0))])
        # malloc ok, pp_post ok (0) and pp_post fail (1)
        for post_ret in (0, 1):
            yield case((0x11, 5, 0x99887766), [
                *osi_writes,
                (arena + 0x8a4, pack("<I", 0)),
                (arena + 0x8a8, pack("<I", 3)),
                (arena + 0x8a0, pack("<I", buf)),
                (arena + 0x8ac, pack("<I", post_ret)),
                (buf, b"\x00" * 16),
            ])
        return
    return FALLTHROUGH
