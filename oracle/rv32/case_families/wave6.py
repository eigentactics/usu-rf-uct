# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave6', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    key = arena + 0x1000
    cipher = arena + 0x1100
    eb = arena + 0x1200
    eb_inner = arena + 0x1300
    eb_tx = arena + 0x1400
    frame = arena + 0x2000
    if name in ("ccmp_encap", "gcmp_encap"):
        buf_cur = arena + 0x2020
        for iv_lo, iv_hi, keyid in product((0, 0xfffffffe, 0x12345678), (0, 0x0102), (0x00, 0x40)):
            yield case((key, eb, keyid), [
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb_inner + 4, pack("<I", buf_cur)),
                (key + 152, pack("<II", iv_lo, iv_hi)),
                (buf_cur - 16, b"\x00" * 16),
            ])
        # Security audit: make the packet-number boundary carry observable.
        yield case((key, eb, 0xc0), [
            (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
            (eb_inner + 4, pack("<I", buf_cur)),
            (key + 152, pack("<II", 0xfffffffe, 0xffff)),
            (buf_cur - 16, b"\xa5" * 16),
        ])
        return
    if name in ("ccmp_decap", "gcmp_decap"):
        hdrlen = 24
        if name == "gcmp_decap":
            # Extra gcmp_decap cases. The shared loop below fills IV byte 2
            # with 0 and keeps PN bytes 1, 4, 5 and 7 and the length's high
            # byte at 0, so byte-assembly mutants survived it. These cases
            # put a distinct value in every IV byte, use lengths above 255,
            # and place the replay state on each side of the all-ones
            # sentinel and of the borrow in the 48-bit window check.
            for iv3, (rx_lo, rx_hi), (pkt_lo, pkt_hi), plen in (
                (0x01, (0, 0), (1, 0), 0x1234),                    # ExtIV clear, bit 0 set
                (0x21, (0, 0), (0x44332211, 0x6655), 0x1234),       # distinct PN bytes
                (0x20, (0x10, 0), (0xa4b3c2d1, 0xf5e6), 0x01ff),    # high bytes set
                (0x20, (0xffffffff, 0), (0x10, 0), 0x1234),         # lo sentinel only, PN behind
                (0x20, (0xffffffff, 5), (0x10, 4), 0x1234),         # lo sentinel only, PN behind
                (0x20, (0x10, 0xffffffff), (0x10, 0x7fff), 0x1234), # hi sentinel only, window 0x8000
                (0x20, (0x10, 0xffffffff), (0x10, 0x7ffe), 0x1234), # hi sentinel only, window 0x7fff
                (0x20, (0x10, 1), (0x20, 0), 0x1234),               # high word behind
                (0x20, (0, 1), (5, 1), 0x1234),                     # old_lo 0: pn_lo == delta_lo
                (0x20, (0, 1), (0, 2), 0x1234),                     # old_lo 0, pn_lo 0
                (0x20, (0x10, 0x7fff), (0x0f, 0xffff), 0x1234),     # borrow into high word
            ):
                iv = bytes([
                    pkt_lo & 0xff, (pkt_lo >> 8) & 0xff, 0x5a, iv3,
                    (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                    pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
                ])
                yield case((key, eb, hdrlen), [
                    (arena + 0x864, pack("<I", 2)),
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", 8, 16)),
                    (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", plen)),
                    (eb_inner + 4, pack("<I", frame)),
                    (frame + hdrlen, iv),
                ])
        for extiv, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
            (0x00, (0, 0), (1, 0)),
            (0x20, (0xffffffff, 0xffffffff), (0x10, 0)),
            (0x20, (0xffffffff, 0), (0x10, 1)),
            (0x20, (0x10, 0), (0x10, 0)),
            (0x20, (0x20, 0), (0x10, 0)),
            (0x20, (0x10, 0), (0x20, 0)),
            (0x20, (0x10, 1), (0x10, 2)),
        ):
            iv = bytes([
                pkt_lo & 0xff, (pkt_lo >> 8) & 0xff, 0, extiv,
                (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
            ])
            yield case((key, eb, hdrlen), [
                (arena + 0x864, pack("<I", 2)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 8, 8 if name == "ccmp_decap" else 16)),
                (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + hdrlen, iv),
            ])
        if name == "ccmp_decap":
            # Every PN byte distinct and nonzero (kills IV byte-index and shift
            # mutants through the stored replay counter), keyid bits without
            # ExtIV, exactly one replay half at 0xffffffff, PN-high deltas that
            # reach bit 15 only under a mutated subtraction or borrow, and an
            # ebuf length above 255.
            pn_lo, pn_hi = 0x44332211, 0x6655
            for tid, extiv, (rx_lo, rx_hi), (p_lo, p_hi), elen, (chl, ctl), hl in (
                (2, 0x20, (0, 0), (pn_lo, pn_hi), 0x1234, (8, 8), 24),
                (0, 0x20, (0x11, 0x0100), (pn_lo, pn_hi), 0x0201, (8, 8), 30),
                (5, 0xe0, (pn_lo - 1, pn_hi), (pn_lo, pn_hi), 0x03f0, (6, 10), 26),
                (2, 0x01, (0, 0), (pn_lo, pn_hi), 0x1234, (8, 8), 24),
                (2, 0xdf, (0, 0), (pn_lo, pn_hi), 0x1234, (8, 8), 24),
                (2, 0x20, (5, 0xffffffff), (0, 0x8000), 0x0180, (8, 8), 24),
                (2, 0x20, (5, 0xffffffff), (0, 0x7ffe), 0x0180, (8, 8), 24),
                (2, 0x20, (0xffffffff, 5), (0, 0), 0x0180, (8, 8), 24),
                (2, 0x20, (0xffffffff, 5), (0, 6), 0x0180, (8, 8), 24),
                (2, 0x20, (0, 0x7000), (0, 0x7001), 0x0180, (8, 8), 24),
                (2, 0x20, (0x10, 0), (0x10, 0x8000), 0x0180, (8, 8), 24),
                (2, 0x20, (0x10, 0), (0x10, 0x7fff), 0x0180, (8, 8), 24),
                (2, 0x20, (0x11, 0), (0x10, 0x8000), 0x0180, (8, 8), 24),
                (2, 0x20, (0x11, 0), (0x10, 0x8001), 0x0180, (8, 8), 24),
                (2, 0x20, (pn_lo, pn_hi), (pn_lo, pn_hi), 0x0180, (8, 8), 24),
            ):
                iv = bytes([
                    p_lo & 0xff, (p_lo >> 8) & 0xff, 0xa5, extiv,
                    (p_lo >> 16) & 0xff, (p_lo >> 24) & 0xff,
                    p_hi & 0xff, (p_hi >> 8) & 0xff,
                ])
                yield case((key, eb, hl), [
                    (arena + 0x864, pack("<I", tid)),
                    (key + 160, pack("<I", cipher)),
                    (cipher + 4, pack("<II", chl, ctl)),
                    (key + 8 + tid * 8, pack("<II", rx_lo, rx_hi)),
                    (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", elen)),
                    (eb_inner + 4, pack("<I", frame)),
                    (frame + hl, iv),
                ])
        # Security audit: distinguish replay slots selected by TID and exercise
        # a receive low-word wrap.  GCMP previously had only TID 2 cases; the
        # CCMP additions retain the same cross-cipher invariant.
        for tid, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
            (0, (0x11111111, 0x0101), (0x22222222, 0x0101)),
            (15, (0x33333333, 0x0202), (0x44444444, 0x0202)),
            (7, (0xfffffffe, 0x1234), (0x00000001, 0x1235)),
        ):
            iv = bytes([
                pkt_lo & 0xff, (pkt_lo >> 8) & 0xff, 0xa5, 0x20,
                (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
            ])
            yield case((key, eb, hdrlen), [
                (arena + 0x864, pack("<I", tid)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 8, 8 if name == "ccmp_decap" else 16)),
                (key + 8 + tid * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 0x0123)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + hdrlen, iv),
            ])
        return
    if name == "ieee80211_decrypt_espnow_pkt":
        for key_ret in (0, key):
            yield case((eb,), [
                (arena + 0x870, pack("<I", key_ret)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 8, 8)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb_inner + 4, pack("<I", frame)),
            ])
        return
    if name == "ieee80211_ccmp_decrypt":
        # NULL key -> -1; short packet (len<=31) -> 260; extiv=0 -> -1; reserved!=0 -> -1; replay -> -1; ok -> 0
        yield case((eb, 0), [])
        yield case((eb, key), [(eb + 20, pack("<HH", 10, 20))])
        for extiv, rsv, (rx_lo, rx_hi), (pkt_lo, pkt_hi), *extra in (
            (0x00, 0, (0, 0), (1, 0)),
            (0x20, 1, (0, 0), (1, 0)),
            (0x20, 0, (0xffffffff, 0xffffffff), (0x10, 0)),
            (0x20, 0, (0xffffffff, 0), (0x10, 1)),
            (0x20, 0, (0x10, 0), (0x10, 0)),
            (0x20, 0, (0x20, 0), (0x10, 0)),
            (0x20, 0, (0x10, 0), (0x20, 0)),
            (0x20, 0, (0x10, 1), (0x10, 2)),
            (0x21, 0, (0, 0), (1, 0)),                                # reserved key-ID bit 0 set
            (0x20, 0, (0x01020304, 0x0506), (0x11223344, 0x5566)),    # every PN byte distinct: accepted
            (0x20, 0, (0x10, 0), (0x10, 0x8000)),                     # PN - RSC == 1 << 47: replay
            (0x20, 0, (0x10, 0), (0x0f, 0x8000)),                     # PN - RSC == (1 << 47) - 1: accepted
            (0x20, 0, (0x10, 0), (0x20, 0), (24, 7)),                 # hdr_len + len == 31 -> 260
            (0x20, 0, (0x10, 0), (0x20, 0), (24, 8)),                 # hdr_len + len == 32: checked
        ):
            lens = extra[0] if extra else (24, 40)
            iv = bytes([
                pkt_lo & 0xff, (pkt_lo >> 8) & 0xff, rsv, extiv,
                (pkt_lo >> 16) & 0xff, (pkt_lo >> 24) & 0xff,
                pkt_hi & 0xff, (pkt_hi >> 8) & 0xff,
            ])
            yield case((eb, key), [
                (arena + 0x864, pack("<I", 2)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 8, 8)),
                (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 20, pack("<HH", *lens)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + 24, iv),
            ])
        return
    if name == "ieee80211_ccmp_encrypt":
        osi = arena + 0x1c00
        wpa = arena + 0x37c0
        enc_src = arena + 0x2400
        for (iv_lo, iv_hi), enc_ret in product(((0xffffffff, 0xffffffff), (0x12345678, 0x0102)), (0, enc_src)):
            yield case((eb, key), [
                (arena + 0x840, pack("<I", osi)),
                (osi + 176, pack("<I", wave6_callbacks.cb_addr("osi_free_cb"))),
                (wpa + 32, pack("<I", wave6_callbacks.cb_addr("wpa_ccmp_encrypt_cb"))),
                (arena + 0x874, pack("<I", enc_ret)),
                (arena + 0x878, pack("<I", 32)),
                (enc_src, b"\x55" * 32),
                (key + 152, pack("<II", iv_lo, iv_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 20, pack("<HH", 24, 16)),
                (eb + 44, pack("<I", eb_tx)),
                (eb_tx + 0, pack("<I", 0xff)), (eb_tx + 16, pack("<H", 0x1005)),
                (eb_inner + 4, pack("<I", frame)),
                (frame, b"\xaa" * 40),
            ])
        return
    if name == "sms4_encap":
        buf_cur = arena + 0x2020
        yield case((key, 0, 1), [])
        for flags, iv_lo, iv_hi in product((0, 2), (0, 0xffffffff, 0x12345678), (0, 0x0102)):
            yield case((key, eb, 1), [
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb + 44, pack("<I", eb_tx)), (eb_tx, pack("<I", flags)),
                (eb_inner + 4, pack("<I", buf_cur)),
                (key + 152, pack("<II", iv_lo, iv_hi)),
                (buf_cur - 24, b"\x00" * 24),
            ])
        yield case((key, eb, 1), [
            (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
            (eb + 44, pack("<I", eb_tx)), (eb_tx, pack("<I", 2)),
            (eb_inner + 4, pack("<I", buf_cur)),
            (key + 152, pack("<II", 0xffffffff, 0xffff)),
            (buf_cur - 24, b"\xa5" * 24),
        ])
        # pp-round3: flags with bit 0 (only bit 1 picks the increment), IV high words with
        # four distinct bytes, and a dirty header area, so every PN byte's source and
        # destination show (a store that moves to the next byte leaves its own byte dirty).
        for flags, iv_lo, iv_hi in ((1, 0x12345678, 0x44332211), (3, 0xfffffffe, 0x88776655),
                                    (0xfffffffd, 0x0a0b0c0d, 0xddccbbaa)):
            yield case((key, eb, 3), [
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb + 44, pack("<I", eb_tx)), (eb_tx, pack("<I", flags)),
                (eb_inner + 4, pack("<I", buf_cur)),
                (key + 152, pack("<II", iv_lo, iv_hi)),
                (buf_cur - 32, bytes((0xa5 + 3 * i) & 0xff for i in range(64))),
            ])
        return
    if name == "sms4_decap":
        hdrlen = 24
        for (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
            ((0xffffffff, 0xffffffff), (0x10, 0)),
            ((0xffffffff, 0), (0x10, 1)),
            ((0x10, 0), (0x10, 0)),
            ((0x20, 0), (0x10, 0)),
            ((0x10, 0), (0x20, 0)),
            ((0x10, 1), (0x10, 2)),
        ):
            yield case((key, eb, hdrlen), [
                (arena + 0x864, pack("<I", 2)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 18, 16)),
                (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 100)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + hdrlen, pack("<BBII", 0, 0, pkt_lo, pkt_hi)),
            ])
        # Security audit: prove the received PN is recorded in the selected
        # TID slot and preserve the retail result at a low-word wrap.
        for tid, (rx_lo, rx_hi), (pkt_lo, pkt_hi) in (
            (0, (0x11111111, 0x0101), (0x22222222, 0x0101)),
            (15, (0x33333333, 0x0202), (0x44444444, 0x0202)),
            (7, (0xfffffffe, 0x1234), (0x00000001, 0x1235)),
        ):
            yield case((key, eb, hdrlen), [
                (arena + 0x864, pack("<I", tid)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 18, 16)),
                (key + 8 + tid * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", 0x0123)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + hdrlen, pack("<BBII", 0, 0, pkt_lo, pkt_hi)),
            ])
        # Appended strict-survivor cases (the cases above are unchanged).
        # A record with only one word all-ones still takes the PN check, so a
        # replayed PN logs; old_lo == 0 separates the borrow test `pn_lo <
        # diff_lo` from `<=`; equal high words of 0x4000 make `pn_hi + old_hi`
        # set the 0x8000 replay bit; lengths above 255 expose the high byte.
        for (rx_lo, rx_hi), (pkt_lo, pkt_hi), length in (
            ((0xffffffff, 5), (0xffffffff, 5), 100),
            ((5, 0xffffffff), (5, 0xffffffff), 100),
            ((0, 0), (5, 0), 100),
            ((0x10, 0x4000), (0x20, 0x4000), 100),
            ((0x10, 0), (0x20, 0), 0x122),
            ((0x10, 0), (0x20, 0), 0x5dc),
        ):
            yield case((key, eb, hdrlen), [
                (arena + 0x864, pack("<I", 2)),
                (key + 160, pack("<I", cipher)),
                (cipher + 4, pack("<II", 18, 16)),
                (key + 8 + 2 * 8, pack("<II", rx_lo, rx_hi)),
                (eb + 4, pack("<I", eb_inner)), (eb + 22, pack("<H", length)),
                (eb_inner + 4, pack("<I", frame)),
                (frame + hdrlen, pack("<BBII", 0, 0, pkt_lo, pkt_hi)),
            ])
        return
    return FALLTHROUGH
