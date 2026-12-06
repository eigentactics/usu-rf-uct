# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""txdc_stable_sub(mode, out): runs the TX DC calibration 20 times (txdc_cal_v70 fills
four 16-bit DC codes in a stack array), prints each result, and from the second run on
hands the I/Q drift from the first run (a two-halfword stack array) to txdc_delta_max,
which keeps the running maximum in a second stack pair; it finally stores that maximum
at `out`.  The stubs never wrote the arrays, so the printed codes, the drift and the
stored maximum were stack fill or zero.  OUT entries have txdc_cal_v70 write per-run DC
codes (10-bit codes that drift by a few steps) and txdc_delta_max update the maximum;
SNAP entries record the drift pairs as passed."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, mode in enumerate((0, 1, 2)):
        i_codes = [(0x200 + 3 * k + d) & 0x3ff for d in (0, 1, 3, 0x3fe, 2, 5, 0, 7, 1, 4, 9, 2, 3, 0, 6, 1)]
        q_codes = [(0x1f0 - k + d) & 0x3ff for d in (0, 2, 1, 4, 0x3fd, 3, 8, 0, 2, 5, 1, 6, 0, 3, 2, 7)]
        maxima = [(1 + c + k) | ((2 + 2 * c) << 16) for c in range(16)]
        entries = [(phy_hooks.OUT, "txdc_cal_v70", i_codes, phy_hooks.out_spec(0, 2, 0)),
                   (phy_hooks.OUT, "txdc_cal_v70", q_codes, phy_hooks.out_spec(0, 2, 2)),
                   (phy_hooks.OUT, "txdc_cal_v70", [0x111 + c for c in range(16)], phy_hooks.out_spec(0, 2, 4)),
                   (phy_hooks.OUT, "txdc_cal_v70", [0x222 + c for c in range(16)], phy_hooks.out_spec(0, 2, 6)),
                   (phy_hooks.SNAP, "txdc_delta_max", [0], phy_hooks.snap_spec(0, 4)),
                   (phy_hooks.OUT, "txdc_delta_max", maxima, phy_hooks.out_spec(1, 4))]
        yield case((mode, bufs[1] + 4 * k), [*ctx["phy_base"], *rets(w52, k),
                                             *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
