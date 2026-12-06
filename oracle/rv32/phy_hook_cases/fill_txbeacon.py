# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""fill_txbeacon(a0, a1, a2_ptr, src, ssid): builds a beacon on TX queue 10: fill_txaddr
sets the addresses, fill_txdataframe(6, 212, ...) returns the PSDU, and the body writes
a fixed 10-word header, a word from the first bytes of a0, a1 and a2, 14 bytes from
`ssid` (little-endian words and a final halfword) and 27 words copied from `src`.  Every
argument buffer was zero in the generic cases, so the byte picks, the little-endian
assembly and the copy were never compared.  These cases fill the five argument buffers
with distinct bytes (and point the PSDU, the fill_txdataframe result, into a case
buffer with a RET hook)."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k in range(3):
        data = [bytes((0x10 * (b + 1) + 7 * i + k) & 0xff for i in range(0x80)) for b in range(5)]
        psdu = bufs[5] + 0x10 * k
        yield case((bufs[0], bufs[1], bufs[2], bufs[3], bufs[4] + k), [
            *ctx["phy_base"], *rets(w52, k), *[(bufs[b], data[b]) for b in range(5)],
            *phy_hooks.writes(arena, [(phy_hooks.RET, "fill_txdataframe", [psdu])], w52.CALLBACKS)])
