# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom_pbus_xpd_tx_on(bb_gain, dac_gain): hands a two-word DC-code array
{0x01000100, 0x01000100} (I/Q DAC midpoints), built on the stack, to g_phyFuns slot 496
(pbus_set_dco), then forces the TX test points.  The call record shows the array only as
"SP"; a SNAP entry records its eight bytes as passed.  The gains are the small codes the
TX calibration passes."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, args in enumerate(((0, 0), (12, 3), (63, 31))):
        yield case(args, [*ctx["phy_base"], *rets(w43, 0x30 + k),
                          *phy_hooks.writes(arena, [(phy_hooks.SNAP, "phyfun_slot_496", [0],
                                                     phy_hooks.snap_spec(0, 8))], w43.CALLBACKS)])
