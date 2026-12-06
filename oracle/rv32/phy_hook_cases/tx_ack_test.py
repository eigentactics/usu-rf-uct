# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_ack_test(a0..a7, two stack bytes): the ACK test command.  It clears tx_pocket_num,
calls tx_ack_init(a2, a3' = a4, a4' = byte at incoming sp+0, a5' = byte at sp+4, ...),
writes 64 into the first PSDU byte, runs tx_ack_start(a3, a5, a6, a7, result) with a
20-byte result record on its stack, and prints the record (flag word, count halfword,
average, max, min) with a3 as tx_num.

The tx_ack_start stub never wrote the record, so the five printed words were the
stack's fill and every offset into the record (the address passed and each load)
was untested; the generic cases also left a6/a7 equal to the stack slots they are
spilled to, and never passed the two stack-argument bytes.  Here FILL models
tx_ack_start's result stores (result[0] = ACK bitmap, [1] = count, [2] = average x10,
[3] = max, [4] = min RSSI; values tx_ack_start produces: a bitmap of 12 attempts,
count 9..11, an average -455, RSSI -20/-95), distinct words with every byte
different so an off-by-one load shows; the stack words carry different bytes 0..3 so
reading the wrong byte shows; a6/a7 are distinct non-zero."""
import struct

import phy_hooks
from phy_hook_cases import rets


def _record(bitmap, count, avg, mx, mn):
    return phy_hooks.fill_values(struct.pack("<IIiii", bitmap, count | 0x5a0000, avg, mx, mn))


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        ((3, 20, 1, 12, 5, 0, 0x1f, 2), (0x00000b21, 0x00000c42), (0x00000fbd, 11, -455, -20, -95)),
        ((1, 7, 0, 10, 9, 0x400, 4, 1), (0x0000f3e4, 0x000087a6), (0x000003ff, 10, -612, -33, -71)),
        ((5, 2, 3, 0x22, 13, 64, 9, 0), (0x00004c5d, 0x00006e7f), (0x80000001, 9, 25, 3, 2)),
    )
    for k, (regs, stack, record) in enumerate(rows):
        yield case((*regs, *stack), [
            *ctx["phy_base"], *rets(w52, k + 1),
            *phy_hooks.writes(arena, [(phy_hooks.FILL, "tx_ack_start", _record(*record),
                                       phy_hooks.snap_spec(4, 20))], w52.CALLBACKS)])
