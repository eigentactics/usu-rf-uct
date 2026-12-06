# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""txdc_stable_test(print_result): runs txdc_stable_sub(0, s0) and txdc_stable_sub(1, s1)
(each stores the maximum I/Q DC drift of its 20 calibrations as two halfwords), folds
each pair into a running maximum with txdc_delta_max(s, max) (max starts {0, 0}), and
either prints "txdc_stable,%d,%d" with the two maxima or returns the last
txdc_delta_max result.

The stubs never wrote the pairs, so both stack arrays were the fixture's fill, the
maximum was never anything but its zero initialiser, and the two calls were recorded
only as ("SP", "SP"): which array went to which call, the initialiser, and which half
was printed were never compared.

OUT entries model the callees: txdc_stable_sub stores a distinct drift pair per call
(small signed DC steps, as txdc_stable_sub.py's cases produce), and txdc_delta_max
stores a distinct running maximum per call.  SNAP entries record both pointers'
contents as txdc_delta_max receives them (the pair, and the maximum before the call,
so the {0, 0} initialiser shows).  txdc_delta_max returns a distinct value per call.
print_result covers 0, 1 and 2."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, flag in enumerate((0, 1, 2, 1)):
        pairs = [(3 + k) | ((7 + 2 * k) << 16), (0xfffe - k) | ((11 + k) << 16)]
        maxima = [(5 + k) | ((9 + k) << 16), (0xfffd - k) | ((13 + 3 * k) << 16)]
        entries = [(phy_hooks.OUT, "txdc_stable_sub", pairs, phy_hooks.out_spec(1, 4)),
                   (phy_hooks.OUT, "txdc_delta_max", maxima, phy_hooks.out_spec(1, 4)),
                   (phy_hooks.SNAP, "txdc_delta_max", [0], phy_hooks.snap_spec(0, 4)),
                   (phy_hooks.SNAP, "txdc_delta_max", [0], phy_hooks.snap_spec(1, 4)),
                   (phy_hooks.RET, "txdc_delta_max", [0x21 + k, 0x42 + k])]
        yield case((flag,), [*ctx["phy_base"], *rets(w52, k),
                             *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
