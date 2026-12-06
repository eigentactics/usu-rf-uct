# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom1_i2c_master_reset: for each of the two I2C master control registers
(0x6000e000, 0x6000e004) whose bit 25 (the reset/busy bit) is set, retail writes
0x04000000 and polls until bit 25 reads clear (0x32..0x38 for +4, 0x52..0x58 for +0).
The register fill is one constant per case, so a poll either exits at once or never
ends: the "still busy" outcome of both poll branches was never reached.  The bit is
self-clearing in hardware; each sequence keeps it set for 0..3 polls, then clear.
Sequences: the first value is the read before the write, then one value per poll."""
import phy_hooks
from phy_hook_cases import rets

MMIO = True  # install the phy_hooks register read hook for this target

BIT = 1 << 25


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (polls0, polls4, other) in enumerate((
            (None, 1, 0x00000000), (None, 2, 0x12345678 & ~BIT), (1, None, 0x00000000),
            (2, 1, 0x5a5a5a5a & ~BIT), (3, 3, 0xffffffff & ~BIT), (1, 2, 0x00010001))):
        entries = []
        for addr, polls in ((0x6000e000, polls0), (0x6000e004, polls4)):
            if polls is None:
                entries.append((phy_hooks.MMIO, addr, [other]))
            else:
                entries.append((phy_hooks.MMIO, addr, [other | BIT] + [other | BIT] * polls + [other]))
        yield case((), [*ctx["phy_base"], *rets(w43, 0x40 + k),
                        *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
