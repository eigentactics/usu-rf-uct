# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom1_wifi_get_tx_gain: for each of the 14 channels retail asks rom2_get_tx_gain_value1 for
the gain entry nearest a target, then stores power - interp clamped to [-80, 24], where interp
is g_phyFuns slot 272 (ROM rom_set_chan_cal_interp: a linear interpolation between the three
signed calibration bytes at a1 for the channel in a0, a sign-extended byte).

Slot 272 is modelled exactly since phy-clamp (wave43_callbacks.chan_cal_interp); before, it
returned a constant the ROM cannot (values beyond a byte), and only such a value reached the
lower clamp (0xc4 taken).  Here the calibration bytes are 20 (interp 20 for every channel) and
the OUT entry gives the entry's power (quarter-dB, s16 at a3) per call: -96 (the low end used in
rom1_bt_get_tx_gain_new.py), around the clamp edges and positive values, so power - interp falls
below -80, on it and above 24.  The body is address-taken (no caller-argument screen)."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    b = [x + 0x20 for x in bufs]
    for k, (chan, powers) in enumerate((
            (5, (-96, -61, -60, -59, 0, 44, 45, 50, -96, -80, 20, 10, -90, 30)),
            (1, (-96,) * 7 + (44,) * 7),
            (12, (-59, -60, -61, -96, 44, 45, 0, -96, -96, 30, 20, -61, -60, -59)))):
        yield case((chan, b[0], b[0], 2, 5, b[1], b[1], b[2], b[2], b[3], b[4], b[5], 1), [
            *ctx["phy_base"], (b[0], bytes([20]) * 16), *rets(w43, k),
            *phy_hooks.writes(arena, [(phy_hooks.OUT, "rom2_get_tx_gain_value1", list(powers),
                                       phy_hooks.out_spec(3, 2))], w43.CALLBACKS)])
