# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave8', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    frm = arena + 0x1000
    src = arena + 0x2000
    oui = arena + 0x3880
    ps_type = arena + 0x3884
    oui_bytes = bytes([0x18, 0xfe, 0x34])
    if name == "ieee80211_add_ie_vendor_esp_head":
        yield case((frm, 4, 2, 11), [(oui, oui_bytes), (frm, b"\x00" * 16)])
        return
    if name == "ieee80211_add_ie_vendor_esp_now_head":
        yield case((frm, 4, 0x3d, 3, 15), [(oui, oui_bytes), (frm, b"\x00" * 16)])
        return
    if name == "ieee80211_add_ie_vendor_esp_mesh_group":
        yield case((frm, 7, src), [(oui, oui_bytes), (src, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff]))])
        return
    if name == "ieee80211_add_ie_vendor_esp_simple_pair":
        yield case((frm, 1, 2, 3, 4, src, 5), [(oui, oui_bytes), (src, b"HELLO")])
        return
    if name == "ieee80211_add_ie_vendor_esp_freq_annon":
        yield case((frm, 6, 2, 0x1234), [(oui, oui_bytes)])
        return
    if name == "ieee80211_add_ie_vendor_esp_now":
        payload = bytes([(i * 17 + 3) & 0xff for i in range(260)])
        for length in (12, 250, 260):
            yield case((frm, src, length), [(oui, oui_bytes), (src, payload[:length])])
        return
    if name == "ieee80211_add_ie_vendor_esp_ssid":
        for ps in (0, 1):
            yield case((frm, src, 6), [(oui, oui_bytes), (ps_type, pack("<I", ps)), (src, b"MESHID")])
        return
    if name == "ieee80211_add_ie_vendor_esp_manufacturer":
        oui2 = arena + 0x1e00
        for data_ptr, length in ((0, 4), (src, 0), (src, 5)):
            yield case((frm, oui2, data_ptr, length), [(oui, oui_bytes), (oui2, b"\x11\x22\x33"), (src, b"ABCDE")])
        return
    if name in ("send_inval", "recv_inval"):
        yield case((arena + 0x1000, 1, 2, arena + 0x1400), [])
        return
    if name in ("ieee80211_send_action_register", "ieee80211_recv_action_register"):
        fn_ptr = 0x42001234
        for cat, act in (
            (0, 0), (5, 0), (9, 0), (200, 0),
            (3, 0), (3, 2), (3, 3),
            (4, 0), (4, 33), (4, 34),
            (7, 0), (7, 1),
            (8, 0), (8, 1), (8, 2),
            (127, 0), (127, 1),
        ):
            yield case((cat, act, fn_ptr), [])
        return
    if name in ("ieee80211_send_action_unregister", "ieee80211_recv_action_unregister"):
        yield case((3, 1), [])
        return
    if name == "ieee80211_send_action":
        ni = arena + 0x1000
        arg = arena + 0x1400
        cb = wave8_callbacks.cb_addr("action_cb_send")
        tables = [
            (arena + 0x3900, pack("<III", cb, 0, cb)),
            (arena + 0x3910, pack("<I", cb)),
            (arena + 0x3914, pack("<I", cb)),
            (arena + 0x3918, pack("<II", cb, cb)),
            (arena + 0x3920, pack("<" + "I" * 34, *([cb] * 34))),
        ]
        # NULL ni on invalid and valid (cat, act)
        yield case((0, 5, 0, arg), tables)
        yield case((0, 7, 0, arg), tables)
        # Non-NULL ni across all categories, bounds, and a NULL table slot (cat=3, act=1)
        for cat, act in (
            (0, 0), (5, 0), (9, 0),
            (3, 0), (3, 1), (3, 3),
            (4, 0), (4, 33), (4, 34),
            (7, 0), (7, 1),
            (8, 0), (8, 1), (8, 2),
            (127, 0), (127, 1),
        ):
            yield case((ni, cat, act, arg), tables)
        # verifier-audit-02 R4: the tables as the firmware holds them after
        # ieee80211_ftm_attach: every slot send_inval (ieee80211_action_tables.c),
        # public slots 32 and 33 registered with two distinct FTM handlers. Retail
        # selects the public slot by `action` (+0x84 shift of a2), so a slot load by
        # any other index reaches a different callback.
        inval = wave8_callbacks.cb_addr("send_inval")
        ftm_req = wave8_callbacks.cb_addr("action_cb_send_ftm_req")
        public = [inval] * 34
        public[32], public[33] = ftm_req, cb
        attached = [
            (arena + 0x3900, pack("<III", inval, inval, inval)),
            (arena + 0x3910, pack("<I", inval)),
            (arena + 0x3914, pack("<I", inval)),
            (arena + 0x3918, pack("<II", inval, inval)),
            (arena + 0x3920, pack("<" + "I" * 34, *public)),
        ]
        for act in (32, 33, 0, 4):
            yield case((ni, 4, act, arg), attached)
        return
    if name == "ieee80211_recv_action":
        ni = arena + 0x1000
        wh = arena + 0x1200
        efrm = arena + 0x1600
        cb = wave8_callbacks.cb_addr("action_cb_recv")
        tables = [
            (arena + 0x3a00, pack("<III", cb, 0, cb)),
            (arena + 0x3a10, pack("<I", cb)),
            (arena + 0x3a14, pack("<II", cb, cb)),
            (arena + 0x3a1c, pack("<I", cb)),
            (arena + 0x3a20, pack("<" + "I" * 34, *([cb] * 34))),
        ]
        for cat, act in (
            (0, 0), (5, 0), (9, 0),
            (3, 0), (3, 1), (3, 3),
            (4, 0), (4, 33), (4, 34),
            (7, 0), (7, 1),
            (8, 0), (8, 1), (8, 2),
            (127, 0), (127, 1),
        ):
            yield case((ni, wh, frm, efrm), [*tables, (frm, bytes([cat, act]))])
        # Single-entry HT and vendor tables must use slot zero, not the first
        # slot of the adjacent SA Query or public-action table.
        yield case((ni, wh, frm, efrm), [
            *tables, (arena + 0x3a14, pack("<I", 0)),
            (frm, bytes([7, 0])),
        ])
        yield case((ni, wh, frm, efrm), [
            *tables, (arena + 0x3a20, pack("<I", 0)),
            (frm, bytes([127, 0])),
        ])
        return
    return FALLTHROUGH
