# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_cont_cfg(mode): sets the TX continuous-mode bias codes through g_phyFuns slot 436
(i2c write, block 103, registers 12..15) from phy_param[360] and [362]: mode 1 raises
them by 9 and 3 and clamps at 63, mode 2 lowers [360] by 10 and clamps at 0, any other
mode writes them unchanged.  librftest's phy_param was all zero, so the arithmetic and
both clamps saw only 0.  These cases set the two bytes through an overlay with values
on each side of the clamps (54/55, 60/61, 9/10, and large codes that wrap the signed
byte), for modes 0, 1, 2 and 3."""
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case = ctx["w43"], ctx["case"]
    for k, (b360, b362) in enumerate(((54, 60), (55, 61), (9, 0), (10, 200), (120, 124), (0, 63), (250, 130))):
        param = bytearray((0x13 + 5 * i + k) & 0xff for i in range(844))
        param[360], param[362] = b360, b362
        for mode in (0, 1, 2, 3):
            args, memory = case((mode,), [*ctx["phy_base"], *rets(w52, k)])
            memory = CaseMemory(memory)
            memory.overlay = ((ctx["phy_param"], bytes(param)),)
            yield args, memory
