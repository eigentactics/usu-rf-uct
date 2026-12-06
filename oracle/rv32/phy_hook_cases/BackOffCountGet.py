# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BackOffCountGet(queue): returns the 12-bit backoff count of a TX queue's register,
0x60033d04 - 8 * index, where index is queue - 10 for queues 10..17, queue - 20 for
20..27 and 0 otherwise.  The fixture fills every MAC register with one seed word, so
all eight registers read the same and the index arithmetic was invisible; the generic
cases also passed only queues 0..3.  These cases give each of the eight registers its
own value (an overlay after the MMIO fill, bits above the 12-bit field set as well) and
pass every queue 0..30 and a large one."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case = ctx["w43"], ctx["case"]
    regs = tuple((0x60033d04 - 8 * i, struct.pack("<I", 0xabc00000 | (0x111 * (i + 1) + i))) for i in range(9))
    for queue in list(range(0, 31)) + [0xffffffff]:
        args, memory = case((queue,), [*ctx["phy_base"], *rets(w52, 0)])
        memory = CaseMemory(memory)
        memory.overlay = regs
        yield args, memory
