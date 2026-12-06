# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""bt_pbus_rx_dco_cal(context, codes, delay, summary, verbose): the BT RX DC-offset loop.
It reads the gain config (g_phyFuns[116](1, 2): coarse gain bits 6..13, fine gain =
popcount of bits 0..5; threshold 3 for fine <= 2, else 5), then up to 12 times writes
the I/Q DCO codes (codes[0], codes[1]) through g_phyFuns[115], measures the residual DC
(g_phyFuns[67](1, context, sample): sample[0] = I, sample[1] = Q), stops when |I| and
|Q| (g_phyFuns[64]) are both <= the threshold, and otherwise steps each channel's code
by sample * table[coarse] * 6 >> (fine + 9, one more when the residual grew), at least
+-1, clamped to 0..1022.  It prints the codes and samples per step (verbose) and a
summary line.

What let mutants through: the measurement stub never wrote `sample`, so I and Q were
the stack fill byte repeated (the same every call), the magnitude stub returned its
RET slot instead of |x|, and the config word was the RET fill, so the loop either
ended at once or never converged and the step arithmetic, threshold choice, clamps and
coarse table were never exercised.

These cases model the ROM helpers: RET gives the config word (coarse 0..5, fine 0..6
bits set), ABS makes g_phyFuns[64] return |a0| (what it computes in ROM), and two OUT
entries store per-call I and Q residuals into sample[0] and sample[1] as the
measurement does.  The residuals follow what a converging calibration measures:
shrinking towards zero from a few hundred / thousand ADC counts, with signs mixed,
landing exactly on the threshold (3 or 5) and one above it, including Q on the
threshold while I is still above it; one row oscillates and
hits the 12-iteration cap; one starts near the code limits so the clamps to 0 and
1022 act; one is small enough that the shifted step is 0 (so +-1 is used).  The
initial codes are mid-range DCO codes."""
import struct

import phy_hooks
from phy_hook_cases import rets

MEASURE, MAG, CONFIG = "phyfun_slot_268", "phyfun_slot_256", "phyfun_slot_464"


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # coarse, fine bits, init (I, Q), I residuals, Q residuals, delay, summary, verbose
        (3, 0b000011, (512, 480), [900, 420, 160, 50, 4, 3], [-650, -280, -100, -30, -4, 2], 10, 1, 1),
        (5, 0b000111, (300, 700), [-1200, -500, 6, 5, 5], [3000, 900, 260, 40, -5], 20, 1, 0),
        (0, 0b100001, (100, 900), [3, 3, 2], [50, -20, 4], 5, 0, 1),
        (1, 0b010101, (640, 128), [5, 6, -6, 5], [4, 200, -80, 1], 1, 1, 1),
        (2, 0b111111, (400, 400), [300, -280, 260, -240, 220, -200, 180, -160, 140, -120, 100, -90, 80],
         [100, 100, -100, 100, -100, 100, -100, 100, -100, 100, -100, 100, -100], 3, 1, 0),
        (4, 0b000001, (1020, 2), [-2000, -1500, -900, 2], [2000, 1500, 700, -3], 7, 1, 1),
        (3, 0b111111, (510, 515), [6, -6, 7, -7, 2], [-6, 9, -8, 6, 0], 2, 1, 1),
        (1, 0b100100, (333, 444), [40, 20, 3], [3, -3, 2], 6, 1, 1),
        (0, 0b000000, (700, 300), [-20000, 21000, -9000, 1200, -3], [40000, -20000, 8000, -700, 1], 4, 1, 1),
    )
    for k, (coarse, fbits, init, i_res, q_res, delay, summary, verbose) in enumerate(rows):
        config = (coarse << 6) | fbits | (0x5a << 14 if k & 1 else 0)
        args, memory = case((bufs[0], bufs[1], delay, summary, verbose), [
            *ctx["phy_base"], *rets(w52, 0),
            (bufs[1], struct.pack("<hh", *init)),
            *phy_hooks.writes(arena, [
                (phy_hooks.RET, CONFIG, [config]),
                (phy_hooks.ABS, MAG, [0]),
                (phy_hooks.OUT, MEASURE, i_res, phy_hooks.out_spec(2, 4, 0)),
                (phy_hooks.OUT, MEASURE, q_res, phy_hooks.out_spec(2, 4, 4)),
            ], w52.CALLBACKS)])
        yield args, memory
