# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_rx_gain_check(print_enabled): two RX gain measurements with g_phyFuns slot
268 (three words through a2: I and Q DC estimates, then the tone power); the
second sample is kept only when |I| <= 49 and |Q| <= 49 (slot 256 = |x|, this
target's ABS model), and the difference is used only when the first power is
above 20.  The stub wrote (v, (v >> 1) ^ 0x15) and no power word, so the 49 limits
and the power test were never on their boundaries (strict survivors '<='->'<',
49->48/50, sample[0] > 20 with 20->19/21).  OUT entries give per-measurement I, Q
(signed, a few tens of codes either side of 49) and powers (dB, around 20).  Slot 40 is
the ROM clamp (wave43_callbacks.slot40_clamp, phy-clamp); these cases no longer set a
constant slot-40 return."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (i_v, q_v, pw) in enumerate((
            ((0, 49), (0, 49), (21, 25)), ((0, 50), (0, 3), (21, 25)), ((0, -49), (0, -50), (30, 10)),
            ((5, 48), (5, 49), (20, 40)), ((1, 49), (2, 49), (19, 40)), ((0, -49), (0, 49), (22, 22)),
            ((0, 0), (0, 0), (21, 0x7fff)), ((0, 10), (0, 10), (0x8000, 21)))):
        for pe in (0, 1):
            yield case((pe,), [*ctx["phy_base"], *rets(w43, k),
                               *phy_hooks.writes(arena, [
                                   (phy_hooks.OUT, "phyfun_slot_268", list(i_v), phy_hooks.out_spec(2, 4, 0)),
                                   (phy_hooks.OUT, "phyfun_slot_268", list(q_v), phy_hooks.out_spec(2, 4, 4)),
                                   (phy_hooks.OUT, "phyfun_slot_268", list(pw), phy_hooks.out_spec(2, 4, 8))],
                                   w43.CALLBACKS)])
    # Round 2 (phy-fix2): the DC-code pattern {0,1,0,1,0,1,0,1} that each pass hands to
    # pbus_rx_dco_cal is a stack array the call record shows only as "SP"; a SNAP entry
    # records it as passed (both passes, so a pattern rebuilt or changed between
    # passes is seen too).
    for k, (i_v, q_v, pw) in enumerate((((0, 49), (0, 49), (21, 25)), ((0, 50), (0, 3), (30, 10)))):
        yield case((k,), [*ctx["phy_base"], *rets(w43, 0x40 + k),
                          *phy_hooks.writes(arena, [
                              (phy_hooks.OUT, "phyfun_slot_268", list(i_v), phy_hooks.out_spec(2, 4, 0)),
                              (phy_hooks.OUT, "phyfun_slot_268", list(q_v), phy_hooks.out_spec(2, 4, 4)),
                              (phy_hooks.OUT, "phyfun_slot_268", list(pw), phy_hooks.out_spec(2, 4, 8)),
                              (phy_hooks.SNAP, "pbus_rx_dco_cal", [0], phy_hooks.snap_spec(1, 8))],
                              w43.CALLBACKS)])
