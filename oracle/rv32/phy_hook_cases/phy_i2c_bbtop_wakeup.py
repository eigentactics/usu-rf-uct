# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_i2c_bbtop_wakeup: two i2c_read calls (g_phyFuns slot 428) of BBTOP host
103, registers 4 and 6.  Retail calls phy_i2c_init2 only when the first read is 16
and the second equals it (0x446 bne s0,16; 0x44a bne a0,s0).  A constant stub return
makes the two reads equal, so 0x44a was never taken.  The reads are 8-bit I2C
register values; the sequences give 16 then a different byte, and equal pairs."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case = ctx["w43"], ctx["case"]
    for first, second in ((16, 15), (16, 0), (16, 0x10), (16, 0x90), (15, 16), (0, 0)):
        yield case((), [*ctx["phy_base"], *rets(w43, 0x33),
                        *phy_hooks.writes(ctx["arena"], [(phy_hooks.RET, "phyfun_slot_428", [first, second])],
                                          w43.CALLBACKS)])
