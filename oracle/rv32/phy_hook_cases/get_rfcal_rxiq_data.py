# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_rfcal_rxiq_data(a0, a1, debug): up to four RX IQ calibrations (rfcal_rxiq,
which stores the int8 I and Q corrections through its fourth argument, sp+12/13).
From the second run on, retail compares each with the previous run through
g_phyFuns slot 256 (|x|): when |dI| <= 1 and |dQ| <= 1 it returns the rounded mean of
the two runs (0x106, 0x11c); otherwise it accumulates, and after four runs returns
(sum + 2) >> 2 clamped to [-31, 31] per component (0x96, 0xa4 for the low clamp).

The stub left the corrections as constant stack bytes, so every run agreed with the
previous one.  Here an OUT entry stores (I, Q) per call (one 16-bit store) and the
ABS entry makes slot 256 return |a0| as the ROM does.  Corrections are int8 values
in the range the RX IQ estimator produces (|x| <= 64)."""
import phy_hooks
from phy_hook_cases import rets


def iq(i, q):
    return (i & 0xff) | ((q & 0xff) << 8)


SEQS = (
    ((-40, 10), (-50, 10), (-40, 10), (-50, 10)),     # I never settles: low I clamp (0x96)
    ((5, -40), (5, -50), (5, -40), (5, -50)),         # I settles, Q does not (0x11c), low Q clamp (0xa4)
    ((40, 50), (50, 40), (40, 50), (50, 40)),         # high clamps
    ((3, -7), (4, -6)),                               # converges on run 2
    ((3, 0), (4, 9), (4, 9)),                         # Q off on run 2, converges on run 3
    ((-30, -31), (-28, -33), (-31, -29), (-33, -31)), # near the low clamp, unsettled
    ((-64, 63), (-62, 61), (-64, 63), (-62, 61)),
    ((0, 0), (1, -1)),
    ((10, 5), (20, 15), (10, 5), (21, 16)),           # sums = 1 (mod 4): rounding of (sum + 2) >> 2
    ((10, 6), (20, 16), (10, 6), (22, 18)),           # sums = 2 (mod 4)
    ((-10, -7), (-20, -17), (-10, -7), (-23, -20)),   # negative sums = 1 (mod 4)
    ((3, 0), (4, 2), (4, 2)),                         # |dQ| = 2 is not settled; run 3 settles
    ((3, 0), (5, 1), (5, 1)),                         # |dI| = 2 is not settled
)


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, seq in enumerate(SEQS):
        for debug in (0, 1):
            yield case((k, 0x20 + k, debug), [
                *ctx["phy_base"], *rets(w43, 0x30 + k),
                *phy_hooks.writes(arena, [(phy_hooks.OUT, "rfcal_rxiq", [iq(*p) for p in seq],
                                           phy_hooks.out_spec(3, 2)),
                                          (phy_hooks.ABS, "phyfun_slot_256", [0])], w43.CALLBACKS)])
