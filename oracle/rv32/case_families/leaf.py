# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Unified-oracle cases promoted from tools/leaf-campaign/cases.py."""

import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    node = arena + 0x1000
    controller = arena + 0x1400
    ie = arena + 0x2000
    second = arena + 0x2400
    out = arena + 0x3003

    if name == "chm_mhz2num":
        frequencies = [0, 1, 2407, 2408, *range(2410, 2522), 3200, 5180, 65535,
                       0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
        for freq, flags in product(frequencies, (0, 0x80, 0x100, 0x180, 0xffffffff)):
            yield case((freq, flags), [])
        yield case((5180, 1), [])
        return
    if name == "ieee80211_regdomain_is_active_scan":
        for policy, channel in product((0, 1, 2, 0x100, 0x80000000), range(256)):
            yield case((channel,), [(nvs + 1036, pack("<I", policy))])
        return
    if name == "ieee80211_is_lr_only":
        yield case((0,), [])
        for value in range(256):
            yield case((node,), [(node + 131, bytes([value]))])
        return
    if name == "ieee80211_is_support_rate":
        sets = (None, b"", bytes([2]), bytes([130, 4, 11]), bytes([127, 128, 255]), bytes(range(1, 9)))
        for first, other, query in product(sets, sets, (0, 2, 4, 8, 11, 13, 127, 128, 130, 132, 139, 255)):
            writes = []
            if first is not None:
                writes.append((ie, bytes((1, len(first))) + first))
            if other is not None:
                writes.append((second, bytes((50, len(other))) + other))
            yield case((ie if first is not None else 0, second if other is not None else 0, query), writes)
        return
    if name == "ieee80211_add_dsparams":
        yield case((out, 0), [])
        for flags, channel in product((0, 1, 0x40, 0x80, 0x100, 0x180, 0x200, 0xffffffff), range(1, 15)):
            yield case((out, ie), [(ie, bytes([channel])), (ie + 8, pack("<I", flags))])
        return
    if name in ("ieee80211_add_rates", "ieee80211_add_xrates"):
        modes = (0, 1, 2, 0xff) if name.endswith("xrates") else (0,)
        for mode, size, stride in product(modes, range(16), (1, 13, 127)):
            rates = bytes((0x82 + i * stride) & 255 for i in range(size))
            yield case((out, ie), [(ie, bytes([size]) + rates), (nvs + 1196, bytes([mode]))])
        return
    return FALLTHROUGH
