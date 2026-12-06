# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""fill_txaddr(): reads the station MAC from eFuse (read_macaddr_from_otp(mac), a
6-byte stack buffer) and programs it into the MAC address registers: bytes 0..3 as one
little-endian word at 0x60033040, bytes 4..5 at 0x60033044; it returns the reader's
result.

The read_macaddr_from_otp stub never wrote the buffer, so every byte the body packed
was the stack's fill (all equal), and a swapped or misplaced byte matched retail.  A
FILL entry writes a real MAC into the buffer: Espressif OUI 24:0a:c4 / 7c:df:a1 /
a0:76:4e with device bytes, all six bytes distinct (and different from the bytes that
follow them on the stack), as the eFuse MAC block holds.  The reader's return value
(0 = ok, 1 = CRC error) varies too."""
import phy_hooks
from phy_hook_cases import rets

MACS = (
    bytes([0x24, 0x0a, 0xc4, 0x5e, 0x91, 0x3b]),
    bytes([0x7c, 0xdf, 0xa1, 0x02, 0xe8, 0x6d]),
    bytes([0xa0, 0x76, 0x4e, 0xb7, 0x19, 0xf4]),
)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, mac in enumerate(MACS):
        yield case((), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, [(phy_hooks.FILL, "read_macaddr_from_otp",
                                       phy_hooks.fill_values(mac), phy_hooks.snap_spec(0, 6))],
                              w52.CALLBACKS)])
