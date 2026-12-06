# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""fill_tx_frame(packed, rate, length, len0..len3, plcp, stack0..stack32): programs one
RF-test TX queue slot.  It asks Plcp0/Plcp1/HTsig/Conf/HT40LenAddrGet for the slot's
registers and writes PLCP, HT-SIG and config words there, then (for an A-MPDU, any
subframe length non-zero) builds four descriptors at TXBUF_START and copies a 40-byte
header (packet type, the six low bytes of stack words 12..32, test_sta_mac) and a counting
payload into the PSDU0..3 buffers.

The fixture's *AddrGet stubs all return one scratch word (arena + 0x2f80), so every
register write landed on the same word and only the last survived; the generic cases
also gave only the eight register arguments (the nine stack words were the harness
fill) and pointed all four PSDU offsets at one buffer.  These cases pass all 17 words,
give each *AddrGet callee its own word (RET hooks; distinct addresses in a case buffer,
standing in for the slot's registers), and point TXBUF_START and PSDU0..3 at separate
buffers, with a test_sta_mac and packet type set.  Rates cover 11b/OFDM (<= 15) and HT
(> 15) codes, queues on both sides of 19, the HT40 flag (packed bits 8..15), and lengths
short enough that the payload copy stays inside the buffers (at most 120 bytes per
subframe, as the copy loop writes `length` bytes in all).  The descriptors and PSDUs are
put in the case buffers, inside the compared arena; txbuffer itself is past it."""
import struct

import phy_hooks
from phy_hook_cases import rets

ADDR_GET = ("Plcp0AddrGet", "Plcp1AddrGet", "HTsigAddrGet", "ConfAddrGet", "HT40LenAddrGet")


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = {k: arena + v[1] for k, v in w52.LAYOUT.items()}
    # Descriptors and PSDUs inside the compared arena (txbuffer itself lies past its first
    # 0x4000 bytes): TXBUF_START and PSDU0..3 are plain pointers the RF-test setup fills.
    txbuf = bufs[0]
    regs = [bufs[1] + 0x40 + 0x10 * i for i in range(len(ADDR_GET))]
    psdu = [bufs[2 + i] for i in range(4)]
    for k, (queue, ht40, rate, lens, plcp, direct, flags) in enumerate((
            (0, 0, 11, (0, 0, 0, 0), 1, 0x12345, 0),
            (3, 0, 7, (60, 0, 0, 0), 0, 0, 1),
            (9, 1, 23, (40, 30, 20, 10), 3, 0, 3),
            (20, 0, 18, (100, 20, 0, 0), 2, 0, 2),
            (19, 1, 16, (0, 0, 0, 0), 1, 0xfffff, 1),
            (1, 0, 15, (10, 0, 30, 0), 0, 0, 0),
            (25, 1, 31, (50, 0, 0, 40), 1, 0, 3),
            (4, 0, 20, (0, 0, 0, 0), 2, 0x54321, 2),        # HT rate, queue <= 19, no HT40
            (12, 0, 17, (30, 30, 0, 0), 0, 0, 1),
            (19, 0, 16, (45, 0, 0, 0), 3, 0, 0),
            (20, 1, 21, (0, 30, 0, 0), 1, 0, 4),           # HT40 flag above queue 19; ht_flags bit 2
            (2, 1, 19, (0, 0, 30, 0), 2, 0, 5),
            (6, 0, 9, (0, 0, 0, 25), 0, 0, 7))):
        length = sum(lens) or 200
        stack = [5 + k, 0x1000 + k, flags, 0xa1 + k, 0xb2, 0xc3 + k, 0xd4, 0xe5, 0xf6 + k]
        args = (queue | (ht40 << 8), rate, length, *lens, plcp, *stack)
        args = args[:9] + (direct,) + args[10:]
        writes = [*ctx["phy_base"], *rets(w52, 0x20 + k),
                  (lay["TXBUF_START"], struct.pack("<I", txbuf)),
                  *[(lay[f"PSDU{i}_OFFSET"], struct.pack("<I", psdu[i])) for i in range(4)],
                  (lay["test_pocket_type"], bytes((0x80 + k,))),
                  (lay["test_sta_mac"], bytes((0x24, 0x0a, 0xc4, 0x10 + k, 0x20, 0x30 + k))),
                  (arena + 0x890, struct.pack("<I", 0x0000ffff if k & 1 else 0xffef0000)),  # MMIO seed
                  *[(r, struct.pack("<I", 0x5a5a5a5b + 0x1111 * i)) for i, r in enumerate(regs)],
                  *phy_hooks.writes(arena, [(phy_hooks.RET, cb, [r]) for cb, r in zip(ADDR_GET, regs)],
                                    w52.CALLBACKS)]
        yield case(args, writes)
