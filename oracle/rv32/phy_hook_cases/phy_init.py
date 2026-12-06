# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_init(): clears phy_param's word at 288 and byte at 229, reads the init
parameters from flash (init_param_read) only when the reset-reason register 0x60004038
reads 12, registers the PHY with init_param_default and a stack calibration buffer
(register_chipv7_phy(..., 2)), and returns flash_init_param_print(read result).

phy_param was all zero before the call, so the two clearing stores were invisible, and
the register held the generic seed, so the "== 12" test never matched.  These cases give
phy_param distinct non-zero bytes (overlay: it holds a previous session's values) and
set 0x60004038 to 12 and to its neighbours 11 and 13 and to a word whose low byte is 12
(the register's reason field; other values are other reset causes)."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case = ctx["w43"], ctx["case"]
    for k, reason in enumerate((12, 11, 13, 0x10c, 12, 1)):
        param = bytearray(((0x5d + 13 * i + 3 * k) & 0xff) | 1 for i in range(844))
        args, memory = case((), [*ctx["phy_base"], *rets(w52, k + 1)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)), (0x60004038, struct.pack("<I", reason)))
        yield args, memory
