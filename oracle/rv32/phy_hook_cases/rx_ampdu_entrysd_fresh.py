# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rx_ampdu_entrysd_fresh(buffer, size): links the A-MPDU length-entry descriptors: one 12-byte
descriptor per 8 bytes of `buffer` (one when size <= 15, else size >> 3), each
0x80008008, the buffer slice's address and the next descriptor's address, written at
RX_aplenbk_start, with the last one pointing back at the list's start.

RX_aplenbk_start pointed at its list in librftest's own BSS, past the compared case arena, and the
generic sizes 0..3 always gave one descriptor, so no descriptor store was compared.
These cases point RX_aplenbk_start into a case buffer and pass sizes on both sides of 15 and
several multiples of 8 (up to 29 descriptors, which fill the 0x160-byte buffer)."""
import struct

from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    start = arena + w52.LAYOUT["RX_aplenbk_start"][1]
    for k, size in enumerate([0, 1, 15, 16, 16, 23, 40, 232]):
        yield case((bufs[1] + 0x40 * (k & 1), size), [
            *ctx["phy_base"], *rets(w52, 0), (start, struct.pack("<I", bufs[2] + 4 * (k & 1)))])
