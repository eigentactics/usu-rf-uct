# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""txdc_delta_max(src, dst): src and dst point at TX DC (I, Q) int16 pairs.  It takes the
magnitude (g_phyFuns[64], |x| in ROM) of src's I and Q, picks the larger component
(Q on a tie), compares |dst[k]| with |src[k]| for that component, and copies both src
values to dst when src's is larger; it returns |src[k]|.

The generic cases had all-zero buffers and the magnitude stub returned one constant,
so every comparison was equal and the copy never ran.  ABS makes g_phyFuns[64] return
|a0| as the ROM does; the pairs are DC codes as the TX DC calibration produces them
(small signed values, -64..63), covering I > Q, Q > I, |I| == |Q|, negative values,
src larger, smaller and equal to dst, so both branches and the tie go both ways."""
import struct

import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # src I, src Q, dst I, dst Q
        (5, -3, 2, 9), (-4, 11, 7, 3), (6, -6, 1, 2), (-9, 9, 20, -20),
        (12, 1, 12, 30), (0, -7, 5, -7), (-30, 25, -31, 4), (3, 8, 6, -9),
        (-1, 0, 0, 0), (40, 41, -41, 40),
    )
    for k, (si, sq, di, dq) in enumerate(rows):
        yield case((bufs[0], bufs[1]), [
            *ctx["phy_base"], *rets(w52, k),
            (bufs[0], struct.pack("<hhI", si, sq, 0x5a5a5a5a)),
            (bufs[1], struct.pack("<hhI", di, dq, 0xa5a5a5a5)),
            *phy_hooks.writes(arena, [(phy_hooks.ABS, "phyfun_slot_256", [0])], w52.CALLBACKS)])
