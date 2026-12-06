# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""change_data_rate(rate): maps the RF-test rate code to the PHY rate in Mbit/s (codes
0..7 the 11b rates, 8..15 the OFDM rates in hardware order, 16..23 MCS0..7 at 20 or 40
MHz by tx_cbw40m_en) and prints an error for any other code, returning 1.

The generic cases passed rate codes 0..3 only, so every OFDM and MCS table value
(48, 24, 12, ... and both columns of 16..23) was never returned.  These cases pass
every code 0..23, both sides of the table end (24, 25, 0xffffffff), and the MCS codes
with tx_cbw40m_en = 0 and 1: what run_rftest_case and esp_tx_func_org pass on from a
host command (any word the host types)."""
import struct

from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    cbw40 = arena + w52.LAYOUT["tx_cbw40m_en"][1]
    rows = [(r, 0) for r in range(24)] + [(r, 1) for r in range(16, 24)]
    rows += [(24, 0), (25, 1), (0xffffffff, 0), (0x100, 1)]
    for rate, wide in rows:
        yield case((rate,), [*ctx["phy_base"], *rets(w52, 0), (cbw40, struct.pack("<B", wide))])
