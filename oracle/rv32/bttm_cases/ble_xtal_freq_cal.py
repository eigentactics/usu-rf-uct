# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ble_xtal_freq_cal(enable, channel, log): the BLE crystal-trim calibration.  On the two
calibration channels (ble_chan_trans_to_normal(channel) = 19 or 39: 2440 or 2480 MHz) it
sweeps two dphase and four dreg settings, reads phy_corr_pwr_sum(128) for each, keeps
the lowest power, writes the best pair back and caches it per channel (rx_cal_flag,
dreg_1p1_data, xtal_dphase_data); with `log` set it prints one line per step.

The generic cases never had freq_rx_cal_en set on a calibration channel, so the sweep,
its best-power tracking and the log line (whose format the C had stripped) were never
run.  These cases do: per-call powers (a strict minimum mid-sweep, a tie that must keep
the earlier setting, and a first-step minimum), both channels, log on and off, enable 0
(restore the reset values and recalibrate the PLL), a channel already calibrated (reuse
the cache) and a non-calibration channel.  The register reads of slots 110 (field read)
give the reset dreg/dphase values the first call caches.  Values are what the RF
hardware returns: a power sum is a positive 32-bit count, field reads are 3- and 4-bit
fields."""
import struct

from bttm_cases import with_writes

RX_CAL_FLAG, DREG, DPHASE, CAL_EN = 6036, 5792, 6156, 5884  # wave53_callbacks.LAYOUT

POWERS = (
    [900, 700, 650, 300, 800, 820, 310, 990],
    [400, 500, 400, 600, 400, 700, 800, 400],
    [100, 200, 300, 400, 500, 600, 700, 800],
)


def cases(base):
    i = 0
    for chan_ret in (19, 39):
        for log in (1, 0):
            for p, powers in enumerate(POWERS):
                for flag0 in (0, 1):
                    b = base[(i + 2) % len(base)]; i += 1
                    writes = [(RX_CAL_FLAG, bytes([flag0, 0, 0])), (DREG, bytes([7, 3, 5])),
                              (DPHASE, bytes([2, 1, 0])), (CAL_EN, b"\x01")]
                    rbc = {"ble_chan_trans_to_normal": chan_ret, "phy_corr_pwr_sum": powers,
                           "phyfun_slot_440": [0xb, 0x6], "force_rx_gain": 0x41 + p}
                    yield (1, 0x20 + chan_ret, log), with_writes(b[1], writes, rbc)
    for chan_ret, flags, enable, cal_en in ((19, (1, 1, 0), 1, 1), (39, (1, 0, 1), 1, 1),
                                            (19, (1, 0, 0), 0, 1), (39, (0, 0, 0), 0, 1),
                                            (12, (1, 0, 0), 1, 1), (19, (1, 0, 0), 1, 0)):
        b = base[(i + 2) % len(base)]; i += 1
        writes = [(RX_CAL_FLAG, bytes(flags)), (DREG, bytes([9, 12, 4])),
                  (DPHASE, bytes([3, 2, 1])), (CAL_EN, bytes([cal_en]))]
        rbc = {"ble_chan_trans_to_normal": chan_ret, "phyfun_slot_440": [0x7, 0x2],
               "ets_delay_us": 0x1234, "rom_phy_bbpll_cal": 0x77}
        yield (enable, chan_ret, 1), with_writes(b[1], writes, rbc)
