# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_2480m_opt(print_result): the 2480 MHz receive optimisation.  At 2485 MHz with a
forced RX gain it measures the correlator power (phy_corr_pwr_sum(128)) for two
settings of a PHY register field (g_phyFuns[111](102, 0, 4, 3, 2, i + 2)), keeps the
setting with the higher power (2 if power[0] < power[1], else 3), stores the field's
read-back (g_phyFuns[107]) in phy_param[793], prints setting and both powers, and
restores the channel from the signed bytes phy_param[498] (channel) and [500]
(offset).

The phy_corr_pwr_sum stub returned one value for both measurements, so the choice was
always 3 and a swapped comparison, swapped print arguments or a wrong setting constant
matched retail; phy_param was all zero, so reading a neighbouring byte did too.  RET
entries give the two measurements distinct powers (correlator sums of a few hundred to
a few thousand, either one larger, and one tie) and the read-back its field value
(2 or 3); an overlay puts distinct signed channel bytes (channels 1..14 and offsets
-2..2) around phy_param[497..501]."""
import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

ROWS = (
    # print_result, (power[0], power[1]), read-back, phy_param[496..502]
    (1, (812, 1430), 2, bytes([0x31, 0x0b, 0x01, 0xfe, 0x02, 0x7f, 0x40])),
    (1, (2210, 640), 3, bytes([0x05, 0x0e, 0xfa, 0x02, 0x81, 0x09, 0x11])),
    (0, (977, 976), 3, bytes([0x22, 0x01, 0x06, 0xff, 0x0c, 0x03, 0x90])),
    (5, (455, 455), 3, bytes([0x0d, 0xf9, 0x0d, 0x01, 0xfd, 0x6a, 0x07])),
)


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k, (pr, powers, readback, chan) in enumerate(ROWS):
        args, memory = case((pr,), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, [
                (phy_hooks.RET, "phy_corr_pwr_sum", list(powers)),
                (phy_hooks.RET, "phyfun_slot_428", [readback]),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"] + 496, chan),)
        yield args, memory
