# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rftest_pll_track(): reads the temperature sensor (rom1_tsens_temp_read), and when PLL
tracking (phy_param[156]) or TX power tracking (phy_tx_pwr_track_en) is on, takes
|temp - track_temp_code| through g_phyFuns[64] (|x| in ROM), with temp the int16 at
phy_param[146]; above 9 it re-tunes with rftest_set_chan(phy_param[498], phy_param[500])
and stores temp into track_temp_code.

phy_param was all zero in the generic cases and the magnitude stub returned one
constant, so the enable test, the threshold and the re-tune arguments never varied.
These cases give phy_param distinct bytes (overlay) with the enable byte and its two
neighbours set separately, temperature codes whose difference from the tracked code is
0, +-9, +-10 and larger (sensor codes, signed, as the TSENS readout gives them), and ABS
on g_phyFuns[64] so the magnitude is |a0| as in ROM."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    pwr_en = arena + w52.LAYOUT["phy_tx_pwr_track_en"][1]
    tracked = arena + w52.LAYOUT["track_temp_code"][1]
    rows = (
        # phy_param[155], [156], [157], pwr_en, temp, tracked, chan [498], mode [500]
        (0, 1, 0, 0, 37, 27, 6, 1),        # +10: re-tune
        (0, 1, 0, 0, 36, 27, 7, 0),        # +9: no re-tune
        (5, 0, 0, 0, 50, 10, 3, 2),        # tracking off, [155] set
        (0, 0, 9, 0, 50, 10, 3, 2),        # tracking off, [157] set
        (0, 0, 0, 1, -12, 3, 11, 1),       # power tracking only, -15
        (0, 2, 0, 1, -20, -11, 13, 0),     # -9
        (0, 1, 0, 0, -21, -11, 1, 3),      # -10
        (0, 0, 0, 0, 0x123, -0x40, 14, 1), # both off, large difference
        (0, 1, 0, 0, 0x7f0, -0x7f0, 9, 2), # large positive difference
        (0, 1, 0, 0, 44, 44, 5, 1),        # no change
    )
    for k, (p155, p156, p157, en, temp, tr, chan, mode) in enumerate(rows):
        param = bytearray((0x3b + 7 * i + 5 * k) & 0xff for i in range(844))
        param[155], param[156], param[157] = p155, p156, p157
        param[146:148] = struct.pack("<h", temp)
        param[498], param[500] = chan, mode
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k),
            (pwr_en, bytes([en])), (tracked, struct.pack("<h", tr)),
            *phy_hooks.writes(arena, [(phy_hooks.ABS, "phyfun_slot_256", [0])], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
