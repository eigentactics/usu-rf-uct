# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""set_adc_rand(enable): with enable != 0 it builds a 16-byte DC-code table on its stack
(alternating 0/1 codes), hands its second half to g_phyFuns slot 496 (pbus_set_dco) and
the whole table to pbus_rx_dco_cal(4000, table, 10, 0, 0).  The call records show the
table only as "SP", so its contents and which half reached pbus_set_dco were never
compared.  SNAP entries record the bytes each callee receives (8 for pbus_set_dco, 16 for
pbus_rx_dco_cal).  enable is the boolean the caller passes (0, 1) and an arbitrary
non-zero word."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, enable in enumerate((1, 0x80000000, 0)):
        yield case((enable,), [*ctx["phy_base"], *rets(w43, 0x30 + k),
                               *phy_hooks.writes(arena, [
                                   (phy_hooks.SNAP, "phyfun_slot_496", [0], phy_hooks.snap_spec(0, 8)),
                                   (phy_hooks.SNAP, "pbus_rx_dco_cal", [0], phy_hooks.snap_spec(1, 16))],
                                   w43.CALLBACKS)])
