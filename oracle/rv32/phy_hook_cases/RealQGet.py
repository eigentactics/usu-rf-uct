# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""RealQGet(rate): maps a PHY rate code 1..27 to its hardware TX queue (a 27-entry
table: 9..11 for the 11b codes 1..3, 1..7 for the MCS codes, 0 for the shared ones) and
any other code to 0.  The generic cases pass only 0..3, so most of the table and the
upper bound were never read; these cases pass every code 0..29 and two large ones (the
unsigned index wraps for 0)."""
from phy_hook_cases import rets


def cases(ctx):
    w43, case = ctx["w43"], ctx["case"]
    for rate in list(range(0, 30)) + [0xffffffff, 0x101]:
        yield case((rate,), [*ctx["phy_base"], *rets(w43, 0)])
