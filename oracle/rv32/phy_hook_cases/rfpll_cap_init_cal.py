# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rfpll_cap_init_cal: sweeps the PLL cap down (first pass) then up (second pass) from
the current cap, ten steps each, reading the lock status (bits 3:2 of I2C host 98
register 12, g_phyFuns slot 428) after each step; in-lock caps (status 0) are summed
and the first out-of-lock reading after at least one in-lock cap ends the pass
(0x84 bnez status, 0x9c beqz count).  A constant status is either always in lock or
never, so "out of lock after locking" (0x9c not taken) was never reached.  The
sequences model the lock window edge: locked for a few caps, then the 2-bit status
reads 1, 2 or 3; other register bits vary as an I2C read byte would."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (cap, seq) in enumerate((
            (0x40, [0x00, 0x00, 0x04, 0x00, 0x08]),           # 2 locked, unlock; pass 2: lock, unlock
            (0x40, [0x03, 0x00, 0x0c]),                        # locked once, then 3
            (0x20, [0x10, 0x11, 0x13, 0x08, 0x08, 0x00, 0x04]),
            (0x7f, [0x04, 0x04, 0x00, 0x00, 0x00, 0x04, 0x04, 0x04, 0x04, 0x04,
                    0x04, 0x00, 0x08]),                        # pass 1 ends after 10 steps
            (0x01, [0x00] * 10 + [0x00, 0x04]))):
        yield case((), [*ctx["phy_base"], *rets(w43, cap, rom2_read_pll_cap=cap),
                        *phy_hooks.writes(arena, [(phy_hooks.RET, "phyfun_slot_428", seq)], w43.CALLBACKS)])
