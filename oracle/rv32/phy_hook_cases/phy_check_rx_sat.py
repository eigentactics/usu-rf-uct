# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_check_rx_sat(): forces the RX gain to the DCO pattern {0,1,0,1,0,1,0,1} (built on
the stack, passed to g_phyFuns slot 496, pbus_set_dco), triggers a gain update, waits 5 us
and samples the AGC status register 0x6001c08c 100 times; when the 7-bit gain field
(bits 12..18) is <= 69 in at least one sample it sets phy_param.rx_sat.  The case seeds
hold that register constant (MMIO_SEED_REGS), so the count was 0 or 100 and only the
seed's own field was seen.  An MMIO entry gives per-read values: the field moves between
gain codes 60..80 around the 69/70 boundary (one low sample among high ones, a single
sample exactly at 69, the field at 70, the saturated limit 0x7f, and register bits outside
the field set or clear as the other AGC status bits are), and a SNAP entry records the
pattern passed to pbus_set_dco.

Left: `gain[8]` -> `gain[9]` (stack size only) and the field mask 0x7f -> 0x7e, which
is equivalent against <= 69: clearing bit 0 never moves an odd bound across."""
import phy_hooks
from phy_hook_cases import rets

MMIO = True
STATUS = 0x6001c08c


def word(field, other):
    return ((field & 0x7f) << 12) | (other & ~(0x7f << 12) & 0xffffffff)


SEQS = (
    [word(70, 0)] * 15 + [word(69, 0)],                  # only the 16th and later reads at 69
    [word(69, 0xfff)] + [word(70, 0xfff)],               # first read low, then high
    [word(70, 0xfff80fff)],                              # never low; every other bit set
    [word(0x7f, 0x0)] * 5 + [word(0, 0)] + [word(0x7f, 0)],  # one 0 among saturated reads
    [word(71, 0x800), word(68, 0x800)] + [word(80, 0x800)],
    [word(60, 0x80000)],                                 # always low; bit 19 set
    [(69 << 12) | 0x80000 | 0x800],                      # 69 with bit 19 set above the field
    [word(0x46, 0x400)],                                 # 70
)


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, seq in enumerate(SEQS):
        yield case((), [*ctx["phy_base"], *rets(w43, 0x30 + k),
                        *phy_hooks.writes(arena, [(phy_hooks.MMIO, STATUS, list(seq)),
                                                  (phy_hooks.SNAP, "phyfun_slot_496", [0],
                                                   phy_hooks.snap_spec(0, 8))], w43.CALLBACKS)])
