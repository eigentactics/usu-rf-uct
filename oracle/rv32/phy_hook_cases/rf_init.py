# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rf_init(): part of the RF bring-up hands an 8-byte DC-code pattern {0,1,0,1,0,1,0,1},
built on the stack, to g_phyFuns slot 496 (pbus_set_dco).  The call record shows the
pattern only as "SP"; a SNAP entry records the bytes as passed."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k in range(2):
        yield case((), [*ctx["phy_base"], *rets(w43, 0x30 + k),
                        *phy_hooks.writes(arena, [(phy_hooks.SNAP, "phyfun_slot_496", [0],
                                                   phy_hooks.snap_spec(0, 8))], w43.CALLBACKS)])
