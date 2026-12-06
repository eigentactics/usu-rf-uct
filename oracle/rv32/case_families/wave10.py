# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave10', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    eb = arena + 0x1000
    inner = arena + 0x1100
    cb = arena + 0x1200
    info = arena + 0x1400
    hdr = arena + 0x1600
    ies = arena + 0x2000
    match = arena + 0x2200
    if name == "ieee80211_rate_ref_init":
        yield case((), [(ic + 464, b"\xaa" * 8)])
        return
    if name == "ieee80211_get_tx_info_from_eb":
        for flags, status, w16 in product((0, 1, 0x40000), (0, 1, 2), (0, 1 << 19)):
            yield case((eb, info), [
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 40)), (eb + 44, pack("<I", cb)),
                (inner + 4, pack("<I", hdr)),
                (cb + 0, pack("<I", flags)), (cb + 12, bytes([7])), (cb + 16, pack("<I", w16)),
                (cb + 19, bytes([status])), (info, b"\xff" * 28),
            ])
        return
    if name == "ieee80211_freedom_inside_cb":
        for fn_ptr in (0, wave10_callbacks.cb_addr("freedom_user_cb")):
            yield case((eb,), [(ic + 448, pack("<I", fn_ptr))])
        return
    if name in ("ieee80211_freedom_init", "ieee80211_freedom_deinit"):
        yield case((), [(ic + 448, pack("<I", 0xdeadbeef))])
        return
    if name == "ieee80211_user_ie_init":
        yield case((), [(ic + 136, b"\x5a" * 72), (ic + 692, b"\xa5" * 8)])
        return
    if name == "wifi_recycle_rx_pkt":
        yield case((eb,), [])
        return
    if name == "ieee80211_find_elem_match":
        # IEs: [0, 3, 'A','B','C'], [221, 2, 0x18, 0xfe] (too short for match),
        #      [221, 5, 0x18, 0xfe, 0x34, 0x01, 0x02] (mismatch at offset 3),
        #      [221, 5, 0x18, 0xfe, 0x34, 0x04, 0x02] (match!)
        ie_buf = bytes([0, 3, 0x41, 0x42, 0x43,
                        221, 2, 0x18, 0xfe,
                        221, 5, 0x18, 0xfe, 0x34, 0x01, 0x02,
                        221, 5, 0x18, 0xfe, 0x34, 0x04, 0x02])
        # Match found
        yield case((221, ies, len(ie_buf), match, 4, 0), [(ies, ie_buf), (match, bytes([0x18, 0xfe, 0x34, 0x04]))])
        # Match with non-zero offset
        yield case((221, ies, len(ie_buf), match, 2, 3), [(ies, ie_buf), (match, bytes([0x04, 0x02]))])
        # Not found (ends cleanly)
        yield case((221, ies, len(ie_buf), match, 4, 0), [(ies, ie_buf), (match, bytes([0x18, 0xfe, 0x34, 0x99]))])
        # Truncated IE (ie_len exceeds remaining bytes)
        yield case((221, ies, len(ie_buf) - 2, match, 4, 0), [(ies, ie_buf), (match, bytes([0x18, 0xfe, 0x34, 0x04]))])
        # Remaining <= 1
        yield case((0, ies, 1, match, 0, 0), [(ies, bytes([0]))])
        return
    if name == "ieee80211_find_ie_match":
        for off in (0xffffffff, 0, 1, 2, 5, 0x80000000, 0x80000001, 0x80000002):
            yield case((221, ies, 20, match, 3, off), [(arena + 0x8b0, pack("<I", ies + 4)), (match, b"XYZ")])
        return
    if name in ("ieee80211_find_elem", "ieee80211_find_ext_elem", "ieee80211_find_ie", "ieee80211_find_ext_ie"):
        yield case((42, ies, 20), [(arena + 0x8b0, pack("<I", ies + 2))])
        return
    if name == "ieee80211_setup_pmf":
        yield case((), [])
        return
    if name == "ieee80211_is_robust_mgmt_frm":
        for sub, cat in (
            (0x80, 0), (0xa0, 0), (0xc0, 0),
            (0xd0, 0), (0xd0, 3), (0xd0, 4), (0xd0, 5), (0xd0, 7),
            (0xd0, 15), (0xd0, 22), (0xd0, 23), (0xd0, 127),
        ):
            yield case((sub, cat), [])
        return
    return FALLTHROUGH
