# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""dactrig(len, wave, clr, arg3): fills the 64 KiB DAC sample buffer at 0x3fcb0000 with a
ramp (a word store of (i >> 3) + 0x100 at every byte offset i, so each word ends up
holding bytes of four neighbouring ramp values), programs the DAC control register
0x60033d64 (length in bits 0..13 and 20..27, bit 15 = !(wave == 1), bit 19 = clr != 0,
bit 31 = start) and polls its done bit 18, then clears 0x60033d5c and prints the four
arguments.

Two gaps let mutants through: the buffer was never compared (the observation stopped at
the arena), and the control register's reads came from wave52's generic sequence
(seed, 0xffffffff, 0, ...), so each read-modify-write dropped what the previous store
left and the poll ended on the second read whatever bit it tested.

DUMP compares the buffer (0x10003 bytes are written: the last word store at offset
0xffff reaches 0x3fcb0000 + 0x10002).  A BITS entry on 0x60033d64 lets reads return
what was last written, as the register does, with done (bit 18) clear until the DAC
has been started and polled `polls` times (0, 1, 2, 3, 4: done at the first poll or a
few polls later).  BITS counts every read of the register: retail reads it six times
(five read-modify-writes and the start) before the first poll, so done is set from
read 6 + polls on.  The register's power-on word is set by an overlay: 0, all ones, and a mixed
pattern, so every AND/OR mask is seen against both values of every bit.  Lengths
cover bit 13/14 and bit 27/28 boundaries; wave = 0, 1, 2 and clr = 0, 1, 5 cover both
sides of each test."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
DUMP = 0x10004

CONTROL = 0x60033d64


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        # arg0, arg1, arg2, arg3, power-on control word, polls before done
        (0x0123, 1, 0, 7, 0x00000000, 0),
        (0x3fff, 0, 1, 0, 0xffffffff, 1),
        (0x4abc, 2, 5, 0x55, 0x5a5ac3a5, 4),
        (0x0ff00321, 1, 1, 3, 0xa5a53c5a, 2),
        (0xfedc_ba98, 0, 0, 0xffffffff, 0x0000c000, 1),
        (0x1000_2fff, 3, 0, 1, 0x7fffffff, 3),
    )
    for k, (a0, a1, a2, a3, word, polls) in enumerate(rows):
        args, memory = case((a0, a1, a2, a3), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [(phy_hooks.BITS, CONTROL, [6 + polls, 0x00040000])], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        # Odd rows start with stale samples in the buffer's first and last words (it
        # is DMA RAM that held the previous capture), so a store skipped at either
        # end shows; even rows start from the fixture's zero fill.
        stale = ((0x3fcb0000, bytes([0xe5, 0x3c, 0x96, 0x7b] * 2)),
                 (0x3fcb0000 + 0xfffc, bytes([0x69, 0xc3] * 4))) if k & 1 else ()
        memory.overlay = ((CONTROL, struct.pack("<I", word)), *stale)
        yield args, memory
