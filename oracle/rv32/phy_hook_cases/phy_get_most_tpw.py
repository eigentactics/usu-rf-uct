# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_get_most_tpw: for channels 1..14 rom1_get_chan_target_power fills a 14-byte
table of per-rate target powers (signed, quarter-dBm) at sp, and retail keeps the
running maximum (0x70 bge byte, max).  The stub filled nothing, so every byte was the
same stack fill and the "smaller than the maximum" outcome was never reached.  Four
OUT entries (bytes 0-3, 4-7, 8-11, 12-13) store per-call tables of realistic target
powers: 40..84 (10..21 dBm) varying by rate and channel, plus a table with negative
entries (a backed-off rate) and the largest power on a middle channel."""
import struct

import phy_hooks
from phy_hook_cases import rets


def _tables(k):
    out = []
    for ch in range(1, 15):
        row = [(40 + ((r * 7 + ch * (k + 3)) % 45)) for r in range(14)]
        if k == 1:
            row[ch % 14] = -8
        if k == 2 and ch == 7:
            row[5] = 84
        out.append(bytes(v & 0xff for v in row))
    return out


def cases(ctx):
    w43, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k in range(4):
        tabs = _tables(k)
        entries = []
        for off, width in ((0, 4), (4, 4), (8, 4), (12, 2)):
            vals = [int.from_bytes(t[off:off + width], "little") for t in tabs]
            entries.append((phy_hooks.OUT, "rom1_get_chan_target_power", vals, phy_hooks.out_spec(2, width, off)))
        yield case((), [*ctx["phy_base"], *rets(w43, k),
                        *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
