# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'regdomain_cb', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    ret_slot = arena + 0x850
    band_slot = arena + 0x854
    if name == "ieee80211_regdomain_max_tx_power":
        for tpw in (-10, -4, 0, 8, 20, 28, 34, 44, 52, 56, 60, 66, 72, 80, 81, 127):
            yield case((), [(ret_slot, pack("<i", tpw))])
        # One above each table threshold: the next row's power must apply.
        for tpw in (-3, 9, 21, 29, 35, 45, 53, 57, 61, 67, 73):
            yield case((), [(ret_slot, pack("<i", tpw))])
        return
    if name == "ieee80211_update_phy_country":
        osi = arena + 0x1c00
        cb_addr = 0x2F000 + 7 * 16  # osi_set_country index 7
        for g489 in (0, 1, 2, 3):
            yield case((), [
                (ic + 489, bytes([g489])),
                (ic + 16, pack("<I", 0)),
                (nvs + 1028, pack("<3sBBBHI", b"US ", 1, 11, 20, 0, 1)),
                (arena + 0x840, pack("<I", osi)),
                (osi + 216, pack("<I", cb_addr)),
            ])
        return
    if name in ("ieee80211_regdomain_update_in_scan", "ieee80211_regdomain_update_in_connect"):
        bss = arena + 0x1000
        ie = arena + 0x2000
        for rv in (0, 1):
            yield case((bss, ie), [(ret_slot, pack("<I", rv))])
        return
    if name == "ieee80211_regdomain_update":
        dst = arena + 0x1000
        ie = arena + 0x2000
        sta = arena + 0x1800
        # NULL dst and NULL ie
        yield case((0, ie), [(band_slot, pack("<I", 1)), (ic + 16, pack("<I", sta))])
        yield case((dst, 0), [(band_slot, pack("<I", 1)), (ic + 16, pack("<I", sta))])
        # Band 1 with > 1 triplets (ie[1]=9 -> 2 triplets) -> early return 0
        yield case((dst, ie), [(band_slot, pack("<I", 1)), (ic + 16, pack("<I", sta)),
                               (ie, bytes([7, 9, ord('U'), ord('S'), ord(' '), 1, 11, 20, 12, 2, 20]))])
        # Invalid triplet (first > 14, or first+num > 15, or band != 1, or 0 triplets) -> buf[3]==0 -> return 0
        for band, ie_bytes in (
            (1, bytes([7, 3, ord('U'), ord('S'), ord(' ')])),
            (1, bytes([7, 6, ord('U'), ord('S'), ord(' '), 15, 1, 20])),
            (1, bytes([7, 6, ord('U'), ord('S'), ord(' '), 6, 11, 20])),
            (2, bytes([7, 6, ord('U'), ord('S'), ord(' '), 1, 11, 20])),
        ):
            yield case((dst, ie), [(band_slot, pack("<I", band)), (ic + 16, pack("<I", sta)), (ie, ie_bytes)])
        # Valid 2.4GHz country IE across policy (0, 1), sta state (2, 3, 5), nvs match/mismatch, dst match/mismatch
        valid_ie = bytes([7, 6, ord('U'), ord('S'), ord(' '), 1, 11, 20])
        expected_rec = pack("<3sBBBHI", b"US ", 1, 11, 20, 0, 0)
        other_rec = pack("<3sBBBHI", b"JP ", 1, 13, 17, 0, 0)
        for policy, state, nvs_same, dst_same in product((0, 1), (2, 3, 5), (True, False), (True, False)):
            nvs_rec = (expected_rec[:8] if nvs_same else other_rec[:8]) + pack("<I", policy)
            yield case((dst, ie), [
                (band_slot, pack("<I", 1)),
                (ic + 16, pack("<I", sta)),
                (ic + 532, bytes([0])),
                (sta + 152, pack("<I", state)),
                (nvs + 1028, nvs_rec),
                (dst, expected_rec if dst_same else other_rec),
                (ie, valid_ie),
            ])
        # Triplet edges from a received Country IE: first channel 14 (accepted)
        # and 15 with no channels (rejected), first + count == 15 (accepted) and
        # 16 (rejected), and IE lengths 5 and 8 (zero and one whole triplet).
        for ie_bytes in (
            bytes([7, 6, ord('J'), ord('P'), ord(' '), 14, 1, 17]),
            bytes([7, 6, ord('J'), ord('P'), ord(' '), 15, 0, 17]),
            bytes([7, 6, ord('U'), ord('S'), ord(' '), 1, 14, 20]),
            bytes([7, 6, ord('U'), ord('S'), ord(' '), 2, 14, 20]),
            bytes([7, 5, ord('U'), ord('S'), ord(' '), 1, 11, 20]),
            bytes([7, 8, ord('U'), ord('S'), ord(' '), 1, 11, 20, 0, 0]),
        ):
            yield case((dst, ie), [
                (band_slot, pack("<I", 1)),
                (ic + 16, pack("<I", sta)),
                (ic + 532, bytes([0])),
                (sta + 152, pack("<I", 5)),
                (nvs + 1028, other_rec[:8] + pack("<I", 1)),
                (dst, other_rec),
                (ie, ie_bytes),
            ])
        return
    return FALLTHROUGH
