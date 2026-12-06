# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom_set_txcap_reg(table, setting): picks column 0 (setting <= 3), 1 (<= 8) or 2 of a
3x3 byte table (row i at table[i], table[i + 3], table[i + 6]) and writes the three
selected bytes to I2C register 107 through g_phyFuns (i2c_write_mask, then i2c_write
of sel[2] << 4 | sel[1]).

The generic cases pass table = bufs[0] + 0x20. While wave44's bufs[0] overlapped the
RET slots (targets.phy_bufs), those nine bytes were stub return words, which differ
from each other; with the buffer moved they are the buffer fill, which is uniform in
the cases (idx < 14) whose setting falls in 4..8, so the column-1 and row-index
mutants survived (strict sweep 43/53 -> 38/53). These cases give every table byte a
distinct value, with high and low nibbles both set, and take setting across each
column boundary (3/4, 8/9) and the extremes."""
from phy_hook_cases import rets


def cases(ctx):
    w43, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    table = bufs[0] + 0x20
    for k, setting in enumerate((0, 3, 4, 6, 8, 9, 12, 0xffffffff)):
        data = bytes(((0x17 + 0x29 * j + 0x05 * k) & 0xff) for j in range(9))
        yield case((table, setting), [*ctx["phy_base"], *rets(w43, 0x30 + k), (table, data)])
