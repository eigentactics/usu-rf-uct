# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_ble_rx_func(chan, syncw, rate): the BLE RX packet-error-rate test.  It programs the
exchange memory, then polls the two RX descriptors until the PLL tracker or the host's stop
command ends the run, classifying each received packet from rw_le_v9_rxstat_unpack_adv's
status flags (sync error, CRC error, length error, ... or good) and accumulating RSSI and
gain from rw_le_v9_rx_phyinfo, and finally prints and stores the counts (esp_rx_result).

The generic cases never mark a descriptor done and the stubs never write the status
words, so the classification, the RSSI min/max/sum arithmetic and the result printout
ran on zeros only.  These cases mark both descriptors done (bit 15 of their first word,
as the controller sets it), poll for several iterations (ble_pll_track_refesh returns 0
until the last; GetStopCmd returns a non-stop command until then, or the host's stop
codes 0 and 3), and give each unpack/phyinfo call its own status (fill_by_cb): every
status class in turn, and good packets whose RSSI bytes (signed dBm, -90..+10, with
arbitrary upper bits in the status word) rise, fall and repeat.  short_log_en 0 and 1
select the two result formats (each scenario runs with both)."""
import struct

import wave53_callbacks as w53
from bttm_cases import with_writes

ARENA = 0x400000
SHORT_LOG_EN = 6180
RX0, RX1 = 0x3fcd02c0, 0x3fcd02e0


def status(cls, rssi, inband, full, gain):
    """fill_by_cb entries for one unpack call and the following phyinfo call."""
    flags = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0}
    # argument index of each status word: out0=1 out3=2 out4=3 out5=4 out9=5 out1=6 out7=7
    # out6=8 out2=9 out8=10
    slot = {"out2": 9, "out6": 8, "out7": 7, "out1": 6, "out4": 3, "out3": 2}
    if cls in slot:
        flags[slot[cls]] = 1 + (rssi & 3)
    flags[10] = rssi
    flags[1] = 0x25 + (gain & 7)
    flags[4] = 0x11
    flags[5] = 0x2a
    return flags, {2: 0x31, 3: inband, 4: full, 5: gain}


SCENARIOS = (
    # (packets: (class, rssi word, inband, full, gain), short_log_en, stop mode)
    ([("good", 0xc8, 0xd0, 0xe0, 40), ("good", 0x1d0, 0xc8, 0xf0, 42), ("good", 0xb0, 0xbe, 0x05, 38),
      ("out2", 0xc0, 0, 0, 0), ("good", 0x7c4, 0xc1, 0xe1, 44), ("good", 0x0a, 0x02, 0x03, 50),
      ("good", 0xa6, 0xa6, 0xa6, 30), ("good", 0xa6, 0xb0, 0xb0, 31)], 0, "refresh"),
    ([("out6", 0xc0, 1, 2, 3), ("out7", 0xc1, 1, 2, 3), ("out1", 0xc2, 0xd3, 0x84, 17),
      ("out4", 0xc3, 1, 2, 3), ("out3", 0xc4, 1, 2, 3), ("good", 0xc5, 0xd5, 0xe5, 25),
      ("out1", 0x9e, 0x7f, 0x80, 9), ("good", 0xd1, 0xd2, 0xd3, 26)], 1, "refresh"),
    ([("good", 0xe2, 0xe3, 0xe4, 11), ("out2", 0, 0, 0, 0), ("good", 0xe0, 0xe1, 0xe2, 12),
      ("good", 0xe6, 0xe7, 0xe8, 13)], 0, "cmd3"),
    ([("good", 0xf0, 0xf1, 0xf2, 7), ("out3", 1, 1, 1, 1)], 1, "cmd0"),
    ([("out1", 0xff, 0x80, 0x7f, 0xffffff9c), ("out4", 0, 0, 0, 0)], 0, "cmd0"),
)


def cases(base):
    for si, (packets, short0, stop) in enumerate(SCENARIOS * 2):
        short = short0 ^ (si >= len(SCENARIOS))
        unpack, phyinfo = [], []
        for p in packets:
            a, b = status(*p)
            unpack.append(a); phyinfo.append(b)
        iters = (len(packets) + 1) // 2
        if stop == "refresh":
            rbc = {"ble_pll_track_refesh": [0] * (iters - 1) + [1], "GetStopCmd": [1, 2]}
            stop_word = 0  # GetStopCmd's later calls return 1 (keep going)
        elif stop == "cmd3":
            rbc = {"ble_pll_track_refesh": 0, "GetStopCmd": [1, 3] if iters == 2 else [3]}
            stop_word = 0
        else:
            rbc = {"ble_pll_track_refesh": 0, "GetStopCmd": [0]}
            stop_word = 0
        rbc["ble_xtal_freq_cal"] = 0x99 + si
        rbc["rw_le_v9_get_clkn"] = 0x1234567 + si
        b = base[(si + 2) % len(base)]
        writes = [(SHORT_LOG_EN, bytes([short])),
                  (w53.RET_MAP["GetStopCmd"] - ARENA, struct.pack("<I", stop_word))]
        overlay = [(RX0, struct.pack("<I", 0x8000 | (si << 20))), (RX1, struct.pack("<I", 0x18000))]
        fills = {"rw_le_v9_rxstat_unpack_adv": unpack, "rw_le_v9_rx_phyinfo": phyinfo}
        chan, syncw, rate = (12 + 7 * si, 0x71764129 ^ (si << 8), si & 1)
        yield (chan, syncw, rate), with_writes(b[1], writes, rbc, overlay, fills)
    yield from long_runs(base)


# Longer runs ending on the host's stop code (bttestmode2).  The cases above that end on
# the command stop by the third poll, the fixture's GetStopCmd default; a bench PER test
# keeps polling until the host stops it.  Each pass here gets a non-stop command (1, 2)
# until the last, which is the stop code 0 or 3.  Appended after the cases above so their
# indices and streams are unchanged.
LONG_RUNS = (
    ([("good", 0xc8, 0xd0, 0xe0, 40), ("out6", 0xc0, 1, 2, 3), ("good", 0x1d0, 0xc8, 0xf0, 42),
      ("out7", 0xc1, 1, 2, 3), ("good", 0xb0, 0xbe, 0x05, 38), ("out1", 0xc2, 0xd3, 0x84, 17),
      ("good", 0x7c4, 0xc1, 0xe1, 44), ("out4", 0xc3, 1, 2, 3), ("good", 0x0a, 0x02, 0x03, 50),
      ("out3", 0xc4, 1, 2, 3), ("good", 0xa6, 0xa6, 0xa6, 30), ("out2", 0, 0, 0, 0)], 0, 3),
    ([("good", 0xe2, 0xe3, 0xe4, 11), ("good", 0xe0, 0xe1, 0xe2, 12), ("out1", 0x9e, 0x7f, 0x80, 9),
      ("good", 0xe6, 0xe7, 0xe8, 13), ("good", 0xf0, 0xf1, 0xf2, 7), ("good", 0xd1, 0xd2, 0xd3, 26),
      ("out3", 1, 1, 1, 1), ("good", 0xa6, 0xb0, 0xb0, 31), ("good", 0xc5, 0xd5, 0xe5, 25),
      ("good", 0xff, 0x80, 0x7f, 0xffffff9c)], 1, 0),
)


def long_runs(base):
    for li, (packets, short, code) in enumerate(LONG_RUNS):
        si = 2 * len(SCENARIOS) + li
        unpack, phyinfo = [], []
        for p in packets:
            a, b = status(*p)
            unpack.append(a); phyinfo.append(b)
        iters = (len(packets) + 1) // 2
        rbc = {"ble_pll_track_refesh": 0, "GetStopCmd": [1 + (k & 1) for k in range(iters - 1)] + [code],
               "ble_xtal_freq_cal": 0x99 + si, "rw_le_v9_get_clkn": 0x1234567 + si}
        b = base[(si + 2) % len(base)]
        # past the list the fixture's next poll would answer 0 (stop)
        writes = [(SHORT_LOG_EN, bytes([short])),
                  (w53.RET_MAP["GetStopCmd"] - ARENA, struct.pack("<I", 5))]
        overlay = [(RX0, struct.pack("<I", 0x8000 | (si << 20))), (RX1, struct.pack("<I", 0x18000))]
        fills = {"rw_le_v9_rxstat_unpack_adv": unpack, "rw_le_v9_rx_phyinfo": phyinfo}
        chan, syncw, rate = (12 + 7 * si, 0x71764129 ^ (si << 8), si & 1)
        yield (chan, syncw, rate), with_writes(b[1], writes, rbc, overlay, fills)
