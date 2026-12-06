# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pbus_rx_dco_cal(path, codes, delay, debug, debug2): RX DC offset calibration.  Each
iteration writes the I/Q DAC codes and measures the residual DC through g_phyFuns
slot 268 (mode 1, path, sp+52), which fills {I, Q} at sp+52/56.  While |I| or |Q| is
above the threshold (5 or 15) retail steps the codes; the step is halved when the
residual grew relative to the previous iteration: |I - I_prev| against |3I/2|
(0x1cc) and the same for Q (0x232).  The loop ends early when |I| <= threshold and
|Q| <= threshold (0x17c, then 0x2ee).

The stub's {I, Q} were one function of the constant return, the same every
iteration, so I - I_prev was always 0 (0x1cc, 0x232 one way) and Q could not be large
while I was small (0x2ee one way).  Two OUT entries store I and Q per call; slot 256 is
already |x| for this target (wave43_callbacks.ABS_MODEL_TARGETS).  Residuals are
signed DC readings within +/-512 that shrink and overshoot as a real loop does."""
import struct

import phy_hooks
from phy_hook_cases import rets

SEQS = (
    # I, Q per measurement (the last pair repeats)
    ((100, 80), (-10, -90), (50, 40), (60, 2), (2, 80), (2, 3)),
    ((-300, 20), (200, 30), (-90, -200), (40, 150), (3, 60), (1, -2)),
    ((4, 200), (3, -150), (2, 70), (1, 1)),
    ((500, -500), (-400, 420), (10, 12), (-6, 7), (5, 4)),
    ((30, 30), (31, 29), (29, 31), (30, 30)),            # residual never shrinks: all iterations
    ((-20, 3), (19, -4), (-3, 2)),
    ((-20, -20), (40, 40), (3, 3)),                     # |I - I_prev| == |3I/2| (and Q): equality
    ((5, 5), (5, 15), (15, 5), (16, 16), (2, 2)),       # residual exactly at the 5 / 15 thresholds
    ((40, 40), (4, 4), (4, 4), (3, 3), (1, 1)),         # stage 2 residual between its 2 and 5 thresholds
    ((40, 40), (2, 2), (2, 2), (3, 1), (1, 3), (0, 0)),
    ((5, 40), (15, 40), (16, 40), (40, 5), (40, 15), (40, 16), (2, 2)),  # one side at its threshold
)


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    codes = ctx["bufs"][1] + 0x20
    for k, seq in enumerate(SEQS):
        for mask, debug in ((0x07, 0), (0x01, 1), (0x3f | 0x40, 0), (0x13, 1), (0x0f, 0), (0x03, 1)):
            entries = [(phy_hooks.OUT, "phyfun_slot_268", [i for i, _ in seq], phy_hooks.out_spec(2, 4, 0)),
                       (phy_hooks.OUT, "phyfun_slot_268", [q for _, q in seq], phy_hooks.out_spec(2, 4, 4))]
            yield case((k & 1, codes, 3, debug, debug ^ (k & 1)), [
                *ctx["phy_base"], (codes, struct.pack("<hhhh", 256 + 8 * k, 240 - 5 * k, 0, 0)),
                *rets(w43, 0x10 + k, phyfun_slot_464=mask, phyfun_slot_268=0x40 + k),
                *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
