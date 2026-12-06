# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_rfcal_data_sub(cal_data, mode): mode != 0 copies phy_param into the
calibration record at cal_data + 12, mode == 0 reads it back word by word through
g_phyFuns slot 164 (0x2c beqz a1).  targets.py's ptr_map lists both arguments as
pointers, so every generic case passed a buffer address as mode and the read-back
path never ran.  These cases pass mode 0 (and 1) with a calibration buffer, and
slot-164 returns that differ per call (successive stored words)."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w43, case, arena, buf = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"][2] + 0x20
    for k, mode in enumerate((0, 0, 1, 0)):
        words = [(0x01020304 * (i + 1) + k) & 0xffffffff for i in range(16)]
        yield case((buf, mode), [*ctx["phy_base"], *rets(w43, 0xa5a50000 + k),
                                 *phy_hooks.writes(arena, [(phy_hooks.RET, "phyfun_slot_164", words)],
                                                   w43.CALLBACKS)])
