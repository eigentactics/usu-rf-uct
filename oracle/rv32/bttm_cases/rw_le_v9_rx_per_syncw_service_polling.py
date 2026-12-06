# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rw_le_v9_rx_per_syncw_service_polling(): one service pass of the BLE sync-word RX PER
test (the cmd_polling timer calls it).  For each of the two RX descriptors (0x3fcd02c0,
0x3fcd02e0) whose done bit (bit 15 of the first word) the controller has set, it unpacks
the status (rw_le_v9_rxstat_unpack_adv's ten out-words), marks the descriptor undone, reads
the PHY info (rw_le_v9_rx_phyinfo's four out-words) and, unless the packet is to be ignored
(out32), counts it as a type, length, CRC, timing or privacy error or as good, adding the
signed RSSI, in-band and full-band power bytes and the gain to the running totals for CRC
errors and good packets.

The generic cases never mark a descriptor done and the stubs never write the out-words, so
only the empty pass ran (2/16 branches).  These cases mark one, the other or both
descriptors done (with arbitrary upper status bits, as the controller leaves them) and
give each unpack and phyinfo call its own words (fill_by_cb).  Both retail callees store
every out-word unconditionally (bt_rw_le_testmode_v9.o: unpack_adv stores all ten, phyinfo
all four), so every fill writes all of them.  Each status class appears alone and in
combination with the flags the earlier tests in the chain take precedence over; the power
bytes are signed dBm (-100..+10) with arbitrary upper bits in the status word; gains are
the AGC's 0..63.  Some cases also leave the following EM block (a TX descriptor at
0x3fcd0300) marked done, as an earlier TX test does; the body never looks at it."""
import struct

from bttm_cases import with_writes

RX0, RX1 = 0x3fcd02c0, 0x3fcd02e0

# unpack_adv argument index of each out-word: out24=1 out36=2 out40=3 out44=4 out60=5
# out28=6 out52=7 out48=8 out32=9 out56=10
CLASSES = {
    "good": {},
    "ignore": {9: 1},                  # out32: not counted at all
    "ignore_type": {9: 2, 8: 1},
    "type": {8: 1},                    # out48
    "type_len": {8: 3, 7: 1, 6: 1},    # type wins over length and CRC
    "len": {7: 1},                     # out52
    "len_crc": {7: 2, 6: 1, 3: 1},
    "crc": {6: 1},                     # out28: counted and accumulated
    "crc_time": {6: 4, 3: 1, 2: 1},
    "time": {3: 1},                    # out40
    "time_priv": {3: 5, 2: 1},
    "priv": {2: 1},                    # out36
}


def unpack_words(cls, rssi, seq):
    words = {i: 0 for i in range(1, 11)}
    words[1] = 0x25 + seq              # out24: header (not tested by the body)
    words[4] = 0x11 + seq              # out44
    words[5] = 0x2a00 + seq            # out60
    words.update(CLASSES[cls])
    words[10] = rssi                   # out56: RSSI, low byte signed
    return words


def phy_words(inband, full, gain, seq):
    return {2: 0x31 + seq, 3: inband, 4: full, 5: gain}


SCENARIOS = (
    # (rx0 packet or None, rx1 packet or None); packet = (class, rssi, inband, full, gain)
    (("good", 0xc8, 0xd0, 0xe0, 40), None),
    (None, ("good", 0x1b0, 0x7c4, 0x05, 63)),
    (("crc", 0x9c, 0x80, 0x7f, 1), ("good", 0x0a, 0x02, 0xfff3, 22)),
    (("type", 0xc1, 1, 2, 3), ("len", 0xc2, 4, 5, 6)),
    (("time", 0xc3, 7, 8, 9), ("priv", 0xc4, 10, 11, 12)),
    (("ignore", 0xc5, 0xd5, 0xe5, 25), ("crc", 0xa6, 0xb0, 0xb1, 31)),
    (("type_len", 0xc6, 1, 1, 1), ("len_crc", 0xc7, 2, 2, 2)),
    (("crc_time", 0x7f, 0x81, 0x80, 33), ("time_priv", 0xc8, 3, 3, 3)),
    (("good", 0x80, 0xff, 0x00, 0), ("ignore_type", 0xd0, 0xd1, 0xd2, 7)),
    (("priv", 0xd3, 0, 0, 0), ("good", 0x7ff6, 0x10f6, 0x2ff6, 50)),
    # the same classes on the other descriptor (each descriptor has its own copy of the chain)
    (("len", 0xb1, 0x91, 0x92, 13), ("type", 0xb2, 0x93, 0x94, 14)),
    (("priv", 0xb3, 1, 2, 3), ("time", 0xb4, 4, 5, 6)),
    (("len_crc", 0xb5, 0xf0, 0xf1, 44), ("type_len", 0xb6, 0xf2, 0xf3, 45)),
    (("time_priv", 0xb7, 7, 7, 7), ("crc_time", 0x81, 0x7e, 0x01, 60)),
    (("ignore_type", 0xb8, 8, 8, 8), ("ignore", 0xb9, 9, 9, 9)),
    (None, None),
)


def cases(base):
    for si, (p0, p1) in enumerate(SCENARIOS):
        unpack, phy, overlay = [], [], []
        for k, (addr, p) in enumerate(((RX0, p0), (RX1, p1))):
            # done bit plus arbitrary status/length bits; an idle descriptor keeps bit 15 clear
            word = (0x8000 if p else 0x7fff) | ((si * 0x111 + k) << 16)
            overlay.append((addr, struct.pack("<I", word)))
            if p:
                cls, rssi, inband, full, gain = p
                unpack.append(unpack_words(cls, rssi, si * 2 + k))
                phy.append(phy_words(inband, full, gain, si * 2 + k))
        if si % 3 == 0:
            # the next EM block (0x3fcd0300, a TX descriptor) left done by an earlier TX
            # test: not one of the two RX descriptors, so it is never polled
            overlay.append((RX1 + 0x20, struct.pack("<I", 0x8000 | si)))
        rbc = {"rw_le_v9_error_print": 0x3a + si, "rw_le_v9_rx_phyinfo": [0x51 + si, 0x61 + si]}
        fills = {"rw_le_v9_rxstat_unpack_adv": unpack, "rw_le_v9_rx_phyinfo": phy} if unpack else None
        b = base[(si + 1) % len(base)]
        yield (), with_writes(b[1], [], rbc, overlay, fills)
