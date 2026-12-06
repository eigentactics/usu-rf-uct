# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rx_2440m_opt(): the 2440 MHz RX-spur optimisation.  When rx_2440_opt_en is set it
stamps rx_2440_opt_time from the MAC timer, tunes to 2444 MHz, sets the analog control
byte of 0x6001c02c to 0x4b (and bit 23), then for two DREG registers (4, then 6) tries
codes 21..26: for each it sends two tone pairs (-103 and -102) and sums the four 64-bit
powers freq_offset_get_pwr writes to measurement[0], keeps the code with the smallest
sum >> 19, writes the winner back and (rx_2440_print_en) prints every power and the
winner.  At the end the control byte becomes 0x32, bit 23 is set and then cleared.

freq_offset_get_pwr never wrote its output, so every power was the stack fill and the
winner was always code 21; the control register's reads came from the generic sequence
(seed, 0xffffffff, 0, ...), so no read-modify-write mask showed.  Two OUT entries store
per-call low and high words of measurement[0] (tone powers of the order the SAR
accumulator returns, 2^20..2^24, one above 2^32), a BITS [0, 0] entry makes
0x6001c02c a plain register that keeps what was written, and overlays give it power-on
words 0, all ones and a mixed pattern.  The first 16 calls (codes 21..24 of the first
register) get distinct powers, so the winner is the first, an inner, or a tied code;
later calls repeat the last value (16 values per entry).  One row's first sum is
0x87ffff, one below a multiple of 2^19, so the truncating >> 19 shows an off-by-one sum."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
CONTROL = 0x6001c02c

ROWS = (
    # low words of measurement[0] for calls 0..15 (four per code; the last repeats for
    # codes 25, 26 and the whole second register), high words, control power-on word, print
    ([0x00f00000] * 4 + [0x00400000] * 4 + [0x00200000, 0x00210000, 0x00180000, 0x00170000]
     + [0x00300000] * 4,
     [0] * 16, 0x00000000, 1),
    ([0x00100000, 0x00110000, 0x00120000, 0x00130000] + [0x00800000] * 4
     + [0x00300000] * 4 + [0x00900000] * 4,
     [0] * 8 + [1] + [0] * 7, 0xffffffff, 1),
    ([0x00333333 + 0x1111 * i for i in range(16)],
     [0] * 16, 0x5ac3a53c, 0),
    # Code 21's four powers sum to 0x87ffff: one below a multiple of 2^19, so the
    # truncating >> 19 shows an off-by-one sum.
    ([0x00212345, 0x00223456, 0x00234567, 0x002162fd] + [0x00281234 + 0x3579 * i for i in range(12)],
     [0] * 16, 0x00800000, 1),
)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    lay = w52.LAYOUT
    for k, (low, high, word, prints) in enumerate(ROWS):
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k),
            (arena + lay["rx_2440_opt_en"][1], b"\x01"),
            (arena + lay["rx_2440_print_en"][1], bytes((prints,))),
            *phy_hooks.writes(arena, [
                (phy_hooks.OUT, "freq_offset_get_pwr", low, phy_hooks.out_spec(2, 4, 0)),
                (phy_hooks.OUT, "freq_offset_get_pwr", high, phy_hooks.out_spec(2, 4, 4)),
                (phy_hooks.BITS, CONTROL, [0, 0]),
                (phy_hooks.TICK, 0x60035000, phy_hooks.tick(0x00123456 + k, 7)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((CONTROL, struct.pack("<I", word)),)
        yield args, memory
