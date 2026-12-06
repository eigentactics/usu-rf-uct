# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""HTsigAddrGet(rate): maps a PHY rate code 1..27 to the HT-SIG register of its TX
queue slot (a 27-entry table: 1..3 the 11b rates, 4..10 and 18..20 the shared slot
0x60034300, 11..17 and 21..27 the per-MCS slots) and any other code to 0x60034300.  The
generic cases pass only 0..3, so 24 of the 27 table entries and the upper bound were
never read.  These cases pass every code 0..29 and a large one (the unsigned index
wraps for 0)."""
from phy_hook_cases import rets


def cases(ctx):
    w43, case = ctx["w43"], ctx["case"]
    for rate in list(range(0, 30)) + [0xffffffff, 0x101]:
        yield case((rate,), [*ctx["phy_base"], *rets(w43, 0)])
