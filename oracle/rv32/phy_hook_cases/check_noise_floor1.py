# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""check_noise_floor1(): starts a noise-floor measurement (0x6001c018: clear bit 23, pulse
bit 25, set bit 23), waits for its done bit 24 or 10001 us of the MAC timer
0x60035000, then reads the 10-bit result at 0x6001c050, centres it (- 1024), clamps it
to -392..-352 and returns it, negated after a timeout.

The generic cases fed the control register and the timer wave52's generic read
sequence, so the read-modify-writes lost what had been written, the poll ended on the
second read, the timeout boundary was never met, and the result was one seed.  Here
the control register keeps its written word (BITS: done bit 24 clear until the 4
read-modify-writes and `polls` polls have been made, then set; or never, for a
timeout), its power-on word is set by an overlay (0, all ones, mixed), the timer is a
TICK whose step puts the elapsed time just under, at or over 10001 us at the deciding
poll (5000 -> 10000 then 15000, 10001, 3334 -> 10002), and the result register holds
raw codes at, inside and outside both clamps (631..633, 650, 671..673, 0, 0x3ff) with
noise in bits 10..31, as the register returns."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True
CONTROL, RESULT, TIMER = 0x6001c018, 0x6001c050, 0x60035000
NEVER = 1000


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        # power-on control word, polls before done (NEVER: timeout), timer start, step, raw result
        (0x00000000, 0, 0x00001000, 7, 632),
        (0xffffffff, 2, 0xfffffff0, 13, 0xfffffe00 | 631),
        (0x5a5a3c3c, 1, 123456, 90, 633),
        (0xa5a5c3c3, NEVER, 0x10, 5000, 650),
        (0x00000000, NEVER, 0xffffd8f0, 10001, 671),
        (0xffffffff, NEVER, 77, 3334, 0x400 | 672),
        (0x12345678, 3, 0x7ffffffe, 1, 673),
        (0x0f0f0f0f, NEVER, 5, 10000, 0),
        (0xf0f0f0f0, 0, 99, 3, 0x3ff),
        (0x00800000, NEVER, 1000, 2500, 640),
    )
    for k, (word, polls, start, step, raw) in enumerate(rows):
        args, memory = case((), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, [
                (phy_hooks.BITS, CONTROL, [4 + polls, 0x01000000]),
                (phy_hooks.TICK, TIMER, phy_hooks.tick(start, step)),
                (phy_hooks.MMIO, RESULT, [raw])], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((CONTROL, struct.pack("<I", word)),)
        yield args, memory
