# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Deterministic valid-buffer RV32 ABI cases for rate and channel helpers."""
from itertools import product
import random
from struct import pack

ARENA = 0x400000
ARENA_BYTES = 0x4000
IC = ARENA + 0x20
NVS_PTR = ARENA + 0x810
BAND = ARENA + 0x820
NVS = ARENA + 0x900
NODE = ARENA + 0x1000
CONTROLLER = ARENA + 0x1400
IE = ARENA + 0x2000
SECOND = ARENA + 0x2400
OUT = ARENA + 0x3003
INITIAL = random.Random(20261126).randbytes(ARENA_BYTES)


def case(args, writes=()):
    memory = bytearray(INITIAL)
    for address, data in [(NVS_PTR, pack("<I", NVS)), *writes]:
        start = address - ARENA
        if start < 0 or start + len(data) > ARENA_BYTES:
            raise ValueError("fixture outside arena")
        memory[start:start + len(data)] = data
    return args, bytes(memory)


def cases(name):
    if name == "chm_mhz2num":
        frequencies = [0, 1, 2407, 2408, *range(2410, 2522), 3200, 5180, 65535,
                       0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff]
        for freq, flags in product(frequencies, (0, 0x80, 0x100, 0x180, 0xffffffff)):
            yield case((freq, flags))
        yield case((5180, 1))
    elif name == "ieee80211_regdomain_is_active_scan":
        for policy, channel in product((0, 1, 2, 0x100, 0x80000000), range(256)):
            yield case((channel,), [(NVS + 1036, pack("<I", policy))])
    elif name == "ieee80211_is_lr_only":
        yield case((0,))
        for value in range(256):
            yield case((NODE,), [(NODE + 131, bytes([value]))])
    elif name == "ieee80211_is_support_rate":
        sets = (None, b"", bytes([2]), bytes([130, 4, 11]), bytes([127, 128, 255]), bytes(range(1, 9)))
        for first, second, query in product(sets, sets, (0, 2, 4, 8, 11, 13, 127, 128, 130, 132, 139, 255)):
            buffers = []
            if first is not None:
                buffers.append((IE, bytes((1, len(first))) + first))
            if second is not None:
                buffers.append((SECOND, bytes((50, len(second))) + second))
            yield case((IE if first is not None else 0, SECOND if second is not None else 0, query), buffers)
    elif name == "ieee80211_setup_lr_rates":
        yield case((NODE, 0))
        yield case((0, 0))
        records = (b"", bytes([2]), bytes([4, 2]), bytes([130, 132]))
        for peer, local, flag in product(records, records, (0, 1, 0x80, 0xff)):
            yield case((NODE, IE), [
                (NODE, pack("<I", CONTROLLER)), (IE, bytes((flag, len(peer))) + peer),
                (CONTROLLER + 406, bytes([len(local)]) + local),
            ])
        # The byte after the peer element matches a local rate: catches a
        # scan that runs one element byte too far.
        for local in (bytes([2, 4]), bytes([130, 132])):
            yield case((NODE, IE), [
                (NODE, pack("<I", CONTROLLER)), (IE, bytes((1, 1, local[0], local[1]))),
                (CONTROLLER + 406, bytes([len(local)]) + local),
            ])
    elif name == "ieee80211_add_dsparams":
        yield case((OUT, 0))
        for flags, channel in product((0, 1, 0x40, 0x80, 0x100, 0x180, 0x200, 0xffffffff), range(1, 15)):
            yield case((OUT, IE), [(IE, bytes([channel])), (IE + 8, pack("<I", flags))])
    elif name in ("ieee80211_add_rates", "ieee80211_add_xrates"):
        modes = (0, 1, 2, 0xff) if name.endswith("xrates") else (0,)
        for mode, size, stride in product(modes, range(16), (1, 13, 127)):
            rates = bytes((0x82 + i * stride) & 255 for i in range(size))
            yield case((OUT, IE), [(IE, bytes([size]) + rates), (NVS + 1196, bytes([mode]))])
    elif name == "ieee80211_add_csa":
        for channel, count in product(range(1, 15), [0, 1, 2, 31, 128, 255]):
            yield case((OUT,), [(IC + 484, bytes([channel])), (IC + 488, bytes([count]))])
    elif name == "ieee80211_add_supportedchannels":
        for band, first, count in product((0, 1, 2), (1, 2, 6, 11), (1, 2, 3)):
            yield case((OUT,), [(BAND, pack("<I", band)), (NVS + 1031, bytes((first, count)))])
    else:
        raise ValueError(name)
