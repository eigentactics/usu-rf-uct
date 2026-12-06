# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_chan_atten(): the per-channel TX attenuation sweep.  For channels 1..14 it tunes the
channel, then runs rfcal_pwrctrl(128, &setting, 1, 40, &results[ch - 1],
phy_param[828] | phy_param[829] << 8, attenuation, 0), where `setting` is a one-byte
stack record holding 56 and `attenuation` is the previous channel's result + 40, wrapped
as a signed byte (> 127 -> - 256); then it prints the 14 results.

rfcal_pwrctrl writes its measured attenuation code into the result byte; the stub never
did, so every result was the stack fill, the chained attenuation never moved and the
phy_param word was zero.  An OUT entry stores one signed result byte per call (codes the
power loop produces, -128..127, including 87 and 88, where result + 40 meets the 127
wrap, and 127/-128 at the byte limits), a SNAP records the setting byte as passed, and
an overlay sets phy_param[828..829] to distinct bytes."""
import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

RESULTS = (
    [87, 88, -40, -100, 127, -128, 3, 50, 86, 89, 0, -1, 20, 60],
    [-5, 120, 88, 87, -41, 1, -128, 127, 33, -77, 64, 2, 89, -2],
    [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23],
)
PARAM = ((0x5a, 0xc3), (0x00, 0x80), (0xff, 0x01))


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    pp = ctx["phy_param"]
    for k, (results, (lo, hi)) in enumerate(zip(RESULTS, PARAM)):
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.OUT, "rfcal_pwrctrl", [r & 0xff for r in results], phy_hooks.out_spec(4, 1)),
                (phy_hooks.SNAP, "rfcal_pwrctrl", [0], phy_hooks.snap_spec(1, 1)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((pp + 828, bytes((lo, hi))),)
        yield args, memory
