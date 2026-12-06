# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_module_test_chan(): picks the 2.4 GHz channel (1..13, 2412 + 5 * (chan - 1) MHz)
closest to the module-test frequency.  It first clamps dut_rx_test_num to 1..8 (8 when
out of range) and module_test_freq to 2380..2520 (2380 when out of range), then scores
each channel with g_phyFuns[64] (|x| in ROM) of (channel frequency - test frequency) and
keeps the first lowest score.

The generic cases left both globals at 0..3 (always clamped, one side only) and the
magnitude stub returned a constant, so the clamp bounds and the comparison were never
compared.  ABS makes g_phyFuns[64] return |a0| as the ROM does.  The test counts cover
0, 1, 8, 9 and 0xffff (both sides of both ends), the frequencies 2379/2380/2381 and
2519/2520/2521, a value off the channel grid, and frequencies near both ends of the band
and between channels, so the chosen channel moves with each bound."""
import struct

import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    lay = w52.LAYOUT
    rows = (
        (0, 2379), (1, 2380), (8, 2381), (9, 2519), (0xffff, 2520), (5, 2521),
        (2, 2443), (7, 2471), (3, 2414), (4, 2465), (6, 0x8000 + 2440), (1, 2398),
    )
    for k, (num, freq) in enumerate(rows):
        yield case((), [
            *ctx["phy_base"], *rets(w52, k),
            (arena + lay["dut_rx_test_num"][1], struct.pack("<H", num)),
            (arena + lay["module_test_freq"][1], struct.pack("<H", freq)),
            *phy_hooks.writes(arena, [(phy_hooks.ABS, "phyfun_slot_256", [0])], w52.CALLBACKS)])
