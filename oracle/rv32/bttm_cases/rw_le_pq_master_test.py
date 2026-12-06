# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rw_le_pq_master_test(a0, a1, a2, timer_arg, tx_arg, event_out, count_out, average_out,
first_out, last_out): the BLE connection-master packet test (le_master_test forwards its
arguments; the last five are output addresses).  After programming the exchange memory it
loops once per connection event until the test timer expires (bit 0 of 0x6001f074) or the
host's stop command (GetStopCmd 0): it clears the TX descriptors' done bits, counts PLL
track events (bit 15 of 0x60011088), and lets rw_le_pq_master_refresh update the received
packet count, the RSSI sum and the first/last RSSI samples in its locals.  On timer expiry
it stores the counts and first/last samples and the average RSSI, dropping the first and
last sample when there are more than two (retail bt_rw_le_pq.o +0x2a4..+0x2fe).

The generic cases left the timer bit at the fixture's MMIO model (its second read is all
ones), so the loop ran once with the refresh stub writing nothing, and the average and the
output stores ran on stack garbage.  These cases run 1 to 9 connection events (per-case
MMIO read sequences: the timer bit sets only after the last event; 0x60011088's PLL bit on
some events, with arbitrary upper bits), give the host's non-stop commands for as many
polls (a GetStopCmd list longer than the fixture's three-poll default), and let each
refresh call store what the retail refresh stores: count and sum as words, first and last
as bytes (sb at +0xa6/+0xaa; rw_le_pq_master_refresh's own body).  Counts grow by 0..2
per event, as two RX descriptors allow; RSSI samples are signed dBm (-100..-20, with the
odd strong +5 dBm packet).  Some cases end on the host's stop command instead, and some
start with both TX descriptors done (bit 15), as a previous event leaves them.  Output
addresses are distinct words and bytes of an arena buffer.  The MAC comes from
read_macaddr_from_otp (fill_by_cb, six bytes), the control-structure fields that
rw_le_v9_prep_cs leaves at em+0x220..0x22b are arbitrary 16-bit values, and the control
registers the body reads back and rewrites read as arbitrary words (per-case MMIO reads)."""
import struct

import wave53_callbacks as w53
from bttm_cases import with_writes

TIMER, PLL = 0x6001f074, 0x60011088
TX0, TX1 = 0x3fcd0300, 0x3fcd0320


def run_events(samples_per_event):
    """Per-refresh fills (count, sum, first, last) for a run where event k receives
    samples_per_event[k] (a tuple of signed RSSI samples)."""
    fills, count, total, first, last = [], 0, 0, None, None
    for samples in samples_per_event:
        for s in samples:
            count += 1
            total += s
            if first is None:
                first = s
            last = s
        f = {}
        if samples:
            # the retail refresh touches its outputs only for a done descriptor
            f = {2: count, 3: total & 0xffffffff, 4: (1, first & 0xff), 5: (1, last & 0xff)}
        fills.append(f)
    return fills


SCENARIOS = (
    # (a0, a1, a2, tx_arg, samples per event, PLL bit per event, end, TX done at start)
    (0x9c, 37, 0, 27, [(-61,), (-63, -60), (), (-58, -66), (-70,)], (1, 0, 1, 1, 0), "timer", True),
    (0xce, 0, 1, 255, [(-40,), (-44,)], (0, 0), "timer", False),
    (0x21, 12, 2, 1, [()], (1,), "timer", False),
    (0x40, 39, 3, 37, [(), (-95,), ()], (0, 1, 0), "timer", True),
    (0x9c, 7, 0, 100, [(-50, -51), (-52,), (-49, -48), (-47,)], (0, 0, 0, 1), "stop", False),
    (0xce, 22, 1, 2, [(5, -100), (-99, -98), (-20, 5), (-97,), (-96, -95), (), (-94,), (-93, -92), (-91,)],
     (1, 1, 0, 0, 1, 0, 1, 1, 0), "timer", True),
    (0x21, 3, 2, 60, [(-80,), (-81, -127)], (0, 1), "stop", True),
    (0x40, 30, 0, 251, [(-128, 127), (-1,)], (1, 1), "timer", False),
    (0x9c, 18, 3, 9, [(-66,), (-66,), (-66,), (-66,), (-66,), (-66,)], (0, 0, 0, 0, 0, 0), "stop", False),
)


def cases(base):
    for si, (a0, a1, a2, tx_arg, events, pll, end, tx_done) in enumerate(SCENARIOS):
        b = base[(si + 1) % len(base)]
        args0 = b[0]
        out = args0[5]                     # an arena buffer: five distinct output slots
        n = len(events)
        if end == "timer":
            timer = [0] * n + [1 | (si << 4)]
            stop = [1, 2, 4, 1, 2, 5, 1, 1, 2, 1][:n]
            stop_word = 0                  # after the list the fixture's next poll answers 1
        else:
            timer = [0] * (n + 1)
            stop = [1, 2, 1, 4, 2, 1, 2, 1][:n - 1] + [0]
            stop_word = 9
        pll_words = [(0x8000 if p else 0) | ((si * 0x1357 + k * 0x10001) & 0xffff7fff) for k, p in enumerate(pll)]
        mmio = {TIMER: timer, PLL: pll_words + [0]}
        # The other registers the body reads back and rewrites (0x60031000 four times,
        # 0x60011090 twice plus once per PLL event, 0x60031018, 0x60031120): arbitrary
        # control words, so a wrong mask or bit is visible in the recorded MMIO writes.
        for k, reg in enumerate((0x60031000, 0x60011090, 0x60031018, 0x60031120)):
            mmio[reg] = [(0x9e3779b1 * (si * 8 + k * 2 + j + 1)) & 0xffffffff for j in range(4)]
        rbc = {"GetStopCmd": stop, "timer_stop": 0x700 + si, "rf_rw_v9_le_disable": 0x30 + si,
               "rw_le_v9_get_clkn": 0x0123457 + 0x1111 * si}
        # the control-structure fields rw_le_v9_prep_cs leaves at em+0x220..0x22b (the
        # stub does not write them), which the body reads back and widens
        overlay = [(0x3fcd0220, struct.pack("<6H", *(((0x4f1b + 0x2b3d * (si + j)) & 0xffff) for j in range(6))))]
        if tx_done:
            overlay += [(TX0, struct.pack("<I", 0x8000 | (si << 20) | 0x1f)), (TX1, struct.pack("<I", 0x18000 | si))]
        writes = [(w53.RET_MAP["GetStopCmd"] - 0x400000, struct.pack("<I", stop_word)),
                  (out - 0x400000, bytes(16))]
        # read_macaddr_from_otp: the chip's six-byte MAC (Espressif OUI 0x10:0x91:0xa8 + device id)
        fills = {"rw_le_pq_master_refresh": run_events(events),
                 "read_macaddr_from_otp": [{0: (6, 0xa89110 | ((0x3c5a17 + 0x10203 * si) << 24))}]}
        args = (a0, a1, a2, args0[3], tx_arg, out, out + 4, out + 8, out + 9, out + 10)
        yield args, with_writes(b[1], writes, rbc, overlay, fills, mmio)
