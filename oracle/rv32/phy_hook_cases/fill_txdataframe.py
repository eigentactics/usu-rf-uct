# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""fill_txdataframe(type, length, word4, word8_low, word32, rate_out, gi_out): builds an
RF-test data frame on TX queue 10.  `type` 0..6 picks the rate and guard interval it
stores through rate_out/gi_out (6, 5, 4, 3 fixed; 2 from ate_rate/ate_gi_bit; 1 from
test_tx_rate; anything else 23/1) and the PLCP mode; the length (plus the 40-byte header
unless type 6) is split into up to four A-MPDU subframes at 2048/3584/3840/4096; it calls
fill_tx_frame with all 17 words, patches the queue's PLCP0 and config words and writes a
nine-word MAC header at PSDU0_OFFSET (type 6 also sets the config timing from
0x6003507c).

The generic cases used types 0..3 and lengths 0..3 only, and the fixture's AddrGet stubs
return one shared word, so the PLCP/config read-modify-writes collided.  These cases
cover every type, lengths on both sides of each split point and above 4096, distinct
PLCP0/config words (RET hooks) holding set bits in the masked fields, ate_rate,
ate_gi_bit and test_tx_rate values, and an MMIO seed for the station MAC registers.
PSDU0_OFFSET and both out pointers point into the compared case buffers."""
import struct

import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = {k: arena + v[1] for k, v in w52.LAYOUT.items()}
    plcp, conf = bufs[1] + 0x80, bufs[1] + 0x90
    rate_out, gi_out = bufs[1] + 0xa0, bufs[1] + 0xa4
    for k, (ftype, length) in enumerate((
            (6, 100), (5, 2008), (4, 2009), (3, 3544), (2, 3545), (1, 3800), (0, 3801),
            (7, 4056), (2, 4057), (6, 2048), (6, 2049), (6, 3584), (6, 3840), (6, 4096),
            (6, 4097), (1, 0), (3, 0xfffffff0))):
        writes = [*ctx["phy_base"], *rets(w52, 0x40 + k),
                  (arena + 0x890, struct.pack("<I", 0x9abcdef0 ^ (k * 0x01010101))),  # MAC regs
                  (lay["PSDU0_OFFSET"], struct.pack("<I", bufs[2])),
                  (lay["TXBUF_START"], struct.pack("<I", bufs[3])),
                  (lay["ate_rate"], struct.pack("<I", 17 + k)),
                  (lay["ate_gi_bit"], struct.pack("<I", k & 1)),
                  (lay["test_tx_rate"], struct.pack("<I", 4 + k)),
                  (plcp, struct.pack("<I", 0xffffffff if k & 1 else 0x07123456)),
                  (conf, struct.pack("<I", 0xffffffff if k & 2 else 0x0a3ff123)),
                  *phy_hooks.writes(arena, [(phy_hooks.RET, "Plcp0AddrGet", [plcp]),
                                            (phy_hooks.RET, "ConfAddrGet", [conf])], w52.CALLBACKS)]
        yield case((ftype, length, 0x1100 + k, 0x22220000 + 3 * k, 0x3300 + k, rate_out, gi_out), writes)
