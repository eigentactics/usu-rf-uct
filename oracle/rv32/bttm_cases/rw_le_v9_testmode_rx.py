# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rw_le_v9_testmode_rx(chan, rate): the BLE v9 test-mode receiver.  It programs the
exchange memory (event table, control structure, two RX descriptors, the PRBS9 pattern),
kicks the controller and then services one event per loop pass (error print, event
refresh, RX state-machine print) until the PLL tracker reports a refresh
(ble_pll_track_refesh nonzero) or the host sends its stop command (GetStopCmd 0).

No callee here writes through a pointer, so there is nothing for fill_by_cb to fill: the
gap was the run length.  The fixture answered GetStopCmd with the case's word for two
polls and the stop answer from the third, so the loop ran at most three passes; a bench
RX test runs for as many events as the host leaves it.  These cases run 1 to 12 passes
(a GetStopCmd list of the host's non-stop commands, as the bench tool sends them, longer
than the default), ending on the stop command or on a PLL refresh, with channels 0..39
and both PHY rates, with PRBS9 holding prbs9_gen's real pattern (the stub writes
nothing, so the copy into the exchange memory otherwise moved zeros)."""
import struct

import wave53_callbacks as w53
from bttm_cases import PRBS9_ADDR, prbs9_bytes, with_writes

SCENARIOS = (
    # (chan, rate, passes, end)
    (0, 0, 1, "stop"),
    (19, 1, 4, "stop"),
    (39, 0, 7, "refresh"),
    (12, 1, 12, "stop"),
    (37, 0, 9, "refresh"),
    (5, 1, 2, "refresh"),
    (26, 0, 5, "stop"),
)


def cases(base):
    for si, (chan, rate, passes, end) in enumerate(SCENARIOS):
        b = base[(si + 2) % len(base)]
        if end == "stop":
            stop = [1 + (k % 3) for k in range(passes - 1)] + [0]
            refresh = 0
        else:
            stop = [2 + (k % 2) for k in range(passes)]
            refresh = [0] * (passes - 1) + [1 + si]
        rbc = {"GetStopCmd": stop, "ble_pll_track_refesh": refresh,
               "rw_le_v9_get_clkn": 0x0fedcba + 0x3333 * si, "rf_rw_v9_le_disable": 0x40 + si}
        # if a body polled past the list, the fixture's next poll would answer 0 (stop)
        writes = [(w53.RET_MAP["GetStopCmd"] - 0x400000, struct.pack("<I", 1))]
        # PRBS9 as prbs9_gen leaves it (the stub writes nothing): the body copies it to EM
        yield (chan, rate), with_writes(b[1], writes, rbc, [(PRBS9_ADDR, prbs9_bytes())])
