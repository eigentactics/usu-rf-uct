# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pbus_rx_dco_cal_1step_new(mode, path, est_arg, codes, samples, status): one-step RX
DC calibration.  Each iteration programs the I/Q codes and estimates the residual
with rxdc_est_min_new, which stores {I, Q, metric} through its third argument:
the samples buffer on the single path (path 1), or two stack records (sp+56, sp+68)
on the dual path, whose difference becomes the samples and whose larger metric is
kept (0x31a).  Magnitudes go through g_phyFuns slot 256 (|x| in ROM).

The rxdc_est_min_new stub writes nothing and slot 256 returned one constant, so on
the dual path both metrics stayed 0 (0x1b6 `44 < metric`, 0x31a one way), and |I| and
|Q| were always on the same side of each threshold (0x22e, 0x3fc one way).  Here
three OUT entries store I, Q and the metric per estimate and the ABS entry makes
slot 256 return |x|.  Estimates are residual DC readings within +/-300 that shrink as
the codes converge; metrics are what rxdc_est_min_new reports (0..99, or its
fallback 56).  Slot 40 (the dual path's step limit) is the ROM clamp
(wave43_callbacks.slot40_clamp, phy-clamp), no longer a constant return."""
import struct

import phy_hooks
from phy_hook_cases import rets

SEQS = (
    # (I, Q, metric) per rxdc_est_min_new call (the last repeats)
    ((40, 3, 30), (20, 2, 20), (8, 1, 10), (2, 0, 5)),             # I large, Q small (0x22e, 0x3fc)
    ((3, 60, 50), (2, 30, 46), (1, 10, 45), (0, 2, 44)),           # Q large, I small
    ((100, -90, 56), (-40, 50, 70), (12, -15, 99), (1, -1, 47)),
    ((-300, 250, 10), (-150, 120, 80), (-20, 30, 20), (-3, 4, 2)),
    ((7, -7, 45), (6, -6, 46), (5, -5, 44), (0, 0, 0)),
    ((0, 0, 60), (0, 0, 30), (1, 1, 50)),
    ((10, 3, 30), (14, 6, 30), (20, 2, 20), (24, 4, 20), (1, 0, 9), (1, 0, 9)),  # dual-path |dI| = 4 and 5
    ((10, 3, 30), (15, 6, 30), (30, 0, 40), (35, 1, 40), (0, 0, 9), (0, 0, 9)),
    # phy-clamp (slot 256 is ROM abs for every target): on the dual path a first record above 49
    # in I or Q whose difference from the second stays under the threshold (0x164, 0x190 taken);
    # before, only a constant abs return reached those arms.
    ((100, -80, 30), (101, -81, 30), (60, 70, 40), (61, 72, 40), (0, 0, 9), (0, 0, 9)),
    ((-120, 20, 30), (-118, 21, 30), (5, -90, 40), (6, -88, 40), (0, 0, 9), (0, 0, 9)),
)


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    codes_p, samples_p, status_p = (ctx["bufs"][i] + 0x20 for i in (0, 1, 2))
    for k, seq in enumerate(SEQS):
        for mode, path, mask, saved in ((0, 1, 0x07, 437), (1, 1, 0x3f, 0), (0, 0, 0x03, 437),
                                        (1, 0, 0x0f, 438), (1, 2, 0x01, 435), (0, 2, 0x3e, 0x1ff)):
            entries = [(phy_hooks.OUT, "rxdc_est_min_new", [p[j] for p in seq], phy_hooks.out_spec(2, 4, 4 * j))
                       for j in range(3)]
            entries.append((phy_hooks.ABS, "phyfun_slot_256", [0]))
            yield case((mode, path, 0x77, codes_p, samples_p, status_p), [
                *ctx["phy_base"],
                *rets(w43, 0, phyfun_slot_464=mask if path == 1 else saved,
                      phyfun_slot_460=0x5a0 + k),
                (codes_p, struct.pack("<hh", 256 - 30 * k, 100 + 40 * k)),
                (samples_p, struct.pack("<iii", 0, 0, 0)), (status_p, b"\xa5"),
                *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
