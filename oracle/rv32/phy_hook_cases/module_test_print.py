# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""module_test_print(): prints the module-test calibration summary from phy_param: VDD33
(514), TX IQ (332, 334) and BT TX IQ (384) decoded by get_iq_value into a two-byte stack
pair, TX DC (292.., 5 x 4 halfwords) and BT TX DC (386.., 3 x 4), and the RX DC words
decoded by get_dc_value into a two-halfword stack pair.  librftest's phy_param was all
zero and the decoders never wrote their output, so every printed value was 0 or stack
fill.  An overlay gives phy_param distinct bytes and OUT entries have get_iq_value and
get_dc_value write per-call decoded values (signed IQ codes, 12-bit DC codes)."""
import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    for k in range(2):
        param = bytes((0x17 + 29 * i + k) & 0xff for i in range(844))
        iq = [(0x100 * ((-5 - 3 * c - k) & 0xff)) | ((7 + 2 * c + k) & 0xff) for c in range(8)]
        dc = [((0x800 + 37 * c + k) & 0xfff) << 16 | ((0x7f0 - 11 * c) & 0xfff) for c in range(16)]
        _, memory = case((), [*ctx["phy_base"], *rets(w52, k),
                              *phy_hooks.writes(arena, [
                                  (phy_hooks.OUT, "get_iq_value", iq, phy_hooks.out_spec(0, 2)),
                                  (phy_hooks.OUT, "get_dc_value", dc, phy_hooks.out_spec(0, 4))],
                                  w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], param),)
        yield (), memory
