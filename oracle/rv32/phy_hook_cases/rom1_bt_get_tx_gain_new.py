# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rom1_bt_get_tx_gain_new: for each BT power level retail asks
rom2_get_tx_gain_value1 for the gain entry nearest a target, which returns the
chosen gain index (u8, out sp+43), a gain word (u16, sp+46) and the entry's power in
quarter-dB (s16, sp+44); retail clamps power - reference to [-64, 24] (0xc2, 0xd2).
The stub wrote none of them, so the power was stack fill and the lower clamp
(0xd2 not taken) was never reached.  OUT entries store per-call results: powers
from -96 to +80 quarter-dB (the slot-40 clamp range this body itself uses), small
indices and gain words.  Slot 40 is the ROM clamp (wave43_callbacks.slot40_clamp,
phy-clamp); these cases no longer set a constant slot-40 return."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, powers in enumerate(((-96, -70, -65, -64, -63, 0, 24, 25, 80),
                                (10, -80, 30, -10, -64, -90, 5, 50, -20),
                                (0,) * 4 + (-96,) * 4 + (80,))):
        entries = [(phy_hooks.OUT, "rom2_get_tx_gain_value1", list(powers), phy_hooks.out_spec(3, 2)),
                   (phy_hooks.OUT, "rom2_get_tx_gain_value1", [(i * 3 + k) & 0x1f for i in range(9)],
                    phy_hooks.out_spec(1, 1)),
                   (phy_hooks.OUT, "rom2_get_tx_gain_value1", [0x100 * i + 0x21 * k for i in range(9)],
                    phy_hooks.out_spec(2, 2))]
        ref = bufs[0] + 0x20
        yield case((ref, 4 + k, 20, 3, 1, 2, bufs[1] + 0x20, bufs[2] + 0x20), [
            *ctx["phy_base"], (ref, bytes([0x10, (8 * k - 8) & 0xff, 0x20, 0x30])),
            *rets(w43, k),
            *phy_hooks.writes(arena, entries, w43.CALLBACKS)])
