# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""FillTxPacket(p0..p11): the RF-test frame builder's entry point.  It reads eight register
arguments and four stack words (catalog.py lists seven, so the generic cases left a7 and
the stack words at the harness fill), unpacks the queue (p0 >> 16), the total length and
three A-MPDU subframe lengths (p1 low/high, p2 low), computes the last subframe's length
when any subframe is given, splits p5 into rate flags (byte 0, bits 8..25, bit 28) and
passes 17 words to fill_tx_frame (eight registers and nine on the stack, now all recorded:
wave52_callbacks.PAYLOAD_ARITY).  These cases give all twelve words: queues 0..9, frame
lengths up to the 4095-byte PLCP limit, subframe splits that leave a positive, zero or
wrapped remainder, the no-subframe case, and p5 values with each flag field set."""
from phy_hook_cases import rets


def cases(ctx):
    w43, case = ctx["w43"], ctx["case"]
    for k, (queue, total, l0, l1, l2, rate, p4, p5) in enumerate((
            (0, 1500, 0, 0, 0, 11, 1, 0x0),
            (3, 1500, 500, 400, 300, 7, 0, 0x10000001),
            (9, 4095, 1000, 1000, 1000, 23, 2, 0x0003ff7f),
            (1, 100, 60, 50, 0, 0, 0x80, 0x12345678),
            (5, 2000, 0, 0, 2000, 15, 3, 0x1fffffff),
            (7, 256, 255, 1, 0, 31, 0xffff, 0xefffff00))):
        args = ((queue << 16) | total, (l1 << 16) | l0, l2, rate, p4, p5,
                0x100 + k, 0x200 + 3 * k, 0x300 + 5 * k, 0x40 + k, 0x500 + 7 * k, k & 1)
        yield case(args, [*ctx["phy_base"], *rets(w43, 0x10 + k)])
