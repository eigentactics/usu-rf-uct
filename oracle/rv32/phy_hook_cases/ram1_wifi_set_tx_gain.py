# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ram1_wifi_set_tx_gain(channel, flags): copies phy_param.wifi_init_power[0..13] into a
stack table, returns early when phy_param[153] (the TX-gain lock) is set, and otherwise
asks rom1_get_chan_target_power for the channel's per-rate target powers (written into a
16-byte stack array, argument 2, from the copied table, argument 3), then passes those
targets to rom1_wifi_get_tx_gain (argument 2).  Both arrays are on the stack, so the
call records showed them only as "SP": the copy loop and the hand-off of the targets were
never compared.

These cases keep phy_param[153] clear, vary wifi_init_power (dBm/4 codes 40..84, as
phy_init_data holds), the signed most_tpw, cal power, correct power and backoff (small
signed dB offsets, including negative ones so signed_byte's sign path is exercised), and
use OUT entries to have rom1_get_chan_target_power fill the 16 target bytes (power codes
in the same range); SNAP entries record the table and the targets as each callee
receives them.  phy_param[259..261] differ, so the control byte passed (argument 4) is
the one read.

Left: the stack array size 32 and the table's offset 16 within it (+-1): stack layout
only, which the "SP" call record deliberately does not compare."""
import struct

import phy_hooks
from phy_hook_cases import rets

INIT_POWER, MOST_TPW, BACKOFF, CAL_POWER, CORRECT = 0xf4, 0x98, 0x9a, 0x175, 0x1fb
LOCK = 153


def cases(ctx):
    w43, case, arena, pp = ctx["w43"], ctx["case"], ctx["arena"], ctx["phy_param"]
    for k, (chan, flags, most, back, cal, corr) in enumerate((
            (1, 0, 78, 0, 0, 0), (6, 1, -4, 2, -3, 5), (11, 3, 84, -6, 7, -2),
            (14, 0, 40, 127, -128, -128), (13, 2, 0, -1, 1, 0x7f))):
        init = bytes((40 + 3 * i + 5 * k) % 90 for i in range(14))
        targets = [int.from_bytes(bytes((52 + 7 * k + 4 * i + j) & 0x7f for j in range(4)), "little")
                   for i in range(0, 16, 4)]
        entries = [(phy_hooks.OUT, "rom1_get_chan_target_power", [targets[i]], phy_hooks.out_spec(2, 4, 4 * i))
                   for i in range(4)]
        entries += [(phy_hooks.SNAP, "rom1_get_chan_target_power", [0], phy_hooks.snap_spec(3, 16)),
                    (phy_hooks.SNAP, "rom1_wifi_get_tx_gain", [0], phy_hooks.snap_spec(2, 16))]
        yield case((chan, flags), [
            *ctx["phy_base"],
            (pp + INIT_POWER, init), (pp + LOCK, b"\x00"),
            (pp + 259, bytes((2 + k, k & 1, 3 - (k & 1)))),   # [260]: the control code passed on
            (pp + MOST_TPW, struct.pack("<b", most)), (pp + BACKOFF, struct.pack("<b", back)),
            (pp + CAL_POWER, struct.pack("<b", cal)), (pp + CORRECT, struct.pack("<b", corr)),
            *rets(w43, 0x30 + k),
            *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
