# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_2400_opt(): the 2.4 GHz TX optimisation sweep.  It saves the digital register
(g_phyFuns[110] read -> dig_reg_default), then for up to 8 steps writes setting =
(uint8)(low byte + step) clamped to 31, takes 4 rounds of 8 power samples
(g_phyFuns[84](3)), keeps the last round's 16-bit sum, and stops when
(sum >> 3) * 100 / phy_param[222..223] exceeds 132; it records the final register as
dig_reg_cal and restores the saved setting.

The generic cases returned one constant from every stub with phy_param zero, so the
ratio was always 0xffff (zero divisor): the loop broke at step 0 and the clamp, the
ratio formula and the 132 bound were never compared.  Here RUNS gives the sampler a
per-step reading (32 calls per step: 4 rounds of 8; some rows give the first three
rounds other readings than the last, and one row a last round whose sum is 7 mod 8),
RET gives the two register reads, and an overlay sets the reference word (with
distinct neighbour bytes at 220..225).  Readings are power codes the SAR returns (up
to 0x3fff); one row sums past 0xffff as the 16-bit sum does.  Ratios hit 132 (continue) and 133 (stop), and 99/101-percent scalings of them;
start settings 28 (clamps from step 4), 0 and 0xfe (the byte wraps)."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

ROWS = (
    # reference, register read 1, register read 2, per-step runs
    (100, 0x5a1c, 0x0f33, [(32, 120), (32, 125), (32, 130), (32, 131), (32, 132), (32, 128), (32, 129), (32, 133)]),
    (100, 0x0000, 0x1234, [(32, 132), (32, 133)]),
    (600, 0x00fe, 0x00aa, [(32, 9000)]),
    (300, 0x0003, 0x0bcd, [(24, 50), (8, 396), (24, 700), (8, 397), (32, 1)]),
    (0, 0x0011, 0x0022, [(32, 7)]),
    (0x1234, 0x001e, 0x77ee, [(32, 0x3000), (32, 0x3fff), (32, 0x1234), (32, 0x2fff), (32, 0x1fff)]),
    (250, 0x00ff, 0x0101, [(24, 900), (8, 331), (24, 2), (8, 330), (32, 333)]),
    # The last round sums 7 * 132 + 139 = 1063, so the per-round reset to 0 decides
    # whether sum >> 3 is 132 (continue) or 133 (stop).
    (100, 0x0009, 0x0019, [(31, 132), (1, 139), (32, 133)]),
)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (ref, rd1, rd2, steps) in enumerate(ROWS):
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, [
                (phy_hooks.RET, "phyfun_slot_440", [rd1, rd2]),
                (phy_hooks.RUNS, "phyfun_slot_336", phy_hooks.runs(*steps)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"] + 220, bytes([0x3d, 0x95]) + struct.pack("<H", ref) + bytes([0x47, 0xc1])),)
        yield args, memory
