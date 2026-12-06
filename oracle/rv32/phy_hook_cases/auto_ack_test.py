# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""auto_ack_test(rate_table, unused, print_packets): the auto-ACK RX test.  It programs
the MAC address and filters, then per frame sets the RX-arm bit 30 of 0x60033084 and
polls it (hardware clears it when a frame lands), calling GetStopCmd on every busy
poll; it follows the RX descriptor at 0x60033094 to the buffer (word 1) plus the RX
offset in 0x60033080's low byte, counts frames whose source address is 02:03:01:34
(stored byte-swapped), decodes rate and length from the legacy or HT header, prints
the addresses, RSSI, rate and length when asked, and keeps the TX status word.  A stop
(GetStopCmd() == 0) during the poll or after a frame ends the test with the counts.

In the generic cases the poll register came from wave52's generic sequence, GetStopCmd
stopped after two calls and the RX block was a fill of one pointer, so the header
decode masks, the frame offsets, the source match and the stop-in-poll path were not
compared.  These cases give 0x60033084 a per-read MMIO sequence (arm bit set for 0..2
polls, then clear; the read-modify-write reads keep other bits), 0x60033080 and
0x60033c78 plain-register BITS entries over distinct power-on words (overlay), a
GetStopCmd RET sequence (non-zero while the operator has not stopped, then 0, once
inside the poll), and a descriptor (overlay at 0x60033094) pointing at a buffer that
holds a received frame: legacy and HT headers, a matching or a different source, a
negative or positive RSSI byte, distinct address and status bytes."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

CTRL, CONF, ACKCFG, DESC = 0x60033084, 0x60033080, 0x60033c78, 0x60033094
MATCH = 0x03020134  # 0x34010203 byte-swapped, as the frame stores it

# 0x60033084 reads: the initial &=, then per frame the |= read and the polls.
POLL_TWO = [0xe5a51234, 0x0000c3c3, 0x4000c3c3, 0x4000c3c3, 0x2000c3c3, 0x00000001, 0x40000001,
            0x00000001, 0x00000000]
POLL_NONE = [0x1fffffff, 0x0fff0000, 0x8fff0000, 0x00000005, 0x00000004, 0x00000000]


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # print, header, extended, sa, offset, poll seq, GetStopCmd seq, conf word
        (1, 0x1a2bc5d6, 0x00123456, MATCH, 0x08, POLL_TWO, [1, 2, 1, 1, 0], 0xf7a5a508),
        (1, 0x0fff3e7f, 0x0abcdef1, 0x03020135, 0x10, POLL_TWO, [1, 1, 3, 1, 0], 0x00000010),
        (0, 0x12345b81, 0xffffff7e, MATCH, 0x00, POLL_NONE, [1, 1, 1, 0], 0x5a5a5a00),
        (1, 0x87654c22, 0x0000ff00, 0x04020134, 0x04, POLL_TWO, [1, 0], 0xffffff04),
        (1, 0x00ff8090, 0x7fff0001, MATCH, 0x0c, POLL_NONE, [1, 1, 0], 0x1000000c),
        (0, 0xdead40f0, 0x13579bdf, MATCH, 0x08, POLL_TWO, [2, 0], 0xefffff08),
    )
    for k, (show, header, ext, sa, off, polls, stops, conf) in enumerate(rows):
        rx = bufs[3] + off
        frame = struct.pack("<IIIIIIIII", 0x00000080 + k, 0xffeeddcc - k, 0x6655aa99 + 0x100 * k, sa,
                            0x11, 0x22, 0x33, 0x44, 0x00070000 * (k + 1) + 0x1234)
        args, memory = case((bufs[0], bufs[1], show), [
            *ctx["phy_base"], *rets(w52, 1),
            (bufs[4], struct.pack("<II", 0x0badf00d, bufs[3])),
            (bufs[3], bytes(0x60)),
            (rx, struct.pack("<II", header, ext)),
            (rx + 48, frame),
            *phy_hooks.writes(arena, [
                (phy_hooks.MMIO, CTRL, polls),
                (phy_hooks.BITS, CONF, [0, 0]),
                (phy_hooks.BITS, ACKCFG, [0, 0]),
                (phy_hooks.RET, "GetStopCmd", stops),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((DESC, struct.pack("<I", bufs[4])), (CONF, struct.pack("<I", conf)),
                          (ACKCFG, struct.pack("<I", 0x5a5a5a5a ^ k)))
        yield args, memory
