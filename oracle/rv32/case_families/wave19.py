# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave19', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave19_callbacks as w19
    osi_tbl = arena + 0x2600
    menu_cfg = arena + 0x3740
    base_osi = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 360, pack("<I", w19.cb_addr("osi_malloc_cb"))),
    ]
    if name == "is_rsne_override_oui":
        ie = arena + 0x1000
        for ln, oui in [
            (0, b"\x50\x6f\x9a\x29"), (3, b"\x50\x6f\x9a\x29"),
            (4, b"\x50\x6f\x9a\x29"), (10, b"\x50\x6f\x9a\x29"),
            (4, b"\x50\x6f\x9a\x28"), (4, b"\x00\x50\xf2\x01"),
        ]:
            yield case((ie,), [(ie, bytes([0xdd, ln]) + oui)])
        return
    if name == "wpa_cipher":
        sel = arena + 0x1000
        klen = arena + 0x1100
        for val in (0x00f25000, 0x01f25000, 0x02f25000, 0x03f25000, 0x04f25000, 0x05f25000, 0x06f25000, 0x00ac0f00):
            yield case((sel, klen), [(sel, pack("<I", val)), (klen, b"\xee")])
        return
    if name == "rsn_cipher":
        sel = arena + 0x1000
        klen = arena + 0x1100
        sels = (0x00ac0f00, 0x01ac0f00, 0x02ac0f00, 0x03ac0f00, 0x04ac0f00, 0x04ac0f01, 0x05ac0f00,
                0x06ac0f00, 0x07ac0f00, 0x08ac0f00, 0x09ac0f00, 0x0aac0f00, 0x0bac0f00,
                0x0cac0f00, 0x0dac0f00, 0x00f25000)
        for flags in (0, 16, 32, 48):
            for val in sels:
                yield case((sel, klen), [(sel, pack("<I", val)), (klen, b"\xee"), (menu_cfg + 64, pack("<I", flags))])
        return
    if name in ("ieee80211_deliver_data", "ieee80211_setup_rateset"):
        yield case((), [])
        return
    if name == "ieee80211_is_11b_rate":
        for r in (0, 1, 2, 11, 127, 128, 130, 255):
            yield case((r,), [])
        return
    if name == "ieee80211_alloc_challenge":
        ni = arena + 0x1000
        for existing, mret in [(0, 0), (0, arena + 0x1400), (arena + 0x1500, arena + 0x1400)]:
            yield case((ni,), [*base_osi, (ni + 176, pack("<I", existing)), (w19.MALLOC_RET, pack("<I", mret))])
        return
    if name == "ieee80211_decap":
        eb = arena + 0x1000
        pb = arena + 0x1100
        wh = arena + 0x1200
        buf = arena + 0x1400
        payload = buf + 32  # 32B headroom before payload
        macs = bytes(range(0x10, 0x30))
        def mk_wh(fc0, fc1, qos=0):
            b = bytearray(32)
            b[0] = fc0
            b[1] = fc1
            b[4:22] = macs[:18]
            b[24] = qos
            b[30] = qos
            return bytes(b)
        # 1) pktlen < hdrlen + 14 -> recycle & return NULL (non-QoS, QoS ds!=3, QoS ds==3)
        for fc0, fc1, hdrlen, pktlen in [(0x08, 0x00, 24, 37), (0x88, 0x01, 26, 30), (0x88, 0x03, 32, 40)]:
            yield case((eb, wh, pktlen, hdrlen), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", 0x10005)),
                (pb + 4, pack("<I", payload)), (wh, mk_wh(fc0, fc1, 0x00)),
            ])
        # 2) Valid LLC/SNAP with normal ethertype (0x0800), ds=0,1,2,3 and QoS AMSDU bit set (0x80) -> recycle
        for fc0, fc1, qos, llc in [
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x08\x00"),
            (0x08, 0x01, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x08\x06"),
            (0x08, 0x02, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x88\x8e"),
            (0x08, 0x03, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x08\x00"),
            (0x88, 0x01, 0x80, b"\xaa\xaa\x03\x00\x00\x00\x08\x00"),
            (0x88, 0x03, 0x80, b"\xaa\xaa\x03\x00\x00\x00\x08\x00"),
            # Excluded ethertypes 0xf380 and 0x3781 -> .L47
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x80\xf3"),
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x00\x00\x00\x81\x37"),
            # Mismatched LLC bytes 0..5 -> .L47
            (0x08, 0x00, 0x00, b"\xab\xaa\x03\x00\x00\x00\x08\x00"),
            (0x08, 0x00, 0x00, b"\xaa\xab\x03\x00\x00\x00\x08\x00"),
            (0x08, 0x00, 0x00, b"\xaa\xaa\x04\x00\x00\x00\x08\x00"),
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x01\x00\x00\x08\x00"),
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x00\x01\x00\x08\x00"),
            (0x08, 0x00, 0x00, b"\xaa\xaa\x03\x00\x00\x01\x08\x00"),
        ]:
            yield case((eb, wh, 60, 24), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", 0x10005)),
                (pb + 4, pack("<I", payload)), (buf, b"\x55" * 48), (payload, llc),
                (wh, mk_wh(fc0, fc1, qos)), (ic + 116, pack("<I", 0)),
            ])
        # 3) Espressif vendor LLC (ic+116 != 0) match & partial mismatches
        for ic116, llc in [
            (1, b"\xaa\xaa\x03\x18\xfe\x34\xee\xee"),
            (1, b"\xaa\xaa\x03\x19\xfe\x34\xee\xee"),
            (1, b"\xaa\xaa\x03\x18\xff\x34\xee\xee"),
            (1, b"\xaa\xaa\x03\x18\xfe\x35\xee\xee"),
            (1, b"\xaa\xaa\x03\x18\xfe\x34\xef\xee"),
        ]:
            yield case((eb, wh, 60, 24), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", 0x10005)),
                (pb + 4, pack("<I", payload)), (buf, b"\x55" * 48), (payload, llc),
                (wh, mk_wh(0x08, 0x01, 0x00)), (ic + 116, pack("<I", ic116)),
            ])
        # 4) Distinct QoS-control bytes at +24 and +30, so the WDS (ds == 3) index choice is
        # visible; QoS TID 1 (bit 0 only, no A-MSDU bit); the exact minimum frame length
        # (header + 14) accepted; the vendor ethertype half-match 0xee/0xef; and flags whose
        # bit 0 is clear before the vendor path ORs in 0x10000.
        snap = b"\xaa\xaa\x03\x00\x00\x00\x08\x00"
        def mk_qos(fc1, q24, q30):
            b = bytearray(mk_wh(0x88, fc1, 0))
            b[24] = q24
            b[30] = q30
            return bytes(b)
        for fc1, q24, q30, hdrlen in [
            (0x03, 0x00, 0x80, 32), (0x03, 0x80, 0x00, 32),
            (0x01, 0x80, 0x00, 26), (0x01, 0x00, 0x80, 26),
            (0x01, 0x01, 0x01, 26), (0x03, 0x01, 0x01, 32),
        ]:
            yield case((eb, wh, 60, hdrlen), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", 0x10005)),
                (pb + 4, pack("<I", payload)), (buf, b"\x55" * 48), (payload, snap),
                (wh, mk_qos(fc1, q24, q30)), (ic + 116, pack("<I", 0)),
            ])
        for fc0, fc1, hdrlen in [(0x08, 0x00, 24), (0x88, 0x01, 26), (0x88, 0x03, 32)]:
            yield case((eb, wh, hdrlen + 14, hdrlen), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", 0x10005)),
                (pb + 4, pack("<I", payload)), (buf, b"\x55" * 48), (payload, snap),
                (wh, mk_wh(fc0, fc1, 0x00)), (ic + 116, pack("<I", 0)),
            ])
        for flags, llc in [
            (0x10005, b"\xaa\xaa\x03\x18\xfe\x34\xee\xef"),
            (0x00000004, b"\xaa\xaa\x03\x18\xfe\x34\xee\xee"),
            (0x00010000, b"\xaa\xaa\x03\x18\xfe\x34\xee\xee"),
        ]:
            yield case((eb, wh, 60, 24), [
                (eb + 4, pack("<I", pb)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", flags)),
                (pb + 4, pack("<I", payload)), (buf, b"\x55" * 48), (payload, llc),
                (wh, mk_wh(0x08, 0x01, 0x00)), (ic + 116, pack("<I", 1)),
            ])
        return
    if name == "ieee80211_parse_wpa":
        se = arena + 0x1000
        ie = arena + 0x1200
        # NULL IE
        yield case((se,), [(se + 52, pack("<I", 0))])
        # Bad version != 1
        yield case((se,), [(se + 52, pack("<I", ie)), (ie, b"\xdd\x16\x00\x50\xf2\x01\x02\x00" + b"\x00" * 16)])
        # Truncated during unicast loop (s2 <= 0)
        yield case((se,), [
            (se + 52, pack("<I", ie)),
            (ie, b"\xdd\x0c\x00\x50\xf2\x01\x01\x00\x00\x50\xf2\x02\x01\x00"),
            (w19.WPA_CIPHER_RET, pack("<I", 3)), (w19.WPA_CIPHER_KEYLEN, pack("<I", 0)),
        ])
        # Valid WPA IEs with different unicast counts, ic[510] init, AKMs, ic[440]
        def mk_wpa_ie(uc_cnt, akm_list, extra_len=0):
            body = b"\x00\x50\xf2\x01" + pack("<H", 1) + b"\x00\x50\xf2\x02" + pack("<H", uc_cnt)
            body += b"\x00\x50\xf2\x04" * uc_cnt
            body += pack("<H", len(akm_list))
            for akm in akm_list:
                body += pack("<I", akm)
            return bytes([0xdd, len(body) + extra_len]) + body
        for uc_cnt, ic510_init, akms, ic440, ic509_init, extra in [
            (1, 0, [0x02f25000], 0, 0, 0),
            (1, 0, [0x02f25000], 0, 0, 4),      # extra trailing bytes -> hits 0x114 fallthrough
            (2, 1, [0x01f25000, 0x09f25000], 0, 0, 0),
            (1, 3, [0x02f25000], 1, 0, 0),      # ic440=1, akm=3 -> invalid (<4)
            (1, 0, [0x01f25000], 1, 0, 0),      # ic440=1, akm=4 -> valid
            (1, 0, [], 1, 5, 0),                # ic440=1, akm=5 -> invalid bitmask
            (1, 0, [], 1, 6, 0),                # ic440=1, akm=6 -> valid bitmask
            (1, 0, [], 1, 20, 0),               # ic440=1, akm=20 -> > 13 invalid
            (1, 0, [0x02f25000], 0, 0, -2),     # short AKM len -> returns 0
            (1, 0, [0x02f25000], 0, 0, -1),     # one byte short: final remaining == -1 -> returns 0
            (1, 0, [0x02f25000], 0, 0, -3),     # remaining == 1 at the AKM loop test: AKM still read
            (1, 0, [0x01f25000, 0x02f25000], 0, 0, 0),  # last AKM wins: 2nd suite read at +4
        ]:
            ie_bytes = mk_wpa_ie(uc_cnt, akms, extra)
            yield case((se,), [
                (se + 52, pack("<I", ie)), (se + 124, b"\x00"), (se + 136, b"\x00"),
                (ie, ie_bytes),
                (ic + 440, pack("<I", ic440)), (ic + 508, bytes([0, ic509_init, ic510_init, 0, 0])),
                (w19.WPA_CIPHER_RET, pack("<I", 3)), (w19.WPA_CIPHER_KEYLEN, pack("<I", 0)),
            ])
        hdr = b"\x00\x50\xf2\x01" + pack("<H", 1) + b"\x00\x50\xf2\x02"
        for ie_bytes in [
            # AKM count 2 but one suite fits: remaining reaches exactly 0 with count left;
            # an 802.1X suite just past the IE end must not be read.
            bytes([0xdd, 22]) + hdr + pack("<H", 1) + b"\x00\x50\xf2\x04" + pack("<H", 2)
            + pack("<I", 0x02f25000) + pack("<I", 0x01f25000),
            # zero unicast suites, remaining == 1 at the unicast test: break, not return
            bytes([0xdd, 13]) + hdr + pack("<H", 0) + pack("<H", 1) + pack("<I", 0x02f25000),
        ]:
            yield case((se,), [
                (se + 52, pack("<I", ie)), (se + 124, b"\x00"), (se + 136, b"\x00"),
                (ie, ie_bytes),
                (ic + 440, pack("<I", 0)), (ic + 508, bytes([0, 0, 0, 0, 0])),
                (w19.WPA_CIPHER_RET, pack("<I", 3)), (w19.WPA_CIPHER_KEYLEN, pack("<I", 0)),
            ])
        return
    if name == "ieee80211_rsn_cipher_priority":
        for c in (0, 1, 2, 3, 11, 12, 32, 99):
            yield case((c,), [])
        return
    if name == "ieee80211_better_rsn_pairwise_cipher":
        for ic510, c, p1, p2 in [(1, 3, 3, 1), (3, 1, 1, 3), (3, 3, 1, 1),
                                 (32, 12, 5, 0), (3, 1, 1, 0)]:
            yield case((c,), [
                (ic + 510, bytes([ic510])),
                (w19.CIPHER_PRIO_COUNT, pack("<I", 0)),
                (w19.CIPHER_PRIO_RET1, pack("<I", p1)),
                (w19.CIPHER_PRIO_RET2, pack("<I", p2)),
            ])
        return
    if name == "ieee80211_amsdu_negotiate":
        ni = arena + 0x1000
        vap = arena + 0x1400
        for opmode, g624, g626, a1, a2 in [
            (0, 0, 0, 0, 0), (0, 0, 0, 1, 0), (0, 0, 0, 0, 1),
            (0, 1024, 0, 0, 0), (0, 1024, 0, 1, 0), (0, 1024, 0, 1, 1), (0, 1024, 0, 0, 1),
            (0, 3072, 0, 0, 0), (0, 3072, 0, 1, 0), (0, 3072, 0, 1, 1),
            (0, 512, 0, 1, 0),
            (1, 0, 1024, 1, 0), (1, 0, 3072, 1, 1), (2, 1024, 1024, 1, 0),
        ]:
            yield case((ni, a1, a2), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", 0x80005)), (ni + 759, b"\xaa"),
                (vap + 312, pack("<I", opmode)),
                (ic + 624, pack("<HH", g624, g626)),
            ])
        return
    if name == "ieee80211_is_ht_cipher":
        for c in (0, 1, 2, 3, 6, 7, 8, 9, 12, 32):
            yield case((), [(ic + 510, bytes([c]))])
        return
    if name == "ieee80211_parse_wapi":
        se = arena + 0x1000
        ie = arena + 0x1200
        wops = arena + 0x1300
        # NULL IE and short IE (len <= 19)
        yield case((se,), [(se + 56, pack("<I", 0))])
        yield case((se,), [(se + 56, pack("<I", ie)), (ie, bytes([0x44, 19]) + b"\x00" * 20)])
        # NULL wapi_ops, NULL parse cb
        yield case((se,), [(se + 56, pack("<I", ie)), (ie, bytes([0x44, 20]) + b"\x00" * 22), (ic + 628, pack("<I", 0))])
        yield case((se,), [(se + 56, pack("<I", ie)), (ie, bytes([0x44, 20]) + b"\x00" * 22), (ic + 628, pack("<I", wops)), (wops + 4, pack("<I", 0))])
        # parse_cb fails, succeeds with post_cb NULL/non-NULL, out_word == 0x1000 / != 0x1000
        for pret, post_cb, out_w in [
            (1, w19.cb_addr("wapi_post_cb"), 0x1000),
            (0, 0, 0x1000),
            (0, w19.cb_addr("wapi_post_cb"), 0x1000),
            (0, w19.cb_addr("wapi_post_cb"), 0x2000),
            (0, w19.cb_addr("wapi_post_cb"), 0x3000),  # clears g_ic+628 inside parse_cb -> hits 0x4e
        ]:
            item = case((se,), [
                (se + 56, pack("<I", ie)), (se + 124, b"\x00"),
                (ie, bytes([0x44, 22]) + b"\x00" * 24),
                (ic + 628, pack("<I", wops)), (ic + 508, b"\x00" * 8),
                (wops + 4, pack("<I", w19.cb_addr("wapi_parse_cb"))),
                (wops + 12, pack("<I", post_cb)),
                (w19.WAPI_PARSE_RET, pack("<I", pret)),
                (w19.WAPI_OUT_WORD, pack("<I", out_w)),
            ])
            if out_w == 0x3000:
                # Hook audit (evidence/c3-snowball-08/libnet80211/hook-audit/README.md): the parse
                # callback stub clears g_ic+628 (the WAPI ops table) between the read at +0x30 and the
                # re-read at +0x4a. Its retail writers (ieee80211_register/unregister_wapi_cb) are not
                # shown to run inside the WAPI parse callback window. Beyond domain until one is.
                import domain_label
                item = (item[0], domain_label.label(item[1], "parse-callback stub clears g_ic+628 between "
                        "the read at +0x30 and the re-read at +0x4a; no retail writer in that window is shown "
                        "(hook-audit README)"))
            yield item
        return
    if name == "ieee80211_parse_action":
        ni = arena + 0x1000
        wh = arena + 0x1100
        frm = arena + 0x1200
        mac_a = b"\x11\x22\x33\x44\x55\x66"
        mac_b = b"\x11\x22\x33\x44\x55\x77"
        # len <= 1 -> -1
        yield case((ni, wh, frm, frm), [])
        yield case((ni, wh, frm, frm + 1), [(frm, b"\x7f")])
        # cat 127, cat 4 -> 0 (bypass memcmp)
        for cat in (127, 4):
            yield case((ni, wh, frm, frm + 4), [(frm, bytes([cat, 0, 0, 0]))])
        # ni != NULL memcmp mismatch -> -1
        yield case((ni, wh, frm, frm + 10), [
            (ni + 4, mac_a), (wh + 10, mac_b), (frm, bytes([3, 0]) + b"\x00" * 8),
        ])
        # All categories & action codes & lengths with ni=0 and ni=matching
        for use_ni, cat, act, ln in [
            (True, 3, 0, 8), (True, 3, 0, 9),
            (False, 3, 1, 8), (False, 3, 1, 9),
            (False, 3, 2, 5), (False, 3, 2, 6),
            (False, 3, 3, 4),
            (False, 7, 0, 2), (False, 7, 0, 3),
            (False, 7, 1, 2), (False, 7, 1, 3),
            (False, 7, 2, 2),
            (False, 8, 0, 3), (False, 8, 0, 4),
            (False, 8, 1, 3), (False, 8, 1, 4),
            (False, 8, 2, 3),
            (False, 5, 0, 4),
        ]:
            yield case((ni if use_ni else 0, wh, frm, frm + ln), [
                (ni + 4, mac_a), (wh + 10, mac_a), (frm, bytes([cat, act]) + b"\x00" * 10),
            ])
        return
    if name == "ieee80211_parse_beacon":
        ni = arena + 0x1000
        vap = arena + 0x1100
        eb = arena + 0x1200
        pb = arena + 0x1280
        rxinfo = arena + 0x12c0
        sp = arena + 0x1300
        frm_buf = arena + 0x1500
        mesh_funcs = arena + 0x3b00
        high_frm = w19.HIGH_BASE + 0x100  # frame base when high=True; ie k at high_frm + 36 + k
        def mk_beacon(ies, rx_chan=6, eb_len=None, vap_flags=0, ic116=0, ic680=0,
                      ic156=0, ic200=0, nvs1192=0, nvs864=1, extra=(), high=False, pokes=()):
            hdr = bytearray(36)
            hdr[10:16] = b"\xaa\xbb\xcc\xdd\xee\xff"  # addr2
            hdr[32:34] = pack("<H", 100)  # bintval
            hdr[34:36] = pack("<H", 0x0411)  # capinfo
            body = bytes(hdr) + ies
            pkt_len = (12 + len(ies)) if eb_len is None else eb_len
            writes = [
                (ni, pack("<I", vap)),
                (vap + 324, pack("<I", vap_flags)),
                (eb + 4, pack("<I", pb)),
                (eb + 22, pack("<H", pkt_len)),
                (eb + 44, pack("<I", rxinfo)),
                (rxinfo + 8, bytes([rx_chan])),
                (pb + 4, pack("<I", high_frm if high else frm_buf)),
                *(() if high else [(frm_buf, body)]),
                (sp, b"\x55" * 160),
                (ic + 116, pack("<I", ic116)),
                (ic + 156, pack("<I", ic156)),
                (ic + 200, pack("<I", ic200)),
                (ic + 204, pack("<I", 0x12345678)),
                (ic + 680, pack("<I", ic680)),
                (nvs + 864, bytes([nvs864])),
                (nvs + 1192, bytes([nvs1192])),
                (mesh_funcs + 8, pack("<I", w19.cb_addr("mesh_cb_8"))),
                (mesh_funcs + 76, pack("<I", w19.cb_addr("mesh_cb_76"))),
                (mesh_funcs + 80, pack("<I", w19.cb_addr("mesh_cb_80"))),
                (mesh_funcs + 84, pack("<I", w19.cb_addr("mesh_cb_84"))),
                (mesh_funcs + 88, pack("<I", w19.cb_addr("mesh_cb_88"))),
                (mesh_funcs + 92, pack("<I", w19.cb_addr("mesh_cb_92"))),
                (mesh_funcs + 96, pack("<I", w19.cb_addr("mesh_cb_96"))),
                (mesh_funcs + 100, pack("<I", w19.cb_addr("mesh_cb_100"))),
                (mesh_funcs + 104, pack("<I", w19.cb_addr("mesh_cb_104"))),
            ] + list(extra)
            if not high:
                return case((ni, eb, sp, 0x80, -45), writes)
            # Frame in the high scratch region (wave19_callbacks.HIGH_BASE), and poke_cb's
            # (address, byte) list; both are out-of-arena overlays.
            args, memory = case((ni, eb, sp, 0x80, -45), writes)
            memory = CaseMemory(memory)
            slots = b"".join(pack("<II", a, v) for a, v in pokes)
            memory.overlay = ((high_frm, body), (w19.POKE_SLOTS, slots + bytes(8)))
            return args, memory
        # 1) Too-short beacon (eb_len <= 11), boundary eb_len=12, and truncated IE (len exceeds remaining)
        yield mk_beacon(b"", eb_len=11)
        yield mk_beacon(b"", eb_len=12)
        yield mk_beacon(b"\x00\x10abc")
        # 2) Rich standard beacon covering jump tables .L167, .L161, >50 tags, dup SSID, valid rates/xrates/country/csa/erp/htcap/htinfo/rsn/wapi/obss/extcap/rsnxe
        ies_std = (
            bytes([0, 4]) + b"TEST" +
            bytes([0, 3]) + b"DUP" +
            bytes([1, 4]) + b"\x82\x84\x8b\x96" +
            bytes([2, 1, 0]) +
            bytes([3, 1, 6]) +
            bytes([5, 4, 0, 1, 0, 0]) +
            bytes([7, 6]) + b"US \x01\x0b\x14" +
            bytes([10, 1, 0]) +
            bytes([37, 3, 1, 6, 3]) +
            bytes([38, 1, 0]) +
            bytes([42, 1, 0x04]) +
            bytes([42, 2, 0x04, 0x00]) +
            bytes([45, 26]) + b"\x00" * 26 +
            bytes([48, 4, 1, 0, 0, 0]) +
            bytes([50, 4]) + b"\x0c\x12\x18\x24" +
            bytes([61, 22, 6]) + b"\x00" * 21 +
            bytes([68, 4, 0, 0, 0, 0]) +
            bytes([74, 4, 0, 0, 0, 0]) +
            bytes([100, 1, 0]) +
            bytes([127, 4, 0, 0, 0, 0]) +
            bytes([200, 1, 0]) +
            bytes([244, 2, 0, 0])
        )
        yield mk_beacon(ies_std, ic116=1)
        # 3) Short/invalid post-loop lengths: SSID>32, RATES>=16, XRATES overflow, short COUNTRY/CSA/HTCAP/HTINFO, out-of-range chan
        ies_bad = (
            bytes([0, 33]) + b"A" * 33 +
            bytes([1, 16]) + b"\x82" * 16 +
            bytes([50, 4]) + b"\x0c" * 4 +
            bytes([7, 2, 0, 0]) +
            bytes([37, 2, 1, 6]) +
            bytes([45, 20]) + b"\x00" * 20 +
            bytes([61, 20, 6]) + b"\x00" * 19
        )
        yield mk_beacon(ies_bad, rx_chan=99, ic116=1)
        # 4) No SSID, no RATES, no DS, HTINFO with valid chan vs invalid chan; and RATES+DS without XRATES/HTINFO
        yield mk_beacon(bytes([61, 22, 11]) + b"\x00" * 21, rx_chan=99)
        yield mk_beacon(bytes([61, 22, 99]) + b"\x00" * 21, rx_chan=6)
        yield mk_beacon(bytes([1, 4]) + b"\x82\x84\x8b\x96" + bytes([3, 1, 6]), rx_chan=6)
        # 5) Vendor IEs: WPA, RSNE override, RSNXE override, WME(sub=0,1,2,short), WPS, OWE(1c9a6f50), ic680(0734fe18), esp(03,dd), user_ie
        def v_ie(payload):
            return bytes([221, len(payload)]) + payload
        ies_vend1 = (
            v_ie(b"\x01\x02") +
            v_ie(b"\x00\x50\xf2\x01\x01\x00") +
            v_ie(b"\x50\x6f\x9a\x29\x01\x00") +
            v_ie(b"\x50\x6f\x9a\x2b\x01\x00") +
            v_ie(b"\x00\x50\xf2\x02\x00\x01") +
            v_ie(b"\x00\x50\xf2\x02\x01\x01") +
            v_ie(b"\x00\x50\xf2\x02\x02\x01") +
            v_ie(b"\x00\x50\xf2\x02\x00") +
            v_ie(b"\x00\x50\xf2\x04\x00\x00") +
            v_ie(b"\x50\x6f\x9a\x1c\x00\x00") +
            v_ie(b"\x18\xfe\x34\x07\x00\x11\x22\x33\x44") +
            v_ie(b"\x18\xfe\x34\x03\x00\x00") +
            v_ie(b"\x18\xfe\x34\xdd\x00\x01\x02\x03\x04\x05") +
            v_ie(b"\x18\xfe\x34\x99\x00\x00") +
            v_ie(b"\x01\x02\x03\x04\x05\x06")
        )
        yield mk_beacon(ies_vend1, ic680=1, ic156=w19.cb_addr("vendor_ie_cb"), ic200=w19.cb_addr("user_ie_cb"), nvs1192=0, nvs864=1)
        # Same with ic156=0, ic200=0, nvs1192=1, nvs864=0
        yield mk_beacon(v_ie(b"\x50\x6f\x9a\x29\x01\x00") + v_ie(b"\x50\x6f\x9a\x2b\x01\x00") + v_ie(b"\x18\xfe\x34\xdd\x00\x01\x02\x03\x04\x05") + v_ie(b"\x01\x02\x03\x04"), ic156=0, ic200=0, nvs1192=1, nvs864=1)
        yield mk_beacon(v_ie(b"\x50\x6f\x9a\x29\x01\x00") + v_ie(b"\x50\x6f\x9a\x2b\x01\x00"), nvs1192=0, nvs864=0)
        # 6) Mesh vendor IEs (ic116=1) hitting mesh_cb_8 (0 and 1) and all 8 mesh sub-callbacks + fallthrough
        ies_mesh = b"".join(v_ie(bytes([0x18, 0xfe, 0x34, 0x55, 0xa0, tag, 0, 0])) for tag in range(1, 10))
        ies_mesh += v_ie(b"\x18\xfe\x34\x55\x00\x00")  # mesh_cb_8 returns 1
        yield mk_beacon(ies_mesh, ic116=1)
        # 7) Broadcom HT vendor IEs (vap+324 & 0x10000000): 00 90 4c 33, 00 90 4c 34, dup, short, valid len, non-matching
        ies_brcm = (
            v_ie(b"\x01\x02") +
            v_ie(b"\x00\x90\x4c\x33" + b"\x00" * 26) +
            v_ie(b"\x00\x90\x4c\x33" + b"\x00" * 26) +
            v_ie(b"\x00\x90\x4c\x34" + b"\x00" * 22) +
            v_ie(b"\x01\x02\x03\x04")
        )
        yield mk_beacon(ies_brcm, vap_flags=0x10000000)
        # Vendor HT cap short (<30) and Vendor HT info (tag 221) short (<26) and valid (>=26)
        yield mk_beacon(v_ie(b"\x00\x90\x4c\x33" + b"\x00" * 10), vap_flags=0x10000000)
        # Note: in .L203, 00 90 4c 34 checks s6[72] then stores to s6[68], so test with s6[72] already set via tag 61
        yield mk_beacon(bytes([61, 22, 6]) + b"\x00" * 21 + v_ie(b"\x00\x90\x4c\x34" + b"\x00" * 22), vap_flags=0x10000000)
        # 8) Return-value cases on a legal channel (rx_chan 6, chan_in_range true), so the
        # post-loop result bits reach the return register instead of being masked by -1.
        ssid = bytes([0, 4]) + b"TEST"
        rates4 = bytes([1, 4]) + b"\x82\x84\x8b\x96"
        # Loop exit with exactly one trailing byte (remaining == 1): parsed, not truncated
        yield mk_beacon(ssid + rates4 + b"\x00")
        # Last element one byte short (len + 1 == remaining): truncated, returns 1
        yield mk_beacon(rates4 + bytes([0, 5]) + b"abcd")
        # ERP alone with len 1, and alone with len 2 (stored only for len 1)
        yield mk_beacon(ssid + rates4 + bytes([42, 1, 0x07]))
        yield mk_beacon(ssid + rates4 + bytes([42, 2, 0x07, 0x00]))
        # Supported-rates length at the 16 boundary: 15 -> 0, 16 -> 2
        yield mk_beacon(ssid + bytes([1, 15]) + b"\x82" * 15)
        yield mk_beacon(ssid + bytes([1, 16]) + b"\x82" * 16)
        # Extended rates against 15 - rates_len: 4 + 11 fits, 4 + 12 sets bit 4
        yield mk_beacon(ssid + rates4 + bytes([50, 11]) + b"\x0c" * 11)
        yield mk_beacon(ssid + rates4 + bytes([50, 12]) + b"\x0c" * 12)
        # SSID length at the 32 boundary: 32 fits, 33 sets bit 8
        yield mk_beacon(bytes([0, 32]) + b"S" * 32 + rates4)
        yield mk_beacon(bytes([0, 33]) + b"S" * 33 + rates4)
        # Country element length 2 (cleared) and 3 (kept)
        yield mk_beacon(ssid + rates4 + bytes([7, 2]) + b"US")
        yield mk_beacon(ssid + rates4 + bytes([7, 3]) + b"US ")
        # Tag 37 with ic[116] set: len 2 sets bit 128, len 3 does not; ic[116] clear but byte
        # ic[115] set (the word at 116 is still zero): no bit 128
        yield mk_beacon(ssid + rates4 + bytes([37, 2, 1, 6]), ic116=1)
        yield mk_beacon(ssid + rates4 + bytes([37, 3, 1, 6, 3]), ic116=1)
        yield mk_beacon(ssid + rates4 + bytes([37, 2, 1, 6]), extra=[(ic + 112, pack("<I", 0xff000000))])
        # HT capabilities (45) at the 26 boundary, vendor HT cap (00 90 4c 33) at the 30 boundary
        yield mk_beacon(ssid + rates4 + bytes([45, 25]) + b"\x00" * 25)
        yield mk_beacon(ssid + rates4 + v_ie(b"\x00\x90\x4c\x33" + b"\x00" * 25), vap_flags=0x10000000)
        yield mk_beacon(ssid + rates4 + v_ie(b"\x00\x90\x4c\x33" + b"\x00" * 26), vap_flags=0x10000000)
        # HT operation (61) len 21 is cleared, so DS-less channel falls back to rx
        yield mk_beacon(ssid + rates4 + bytes([61, 21, 11]) + b"\x00" * 20)
        # HT operation of length 221 without DS: channel from p[2] (11), not p[6] (3)
        yield mk_beacon(ssid + rates4 + bytes([61, 221, 11, 0, 0, 0, 3]) + b"\x00" * 216)
        # DS channel (11) differs from the rx channel (6)
        yield mk_beacon(ssid + rates4 + bytes([3, 1, 11]))
        # Illegal DS channel (14) on a legal rx channel (6): returns -1 and logs 14, not 6
        yield mk_beacon(ssid + rates4 + bytes([3, 1, 14]))
        # 9) Frames in the high scratch region: stored pointers have top byte 0x3f, so a clear
        # of out+32/68/72 shifted one byte down (zeroing the top byte of out+28/64/68) shows.
        yield mk_beacon(ies_std, ic116=1, high=True)
        yield mk_beacon(ssid + rates4 + bytes([7, 2]) + b"US", high=True)  # country cleared, out+28 kept
        wme = v_ie(b"\x00\x50\xf2\x02\x00\x01")
        yield mk_beacon(ssid + rates4 + wme + bytes([45, 25]) + b"\x00" * 25, high=True)  # out+64 kept
        yield mk_beacon(ssid + rates4 + bytes([45, 26]) + b"\x00" * 26 + bytes([61, 21, 11]) + b"\x00" * 20,
                        high=True)  # out+68 kept, out+72 cleared
        # Loop exit with remaining == 2: a trailing zero-length SSID is still parsed
        yield mk_beacon(rates4 + bytes([0, 0]), high=True)
        # 10) poke_cb as the user vendor-IE callback (ic[200]) rewrites memory mid-parse.
        other = v_ie(b"\x01\x02\x03\x04")  # unknown OUI: reaches ic[200]
        poke = w19.cb_addr("poke_cb")
        def at(ies_before):  # address of the element that follows ies_before
            return high_frm + 36 + len(ies_before)
        # HT operation rewritten to tag 221 after it was stored at out+72: the 221 arms of the
        # length threshold (26, not 22) and the channel offset (p + 4: channel from p[6]).
        for ht_len in (22, 24, 25, 26, 27):
            head = ssid + rates4
            htop = bytes([61, ht_len, 11, 0, 0, 2, 3, 4]) + b"\x00" * (ht_len - 6)
            yield mk_beacon(head + htop + other, ic200=poke, high=True, pokes=[(at(head), 221)])
        # Same rewrite with a DS element: the channel stays the DS one
        head = ssid + rates4 + bytes([3, 1, 6])
        yield mk_beacon(head + bytes([61, 26, 11, 0, 0, 2, 3, 4]) + b"\x00" * 20 + other, ic200=poke,
                        high=True, pokes=[(at(head), 221)])
        # rx channel changed by the callback (6 -> 11): the no-HT-op/no-DS fallback reloads it
        # into out[4]; out[5] keeps the value read before the loop.
        yield mk_beacon(ssid + rates4 + other, ic200=poke, high=True, pokes=[(rxinfo + 8, 11)])
        # The callback shortens its own element (7 -> 4): the step reloads ie[1], so the
        # embedded DS element (channel 11) is parsed next.
        head = ssid + rates4
        yield mk_beacon(head + v_ie(b"\x01\x02\x03\x04\x03\x01\x0b"), ic200=poke, high=True,
                        pokes=[(at(head) + 1, 4)])
        # The callback moves the frame pointer (pb+4, low byte +0x10) before a TIM element:
        # out[12] is computed against the reloaded frame base.
        head = ssid + rates4 + other
        yield mk_beacon(head + bytes([5, 4, 0, 1, 0, 0]), ic200=poke, high=True,
                        pokes=[(pb + 4, (high_frm + 0x10) & 0xff)])
        return
    if name == "ieee80211_parse_rsn":
        se = arena + 0x1000
        ie = arena + 0x1200
        auth_fail = arena + 0x3f80
        def mk_rsn(raw_ie, nvs864=1, nvs865=0, nvs1044=0, nvs1045=0, ic440=0, ic659=0, ic756=0,
                   se52=0, ent=0, wpa3=0, ft=0, ic516=0):
            writes = [
                (se, b"\x00" * 160),
                (se + 52, pack("<I", se52)),
                (ic + 440, pack("<I", ic440)),
                (ic + 508, b"\x00" * 16),
                (ic + 516, pack("<H", ic516)),
                (ic + 659, bytes([ic659])),
                (ic + 756, bytes([ic756])),
                (nvs + 864, bytes([nvs864, nvs865])),
                (nvs + 1044, bytes([nvs1044, nvs1045])),
                (auth_fail, b"\x00"),
                (w19.STA_ENT_RET, pack("<I", ent)),
                (w19.STA_WPA3_RET, pack("<I", wpa3)),
                (w19.STA_11R_RET, pack("<I", ft)),
            ]
            if raw_ie is not None:
                writes.append((ie, raw_ie))
                return case((se, ie), writes)
            return case((se, 0), writes)
        def build_rsn(ver=1, grp=3, pw=(3,), akms=(0x02ac0f00,), cap=None, pmkids=None, gmgmt=None, ovr=False, extra=b""):
            body = (b"\x50\x6f\x9a\x29" if ovr else b"") + pack("<H", ver)
            if grp is not None:
                body += bytes([0x00, 0x0f, 0xac, grp])
            if pw is not None:
                body += pack("<H", len(pw))
                for c in pw:
                    body += bytes([0x00, 0x0f, 0xac, c])
            if akms is not None:
                body += pack("<H", len(akms))
                for a in akms:
                    body += pack("<I", a)
            if cap is not None:
                body += pack("<H", cap)
            if pmkids is not None:
                body += pack("<H", len(pmkids)) + b"\x11" * (16 * len(pmkids))
            if gmgmt is not None:
                body += bytes([0x00, 0x0f, 0xac, gmgmt])
            body += extra
            tag = 221 if ovr else 48
            return bytes([tag, len(body)]) + body
        # 1) NULL IE, len==1, bad version, RSNE override, len==2 (version only, pmf req/opt), short group cipher (len==4)
        yield mk_rsn(None)
        yield mk_rsn(bytes([48, 1, 0]))
        yield mk_rsn(build_rsn(ver=2, grp=None, pw=None, akms=None))
        yield mk_rsn(build_rsn(ver=1, grp=None, pw=None, akms=None), nvs864=0, nvs865=0)
        yield mk_rsn(build_rsn(ver=1, grp=None, pw=None, akms=None), nvs864=1, nvs865=1)
        yield mk_rsn(build_rsn(ver=1, grp=None, pw=None, akms=None), nvs864=1, nvs865=0, ic659=0)
        yield mk_rsn(bytes([48, 4, 1, 0, 0, 0]))  # short group cipher
        # 2) Bad group cipher (0 or 32), grp-only (len==6), short pw count (len==7), pw_cnt==0 (len==8 vs extra), short pw list, pw all 32, pw with 2 (not better) and 32
        yield mk_rsn(build_rsn(grp=0, pw=None, akms=None))
        yield mk_rsn(build_rsn(grp=32, pw=None, akms=None))
        yield mk_rsn(build_rsn(grp=3, pw=None, akms=None))
        yield mk_rsn(build_rsn(grp=3, pw=None, akms=None, extra=b"\x00"))  # len==7
        yield mk_rsn(build_rsn(grp=3, pw=(), akms=None))  # pw_cnt=0, rem=0
        yield mk_rsn(build_rsn(grp=3, pw=(), akms=None, extra=b"\x00"))  # pw_cnt=0, rem=1 -> short akm count
        yield mk_rsn(bytes([48, 10, 1, 0, 0, 15, 172, 3, 1, 0, 0, 0]))  # pw_cnt=1, rem=2 -> short pw
        yield mk_rsn(build_rsn(grp=3, pw=(32,), akms=(0x02ac0f00,)))  # all pw unsupported
        yield mk_rsn(build_rsn(grp=3, pw=(3, 2, 32), akms=(0x02ac0f00,), ovr=True))
        # 3) AKM truncation, akm_cnt==0 (rem=0 vs rem>0), short akm list, ALL AKM selectors + unknown selectors in each binary-search subtree
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=None))  # rem=0 after pw
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=None, extra=b"\x00"))  # rem=1 -> short akm count
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=()))  # akm_cnt=0, rem=0
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(), extra=b"\x00\x00"))  # akm_cnt=0, rem=2 (cap=0)
        yield mk_rsn(bytes([48, 16, 1, 0, 0, 15, 172, 3, 1, 0, 0, 15, 172, 3, 1, 0, 0, 0]))  # akm_cnt=1, rem=2
        all_akms = (
            0x029a6f50, 0x08ac0f00, 0x04ac0f00, 0x01ac0f00, 0x02ac0f00, 0x03ac0f00,
            0x05ac0f00, 0x06ac0f00, 0x07ac0f00, 0x12ac0f00, 0x09ac0f00, 0x0cac0f00,
            0x0aac0f00, 0x18ac0f00, 0x19ac0f00,
        )
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=all_akms, cap=0x0cc0))  # exercises every AKM compare + SPP bits 10,11
        # 4) Cap/PMKID/GMGMT parsing: rem=1 (short cap), rem=2 (cap only), rem=3 (short pmkid cnt), short pmkid list, pmkid valid + short gmgmt, gmgmt=9/13/14/invalid
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), extra=b"\x00"))  # rem=1 -> short cap
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, extra=b"\x00"))  # rem=1 -> short pmkid cnt
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, extra=b"\x01\x00\x00\x00"))  # pmkid cnt=1, rem=2 -> short pmkid list
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(1,), extra=b"\x00\x00"))  # short gmgmt
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(1,), gmgmt=9))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(), gmgmt=13))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(), gmgmt=14))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(), gmgmt=5))  # invalid gmgmt
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0040, pmkids=(), gmgmt=9), nvs864=0)  # pmf disabled + MFPR -> fail
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0000), nvs864=0)  # pmf disabled + !MFPR -> ok
        # 5) PMF cipher checks (.L363/.L366/.L368): pw=11/12, pw=1 (TKIP) with MFPR (se52=0 vs non-0), pw=1 !MFPR with grp=3/11/1 & AKMs (OWE/SAE/FT-SAE/SAE-EXT/PSK)
        yield mk_rsn(build_rsn(grp=3, pw=(11,), akms=(0x02ac0f00,), cap=0x0080))
        yield mk_rsn(build_rsn(grp=3, pw=(1,), akms=(0x02ac0f00,), cap=0x00c0), se52=0)
        yield mk_rsn(build_rsn(grp=3, pw=(1,), akms=(0x02ac0f00,), cap=0x00c0), se52=arena + 0x1500)
        yield mk_rsn(build_rsn(grp=3, pw=(1,), akms=(0x02ac0f00,), cap=0x0080))  # grp=3 -> .L368
        yield mk_rsn(build_rsn(grp=11, pw=(1,), akms=(0x02ac0f00,), cap=0x0080))  # grp=11 -> .L368
        yield mk_rsn(build_rsn(grp=1, pw=(1,), akms=(0x12ac0f00,), cap=0x0080))  # OWE + TKIP -> .L369
        yield mk_rsn(build_rsn(grp=1, pw=(1,), akms=(0x08ac0f00,), cap=0x0080))  # SAE + TKIP -> .L369
        yield mk_rsn(build_rsn(grp=1, pw=(1,), akms=(0x09ac0f00,), cap=0x0080))  # FT-SAE + TKIP -> .L369
        yield mk_rsn(build_rsn(grp=1, pw=(1,), akms=(0x08ac0f00, 0x09ac0f00, 0x18ac0f00), cap=0x0080))  # 0x50200 -> .L369
        yield mk_rsn(build_rsn(grp=1, pw=(1,), akms=(0x02ac0f00,), cap=0x0080))  # PSK + TKIP -> .L368
        # 6) Enterprise Suite-B-192 (.L372), DPP (.L373, .L403/.L410/.L411)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x0cac0f00,), cap=0x00c0), ent=1, ic440=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x0cac0f00,), cap=0x0080), ent=1, ic440=1)  # no MFPR
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x029a6f50,), cap=0x0080), ic756=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x029a6f50,), cap=0x0040), nvs864=1, ic756=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x029a6f50,), cap=0x0040), nvs864=1, ic756=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x029a6f50,), cap=0x0000), nvs864=1, ic756=1)
        # 7) WPA3 / SAE / FT-SAE / SAE-EXT (.L375..L395)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x18ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1)  # transition SAE-EXT
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1, nvs1044=1, ft=1)  # transition FT-SAE
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x08ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1, nvs1044=1, ft=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x06ac0f00), cap=0x0080), wpa3=1, nvs1044=0)  # fallback PSK-SHA256
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1, nvs1044=0)  # fallback PSK
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x04ac0f00), cap=0x0080), wpa3=1, nvs1044=0)  # fallback fail (.L383)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1)  # transition SAE (.L381)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x18ac0f00,), cap=0x00c0), wpa3=1)  # pure SAE-EXT (.L379)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00,), cap=0x00c0), wpa3=1, nvs1044=1, ft=1)  # pure FT-SAE
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00, 0x08ac0f00), cap=0x00c0), wpa3=1, nvs1044=1, ft=0)  # pure SAE
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x09ac0f00,), cap=0x00c0), wpa3=1, nvs1044=0)  # pure fail (.L392)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00,), cap=0x00c0), wpa3=1)  # pure SAE (.L390)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00,), cap=0x0080), wpa3=1)  # pure no MFPR (.L387)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x06ac0f00), cap=0x0080), wpa3=0)  # wpa3 off -> PSK-SHA256
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0080), wpa3=0)  # wpa3 off -> PSK
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00,), cap=0x0080), wpa3=0)  # wpa3 off -> fail
        yield mk_rsn(build_rsn(grp=1, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1)  # grp=1 -> .L378
        # 8) OWE (.L377/.L397/.L413), Enterprise (.L396/.L399/.L401/.L402/.L424), FT-PSK (.L398/.L404/.L406/.L407), PSK-SHA256/PSK (.L403)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x12ac0f00,), cap=0x00c0), nvs1045=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x12ac0f00,), cap=0x00c0), nvs1045=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x12ac0f00,), cap=0x0080))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00,), cap=0x00c0), ent=1, ic440=1)  # 1X-SHA256 MFPR
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00,), cap=0x0080), ent=1, ic440=1)  # 1X-SHA256 MFPC
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00, 0x01ac0f00), cap=0x00c0), ent=1, ic440=1, se52=arena + 0x1500)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00, 0x01ac0f00), cap=0x0000), ent=1, ic440=1)  # no pmf -> .L399
        yield mk_rsn(build_rsn(grp=1, pw=(3,), akms=(0x05ac0f00,), cap=0x0080), ent=1, ic440=1)  # grp=1 -> .L399
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x01ac0f00,), cap=0x0080), ent=1, ic440=1)  # 1X -> .L454
        yield mk_rsn(build_rsn(grp=3, pw=(1,), akms=(0x01ac0f00,), cap=0x0000), ent=1, ic440=1)  # TKIP ent -> .L420
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x01ac0f00,), cap=0x0080), ent=0, ic440=0)  # ent off, akm=0x10 -> .L414/.LANCHOR47
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x04ac0f00,), cap=0x0080), nvs1044=1, ft=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x04ac0f00, 0x06ac0f00), cap=0x0080), nvs1044=1, ft=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x04ac0f00, 0x02ac0f00), cap=0x0080), nvs1044=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x04ac0f00,), cap=0x0080), nvs1044=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x06ac0f00,), cap=0x0080))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080), ic440=1)  # ic440=1 + PSK -> .L424
        # 9) Final checks (.L418/.L419/.L421/.L422): ic659=1 with ic440=1/0, akm=0x10, MFPR=0/1, authmode 6/7 vs other
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x01ac0f00,), cap=0x00c0), ent=1, ic440=1, ic659=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00,), cap=0x0080), ent=1, ic440=1, ic659=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00,), cap=0x00c0), ent=1, ic440=1, ic659=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00,), cap=0x00c0), wpa3=1, ic659=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080), ic659=1)
        # 10) Remaining edge cases: pmkid_cnt=0 rem=0 (0x2d4/0x2f2), pmf req + !MFPC (0x360), Suite-B ic440=0/ic516=0,
        #     DPP nvs864=0, SAE ic516=0 / cap&128==0 with ic516=1, unknown AKM, OWE nvs864=0, 1X ic440=0,
        #     1X-SHA256+1X se52=0, 1X-SHA256 cap=0 ic516=1, pw_cnt=0 + valid AKM (0x82a), TKIP + authmode!=3/5 (0x8c2),
        #     truncated right after pw_cnt / akm_cnt / mid-pw-list
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080, pmkids=()))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0000), nvs864=1, nvs865=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x0cac0f00,), cap=0x00c0), ent=1, ic440=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x0cac0f00,), cap=0x0040), ent=1, ic440=1, nvs864=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x0cac0f00,), cap=0x0000), ent=1, ic440=1, nvs864=1, ic516=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x029a6f50,), cap=0x0080), nvs864=0, ic756=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0000), wpa3=1, ic516=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0040), wpa3=1, nvs864=0, ic516=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0000), wpa3=1, nvs864=1, ic516=1)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x07ac0f00,), cap=0x0080))
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x12ac0f00,), cap=0x0000), nvs864=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x01ac0f00,), cap=0x0080), ent=1, ic440=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00, 0x01ac0f00), cap=0x0080), ent=1, ic440=1, se52=0)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x05ac0f00,), cap=0x0000), ent=1, ic440=1, se52=0, ic516=1)
        yield mk_rsn(build_rsn(grp=3, pw=(), akms=(0x02ac0f00,), cap=0x0080))
        yield mk_rsn(build_rsn(grp=3, pw=(1,), akms=(0x029a6f50,), cap=0x0080), ic756=1)
        yield mk_rsn(bytes([48, 8, 1, 0, 0, 15, 172, 3, 1, 0]))  # pw_cnt=1, s4=0 -> 0x998
        yield mk_rsn(bytes([48, 12, 1, 0, 0, 15, 172, 3, 2, 0, 0, 15, 172, 3]))  # pw_cnt=2, 1 entry -> 0x9aa
        yield mk_rsn(bytes([48, 14, 1, 0, 0, 15, 172, 3, 1, 0, 0, 15, 172, 3, 1, 0]))  # akm_cnt=1, a3=0 -> 0x91e
        # 11) Truncation boundaries (pilot sweep survivors). Bytes after the IE length are
        #     deterministic trailing data that only an over-read (or a missed truncation) sees.
        trail = bytes([0x00, 0x0f, 0xac, 0x04]) * 6
        pfx_pw = bytes([1, 0, 0, 15, 172, 3])  # version + group CCMP
        pfx_akm = pfx_pw + bytes([1, 0, 0, 15, 172, 4])  # + one pairwise CCMP
        yield mk_rsn(bytes([48, 3, 1, 0, 0]) + trail)  # group cipher: rem=3 truncated
        yield mk_rsn(bytes([48, 5, 1, 0, 0, 15, 172]) + trail)  # group cipher: rem=5 not truncated
        yield mk_rsn(bytes([48, 9]) + pfx_pw + bytes([1, 0, 0]) + trail)  # pairwise list: rem=1
        yield mk_rsn(bytes([48, 11]) + pfx_pw + bytes([1, 0, 0, 15, 172]) + trail)  # pairwise list: rem=3
        # pairwise count=2 with rem=5: retail reads the second (partial) suite, which is the better one
        yield mk_rsn(bytes([48, 13]) + pfx_pw + bytes([2, 0, 0, 15, 172, 2, 0]) + bytes([15, 172, 4]) + b"\x00" * 24,
                     nvs864=0)
        yield mk_rsn(bytes([48, 15]) + pfx_akm + bytes([1, 0, 0]) + trail)  # AKM list: rem=1
        yield mk_rsn(bytes([48, 17]) + pfx_akm + bytes([1, 0, 0, 15, 172]) + trail)  # AKM list: rem=3
        # AKM count=2 with rem=5: retail reads the second (partial) selector, SAE after an unknown one
        yield mk_rsn(bytes([48, 19]) + pfx_akm + bytes([2, 0]) + pack("<I", 0x07ac0f00) + b"\x00"
                     + bytes([15, 172, 8]) + b"\x00" * 24, nvs864=0, wpa3=1)
        akm_psk = pack("<H", 1) + pack("<I", 0x02ac0f00)
        pfx_cap = pfx_akm + akm_psk + pack("<H", 0x0080)
        # PMKID count=1 with 0, 1 and exactly 16 list bytes
        yield mk_rsn(bytes([48, len(pfx_cap) + 2]) + pfx_cap + bytes([1, 0]) + b"\x11" * 16 + bytes([0, 15, 172, 9]) + trail)
        yield mk_rsn(bytes([48, len(pfx_cap) + 3]) + pfx_cap + bytes([1, 0, 0x11]) + b"\x11" * 15 + bytes([0, 15, 172, 9]) + trail)
        yield mk_rsn(build_rsn(grp=3, pw=(4,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(1,)) + trail)
        # group management cipher: rem=3 after an empty PMKID list
        yield mk_rsn(build_rsn(grp=3, pw=(4,), akms=(0x02ac0f00,), cap=0x0080, pmkids=(), extra=bytes([0, 15, 172])) + bytes([9]) + trail)
        # 12) AKM selection masks (pilot sweep survivors)
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x02ac0f00,), cap=0x0080), ic756=1)  # PSK only, DPP configured
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00, 0x02ac0f00), cap=0x0080), wpa3=1, nvs1044=1, ft=1)  # SAE+PSK, FT on
        yield mk_rsn(build_rsn(grp=3, pw=(3,), akms=(0x08ac0f00,), cap=0x00c0), wpa3=1, nvs1044=1, ft=1)  # pure SAE, FT on
        return
    return FALLTHROUGH
