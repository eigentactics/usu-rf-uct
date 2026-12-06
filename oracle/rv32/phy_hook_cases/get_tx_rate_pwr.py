# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_tx_rate_pwr(): looks up the TX power index of the current rate: get_tx_rate()
gives the rate code, whose 4-bit power-group field sits in the PHY rate table registers
0x60006180 + 4 * (rate >> 3), nibble rate & 7, and the result is phy_param[244 + group].
The fixture filled every register with one seed and phy_param was all zero, so neither
the register, the nibble nor the phy_param byte was observable.  These cases give the
rate-table words distinct nibbles and phy_param distinct bytes (overlays) and have
get_tx_rate return codes across the table (RET hook; 0..31 and two larger values)."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    table = tuple((0x60006180 + 4 * i, struct.pack("<I", (0x76543210 + 0x11111111 * i) & 0xffffffff))
                  for i in range(40))
    param = bytes((0x61 + 3 * i) & 0xff for i in range(844))
    for rate in list(range(0, 32, 1)) + [0x41, 0x137]:
        args, memory = case((), [*ctx["phy_base"], *rets(w52, 0),
                                 *phy_hooks.writes(arena, [(phy_hooks.RET, "get_tx_rate", [rate])], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = table + ((ctx["phy_param"], param),)
        yield args, memory
