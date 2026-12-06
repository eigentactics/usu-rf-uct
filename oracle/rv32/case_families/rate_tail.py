# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Cases for the final known-reached input, HT, and PHY rate helpers."""
from itertools import product
from struct import pack

import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    node, vap, ie, xie = arena + 0x1000, arena + 0x1400, arena + 0x2000, arena + 0x2200
    if name == "ieee80211_setup_phy_mode":
        rate_sets = (b"", b"\x82\x84\x8b\x96", b"\x0c", b"\x82\x84\x8b\x96\x0c")
        for configured, ht, lr, rates in product((1, 2, 3, 4, 5), (0, 1), (0, 1), rate_sets):
            yield case((node, ht), [(node, pack("<I", vap)), (node + 0x73, bytes([len(rates)]) + rates),
                                    (node + 0x83, bytes([1 if lr else 0])), (vap + 0x154, bytes([configured]))])
        return
    if name == "ieee80211_setup_rates":
        local_sets = (b"\x82\x84\x8b\x96", b"\x96\x8b\x84\x82",
                      b"\x0c\x12\x24\x30\x48\x60\x6c", b"\x6c\x60\x48\x30\x24\x12\x0c",
                      b"\x82\x84\x8b\x96\x0c\x12\x24\x30\x48\x60\x6c")
        peer_sets = (b"", b"\x82", b"\x0c", b"\x82\x84", b"\x82\x84\x8b\x96",
                     b"\x8b\x96\x0c\x6c", b"\x0c\x12\x24\x30\x48\x60\x6c")
        for local, peer, ext in product(local_sets, peer_sets, peer_sets):
            yield case((node, ie, xie), [(node, pack("<I", vap)),
                                        (vap + 0x155, bytes([len(local)]) + local),
                                        (ie, bytes([1, len(peer)]) + peer),
                                        (xie, bytes([50, len(ext)]) + ext)])
        return
    if name == "ieee80211_set_max_rate":
        for phy, flag, candidates, signals, running in product(
                (1, 2, 3, 4, 5), (0, 4), ((1, 2, 3), (9, 4, 2), (0, 0, 0)),
                ((10, 20, 30), (0, 0, 0)), (0, 1)):
            writes = [(node, pack("<I", vap)), (node + 0x0a, bytes([flag])),
                      (node + 0x32, bytes([phy])),
                      (node + 0x2ec, bytes((*candidates, 7, *signals, 8))),
                      (vap + 0x98, pack("<I", 5 if running else 1)),
                      (vap + 0xe4, pack("<I", node if running else 0))]
            yield case((node,), writes)
        # Isolate the log/update decision boundaries: unchanged selection,
        # NULL VAP, same BSS in non-run state, and the full hardware update.
        for old_rate, old_signal, vap_ptr, bss, state in (
                (3, 30, vap, node, 5), (3, 29, vap, node, 5),
                (7, 8, 0, 0, 0), (7, 8, vap, node, 1), (7, 8, vap, node, 5)):
            yield case((node,), [(node, pack("<I", vap_ptr)), (node + 0x0a, b"\x04"),
                                 (node + 0x32, b"\x03"),
                                 (node + 0x2ec, bytes((1, 2, 3, old_rate, 10, 20, 30, old_signal))),
                                 (vap + 0x98, pack("<I", state)), (vap + 0xe4, pack("<I", bss))])
        return
    if name == "ieee80211_setup_basic_htrates":
        for vendor, rates, basic in product((0, 1), (b"", b"\x00\x01\x20", b"\x80\x05\x26"),
                                             ((), (0,), (1, 5, 32, 38))):
            body = bytearray(28)
            body[0] = 221 if vendor else 61
            shift = 4 if vendor else 0
            for mcs in basic:
                body[shift + 8 + mcs // 8] |= 1 << (mcs % 8)
            yield case((node, ie), [(node + 0x163, bytes([len(rates)]) + rates), (ie, bytes(body))])
        return
    if name == "ieee80211_setup_htrates":
        for streams, caps, vendor, selected in product((1, 2, 3, 4), (0, 1 << 23, 1 << 24, 3 << 23),
                                                       (0, 1), ((), (0, 7, 8, 31, 32, 38, 52, 76, 126))):
            body = bytearray(28)
            body[0] = 221 if vendor else 45
            shift = 4 if vendor else 0
            for mcs in selected:
                body[shift + 5 + mcs // 8] |= 1 << (mcs % 8)
            yield case((node, ie), [(node, pack("<I", vap)), (vap + 0x14c, pack("<I", caps)),
                                    (vap + 0x153, bytes([streams])), (ie, bytes(body))])
        yield case((node, 0), [(node, pack("<I", vap)), (vap + 0x153, b"\x01")])
        return
    if name == "ieee80211_phy_type_get":
        for phy, primary, secondary, flags in product(range(7), (1, 5, 9, 13, 14),
                                                      (0, 1, 2, 3), (0, 1 << 15, 1 << 16, 3 << 15)):
            yield case((node,), [(node + 0x32, bytes([phy])), (node + 0xab, bytes([primary, secondary])),
                                 (node + 0x0c, pack("<I", flags))])
        return
    if name == "ieee80211_setup_ratetable":
        import rate_tail_callbacks as rtc
        osi = arena + 0x1c00
        base = [(arena + 0x840, pack("<I", osi)),
                (osi + 372, pack("<I", rtc.CALLBACK_BASE)),
                (osi + 176, pack("<I", rtc.CALLBACK_BASE + 64))]
        yield case((vap, 1, 1), [*base, (rtc.ALLOC_CONTROL, pack("<I", 0))])
        for mode, selector, mask, is_ap in product((0, 1, 2, 3), (1, 2, 4),
                                                   (0, 1, 0x0f, 0xff0, 0xfff), (0, 1)):
            yield case((vap, mode, selector), [*base, (rtc.ALLOC_CONTROL, pack("<I", 1)),
                                               (vap + 0x1a0, pack("<I", mask)),
                                               (ic + 20, pack("<I", vap if is_ap else 0)),
                                               (rtc.ALLOCATION, b"\xa5" * 212)])
        return
    return FALLTHROUGH
