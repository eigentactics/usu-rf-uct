# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'chm_cb', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    chm = arena + 0x1000
    osi = arena + 0x1c00
    lock = arena + 0x1e00
    osi_writes = [
        (arena + 0x828, pack("<I", chm)),
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", lock)),
        (osi + 4, pack("<I", chm_callbacks.cb_addr("osi_4"))),
        (osi + 84, pack("<I", chm_callbacks.cb_addr("osi_84"))),
        (osi + 88, pack("<I", chm_callbacks.cb_addr("osi_88"))),
        (osi + 224, pack("<I", chm_callbacks.cb_addr("osi_224"))),
        (osi + 228, pack("<I", chm_callbacks.cb_addr("osi_228"))),
        (osi + 232, pack("<I", chm_callbacks.cb_addr("osi_232"))),
        (osi + 236, pack("<I", chm_callbacks.cb_addr("osi_236"))),
    ]
    if name == "chm_acquire_lock":
        cancel = chm_callbacks.cb_addr("chm_cancel_op")
        for locked, old_priority, priority in product((0, 1), (0, 3, 255), (0, 2, 4, 255)):
            yield case((priority, 0x12345678, 0x87654321), [
                *osi_writes, (chm + 28, pack("<II", cancel, 0xabcdef01)),
                (chm + 76, bytes([locked, old_priority])),
            ])
        return
    if name == "chm_cancel_op":
        callback = chm_callbacks.cb_addr("op_start_cb")
        for primary, cb in product((0xff, 1, 11), (0, callback)):
            yield case((), [
                *osi_writes, (chm + 4, bytes([primary])),
                (chm + 28, pack("<II", cb, 0x24681357)),
            ])
        return
    if name == "chm_check_channel_is_valid":
        for flags, channel in product((0, 1, 2, 3, 0xffffffff), range(256)):
            yield case((channel,), [*osi_writes, (nvs + 1480, pack("<I", flags))])
        return
    if name == "chm_end_op":
        callback = chm_callbacks.cb_addr("op_start_cb")
        for status, cb in product((0, 1, 4, -1), (0, callback)):
            yield case((status,), [
                *osi_writes, (chm + 4, bytes(range(24))),
                (chm + 16, pack("<I", 0x24681357)), (chm + 24, pack("<I", cb)),
            ])
        return
    if name == "chm_get_chan_info":
        for channel in range(256):
            yield case((channel,), osi_writes)
        return
    if name == "chm_get_channel_index":
        table = arena + 0x2200
        for count, channel in product((0, 1, 4, 14, 255), (0, 1, 6, 11, 14, 255)):
            channels = bytes(((index * 5 + 1) & 0xff) for index in range(count))
            yield case((channel,), [*osi_writes, (arena + 0x824, pack("<I", arena + 0x1800)),
                                    (arena + 0x1800 + 72, bytes([count]) + b"\0\0\0" + pack("<I", table)),
                                    (table, channels)])
        return
    if name == "chm_get_snd_chan_mode":
        for minimum, maximum, channel in product((0, 1, 6, 11, 0xffffffff),
                                                  (0, 4, 11, 14, 0xffffffff), range(256)):
            yield case((channel,), [*osi_writes, (arena + 0x858, pack("<I", minimum)),
                                    (arena + 0x85c, pack("<I", maximum))])
        return
    if name == "chm_release_lock":
        yield case((), [*osi_writes, (chm + 28, pack("<II", 0x12345678, 0x9abcdef0)), (chm + 76, pack("<H", 0xbeef))])
        return
    if name == "chm_deinit":
        yield case((), osi_writes)
        return
    if name == "chm_end_op_timeout_process":
        for flag in (0, 1, 2):
            yield case((flag,), osi_writes)
        return
    if name == "chm_end_op_timeout":
        for arg in (0, 1, 0x1234):
            yield case((arg,), osi_writes)
        return
    if name == "chm_set_snd_chan":
        channel = arena + 0x2000
        for number, mode in product((1, 6, 11, 14, 255), (0, 1, 2, 3, 0xffffffff)):
            yield case((channel,), [*osi_writes, (arena + 0x850, pack("<I", mode)),
                                    (channel, bytes([number, 0xa5]))])
        return
    if name in ("chm_phy_change_channel", "chm_phy_change_channel.constprop.0"):
        for freq, bw in product((2412, 2437, 2472), (0, 1, 2, 3)):
            yield case((freq, bw), osi_writes)
        return
    if name == "chm_return_home_channel":
        for (h0, h1), (c0, c1) in product(((6, 0), (6, 1)), ((6, 0), (6, 1), (11, 0))):
            yield case((), [*osi_writes, (chm + 80, bytes([h0, h1, c0, c1]))])
        return
    if name == "chm_set_home_channel":
        chan = arena + 0x2000
        for (old0, old1), (new0, new1) in product(((6, 0), (6, 1)), ((6, 0), (6, 1), (11, 2))):
            yield case((chan,), [*osi_writes, (chm + 80, bytes([old0, old1])), (chan, bytes([new0, new1])), (ic + 532, bytes([0]))])
        return
    if name == "chm_start_op":
        chan = arena + 0x2000
        for cur_ch in (0xff, 6, 0):
            yield case((chan, 100, 300, 0x1111, 0x2222, 0x3333),
                       [*osi_writes, (chm + 4, bytes([cur_ch])), (chan, bytes([11, 1]))])
        return
    if name == "chm_change_channel":
        cb = chm_callbacks.cb_addr("op_start_cb")
        for osi4, cur_ch, op_ch, has_cb, (min_d, max_d) in product(
                (0, 1), (6, 11), (6, 11), (0, cb), ((0, 0), (0, 200), (100, 200), (200, 100))):
            yield case((), [
                *osi_writes,
                (arena + 0x854, pack("<I", osi4)),
                (chm + 4, pack("<BBHIIIII", op_ch, 1, 0, min_d, max_d, 0xabcd, has_cb, 0)),
                (chm + 82, bytes([cur_ch, 0])),
            ])
        # Equal nonzero durations arm only the maximum timer; the minimum
        # timer is reserved for a strictly earlier intermediate deadline.
        yield case((), [
            *osi_writes,
            (arena + 0x854, pack("<I", 1)),
            (chm + 4, pack("<BBHIIIII", 6, 1, 0, 100, 100, 0xabcd, 0, 0)),
            (chm + 82, bytes([6, 0])),
        ])
        return
    if name == "chm_set_current_channel":
        chan = arena + 0x2000
        info = arena + 0x2200
        # Invalid channel numbers (0, 15) -> early log return
        for bad in (0, 15):
            yield case((chan,), [*osi_writes, (chan, bytes([bad, 0]))])
        # Valid channel, NULL info -> log return
        yield case((chan,), [*osi_writes, (chan, bytes([6, 0])), (arena + 0x850, pack("<I", 0))])
        # Valid channel + info across snd (0, 1, 2), ch (1, 5, 9, 13, 14), osi4 (0, 1)
        for ch, snd, osi4 in product((1, 5, 9, 13, 14), (0, 1, 2), (0, 1)):
            freq = 2484 if ch == 14 else 2407 + 5 * ch
            yield case((chan,), [
                *osi_writes,
                (chan, bytes([ch, snd])),
                (arena + 0x850, pack("<I", info)),
                (arena + 0x854, pack("<I", osi4)),
                (info, pack("<BBH", ch, 0, freq)),
                (chm + 82, bytes([0, 0])),
            ])
        # Exact invalid HT40 edges: below the HT40D minimum and above the
        # HT40U maximum must retain the ordinary HT20 frequency and width.
        for ch, snd in ((4, 2), (10, 1)):
            yield case((chan,), [
                *osi_writes,
                (chan, bytes([ch, snd])),
                (arena + 0x850, pack("<I", info)),
                (arena + 0x854, pack("<I", 1)),
                (info, pack("<BBH", ch, 0, 2407 + 5 * ch)),
                (chm + 82, bytes([0, 0])),
            ])
        return
    if name == "chm_init":
        # Cover nvs[0] in (0, 2), s4 (nvs+1480) in (0, 1, 2), nvs[1332], nvs[1337], and pre-populated vs zero entry[0]
        for nvs0, s4, f1332, f1337, pre_ch in product((0, 2), (0, 1, 2), (0, 1), (0, 1), (0, 1)):
            writes = [
                *osi_writes,
                (arena + 0x858, pack("<I", 3)),
                (nvs + 0, bytes([nvs0])),
                (nvs + 1011, bytes([6])),
                (nvs + 1020, bytes([1])),
                (nvs + 1332, bytes([f1332])),
                (nvs + 1335, bytes([2, 11, f1337])),
                (nvs + 1480, pack("<I", s4)),
                (chm + 84, bytes([pre_ch]) + b"\x00" * (14 * 12 - 1)),
            ]
            # arity-crossarchive-01: chm_init(struct ieee80211com *ic); retail callers
            # (wifi_hw_start, wifi_set_band_mode_process) pass &g_ic, stored at g_chm+0.
            yield case((ic,), writes)
        return
    return FALLTHROUGH
