# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_set_wifi_cali_data(words): stores host-supplied Wi-Fi calibration data in
phy_param: the mode nibble into 516 (keeping its high nibble), a rate byte into 517
(two 4-bit rate indices, each at most 13), six power-index bytes into 518..523 (each
must lie in -100..100), and with mode 1 the current temperature code (phy_param 146,
16-bit) into 524.  It returns 1 for a bad rate, 2 for a bad power index, else 0.
librftest's phy_param lies outside the case arena (now compared, but always zero
before the call) and the data words were zero in every generic case.  These cases give
phy_param distinct bytes (overlay) and data on both sides of each limit: rate nibbles
13/14, power indices 100/101, 155/156 (the unsigned window edges), -100/-101."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    for k, (mode, rate, powers) in enumerate((
            (1, 0xdd, (0, 10, 50, 100, 0x9c, 0xff)),       # all valid; mode 1 copies the temperature
            (0, 0xde, (1, 2, 3, 4, 5, 6)),                 # low nibble 14
            (2, 0xed, (1, 2, 3, 4, 5, 6)),                 # high nibble 14
            (0x11, 0x00, (101, 0, 0, 0, 0, 0)),
            (1, 0x37, (0, 0, 0, 0, 0, 155)),
            (3, 0x37, (0, 0, 156, 0, 0, 0)),
            (0x0f, 0xff, (0x9b, 0, 0, 0, 0, 0)),           # -101 and both nibbles 15
            (0xf1, 0x9a, (100, 0x9c, 99, 1, 0x80, 0x7f)))):
        param = bytearray((0x41 + 11 * i + k) & 0xff for i in range(844))
        words = struct.pack("<8I", mode | 0x3210, rate | 0x5500, *[p | 0x7700 for p in powers])
        args, memory = case((bufs[0],), [*ctx["phy_base"], *rets(w52, k), (bufs[0], words)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
