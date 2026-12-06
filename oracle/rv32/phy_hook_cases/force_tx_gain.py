# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""force_tx_gain(pa_gain, bb_gain, dig_gain, auto): with auto != 0 it re-enables power
tracking and reapplies the table gain phy_param[498]; otherwise it fills three 14-entry
stack tables with the forced PA gain (bytes), BB gain (16-bit words) and digital gain
(bytes), hands them to rom_set_tx_gain_mem(0, 14, pa, bb, phy_param + 292,
phy_param + 332) and rom1_wifi_tx_dig_gain(dig), then forces the BLE gains the same
way.  The tables are on the stack (recorded as "SP") and phy_param was all zero, so the
fill loops, the table hand-off and phy_param[498] were never compared.  SNAP entries
record the three tables as passed and an overlay gives phy_param distinct bytes; gains
are the codes the RF-test tool sends (PA 0..15, BB 0..0x7ff, digital 0..63)."""
import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, args in enumerate(((5, 0x123, 17, 0), (15, 0x7ff, 63, 0), (0, 0, 0, 0),
                              (9, 0x345, 33, 1), (3, 0x0ab, 1, 0xffffffff))):
        param = bytearray((0x23 + 9 * i + k) & 0xff for i in range(844))
        _, memory = case(args, [*ctx["phy_base"], *rets(w52, k),
                                *phy_hooks.writes(arena, [
                                    (phy_hooks.SNAP, "rom_set_tx_gain_mem", [0], phy_hooks.snap_spec(2, 14)),
                                    (phy_hooks.SNAP, "rom_set_tx_gain_mem", [0], phy_hooks.snap_spec(3, 28)),
                                    (phy_hooks.SNAP, "rom1_wifi_tx_dig_gain", [0], phy_hooks.snap_spec(0, 14))],
                                    w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
