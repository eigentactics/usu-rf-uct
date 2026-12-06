# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rfrx_sat_check(debug): the first loop measures a TX tone with g_phyFuns slot 268
(tone power measurement into sp+52: three words) and stops when the third word, the
tone power, is 33..35 (0x216 bgeu 2, power-33); otherwise it moves the tone
attenuation by 4*(34-power) and retries, up to 20 times.  The slot-268 stub writes
only the first two words, so the power was uninitialised stack and never in 33..35.
An OUT hook stores per-measurement tone powers (dB values the detector reports,
converging on, overshooting or never reaching the window).

0x2a6 (attenuation + 8 negative after the <= 127 clamp) is left one way: the
attenuation is 80 when the first loop exits on its first reading and >= 120 after any
correction (0x228 keeps a5 only when a5 >= 120), so attenuation + 8 is negative only
when the attenuation reaches 32760..32767: one reading of 8204 or 8205 (mod 16384), or
readings of a few hundred dB accumulated over the 20 passes. The real callee (ROM
rom_dc_iq_est through rom_linear_to_db) reports at most 87, which caps the attenuation
at 4320: see the proof in tools/infeasible_sites.json. The hook values here go beyond
that range on purpose, to exercise the other branches."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    spec = phy_hooks.out_spec(2, 4, 8)
    for k, powers in enumerate(((34,), (33,), (35,), (32, 36, 34), (20, 30, 33),
                                (40, 38, 36, 35), (10,) * 16, (36, 32, 36, 32, 35))):
        for debug in (0, 1):
            yield case((debug,), [
                *ctx["phy_base"], *rets(w43, k),
                *phy_hooks.writes(arena, [(phy_hooks.OUT, "phyfun_slot_268", list(powers), spec)],
                                  w43.CALLBACKS)])
