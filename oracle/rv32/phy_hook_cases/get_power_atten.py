# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_power_atten(rate, atten, target, chan, debug): up to six tone measurements;
each get_power_db reading (quarter-dB, >> 2) is compared with the target, the error
clamped by g_phyFuns slot 40 sets the next attenuation, and retail backs the
attenuation off by 20 when a step that raised the attenuation also raised the
measured power (0x84 t1 < s10 and 0x8a t3 < s3).  A constant get_power_db return
gives equal successive powers, so 0x8a was never taken.  The RET sequences are
measured powers that rise, fall or settle across the loop (tens of dB, as the
PA detector reports).  Slot 40 is the ROM clamp (wave43_callbacks.slot40_clamp, phy-clamp); an
earlier version set constant slot-40 steps that the clamp could not return for the
body's error."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (atten, target, powers) in enumerate((
            (20, 10, (30, 40, 50, 60, 70, 80)),     # power rises with attenuation
            (20, 10, (30, 25, 20, 15, 12, 11)),     # power falls as expected
            (40, 60, (30, 40, 45, 50, 55, 59)),     # attenuation falls, power rises
            (10, 30, (50, 60, 31, 30, 30, 30)),     # anomaly then settles in +-3
            (0, 5, (40, 41, 42, 43, 44, 45)),
            (60, 20, (25, 26, 10, 30, 22, 21)))):
        for debug in (0, 1):
            yield case((k, atten, target, 1, debug), [
                *ctx["phy_base"], *rets(w43, 0),
                *phy_hooks.writes(arena, [(phy_hooks.RET, "get_power_db", [4 * p + (k & 3) for p in powers])],
                                  w43.CALLBACKS)])
