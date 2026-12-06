# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""run_rftest_case(command, parameters, count): the RF-test console dispatcher.  It
compares the command text with about 190 command names in turn (strcmp) and runs the
first match with the parsed numeric parameters W(0..n) (32-bit words at `parameters`),
mostly by calling one librftest/libphy helper with them and echoing them with
phy_printf.

The stored searched cases reach the commands (per-call strcmp results), but every case
had an all-zero parameter array, so a command that passes W(2) where retail passes W(3),
or prints W(i) + 1, matched retail.  These cases select each command in turn: strcmp
returns non-zero for the first k comparisons and 0 for the (k+1)-th (k = 0 is the
"temp_read" test before the table), with one of two parameter arrays (alternating) of distinct small words
(as a host would type: channels, rates, gains, counts; the second with negative and
larger values).  The memory commands (rd, rd_dport, wr_dport, wr and RdMem, sm, cm, gb:
selected at k = 13..16 and 25..28) take addresses in W(0..): for them the arrays hold
addresses of words in a case buffer instead (and values for the odd words)."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory

FILLS = (
    [3 + 2 * i for i in range(32)],
    [(-5 - 7 * i) & 0xffffffff if i % 2 else 0x100 + 37 * i for i in range(32)],
)


ADDRESS_COMMANDS = set(range(13, 17)) | set(range(25, 29))


def cases(ctx):
    w52, case, bufs = ctx["w43"], ctx["case"], ctx["bufs"]
    addresses = (
        [bufs[2] + 8 * i if i % 2 == 0 else 0x11 + 3 * i for i in range(32)],
        [bufs[3] + 4 * i if i % 2 == 0 else 2 + i for i in range(32)],
    )
    for k in range(196):
        f = k & 1  # one of the two arrays per command, alternating (keeps the run short)
        for fill in ((addresses if k in ADDRESS_COMMANDS else FILLS)[f],):
            args, memory = case((bufs[0], bufs[1], 4 + (k % 5)), [
                *ctx["phy_base"], *rets(w52, (k + f) & 3),
                (bufs[0], b"rftest\x00"), (bufs[1], struct.pack("<32I", *fill))])
            memory = CaseMemory(memory)
            memory.ret_by_cb = {"strcmp": [1] * k + [0, 1]}
            yield args, memory
