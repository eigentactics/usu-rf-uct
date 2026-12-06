# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""adctrig(count, selector, arg2, arg3, arg4, mode, first, second, dwell): one ADC capture
into the 0x3fcb0000 sample buffer.  It programs the ADC control register 0x60033d5c
(count + 1, arg2 << 20, bit 16 = !(arg3 & 1), bit 17 = arg4 & 1, selector << 28),
selects the clock in 0x600c1020 (bits 0..2 = 2, bit 3), drives the PHY test byte
0x6001c02c[31:24] (or g_phyFuns[115]) with `first`/`second` according to `mode`, starts
the capture (bit 31), pulses bit 19 for selector 0, then polls done bit 18 (toggling
the test value in modes 4/5 and sending a frame for selectors 5/6 on every poll),
reads the captured length from 0x60033d60 (bits 0..13 and bit 14) and prints either
"fail" (length != count + 1 and arg4 == 0) or the length and all nine arguments.
Arguments 7..9 (first, second, dwell) arrive in a6, a7 and the word at 0(sp).

What let mutants through: every register read came from wave52's generic sequence
(seed, 0xffffffff, 0, a counter), so the read-modify-writes of 0x600c1020 and
0x6001c02c and the length read never saw a register value the body had written or a
length the capture produced; the poll ended on the second read; and the base cases
passed a6/a7/sp+0 as the harness's register pattern.

These cases give the three control registers BITS entries: reads return the word last
written (mask 0 on 0x600c1020 and 0x6001c02c, which are plain registers; done bit 18
on 0x60033d5c, clear until the capture has been started and polled `polls` times).
BITS counts every read: retail reads 0x60033d5c twice before the first poll (four
times for selector 0, which pulses bit 19).  Their power-on words are set by an
overlay (0, all ones, mixed), so every AND/OR mask meets both values of each bit.
The length register 0x60033d60 is an MMIO sequence of the three reads retail makes
(bit, length, then the length again on the success path): the captured length is
count + 1 (bit 14 = the 2**14 bit) or, for the fail rows, one less, with other status
fields set in bits 15..31.  count reaches 0x3fff and 0x4005 (length 0x4000 and 0x4006: bit 14 set), with arg4 = 0
so a misplaced bit 14 takes the fail path.  Modes
1..5 and 10, selectors 0, 1, 2, 5 and 6 cover every branch.  DUMP compares the sample
buffer (it holds stale samples in odd rows): adctrig itself must not store there."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
DUMP = 0x10004

CTRL, STATUS, SYS, PHY = 0x60033d5c, 0x60033d60, 0x600c1020, 0x6001c02c


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        # count, selector, arg2, arg3, arg4, mode, first, second, dwell, polls, ok, words
        (0x0123, 0, 3, 0, 0, 1, 0x5a, 0xa5, 0x0102_0011, 0, True, (0, 0, 0)),
        (0x3fff, 1, 0, 1, 1, 2, 0xc3, 0x3c, 0xffff_0007, 1, True, (0xffffffff,) * 3),
        (0x0abc, 5, 0xf, 2, 0, 3, 0x81, 0x7e, 0x0000_1234, 2, True, (0x5a5ac3a5, 0xa5a53c5a, 0x5aa5c33c)),
        (0x1555, 6, 1, 3, 2, 4, 0x96, 0x69, 0x8000_0003, 2, True, (0xa5a53c5a, 0x5a5ac3a5, 0xc33c5aa5)),
        (0x2001, 2, 7, 0, 0, 5, 0x1234, 0xfedc, 0x0001_0009, 3, True, (0x0f0f0f0f, 0xf0f0f0f0, 0x33333333)),
        (0x0040, 0, 0, 1, 0, 10, 0x11, 0x22, 0x7fff_0100, 1, True, (0xcccccccc, 0x12345678, 0x87654321)),
        (0x0100, 1, 2, 0, 0, 4, 0x33, 0x44, 0x0000_0005, 1, False, (0xffffffff, 0, 0xffffffff)),
        (0x0fff, 0, 5, 1, 1, 5, 0x0102, 0x8008, 0x0000_0002, 0, False, (0, 0xffffffff, 0)),
        (0x0007, 3, 1, 2, 1, 0, 0x55, 0xaa, 0x0000_0001, 4, False, (0x5a5ac3a5, 0, 0xffffffff)),
        (0x3ffe, 0, 0xf, 3, 0, 3, 0xfe, 0x01, 0x0003_0040, 2, True, (0x80000001, 0x7ffffffe, 0x00ff00ff)),
        (0x3fff, 2, 4, 1, 0, 1, 0x77, 0x88, 0x0000_0010, 1, True, (0x00ff00ff, 0xff00ff00, 0x0f0f0f0f)),
        (0x4005, 1, 6, 0, 0, 2, 0x99, 0x66, 0x0000_0020, 0, True, (0x3c3c3c3c, 0xc3c3c3c3, 0xaaaaaaaa)),
    )
    for k, (count, sel, a2, a3, a4, mode, first, second, dwell, polls, ok, words) in enumerate(rows):
        length = (count + 1) if ok else count
        noise = (0x5a5a8000, 0xa5a48000, 0x00018000, 0xffff8000)[k & 3]
        status = noise | (length & 0x7fff)
        pre = 4 if sel == 0 else 2
        args, memory = case((count, sel, a2, a3, a4, mode, first, second, dwell), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.BITS, CTRL, [pre + polls, 0x00040000]),
                (phy_hooks.BITS, SYS, [0, 0]),
                (phy_hooks.BITS, PHY, [0, 0]),
                (phy_hooks.MMIO, STATUS, [status, status, status]),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        stale = ((0x3fcb0000, bytes([0xe5, 0x3c, 0x96, 0x7b] * 2)),
                 (0x3fcb0000 + 0xfffc, bytes([0x69, 0xc3] * 4))) if k & 1 else ()
        memory.overlay = ((CTRL, struct.pack("<I", words[0])), (SYS, struct.pack("<I", words[1])),
                          (PHY, struct.pack("<I", words[2])), *stale)
        yield args, memory
