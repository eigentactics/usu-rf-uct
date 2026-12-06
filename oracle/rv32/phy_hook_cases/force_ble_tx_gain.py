# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""force_ble_tx_gain(gain, gain_word, digital_gain, restore): forces the BLE TX gain.
restore != 0 sets phy_param[153] = 0 and [157] = 1 and restores the gain
(rom1_bt_set_tx_gain(0)); otherwise it sets [153] = 1 and [157] = 0, fills a 16-entry
gain table (bytes), digital-gain table (bytes) and gain-word table (halfwords) on its
stack, and hands them to rom_set_tx_gain_mem and rom_bt_tx_dig_gain.

The tables were seen only as "SP", and phy_param started as zero, so table contents,
table size and which store hit which phy_param byte were not compared.  SNAP entries
record the 16 gain bytes and 32 gain-word bytes at rom_set_tx_gain_mem and the 16
digital-gain bytes at rom_bt_tx_dig_gain (a table size or loop bound one short leaves
a stale stack byte, one long overwrites the next table's first entry); an overlay leaves distinct stale bytes in phy_param[150..160].
Gains are byte/halfword values a host passes (with high bits set, which the body
truncates); restore covers 0, 1 and 2."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        (0x1f, 0x0123, 0x07, 0), (0x5a, 0x8a9b, 0x3c, 0), (0x1a7, 0x1fedc, 0x2ff, 0),
        (0x11, 0x2222, 0x33, 1), (0x44, 0x5555, 0x66, 2), (0xff, 0xffff, 0x80, 0),
    )
    stale = bytes(0x90 + 7 * i for i in range(12))
    for k, (g, gw, dg, rest) in enumerate(rows):
        args, memory = case((g, gw, dg, rest), [
            *ctx["phy_base"], *rets(w52, k + 1),
            *phy_hooks.writes(arena, [
                (phy_hooks.SNAP, "rom_set_tx_gain_mem", [0], phy_hooks.snap_spec(2, 16)),
                (phy_hooks.SNAP, "rom_set_tx_gain_mem", [0], phy_hooks.snap_spec(3, 32)),
                (phy_hooks.SNAP, "rom_bt_tx_dig_gain", [0], phy_hooks.snap_spec(0, 16)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"] + 150, stale),)
        yield args, memory
