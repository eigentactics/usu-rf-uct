# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""set_rx_gain_cal_iq(save_restore, tone, output_addr, debug) (phy-power-01): for each
of two RX baseband gains it sends a TX tone in loopback, reads the IQ estimator's total
power (0x60006164, arithmetic >> 7, 0x1ae) and, up to four times, steps the TX gain
index or the tone attenuation until the power lies in [16384, 131072]:
  power > 131072 (0x21e): raise the gain index (0x22c: up to 6), then attenuation += 20;
  power < 16384 (0x304): lower the gain index (0x308: down to 0), then attenuation -= 20;
  otherwise stop.  The attenuation is clamped to [0, 120] (0x23e, 0x24c) and passed to
  get_rfcal_rxiq_data, whose result goes to output_addr[i].

The generic cases hold the register constant for a whole case (one MMIO fill), so the
window edges were never read: the strict sweep left power > 131073, power <= 16384,
power < 16385 and power < 16383 alive.  An MMIO entry gives per-read powers: each edge
and the value beside it, and sequences that walk the gain index both ways and push
the attenuation below 0.  Powers are what the estimator reports for a loopback tone
(non-negative, below 2**24 so reg >> 7 matches the hardware field).

0x23e (attenuation > 120) stays one way, classified infeasible in verify.py's
assert_hangs: the attenuation starts at 24 for each gain (0x134) and only the +20 step
raises it, which needs the gain index at 6 first; from index 2 (first gain) four
increments reach 6 with no +20 step left, and from index 3 (second gain) the fourth
attempt is the only +20 step, so it never exceeds 44.  The clamp mutants (> 120 vs
>= 120 / > 119 / > 121, = 119 / = 121) and attenuation < 0 vs <= 0 or < 1 (clamping 0
to 0) are equivalent for the same reason, and `saved = 0` -> 1 is overwritten before
any use (save_restore != 0 reads it first)."""
import phy_hooks
from phy_hook_cases import rets

MMIO = True
POWER = 0x60006164


def reg(power):
    return (power << 7) & 0xffffffff


LOW, MID, HIGH = 9000, 60000, 250000
SEQS = (
    [131073],                       # just above the window: steps up every attempt
    [131072],                       # upper edge: in the window, stops at once
    [16384],                        # lower edge: in the window
    [16383],                        # just below: steps down; attenuation 24 -> 4 -> -16 -> 0
    [16385],
    [131071],
    [HIGH] * 8,                     # first gain: index 2 -> 6; second: index 3 -> 6, then +20
    [HIGH, HIGH, HIGH, 131073, LOW, LOW, 16383, 16384],
    [LOW, 16383, 131073, MID, HIGH, 16383, LOW, 131072],
    [LOW, LOW, LOW, 16384, HIGH, HIGH, HIGH, HIGH],
)


def cases(ctx):
    w43, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    out = bufs[0] + 0x20
    for k, seq in enumerate(SEQS):
        for save_restore, debug in ((0, 0), (1, 1)) if k < 4 else ((k & 1, (k >> 1) & 1),):
            yield case((save_restore, 3 + k, out, debug), [
                *ctx["phy_base"], *rets(w43, 0x40 + k),
                *phy_hooks.writes(arena, [(phy_hooks.MMIO, POWER, [reg(p) for p in seq])],
                                  w43.CALLBACKS)])
