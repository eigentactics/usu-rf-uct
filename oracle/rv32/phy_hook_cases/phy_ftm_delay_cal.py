# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_ftm_delay_cal(result, debug): every pass calls pbus_rx_dco_cal(n, dco, 10, 0, 0)
with a two-word stack array of RX DC codes that starts as {0x01000100, 0x01000100}
(I/Q DAC midpoints 256 for both paths) and that pbus_rx_dco_cal updates in place, so
each later call starts from the codes the previous calibration left.  The call record
shows the array only as "SP", so neither the initial codes nor the hand-over between
calls were compared.  SNAP records the eight bytes as each call receives them; OUT
entries write the calibrated codes back after each call (9-bit DAC codes near the
midpoint, packed as the ROM packs them, two 16-bit codes per word).  Tone powers and
phases are the generic cases' FTM_SEQ sequences (two and four calls)."""
import struct

import phy_hooks
from phy_hook_cases import rets


def codes(i, q):
    return (i & 0x1ff) | ((q & 0x1ff) << 16)


def cases(ctx):
    w43, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    phases = (0x3fb85ccf, 0x409702a1, 0xbb74bc8c, 0x3ee1aa72)
    for k, pw in enumerate(((49, 41), (42,), (41, 49))):
        for debug in (0, 1):
            w0 = [codes(250 + 3 * c + k, 262 - 2 * c) for c in range(6)]
            w1 = [codes(240 + c, 270 - 4 * c - k) for c in range(6)]
            entries = [(phy_hooks.SNAP, "pbus_rx_dco_cal", [0], phy_hooks.snap_spec(1, 8)),
                       (phy_hooks.OUT, "pbus_rx_dco_cal", w0, phy_hooks.out_spec(1, 4, 0)),
                       (phy_hooks.OUT, "pbus_rx_dco_cal", w1, phy_hooks.out_spec(1, 4, 4))]
            yield case((bufs[1] + 0x20, debug), [
                *ctx["phy_base"], *rets(w43, 0x2400 + k),
                (w43.FTM_SEQ, struct.pack("<II", 0, len(pw)) + b"".join(struct.pack("<I", v) for v in pw)),
                (w43.FTM_SEQ + 0x40, struct.pack("<II", 0, 4) + b"".join(struct.pack("<I", v) for v in phases)),
                *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
