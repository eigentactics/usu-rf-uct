# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave5', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    if name == "ieee80211_getmgtframe":
        out_ptr = arena + 0x1000
        eb = arena + 0x1200
        eb_inner = arena + 0x1300
        buf_base = arena + 0x2000
        for alloc_ret, hdr_len, pkt_len in product((0, eb), (24, 32), (10, 64, 100, 300)):
            yield case((out_ptr, hdr_len, pkt_len), [
                (arena + 0x860, pack("<I", alloc_ret)),
                (out_ptr, pack("<I", 0)),
                (eb + 4, pack("<I", eb_inner)),
                (eb + 22, pack("<H", 0)),
                (eb_inner + 4, pack("<I", buf_base)),
            ])
        return
    if name == "ieee80211_getbcnframe":
        out_ptr = arena + 0x1000
        eb = arena + 0x1200
        eb_inner = arena + 0x1300
        buf_base = arena + 0x2000
        bcn_eb = arena + 0x3700
        bcn_idx = arena + 0x3720
        menucfg = arena + 0x3740
        for existing_eb, alloc_ret, cfg_len in product((0, eb), (0, eb), (512, 752, 1024)):
            yield case((out_ptr, 24, 128), [
                (bcn_idx, bytes([1])),
                (bcn_eb + 4, pack("<I", existing_eb)),
                (menucfg + 56, pack("<I", cfg_len)),
                (arena + 0x860, pack("<I", alloc_ret)),
                (out_ptr, pack("<I", 0)),
                (eb + 4, pack("<I", eb_inner)),
                (eb + 22, pack("<H", 0)),
                (eb_inner + 4, pack("<I", buf_base)),
            ])
        return
    if name == "ieee80211_proto_attach":
        obj = arena + 0x1000
        for init_flags in (0, 0x1234, 0xffffffff):
            yield case((obj,), [(obj + 12, pack("<I", 0)), (obj + 28, pack("<I", init_flags))])
        return
    if name == "ieee80211_gettid":
        hdr = arena + 0x1000
        # Mgmt (type=0), ctrl (type=4), non-QoS data (type=8), QoS data (0x88) 3-addr and 4-addr (fc1&3==3)
        for fc0, fc1, q24, q30 in (
            (0x00, 0x00, 0x05, 0x07),
            (0x04, 0x00, 0x05, 0x07),
            (0x08, 0x00, 0x05, 0x07),
            (0x88, 0x01, 0x35, 0x27),
            (0x88, 0x03, 0x35, 0x27),
        ):
            yield case((hdr,), [(hdr, bytes([fc0, fc1]) + b"\x00" * 22 + bytes([q24]) + b"\x00" * 5 + bytes([q30]))])
        return
    if name == "ieee80211_set_shortslottime":
        obj = arena + 0x1000
        for init_flags, on in product((0, 1024, 0xffffffff), (0, 1)):
            yield case((obj, on), [(obj + 28, pack("<I", init_flags))])
        return
    if name in ("ieee80211_wme_initparams", "ieee80211_rfid_locp_recv_close"):
        yield case((), [])
        return
    if name == "ieee80211_wme_updateparams":
        wme = arena + 0x1000
        improve = arena + 0x3780
        # 4 AC entries at wme+3 + 7*i: [aifsn, cwmin, cwmax, txop]
        # AC0: aifsn==0 (skip), AC1: cwmax < cwmin (skip), AC2 & AC3: valid
        entries = (
            bytes([0, 3, 7, 0, 0, 0, 0]) +
            bytes([2, 7, 3, 0, 0, 0, 0]) +
            bytes([3, 4, 10, 47, 0, 0, 0]) +
            bytes([2, 2, 3, 94, 0, 0, 0])
        )
        for imp in (0, 1):
            yield case((0, wme), [(wme + 3, entries), (improve, bytes([imp]))])
        return
    if name == "ieee80211_mlme_connect_bss":
        bss = arena + 0x1000
        sta = arena + 0x1400
        for reconnect, auth in product((0, 1), (0, 1, 2)):
            yield case((bss, reconnect, auth), [
                (ic + 16, pack("<I", sta)),
                (bss + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (sta + 156, b"\x00" * 8),
                (sta + 228, pack("<I", 0)),
            ])
        return
    if name == "ieee80211_rfid_locp_recv_open":
        for mode in (0, 1, 2, 3, 4, 5):
            yield case((), [(nvs + 0, bytes([mode]))])
        return
    if name in ("ieee80211_rfid_locp_recv_reset", "unregister_ieee80211_rfid_locp_recv_cb"):
        yield case((), [(ic + 452, pack("<I", 0xdeadbeef))])
        return
    if name == "ieee80211_rfid_locp_recv":
        pkt = arena + 0x1000
        cb = wave5_callbacks.cb_addr("rfid_recv_cb")
        for flags, fn_ptr in product((0, 1, 2, 3), (0, cb)):
            yield case((pkt, 0x55 + flags, -40 - flags), [(pkt + 4, bytes([flags])), (ic + 452, pack("<I", fn_ptr))])
        return
    if name == "register_ieee80211_rfid_locp_recv_cb":
        for fn_ptr in (0, 0x12345678):
            yield case((fn_ptr,), [(ic + 452, pack("<I", 0xdeadbeef))])
        return
    if name in ("wep_encap", "tkip_encap"):
        key = arena + 0x1000
        eb = arena + 0x1200
        eb_inner = arena + 0x1300
        buf_cur = arena + 0x2020
        if name == "wep_encap":
            yield case((key, 0, 0x40), [])
            for iv_lo, iv_hi, keyid in product((0, 0xfffffffe, 0x123456), (0, 1), (0x00, 0x40, 0xc0)):
                yield case((key, eb, keyid), [
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", buf_cur)),
                    (key + 152, pack("<II", iv_lo, iv_hi)),
                    (buf_cur - 16, b"\x00" * 16),
                ])
        else:
            for ic28, iv_lo, iv_hi, keyid in product((0, 0x04000000), (0, 0xfffffffe, 0x123456), (0, 0x102), (0x00, 0x40)):
                yield case((key, eb, keyid), [
                    (ic + 28, pack("<I", ic28)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", buf_cur)),
                    (key + 152, pack("<II", iv_lo, iv_hi)),
                    (buf_cur - 16, b"\x00" * 16),
                ])
        # Security audit: exercise the packet-number representation boundary,
        # making both the carry and the emitted header bytes observable.
        yield case((key, eb, 0x40), [
            *(((ic + 28, pack("<I", 0)),) if name == "tkip_encap" else ()),
            (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
            (eb_inner + 4, pack("<I", buf_cur)),
            (key + 152, pack("<II", 0xfffffffe, 0xffff)),
            (buf_cur - 16, b"\xa5" * 16),
        ])
        return
    if name in ("wep_decap", "tkip_decap"):
        key = arena + 0x1000
        cipher = arena + 0x1100
        eb = arena + 0x1200
        eb_inner = arena + 0x1300
        frame = arena + 0x2000
        if name == "wep_decap":
            for hdrlen in (24, 26, 30):
                yield case((key, eb, hdrlen), [
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 4, 4)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", frame)),
                ])
            # Lengths with a nonzero high byte (data frames up to 1,500 bytes):
            # 0x108 - 8 leaves exactly 0x100; 0x5dc and 0x2a3 keep distinct
            # high and low bytes before and after the subtraction.
            for hdrlen, length in ((24, 0x108), (24, 0x5dc), (30, 0x2a3)):
                yield case((key, eb, hdrlen), [
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 4, 4)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", length)),
                    (eb_inner + 4, pack("<I", frame)),
                ])
        else:
            # Test: extiv bit=0, ic28 bit=1, replay (equal, older), initial (-1,-1), newer PN
            hdrlen = 24
            for ic28, extiv, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
                (0, 0x00, (0, 0), (1, 0)),
                (0x04000000, 0x20, (0, 0), (1, 0)),
                (0, 0x20, (0xffffffff, 0xffffffff), (0x10, 0)),
                (0, 0x20, (0xffffffff, 0), (0x10, 1)),
                (0, 0x20, (0x10, 0), (0x10, 0)),
                (0, 0x20, (0x20, 0), (0x10, 0)),
                (0, 0x20, (0x10, 0), (0x20, 0)),
                (0, 0x20, (0x10, 1), (0x10, 2)),
            ):
                iv = bytes([
                    (pkt_lo >> 8) & 0xff, 0x20, pkt_lo & 0xff, extiv,
                    (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                    pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
                ])
                yield case((key, eb, hdrlen), [
                    (ic + 28, pack("<I", ic28)),
                    (arena + 0x864, pack("<I", 2)),  # tid = 2
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 8, 12)),
                    (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", frame)),
                    (frame + hdrlen, iv),
                ])
        if name == "tkip_decap":
            # Strict-survivor cases (appended; the cases above are unchanged).
            # iv byte order: TSC1, WEPSeed, TSC0, keyid|ExtIV, TSC2..TSC5.
            for ic28, keyid, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
                # keyid byte 0x01: ExtIV clear but bit 0 set (mask 0x20 vs 0x21)
                (0, 0x01, (0, 0), (1, 0)),
                # countermeasures word bit 0 only (mask 0x04000000 vs 0x04000001)
                (0x00000001, 0x20, (0, 0), (1, 0)),
                # distinct TSC bytes: the stored PN pins every byte position and shift
                (0, 0x20, (0xffffffff, 0xffffffff), (0x44332211, 0x6655)),
                (0, 0x20, (0x10, 0), (0x8877aa99, 0xccbb)),
                # old_lo all-ones but old_hi not: replay check still applies (older PN)
                (0, 0x20, (0xffffffff, 5), (0x10, 1)),
                # old_hi all-ones but old_lo not: replay check applies (delta 0x8000)
                (0, 0x20, (0x10, 0xffffffff), (0x20, 0x7fff)),
                # equal lo, hi ahead by 0x8000, no borrow: rejected
                (0, 0x20, (0x10, 0), (0x10, 0x8000)),
                # lo borrow, hi ahead by 0x8000: delta 0x7fff, accepted
                (0, 0x20, (0x20, 1), (0x10, 0x8001)),
                (0, 0x20, (0x20, 0), (0x10, 0x8000)),
            ):
                iv = bytes([
                    (pkt_lo >> 8) & 0xff, 0x20, pkt_lo & 0xff, keyid,
                    (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                    pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
                ])
                yield case((key, eb, hdrlen), [
                    (ic + 28, pack("<I", ic28)),
                    (arena + 0x864, pack("<I", 2)),  # tid = 2
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 8, 12)),
                    (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", frame)),
                    (frame + hdrlen, iv),
                ])
            # Security audit: pin replay state to the TID selected by the
            # caller and cover a low-word wrap.  Earlier cases selected only
            # TID 2, so an implementation hard-wired to that slot survived.
            for tid, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
                (0, (0x11111111, 0x0101), (0x22222222, 0x0101)),
                (15, (0x33333333, 0x0202), (0x44444444, 0x0202)),
                (7, (0xfffffffe, 0x1234), (0x00000001, 0x1235)),
            ):
                iv = bytes([
                    (pkt_lo >> 8) & 0xff, 0x20, pkt_lo & 0xff, 0x20,
                    (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                    pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
                ])
                yield case((key, eb, hdrlen), [
                    (ic + 28, pack("<I", 0)),
                    (arena + 0x864, pack("<I", tid)),
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 8, 12)),
                    (key + 8 + tid * 8, pack("<II", rx_lo, rx_hi)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                    (eb_inner + 4, pack("<I", frame)),
                    (frame + hdrlen, iv),
                ])
        return
    return FALLTHROUGH
