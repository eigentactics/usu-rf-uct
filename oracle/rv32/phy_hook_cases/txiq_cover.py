# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""txiq_cover(gain, path, out): seven TX IQ iterations, each calling txiq_get_mis_pwr
twice (mode 1, then mode 0), which stores two signed 16-bit tone powers through its
a3 (sp+12) and a4 (sp+14) out-parameters.  The stub stored nothing, so both powers
were the same uninitialised stack bytes: 0x80 (bge p12,p14 for min(p12,p14)) was
reached one way only, and the corrections were always 0.  g_phyFuns slot 256 is
|x| in ROM (ABS hook), so 0x11c/0x148 (|amp|>1, |phase|>1) depend on the
corrections as in hardware; with the constant stub return 0x148 matched 0x11c.

Powers are tone-power readings of the order the calibration sees (hundreds to a
few thousand, positive), with mismatches from 0 up to ~25%; each sequence gives one
value per call in call order (iteration k: mode-1 call 2k, mode-0 call 2k+1)."""
import phy_hooks
from phy_hook_cases import rets


def _seq(base, d12, d14, k):
    p12, p14 = [], []
    for i in range(7):
        for mode in (1, 0):
            p12.append(base + d12 * (i + 1) // (k + 1) + mode * 7)
            p14.append(base + d14 * (7 - i) // (k + 2) - mode * 5)
    return p12, p14


def cases(ctx):
    w43, case, arena, out = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"][0] + 0x20
    spec3, spec4 = phy_hooks.out_spec(3, 2), phy_hooks.out_spec(4, 2)
    for k, (gain, path, base, d12, d14) in enumerate((
            (12, 0, 1000, 0, 0), (13, 1, 1000, 40, -40), (20, 0, 800, -120, 90),
            (0, 1, 2000, 300, 10), (30, 2, 600, 5, 150), (12, 3, 1500, -400, -350),
            (8, 0, 900, 1, -1), (25, 1, 3000, 700, -700),
            (14, 0, 1000, None, 100), (14, 1, 1200, None, -60))):
        if d12 is None:
            # Amplitude pair (mode 1) balanced, phase pair (mode 0) off by d14: the
            # amplitude correction stays within +-1 while the phase one exceeds 1
            # (0x11c not taken, 0x148 taken).
            p12 = [base if c % 2 == 0 else base + d14 for c in range(14)]
            p14 = [base] * 14
        else:
            p12, p14 = _seq(base, d12, d14, k % 3)
        if k == 0:
            p14 = [v + 3 for v in p12]   # p12 < p14 on every call
        yield case((gain, path, out), [
            *ctx["phy_base"], *rets(w43, k), (out, b"\x00\x00"),
            *phy_hooks.writes(arena, [(phy_hooks.OUT, "txiq_get_mis_pwr", p12, spec3),
                                      (phy_hooks.OUT, "txiq_get_mis_pwr", p14, spec4),
                                      (phy_hooks.ABS, "phyfun_slot_256", [0])], w43.CALLBACKS)])
