# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave17', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave17_callbacks as w17
    osi = arena + 0x1c00
    wpa = arena + 0x37c0
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (osi + 176, pack("<I", w17.cb_addr("osi_free_cb"))),
        (osi + 372, pack("<I", w17.cb_addr("osi_zalloc_cb"))),
        (wpa + 24, pack("<I", w17.cb_addr("wpa_cmac_cb"))),
        (wpa + 36, pack("<I", w17.cb_addr("wpa_gmac_cb"))),
    ]
    if name in ("ieee80211_crypto_attach", "ieee80211_crypto_available", "ieee80211_crypto_setkey"):
        yield case((), [])
        return
    if name == "ieee80211_get_cipher_mic_len":
        for c in (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 255):
            yield case((c,), [])
        return
    if name == "ieee80211_crypto_encap":
        ni, eb, cb, key, cipher = arena + 0x1000, arena + 0x1400, arena + 0x1500, arena + 0x1600, arena + 0x1700
        for flags, kix, key_ptr, cip_ptr, ret in (
            (0, 1, key, cipher, 1),      # unicast, success
            (0, 1, key, cipher, 0),      # unicast, encap returns 0
            (0, 1, 0, cipher, 1),        # unicast, NULL key
            (0, 1, key, 0, 1),           # unicast, NULL cipher
            (2, 0, key, cipher, 1),      # mcast kix=0 (<=1 -> keyidx=1)
            (2, 1, key, cipher, 1),      # mcast kix=1 (<=1 -> keyidx=2)
            (2, 3, key, cipher, 1),      # mcast kix=3 (>1 -> keyidx=2)
        ):
            yield case((ni, eb), [
                (eb + 44, pack("<I", cb)), (cb, pack("<I", flags)),
                (ni + 308, bytes([kix, kix])),
                (ic + (kix + 80) * 4, pack("<I", key_ptr)),
                (key + 160, pack("<I", cip_ptr)),
                (cipher + 16, pack("<I", w17.cb_addr("cipher_encap_cb"))),
                (w17.ENCAP_RET, pack("<i", ret)),
            ])
        # Distinct unicast (key_index) and group (gtk_index) slots, each with its own key, and
        # txdesc flag words other than 0/2: bit 0 alone, bits 0+1, everything but bit 1, and
        # group slots 2 and 4 (the `index > 1` boundary of the key-ID computation).
        key2 = arena + 0x1800
        for flags, uix, gix in (
            (1, 5, 1), (3, 5, 1), (0xfffffffd, 5, 1), (0xffffffff, 5, 2),
            (2, 5, 2), (2, 6, 4), (0, 6, 4),
        ):
            yield case((ni, eb), [
                (eb + 44, pack("<I", cb)), (cb, pack("<I", flags)),
                (ni + 308, bytes([uix, gix])),
                (ic + (uix + 80) * 4, pack("<I", key)),
                (ic + (gix + 80) * 4, pack("<I", key2)),
                (key + 160, pack("<I", cipher)), (key2 + 160, pack("<I", cipher)),
                (cipher + 16, pack("<I", w17.cb_addr("cipher_encap_cb"))),
                (w17.ENCAP_RET, pack("<i", 1)),
            ])
        return
    if name == "ieee80211_crypto_decap":
        ni, eb, inner, hdr, key, cipher = arena + 0x1000, arena + 0x1400, arena + 0x1480, arena + 0x1500, arena + 0x1600, arena + 0x1700
        def mk(l20, l22, vap_mode, da0, iv0, iv3, k308, k309, k311_val, key_ptr, ret):
            kix = k308 if (da0 & 1) == 0 else (iv0 if vap_mode == 8 else (k311_val if (iv3 & 0x20) else k309))
            writes = [
                (eb + 4, pack("<I", inner)), (eb + 20, pack("<HH", l20, l22)),
                (inner + 4, pack("<I", hdr)),
                (hdr + 4, bytes([da0])), (hdr + 24, bytes([iv0, 0, 0, iv3])),
                (ni + 308, bytes([k308, k309, 0, k311_val, k311_val, k311_val, k311_val])),
                (ni + 651, bytes([vap_mode])),
                (key + 160, pack("<I", cipher)),
                (cipher + 20, pack("<I", w17.cb_addr("cipher_decap_cb"))),
                (w17.DECAP_RET, pack("<i", ret)),
            ]
            if kix < 20:
                writes.append((ic + (kix + 80) * 4, pack("<I", key_ptr)))
            return writes
        yield case((ni, eb, 24), mk(10, 21, 0, 0, 0, 0, 1, 2, 3, key, 1))        # total=31 <= 31 -> NULL
        yield case((ni, eb, 24), mk(16, 20, 0, 0, 0, 0, 1, 2, 3, key, 1))        # unicast success
        yield case((ni, eb, 24), mk(16, 20, 0, 0, 0, 0, 1, 2, 3, key, 0))        # unicast decap=0 -> NULL
        yield case((ni, eb, 24), mk(16, 20, 0, 0, 0, 0, 1, 2, 3, 0, 1))          # unicast NULL key
        yield case((ni, eb, 24), mk(16, 20, 0, 1, 4, 0x20, 1, 2, 3, key, 1))     # mcast ExtIV non-8 valid kix
        yield case((ni, eb, 24), mk(16, 20, 0, 1, 4, 0x20, 1, 2, 255, key, 1))   # mcast ExtIV non-8 kix=255 -> NULL
        yield case((ni, eb, 24), mk(16, 20, 8, 1, 4, 0x20, 1, 2, 3, key, 1))     # mcast ExtIV vap_mode=8
        yield case((ni, eb, 24), mk(16, 20, 8, 1, 4, 0x00, 1, 2, 3, key, 1))     # mcast !ExtIV vap_mode=8
        yield case((ni, eb, 24), mk(16, 20, 0, 1, 4, 0x00, 1, 2, 3, key, 1))     # mcast !ExtIV non-8
        # Security audit: the two KeyID bits select four distinct receive-key
        # slots.  Earlier cases exercised only KeyID 0, so a fixed selector was
        # not observable.  Low reserved bits remain set in the last case to pin
        # retail's use of bits 6..7 only at this dispatch layer.
        key_slots = (arena + 0x1800, arena + 0x1900,
                     arena + 0x1a00, arena + 0x1b00)
        for keyid, flags in enumerate((0x20, 0x60, 0xa0, 0xff)):
            selected = key_slots[keyid]
            yield case((ni, eb, 24), [
                (eb + 4, pack("<I", inner)), (eb + 20, pack("<HH", 16, 20)),
                (inner + 4, pack("<I", hdr)),
                (hdr + 4, b"\x01"), (hdr + 24, bytes([4, 0, 0, flags])),
                (ni + 308, bytes([1, 2, 0, 7, 8, 9, 10])),
                *[(ic + (slot + 80) * 4, pack("<I", ptr))
                  for slot, ptr in zip((7, 8, 9, 10), key_slots)],
                *[(ptr + 160, pack("<I", cipher)) for ptr in key_slots],
                (cipher + 20, pack("<I", w17.cb_addr("cipher_decap_cb"))),
                (w17.DECAP_RET, pack("<i", 1)),
            ])
        return
    if name == "ieee80211_crypto_bip_encrypt":
        eb, inner, hdr, igtk, aad = arena + 0x1000, arena + 0x1080, arena + 0x1100, arena + 0x1400, arena + 0x1800
        hdr_bytes = bytes([0xc0, 0x3f, 0x11, 0x22]) + bytes(range(0x10, 0x24)) + b"BODYDATA1234" + b"\x00" * 40
        igtk_bytes = pack("<H", 4) + bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0xff]) + bytes(range(32))
        for cipher, kid, igtk_p, z_p, cmac_r, gmac_r, *extra in (
            (9, 3, igtk, aad, 0, 0),      # invalid key_id (<4)
            (9, 4, 0, aad, 0, 0),         # NULL igtk
            (9, 4, igtk, 0, 0, 0),        # zalloc NULL -> 257
            (9, 4, igtk, aad, 0, 0),      # CMAC success (also tests IPN carry)
            (9, 5, igtk, aad, -5, 0),     # CMAC fail
            (13, 4, igtk, aad, 0, 0),     # GMAC-128 success
            (14, 4, igtk, aad, 0, 0),     # GMAC-256 success
            (14, 4, igtk, aad, 0, -7),    # GMAC fail
            (9, 0x104, igtk, aad, 0, 0),  # key ID 0x104: both MMIE key-ID bytes stored, then rejected
            (9, 4, igtk, aad, 0, 0, bytes([0x01, 0x02, 0x03, 0x04, 0x05, 0xff])),  # carry into byte 4, byte 0 kept
            (13, 4, igtk, aad, 0, 0, bytes([0x00, 0xff, 0xff, 0xff, 0xff, 0xff])), # carry into byte 0
        ):
            ipn = extra[0] if extra else bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0xff])
            yield case((0, eb, cipher), [
                *osi_base,
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 12)),
                (inner + 4, pack("<I", hdr)), (hdr, hdr_bytes),
                (igtk, pack("<H", 4) + ipn + bytes(range(32))), (aad, b"\xaa" * 96),
                (w17.ACTIVE_KID_RET, pack("<I", kid)),
                (w17.IGTK_PTR_RET, pack("<I", igtk_p)),
                (w17.ZALLOC_RET, pack("<I", z_p)),
                (w17.CMAC_RET, pack("<i", cmac_r)),
                (w17.GMAC_RET, pack("<i", gmac_r)),
            ])
        return
    if name == "ieee80211_crypto_bip_encrypt_with_key":
        eb, inner, hdr, igtk, aad = arena + 0x1000, arena + 0x1080, arena + 0x1100, arena + 0x1400, arena + 0x1800
        def mk_hdr(fc0):
            return bytes([fc0, 0x3f, 0x11, 0x22]) + bytes(range(0x10, 0x24)) + b"12345678ABCD" + b"\x00" * 40
        igtk_carry = pack("<H", 4) + bytes([0xff, 0xff, 0xff, 0xff, 0xff, 0xff]) + bytes(range(32))
        igtk_norm = pack("<H", 4) + bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x00]) + bytes(range(32))
        yield case((eb, 0, 4, 9), osi_base)
        for fc0, cipher, igtk_b, z_p, cmac_r, gmac_r in (
            (0xc0, 9, igtk_norm, 0, 0, 0),       # zalloc NULL
            (0xc0, 9, igtk_norm, aad, 0, 0),     # non-beacon CMAC ok
            (0x80, 9, igtk_carry, aad, 0, 0),    # beacon (zeros 8B timestamp!) + full IPN wrap
            (0xc0, 9, igtk_norm, aad, -3, 0),    # CMAC fail
            (0xc0, 13, igtk_norm, aad, 0, 0),    # GMAC-128 ok
            (0x80, 14, igtk_norm, aad, 0, -4),   # beacon GMAC-256 fail
            # IPN with a nonzero top byte and key bytes that differ from the zero-filled
            # frame: with the MIC left unwritten (MIC failure), the MMIE's IPN bytes 4..9
            # and the byte after them (mmie[10]) show exactly six IPN bytes were copied.
            (0xc0, 9, pack("<H", 4) + bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x7a]) + bytes(range(0x40, 0x60)), aad, -3, 0),
            (0xc0, 13, pack("<H", 4) + bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x7a]) + bytes(range(0x40, 0x60)), aad, 0, -4),
        ):
            yield case((eb, igtk, 4, cipher), [
                *osi_base,
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", 12)),
                (inner + 4, pack("<I", hdr)), (hdr, mk_hdr(fc0)),
                (igtk, igtk_b), (aad, b"\xaa" * 96),
                (w17.ZALLOC_RET, pack("<I", z_p)),
                (w17.CMAC_RET, pack("<i", cmac_r)),
                (w17.GMAC_RET, pack("<i", gmac_r)),
            ])
        return
    if name == "ieee80211_crypto_bip_verify_with_key":
        eb, inner, hdr, igtk, aad = arena + 0x1000, arena + 0x1080, arena + 0x1100, arena + 0x1400, arena + 0x1800
        cmac_mic = pack("<II", 0x44332211, 0x88776655)
        gmac_mic = pack("<IIII", 0x10203040, 0x50607080, 0x90a0b0c0, 0xd0e0f001)
        igtk_b = pack("<H", 4) + bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x00]) + bytes(range(32))
        yield case((eb, 0, 9), osi_base)
        def mk_pkt(fc0, body_len, tag, mlen, ipn, mic):
            mmie = bytes([tag, mlen, 4, 0]) + ipn + mic
            return bytes([fc0, 0x3f, 0x11, 0x22]) + bytes(range(0x10, 0x24)) + b"12345678ABCD"[:body_len] + mmie
        for fc0, cipher, eb_len, pkt, z_p, cmac_r, gmac_r in (
            (0xc0, 9, 19, mk_pkt(0xc0, 2, 76, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),   # too short (<20)
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 75, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # bad tag
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 15, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # bad len
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x05\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # replay ==
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x04\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # replay <
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), 0, 0, 0),    # zalloc NULL
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # CMAC ok
            (0x80, 9, 30, mk_pkt(0x80, 12, 76, 16, b"\x06\x00\x00\x00\x00\x00", b"\x00" * 8), aad, 0, 0), # beacon MIC mismatch
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, -2, 0), # CMAC fail
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x05\x01\x00\x00\x00\x00", cmac_mic), aad, 0, 0),  # IPN differs at high byte
            (0xc0, 13, 38, mk_pkt(0xc0, 12, 76, 24, b"\x06\x00\x00\x00\x00\x00", gmac_mic), aad, 0, 0), # GMAC-128 ok
            (0xc0, 14, 38, mk_pkt(0xc0, 12, 76, 24, b"\x06\x00\x00\x00\x00\x00", gmac_mic), aad, 0, 0), # GMAC-256 ok
            (0xc0, 13, 38, mk_pkt(0xc0, 12, 76, 24, b"\x05\x01\x00\x00\x00\x00", gmac_mic), aad, 0, -7), # GMAC failure, IPN unchanged
            (0xc0, 13, 38, mk_pkt(0xc0, 12, 76, 24, b"\x05\x01\x00\x00\x00\x00", b"\x00" * 16), aad, 0, 0), # GMAC mismatch, IPN unchanged
            # Exact minimum body length (mic_len + 12): accepted and parsed, CMAC and GMAC.
            (0xc0, 9, 20, mk_pkt(0xc0, 2, 76, 16, b"\x06\x00\x00\x00\x00\x00", cmac_mic), aad, 0, 0),
            (0xc0, 13, 28, mk_pkt(0xc0, 2, 76, 24, b"\x06\x00\x00\x00\x00\x00", gmac_mic), aad, 0, 0),
            # Received IPN newer only in its most significant byte (index 5): not a replay,
            # and all six bytes are saved back into the key after the MIC matches.
            (0xc0, 9, 30, mk_pkt(0xc0, 12, 76, 16, b"\x05\x00\x00\x00\x00\x01", cmac_mic), aad, 0, 0),
        ):
            yield case((eb, igtk, cipher), [
                *osi_base,
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", eb_len)),
                (inner + 4, pack("<I", hdr)), (hdr, pkt),
                (igtk, igtk_b), (aad, b"\xaa" * 96),
                (w17.ZALLOC_RET, pack("<I", z_p)),
                (w17.CMAC_RET, pack("<i", cmac_r)),
                (w17.GMAC_RET, pack("<i", gmac_r)),
            ])
        return
    if name == "ieee80211_crypto_aes_128_cmac_decrypt":
        eb, inner, hdr, igtk, aad = arena + 0x1000, arena + 0x1080, arena + 0x1100, arena + 0x1400, arena + 0x1800
        cmac_mic = pack("<II", 0x44332211, 0x88776655)
        igtk_b = pack("<H", 4) + bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x05]) + bytes(range(32))
        def mk_c(tag, mlen, kid, ipn, mic):
            return bytes([0xc0, 0x3f, 0x11, 0x22]) + bytes(range(0x10, 0x24)) + b"BODYDATA1234" + bytes([tag, mlen, kid & 0xff, kid >> 8]) + ipn + mic
        for eb_len, pkt, z_p, cmac_r in (
            (19, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # <=19 -> 260
            (30, mk_c(75, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # bad tag
            (30, mk_c(76, 15, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # bad len
            (30, mk_c(76, 16, 3, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # bad kid
            (30, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x05", cmac_mic), aad, 0),     # replay
            (30, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), 0, 0),       # zalloc NULL
            (30, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # ok
            (30, mk_c(76, 16, 5, b"\x00\x00\x00\x00\x00\x06", b"\x00" * 8), aad, 0),  # MIC mismatch
            (30, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, -6),    # CMAC fail
            (20, mk_c(76, 16, 4, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0),     # len 20: parsed (MMIE misplaced)
            (30, mk_c(76, 16, 0x104, b"\x00\x00\x00\x00\x00\x06", cmac_mic), aad, 0), # key ID 0x104 -> invalid
        ):
            yield case((0, eb), [
                *osi_base,
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", eb_len)),
                (inner + 4, pack("<I", hdr)), (hdr, pkt),
                (igtk, igtk_b), (aad, b"\xaa" * 96),
                (w17.IGTK_PTR_RET, pack("<I", igtk)),
                (w17.ZALLOC_RET, pack("<I", z_p)),
                (w17.CMAC_RET, pack("<i", cmac_r)),
            ])
        return
    if name == "ieee80211_crypto_gmac_decrypt":
        eb, inner, hdr, igtk, aad = arena + 0x1000, arena + 0x1080, arena + 0x1100, arena + 0x1400, arena + 0x1800
        gmac_mic = pack("<IIII", 0x10203040, 0x50607080, 0x90a0b0c0, 0xd0e0f001)
        igtk_b = pack("<H", 4) + bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x05]) + bytes(range(32))
        def mk_g(tag, mlen, kid, ipn, mic):
            return bytes([0xc0, 0x3f, 0x11, 0x22]) + bytes(range(0x10, 0x24)) + b"BODYDATA1234" + bytes([tag, mlen, kid & 0xff, kid >> 8]) + ipn + mic
        for eb_len, pkt, ic518, z_p, gmac_r in (
            (27, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # <=27 -> 260
            (38, mk_g(75, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # bad tag
            (38, mk_g(76, 23, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # bad len
            (38, mk_g(76, 24, 3, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # bad kid
            (38, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x05", gmac_mic), 13, aad, 0),     # replay
            (38, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, 0, 0),       # zalloc NULL
            (38, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # GMAC-128 ok
            (38, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 14, aad, 0),     # GMAC-256 ok
            (38, mk_g(76, 24, 5, b"\x00\x00\x00\x00\x00\x06", b"\x00" * 16), 13, aad, 0), # MIC mismatch
            (38, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 14, aad, -8),    # GMAC fail
            (28, mk_g(76, 24, 4, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0),     # len 28: parsed (MMIE misplaced)
            (38, mk_g(76, 24, 0x104, b"\x00\x00\x00\x00\x00\x06", gmac_mic), 13, aad, 0), # key ID 0x104 -> invalid
        ):
            yield case((0, eb), [
                *osi_base,
                (ic + 518, bytes([ic518])),
                (eb + 4, pack("<I", inner)), (eb + 22, pack("<H", eb_len)),
                (inner + 4, pack("<I", hdr)), (hdr, pkt),
                (igtk, igtk_b), (aad, b"\xaa" * 96),
                (w17.IGTK_PTR_RET, pack("<I", igtk)),
                (w17.ZALLOC_RET, pack("<I", z_p)),
                (w17.GMAC_RET, pack("<i", gmac_r)),
            ])
        return
    return
    return FALLTHROUGH
