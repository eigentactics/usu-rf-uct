# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ram_get_corr_power(out, scale): reads the correlator registers 0x60006148..0x60006164
and stores the scaled tone power (0x164 >> (scale - 3)), |I + Q|^2-style sums of the
0x148..0x150 words (>> 9) and of 0x15c/0x160 (>> 8), each shifted right by
2 * (scale - 2), into out[0..2].  The fixture filled every register with one seed, so
the seven registers were indistinguishable (a swapped register or sign matched retail).
These cases give each register its own signed value (overlay after the MMIO fill;
correlator outputs are signed and up to about 2^24) and pass the scales 2..10 the RF test
uses."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    for k, scale in enumerate((2, 3, 4, 6, 10)):
        vals = [(0x00123400 + 0x10101 * i * (k + 1)) * (-1 if (i + k) % 3 == 0 else 1) for i in range(8)]
        regs = tuple((0x60006148 + 4 * i, struct.pack("<i", v)) for i, v in enumerate(vals))
        args, memory = case((bufs[1], scale), [*ctx["phy_base"], *rets(w52, k)])
        memory = CaseMemory(memory)
        memory.overlay = regs
        yield args, memory
