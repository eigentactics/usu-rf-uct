# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rfcal_txiq: txiq_cover(gain, path, sp+28) stores the amplitude and phase
corrections (two signed bytes) through its a2 out-parameter, which retail then clamps
to [-15, 15] (0x108/0x114) and [-31, 31] (0x11e/0x12a).  The stub stored nothing,
so the bytes were the stack fill (the case index, small and positive): the
"below -15" and "below -31" outcomes were never reached.  The corrections here span
the signed-byte range txiq_cover produces (its own byte arithmetic), including
values inside, at and beyond both limits."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena, buf = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"][0] + 0x20
    for k, (amp, phase) in enumerate(((-16, -32), (-15, -31), (16, 32), (-128, 127),
                                      (0, -1), (-20, 5), (7, -40), (15, 31))):
        for path in (0, 1):
            yield case((1 + k, path, buf, 1, k & 1, 2), [
                *ctx["phy_base"], *rets(w43, k + 1),
                *phy_hooks.writes(arena, [
                    (phy_hooks.OUT, "txiq_cover", [amp], phy_hooks.out_spec(2, 1, 0)),
                    (phy_hooks.OUT, "txiq_cover", [phase], phy_hooks.out_spec(2, 1, 1))], w43.CALLBACKS)])
