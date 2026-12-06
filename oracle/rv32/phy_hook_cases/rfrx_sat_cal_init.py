# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rfrx_sat_cal_init(gain_a, gain_b, gain_sel, atten): puts the RX path in loopback,
runs an RX DC calibration with the DC-code pattern {0,1,0,1,0,1,0,1} that it builds on
its stack (pbus_rx_dco_cal(4000, pattern, 10, 0, 0)), starts a 128-step TX tone at
`atten` and forces two test points.  The call record shows the pattern only as "SP",
so its eight bytes were never compared; a SNAP entry records them as passed.  The
arguments are the loopback gain codes and attenuations the RX saturation calibration
passes (small unsigned codes)."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, args in enumerate(((0, 0, 0, 0), (3, 7, 1, 24), (15, 2, 2, 80), (1, 31, 0, 127))):
        yield case(args, [*ctx["phy_base"], *rets(w43, 0x30 + k),
                          *phy_hooks.writes(arena, [(phy_hooks.SNAP, "pbus_rx_dco_cal", [0],
                                                     phy_hooks.snap_spec(1, 8))], w43.CALLBACKS)])
