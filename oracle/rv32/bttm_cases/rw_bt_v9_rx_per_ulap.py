# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rw_bt_v9_rx_per_ulap(mode, arg1, ulap, arg3): the BR/EDR RX packet-error-rate test.  It
programs the exchange memory for one RX descriptor (0x3fcd02c0), then polls it until the
host's stop command (GetStopCmd 0 or 3), classifying each received packet from
rw_bt_v9_rxstat_unpack's status flags (HEC, CRC, length, sync, ...), counting PRBS9 bit
errors (rw_bt_v9_rx_prbs9_status) for the packets that carry a payload, and prints the
counts.

The generic cases never mark the descriptor done and the stubs never write the status
words, so the classification, the bit-error sums and the payload-length arithmetic ran on
zeros only.  These cases mark the descriptor done (bit 15, as the controller sets it) and
give each unpack and PRBS9 call its own results (fill_by_cb): every status class in turn
over three polls per case (the fixture's GetStopCmd gives two host commands, then the
stop), with payload lengths 0..255 and bit-error counts as the PRBS checker reports them."""
import struct

import wave53_callbacks as w53
from bttm_cases import with_writes

ARENA = 0x400000
RXDESC = 0x3fcd02c0
# unpack argument index of stat[i] is i + 1
CLASSES = {"good": {}, "s9": {10: 1}, "s8": {9: 1}, "s7": {8: 2}, "s4": {5: 1},
           "s6": {7: 1}, "s5": {6: 3}, "s3": {4: 1}, "s2": {3: 5}}
SCENARIOS = (
    (("good", 27, 3, 1), ("s8", 0, 0, 0), ("s7", 200, 9, 2)),
    (("s4", 1, 1, 1), ("s6", 1, 1, 1), ("s5", 1, 1, 1)),
    (("s3", 1, 1, 1), ("s2", 1, 1, 1), ("s9", 1, 1, 1)),
    (("good", 255, 0, 17), ("good", 0, 4, 0), ("s4", 3, 3, 3)),
    (("s7", 128, 1, 1), ("good", 64, 0x10, 0x20), ("s2", 9, 9, 9)),
)


def cases(base):
    for si, packets in enumerate(SCENARIOS):
        for stop in (0, 3):
            unpack, prbs = [], []
            for cls, length, e0, e1 in packets:
                words = {i: 0 for i in range(1, 12)}
                words.update(CLASSES[cls])
                words[11] = length
                words[1] = 0x40 + si
                unpack.append(words)
                prbs.append({1: e0, 2: e1})
            n = len(packets)
            if stop == 0:
                rbc = {"GetStopCmd": [1, 2]}       # the third call stops (RET slot non-zero)
                stop_word = 7
            else:
                rbc = {"GetStopCmd": [2, 1]}
                stop_word = 9
                rbc["GetStopCmd"] = [2, 3]; n = 2  # the host's stop code 3 on the second poll
            rbc["rw_bch_gen"] = 0
            rbc["rw_bt_v9_get_clkn"] = 0x0abcdef1 + si
            rbc["rf_rw_v9_bt_disable"] = 0x55 + si
            b = base[(si + 3) % len(base)]
            writes = [(w53.RET_MAP["GetStopCmd"] - ARENA, struct.pack("<I", stop_word))]
            overlay = [(RXDESC, struct.pack("<I", 0x8000 | (si << 24)))]
            fills = {"rw_bt_v9_rxstat_unpack": unpack[:n], "rw_bt_v9_rx_prbs9_status": prbs}
            args = (si & 1, 0x11 + si, 0x9e8b33 ^ (si << 4), 3 + si)
            yield args, with_writes(b[1], writes, rbc, overlay, fills)
    yield from long_runs(base)


# Longer runs (bttestmode2): a bench PER test receives packets until the host stops it, so
# a run is not limited to the three polls the fixture's GetStopCmd default allows.  A
# GetStopCmd list of the host's non-stop commands (1, 2: other console commands) lasts as
# many polls as the run has packets and ends with the stop code (0 or 3).  Appended after
# the cases above so their indices and streams are unchanged.
LONG_RUNS = (
    (("good", 27, 3, 1), ("s9", 1, 1, 1), ("s8", 0, 0, 0), ("s7", 200, 9, 2), ("s4", 1, 1, 1),
     ("s6", 1, 1, 1), ("s5", 1, 1, 1), ("s3", 1, 1, 1), ("s2", 1, 1, 1), ("good", 255, 0, 17)),
    (("good", 64, 1, 0), ("good", 63, 0, 2), ("s7", 10, 4, 4), ("good", 1, 0x20, 0x21),
     ("s2", 5, 5, 5), ("good", 128, 7, 0), ("good", 200, 0, 0)),
)


def long_runs(base):
    for li, packets in enumerate(LONG_RUNS):
        for stop in (0, 3):
            si = len(SCENARIOS) + 2 * li + (stop == 3)
            unpack, prbs = [], []
            for cls, length, e0, e1 in packets:
                words = {i: 0 for i in range(1, 12)}
                words.update(CLASSES[cls])
                words[11] = length
                words[1] = 0x40 + si
                unpack.append(words)
                prbs.append({1: e0, 2: e1})
            n = len(packets)
            rbc = {"GetStopCmd": [1 + (k & 1) for k in range(n - 1)] + [stop],
                   "rw_bch_gen": 0, "rw_bt_v9_get_clkn": 0x0abcdef1 + si,
                   "rf_rw_v9_bt_disable": 0x55 + si}
            b = base[(si + 3) % len(base)]
            # past the list the fixture's next poll would answer 0 (stop)
            writes = [(w53.RET_MAP["GetStopCmd"] - ARENA, struct.pack("<I", 5))]
            overlay = [(RXDESC, struct.pack("<I", 0x8000 | (si << 24)))]
            fills = {"rw_bt_v9_rxstat_unpack": unpack, "rw_bt_v9_rx_prbs9_status": prbs}
            args = (si & 1, 0x11 + si, 0x9e8b33 ^ (si << 4), 3 + si)
            yield args, with_writes(b[1], writes, rbc, overlay, fills)
