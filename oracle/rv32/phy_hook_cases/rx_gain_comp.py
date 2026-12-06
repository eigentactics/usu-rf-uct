# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rx_gain_comp(): RX gain compensation sweep: for channels 1..14 it tunes, runs the RX DC
calibration (pbus_rx_dco_cal with a 2-word DC-code pattern on the stack, 0x01000100
each), sends a TX tone, reads the IQ estimate power (get_iq_est_pwr), then prints the 14
powers; around the loop it sets and restores bits 27, 28 and 12 of 0x6000607c.

The DC pattern was recorded only as "SP", every get_iq_est_pwr call returned one
constant, and 0x6000607c read the generic sequence (seed, all ones, 0, ...), so the
pattern, the per-channel power order and the RMW masks were never compared.  SNAP
records the 8 pattern bytes at each pbus_rx_dco_cal call; RET gives the 14 calls
distinct powers (IQ estimate powers are positive sums, here 3..0x7ffff); 0x6000607c is a
plain register (BITS [0, 0]: reads return the last written word) with power-on words 0,
all ones and mixed (overlay)."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
REG = 0x6000607c


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, word in enumerate((0x00000000, 0xffffffff, 0x5a5ac3a4, 0xa5a53c5b)):
        powers = [(0x1234 * (i + 1) + 0x101 * k + 3 * i * i) & 0x7ffff for i in range(14)]
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.BITS, REG, [0, 0]),
                (phy_hooks.SNAP, "pbus_rx_dco_cal", [0], phy_hooks.snap_spec(1, 8)),
                (phy_hooks.RET, "get_iq_est_pwr", powers),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((REG, struct.pack("<I", word)),)
        yield args, memory
