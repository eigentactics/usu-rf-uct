# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_rx_freq_local(): the RX frequency-offset readout.  It takes the current RX control
record from get_rxctrl_addr(), decodes the rate code from it (HT/VHT records, word0 bits
14..15 non-zero: (word0 >> 10 & 0x30) + (word1 & 0x7f); legacy records: word0 >> 8 & 0x1f)
and returns g_phyFuns[55](code, word4), the ROM's offset estimate for that rate.

get_rxctrl_addr returns arena + 0x2f80 (bufs[5]) in wave52, and the generic cases left
those words zero or a uniform pointer fill, so every decode mutant (shift, mask, field
offset, the HT test) gave the same code and word4.  These cases write RX control records
there as the MAC's RX DMA leaves them: legacy rates (word0 bits 8..12 the rate, upper bits
the length), HT records with each of bits 14 and 15 alone and both, MCS fields in word1
with bit 7 set (the next field), and distinct words 3, 4 and 5 so the offset word is the
fourth one.  Word values stay outside 0x10000..0x1ffff (recorded as "RODATA")."""
import struct

from phy_hook_cases import rets

RECORDS = (
    # word0, word1, word3, word4, word5
    (0x0b2f1a37, 0x00000085, 0x11111111, 0x7a0c0035, 0x55555555),   # legacy, rate 0x1a
    (0x00004c00, 0x000000ff, 0x22222222, 0x0003f00d, 0x66666666),   # HT bit 14, field 0x13
    (0x0000b7ff, 0x00000a3c, 0x33333333, 0xfffff123, 0x77777777),   # HT bit 15
    (0x0003c9a5, 0x0000ff80, 0x44444444, 0x00000040, 0x88888888),   # bits 14 and 15
    (0x00003f00, 0x0000007f, 0x99999999, 0x12345678, 0xaaaaaaaa),   # legacy, rate 0x1f, bits 12..13
    (0x8000e1c3, 0x00000101, 0xbbbbbbbb, 0x00200000, 0xcccccccc),   # HT, MCS 1, bit 31 set
)


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    for k, (w0, w1, w3, w4, w5) in enumerate(RECORDS):
        record = struct.pack("<6I", w0, w1, 0x5a5a5a5a, w3, w4, w5)
        yield case((bufs[0], bufs[1]), [*ctx["phy_base"], *rets(w52, 0x300 + 7 * k), (bufs[5], record)])
