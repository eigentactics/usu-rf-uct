# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tx_ack_init(addr0, addr1, rate, length, gi, use_default_mac): sets up the ACK test:
stores the peer addresses, rate and length, enables the RX filter, loads the MAC
address registers 0x60033040/44 from a default (18:fe:34:01:02:03:04:05 words) or, with
use_default_mac == 0, from get_macaddr(), sets bit 1 of 0x60033c78, builds the data
frame (fill_txdataframe), puts the short-GI flag (gi bit 0) into bit 7 of the HT-SIG
register (HTsigAddrGet(10)), and programs 0x60033084/80/c44 by read-modify-write.

The generic cases always passed gi = 1 and use_default_mac = 1, and the registers read
back the generic sequence (seed, all ones, 0, ...), so the GI bit, the get_macaddr path
and each RMW mask were never seen against a stored value.  These cases pass gi 0..3 and
use_default_mac 0/1/2, make the four RMW registers plain registers (BITS [0, 0]: a read
returns the last written word) with distinct power-on words (overlay), give the HT-SIG
stand-in word (arena+0x2f80, where HTsigAddrGet returns) all-ones and mixed values, and
let get_macaddr fill the 6-byte MAC (FILL), as the eFuse MAC read does."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
REGS = (0x60033084, 0x60033080, 0x60033c78, 0x60033c44)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # gi, use_default_mac, HT-SIG word, power-on words, MAC
        (0, 0, 0xffffffff, (0xffffffff, 0xffffffff, 0x00000000, 0xffffffff), b"\x24\x0a\xc4\x11\x22\x33"),
        (1, 1, 0x00000000, (0x00000000, 0x00000000, 0xffffffff, 0x00000000), b"\x7c\xdf\xa1\x00\x5e\x9b"),
        (2, 0, 0x5a5a5aa5, (0x5aa5c33c, 0xa55a3cc3, 0x12345679, 0x9abcdef0), b"\x84\xf7\x03\xa6\x47\x10"),
        (3, 2, 0xa5a5a55a, (0x6996a55a, 0x9669c33c, 0xfedcba98, 0x0f1e2d3c), b"\x58\xcf\x79\xfe\x01\xee"),
        (0xfffffffe, 0, 0x00000080, (0xe0000000, 0x10000000, 0x00000002, 0x0000ff00), b"\x60\x55\xf9\x12\x34\x56"),
    )
    for k, (gi, dflt, htsig, words, mac) in enumerate(rows):
        args, memory = case((bufs[0], bufs[1], 11 + k, 100 + 37 * k, gi, dflt), [
            *ctx["phy_base"], *rets(w52, k),
            (bufs[0], bytes(range(0x30 + k, 0x40 + k))), (bufs[1], bytes(range(0x90 - k, 0xa0 - k))),
            (bufs[5], struct.pack("<I", htsig)),
            *phy_hooks.writes(arena, [
                *[(phy_hooks.BITS, r, [0, 0]) for r in REGS],
                (phy_hooks.FILL, "get_macaddr", phy_hooks.fill_values(mac), phy_hooks.snap_spec(0, 6)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = tuple((r, struct.pack("<I", w)) for r, w in zip(REGS, words))
        yield args, memory
