# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rx_buffer_init(buffer, size): links the receive buffer (then hands the list to the MAC, 0x60033088) descriptors: one 12-byte
descriptor per 256 bytes of `buffer` (one when size <= 511, else size >> 8), each
0x80000100, the buffer slice's address and the next descriptor's address, written at
RX_bufflk_start, with the last one pointing back at the list's start.

RX_bufflk_start pointed at its list in librftest's own BSS, past the compared case arena, and the
generic sizes 0..3 always gave one descriptor, so no descriptor store was compared.
These cases point RX_bufflk_start into a case buffer and pass sizes on both sides of 511 and
several multiples of 256 (up to 29 descriptors, which fill the 0x160-byte buffer)."""
import struct

from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    start = arena + w52.LAYOUT["RX_bufflk_start"][1]
    for k, size in enumerate([0, 1, 511, 512, 512, 767, 1280, 7424]):
        yield case((bufs[1] + 0x40 * (k & 1), size), [
            *ctx["phy_base"], *rets(w52, 0), (start, struct.pack("<I", bufs[2] + 4 * (k & 1)))])
