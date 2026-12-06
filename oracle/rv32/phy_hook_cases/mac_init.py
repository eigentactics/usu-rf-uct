# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""mac_init(): brings up the MAC RX path for the RF test.  It requests the MAC reset/
enable at 0x60033d14 (bit 1) and polls its ready bit 0, then clears and sets bits in
the RX queue registers 0x600330d8..e4, 0x60033c6c, 0x60033c18 and the RX config
0x60033080 by read-modify-write, writes fixed filter and timing words and initialises
the RX buffers.

Under wave52's generic read sequence (seed, 0xffffffff, 0, counter bytes) each
read-modify-write read an unrelated word, so most AND/OR masks met all-ones or all-zero
inputs and the ready poll ended on its second read whatever it tested.  These cases
give the eight read-modified registers BITS entries: reads return the word last
written, as a MAC register does, from a power-on word set by overlay (all ones, all
zeros and mixed patterns, so every mask bit is seen both ways).  0x60033d14's ready bit
0 is clear until read 1 + polls (its first read is the `|= 2`); the other seven use
mask 0, a plain register."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

READY = 0x60033d14
PLAIN = (0x600330d8, 0x600330dc, 0x600330e0, 0x600330e4, 0x60033c6c, 0x60033080, 0x60033c18)
WORDS = (0xffffffff, 0x00000000, 0x5a5ac3a5, 0xa5a53c5a, 0x0f0ff0f0, 0x80000001, 0x7ffffffe)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, polls in enumerate((0, 1, 3, 2, 5, 1)):
        entries = [(phy_hooks.BITS, READY, [1 + polls, 1])]
        entries += [(phy_hooks.BITS, reg, [0, 0]) for reg in PLAIN]
        args, memory = case((), [*ctx["phy_base"], *rets(w52, k),
                                 *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = tuple((reg, struct.pack("<I", WORDS[(k + i) % len(WORDS)]))
                               for i, reg in enumerate((READY,) + PLAIN))
        yield args, memory
