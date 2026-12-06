# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""HT40LenAddrGet(rate): maps a PHY rate code to the HT40 length register of its TX queue slot (a
7-entry table for codes 11..17, the per-MCS slots) and any other code to the shared
slot.  The generic cases pass only 0..3, so the table and both bounds (10/11, 17/18)
were never reached.  As in HTsigAddrGet.py, these cases pass every code 0..29, plus a
large one and one whose low byte is in the table range (the unsigned index wraps
below 11)."""
from phy_hook_cases import rets


def cases(ctx):
    w43, case = ctx["w43"], ctx["case"]
    for rate in list(range(0, 30)) + [0xffffffff, 0x10b]:
        yield case((rate,), [*ctx["phy_base"], *rets(w43, 0)])
