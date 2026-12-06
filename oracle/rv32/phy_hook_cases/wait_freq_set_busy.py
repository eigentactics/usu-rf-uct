# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wait_freq_set_busy: retail samples the MAC microsecond timer (0x60035000), then
polls the frequency-set busy flag (bit 31 of 0x6000e168) and, while it is set,
re-reads the timer; after more than 1000 us it resets the module, logs and
returns 1 (0x4a bgeu 1000, elapsed).  The fixture's poll model adds 0x10000 to
every read, so the timeout fired on the first poll and the "still within 1000 us"
outcome was never reached.  These sequences make the timer advance by realistic
steps (a few us to just over 1000) while the flag stays set for some polls and then
clears (or never clears before the timeout); 0x60035000 wraps once."""
import phy_hooks
from phy_hook_cases import rets

MMIO = True  # install the phy_hooks register read hook for this target

TIMER, BUSY = 0x60035000, 0x6000e168
SET, CLEAR = 0x80000000 | 0x1234, 0x1234


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (t0, steps, busy) in enumerate((
            (1000, (3, 3), (SET, SET, CLEAR)),             # busy for two polls, then done
            (5000, (500, 1000), (SET, SET, SET)),           # exactly 1000 us: keeps polling
            (5000, (500, 1001), (SET, SET, SET)),           # 1001 us: timeout
            (0xfffffe00, (0x100, 0x100, 0x2f0), (SET, SET, SET, SET)),  # wraps, then 1264 us
            (77, (999,), (SET, CLEAR)),
            (77, (1000, 1), (SET, SET, SET)))):
        times = [t0]
        for st in steps:
            times.append((times[-1] + st) & 0xffffffff)
        yield case((), [*ctx["phy_base"], *rets(w43, 0x20 + k),
                        *phy_hooks.writes(arena, [(phy_hooks.MMIO, TIMER, times),
                                                  (phy_hooks.MMIO, BUSY, list(busy))], w43.CALLBACKS)])
