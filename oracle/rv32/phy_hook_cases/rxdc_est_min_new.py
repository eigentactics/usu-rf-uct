# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rxdc_est_min_new(path, _, out): up to eight RX DC measurements through g_phyFuns
slot 268 (mode 1, path, sp+4).  The callee fills a three-word record {I, Q, metric};
the stub writes only the first two, so the metric (12(sp)) was uninitialised stack and
constant over the iterations.  Retail keeps the record with the smallest metric below
100 (0x48; when phy_param+838 is nonzero only if phy_param+840 == 1, sites 0x50/0x58),
stops once the best metric is <= 47 and either at least two more tries ran (0x6e) or it
is <= 35 (0x72), and otherwise stores {0, 0, 56} after eight tries.

Here an OUT entry stores the metric (third word, offset 8) per call, and two more
store small per-try I/Q DC estimates (|x| <= 30), so the kept record is visible.  Metrics are small
non-negative residual powers as the DC estimator reports them (0..127)."""
import struct

import phy_hooks
from phy_hook_cases import rets

SEQS = (
    (120,),                       # never below 100: fallback {0, 0, 56}
    (90, 80, 30),                 # improves twice, stops at try 3 (0x6e taken)
    (40, 40, 40),                 # 36..47 band: keeps trying until try 3 (0x6e both ways)
    (30,),                        # <= 35 at once (0x72 taken)
    (36, 20),                     # band, then <= 35 at try 2 (0x6e not taken, 0x72)
    (47, 48, 46),                 # boundary at 47
    (35,), (99, 100, 101, 60, 50, 48, 48, 49),   # all eight tries, never <= 47
    (100, 99, 0),
    (60, 60, 47),                 # exactly 47 on try 3
    (60, 50, 50, 20),             # equal metrics with different I/Q: the first is kept
)


def cases(ctx):
    w43, case, arena, pp = ctx["w43"], ctx["case"], ctx["arena"], ctx["phy_param"]
    out = ctx["bufs"][2] + 0x20
    for k, seq in enumerate(SEQS):
        for flag, sel in ((0, 0), (1, 1), (1, 2), (0x100, 1), (0x100, 0)):
            if k > 3 and flag == 0x100 and k < 9:
                continue
            pp_bytes = bytearray(844)
            pp_bytes[838:840] = struct.pack("<H", flag)
            pp_bytes[840] = sel
            yield case((k & 3, 0x55, out), [
                *ctx["phy_base"], (pp, bytes(pp_bytes)), (out, b"\xa5" * 12),
                *rets(w43, 0x200 + 0x11 * k, phyfun_slot_268=0x1f0 + k),
                *phy_hooks.writes(arena, [(phy_hooks.OUT, "phyfun_slot_268", list(seq),
                                           phy_hooks.out_spec(2, 4, 8)),
                                          # I, Q differ per try so the kept record shows
                                          (phy_hooks.OUT, "phyfun_slot_268",
                                           [(-3 * j + k) & 0xffffffff for j in range(len(seq))],
                                           phy_hooks.out_spec(2, 4, 0)),
                                          (phy_hooks.OUT, "phyfun_slot_268",
                                           [5 * j - k for j in range(len(seq))],
                                           phy_hooks.out_spec(2, 4, 4))], w43.CALLBACKS)])
