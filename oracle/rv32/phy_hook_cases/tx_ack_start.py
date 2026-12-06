# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_ack_start(attempts, length, config, delay_count, result): the ACK test's TX loop.
It sets the queue-10 config word's bits 24..27 from `config`, then per attempt sends a
data frame (tx_data_frame(50000)) whose length field (bits 12..21) is `length`, or,
when length is 0, ((0x6003507c & 15) + 1) * 8; an attempt whose tx_data_frame result
has a zero top byte got an ACK, and the ACK's RSSI is the signed top byte of
0x600330ac.  It counts ACKs (rx_ack_num and a local count, a bitmap of the first 32
attempts), tracks min/max/sum of all RSSI samples and of those after the fourth ACK,
and stores the average x10 (over the later samples once there are >= 10 ACKs), the
count, max, min and bitmap in result[0..4].

The generic cases had ConfAddrGet returning 0..3 (a store into the fixture's low page,
never compared), one tx_data_frame result for every attempt (all ACKs or none), the
RSSI register at wave52's generic sequence, and attempts 0..3, so count never reached
the 4/10 thresholds and the length/config fields were never seen.

Here ConfAddrGet's return, the fixture's register stand-in word (arena+0x2f80,
wave52_callbacks), holds all ones, zeros or a mixed pattern instead of the zero fill, so each mask shows in the stored word; tx_data_frame gets
a per-call result list (top byte 0 = ACKed, 0x01/0x80 = no ACK, low bits set as the
returned status carries); 0x600330ac is an MMIO sequence of RSSI readings (-20 .. -95
dBm, the -128 floor, and in one row +2/+3 dBm: a conducted ATE link can saturate),
0x6003507c a sequence of rate/length words whose low nibble covers 0..15 with high
bits set.  Rows give 9, 10 and 11 ACKs (both sides of the >= 10 average switch), 0
ACKs, 34 attempts (the bitmap's i < 32 bound), lengths 0, 1 and 0x3ff/0x400 (the
10-bit field), delay counts 0..2, configs crossing the 4-bit field."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

RSSI, LENREG = 0x600330ac, 0x6003507c

ACK, NOACK, NOACK2 = 0x00ffffff, 0x01000000, 0x80000005


def _rssi(values):
    return [((v & 0xff) << 24) | 0x00a5c3 for v in values]


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # attempts, length, config, delays, conf word, tx results, rssi dBm list, len regs
        (12, 0, 0x1f, 1, 0xffffffff, [ACK, ACK, NOACK, ACK, ACK, ACK, ACK, ACK, NOACK2, ACK, ACK, ACK],
         [-40, -40, -62, -20, -95, -33, -33, -128, -71, -50, -45, -20, -90], [0xfffffff5, 0x1f, 0xa5a5a5a7, 0x0c, 0xf]),
        (10, 0x3ff, 5, 0, 0x00000000, [ACK] * 10,
         [-60, -59, -61, -70, -50, -50, -80, -55, -65, -66], [0x7]),
        (9, 0x400, 0xa, 2, 0x5a5a5a5a, [ACK] * 9,
         [-30, -31, -29, -45, -45, -46, -44, -30, -60], [0x3]),
        (11, 1, 0xfffffff3, 0, 0xffffffff, [ACK] * 11,
         [2, 3, 2, 3, 3, 2, 3, 3, 2, 2, 3], [0x5]),
        (5, 0, 0, 1, 0xffffffff, [NOACK, NOACK2, NOACK, NOACK, 0xff000000], [-50], [0x3, 0xfffffff5]),
        (34, 64, 7, 0, 0x12345678, [NOACK] * 31 + [ACK, ACK, ACK],
         [-77, -88, -66], [0x1]),
        (6, 0, 9, 1, 0xffffffff, [ACK, NOACK, ACK, ACK, NOACK, ACK],
         [-25, -26, -24, -27], [0xe, 0x2, 0x9, 0xd, 0x0, 0xb]),
        (5, 0, 2, 0, 0xa5a5a5a5, [ACK, ACK, NOACK, ACK, ACK],
         [1, 3, 2, 1], [0xd]),
    )
    for k, (attempts, length, config, delays, word, results, rssi, lens) in enumerate(rows):
        args, memory = case((attempts, length, config, delays, bufs[2]), [
            *ctx["phy_base"], *rets(w52, 0x40 + k),
            (arena + 0x2f80, struct.pack("<I", word)), (bufs[2], b"\xee" * 20),
            *phy_hooks.writes(arena, [(phy_hooks.MMIO, RSSI, _rssi(rssi)),
                                      (phy_hooks.MMIO, LENREG, lens)], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.ret_by_cb = {"tx_data_frame": results,
                            "ets_delay_us": [0x100 + i for i in range(64)]}
        yield args, memory
