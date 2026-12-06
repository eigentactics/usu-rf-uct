# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_set_bt_cali_data(words): stores host-supplied BT calibration data in phy_param:
the mode into 516's high nibble (keeping the low one), four attenuation bytes into 380,
377, 378, 379, and when the high nibble is 1 the temperature code (phy_param 146,
16-bit) into 526; it returns 1 when any of 377..379 exceeds 40.  phy_param was all zero
before the call in every case and the data words were zero.  These cases give
phy_param distinct bytes (overlay) and attenuations 40/41 in each checked slot, with
modes 0, 1, 2 and a wide word."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    for k, (mode, att) in enumerate((
            (1, (7, 40, 40, 40)), (0, (50, 41, 0, 0)), (2, (0, 0, 41, 0)), (1, (0, 0, 0, 41)),
            (0x31, (255, 39, 40, 1)), (0xffffffff, (3, 4, 5, 6)))):
        param = bytearray((0x52 + 13 * i + k) & 0xff for i in range(844))
        words = struct.pack("<5I", mode, *[a | 0x6600 for a in att])
        args, memory = case((bufs[0],), [*ctx["phy_base"], *rets(w52, k), (bufs[0], words)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
