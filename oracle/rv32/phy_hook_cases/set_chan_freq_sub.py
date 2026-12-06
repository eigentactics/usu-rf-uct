# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""set_chan_freq_sub(freq): writes the channel code into bits 20.. of 0x6000e150 and
(freq << 1) into the low byte of 0x6000e0c4, waits while the RF PLL status 0x6000e168
reads busy (bit 31), pulses bit 8 of 0x6000e0c4 (set, then clear), calls
ets_delay_us(1) and waits for the PLL again; it returns what ets_delay_us left in a0.

The generic cases read every register through wave52's generic sequence (seed,
0xffffffff, 0, ...), so each read-modify-write lost the word the previous store left,
and the status reads ended both polls at the third read whatever bit or address was
tested: all 15 surviving mutants are masks, the poll bit, the status address and the
two loop conditions.

Here 0x6000e150 and 0x6000e0c4 are plain registers (BITS [0, 0]: a read returns the word
last written) with distinct power-on words set by overlay (zero, all ones, mixed), and
freq covers bits 0..11 (the field is not masked, so codes above 0xff reach bits 28..31).
The status register is an MMIO sequence: busy (bit 31 set) for zero to three reads,
then idle, and busy again for part of the second wait.  Its idle word has low bits set
(0x5a9a5a5b), and the word after it (0x6000e16c) reads 0x80808080, so a poll that tests
the wrong bit or reads one byte off spins on a register that never goes idle; the
always-idle row also makes either inverted loop spin.  These are the shapes the PLL
status takes: busy while the synthesiser relocks after a channel write, then idle."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

FREQ, CTRL, STATUS = 0x6000e150, 0x6000e0c4, 0x6000e168
IDLE, BUSY = 0x5a9a5a5b, 0x80000000


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    rows = (
        # freq, power-on 0x6000e150, power-on 0x6000e0c4, status reads
        (0x001, 0x00000000, 0xffffffff, [IDLE]),
        (0x07f, 0xffffffff, 0x00000000, [BUSY, BUSY, IDLE, BUSY, IDLE]),
        (0x080, 0x5a5ac3a5, 0xa5a53c5a, [BUSY | 0x1234, IDLE, IDLE, BUSY, BUSY, BUSY, IDLE]),
        (0x0ff, 0xa5a53c5a, 0x5a5ac3a5, [BUSY, BUSY, BUSY, IDLE, IDLE]),
        (0x123, 0x0ff00000, 0x000001ff, [IDLE, BUSY, IDLE]),
        (0xabc, 0xf00fffff, 0xfffffe00, [BUSY, IDLE, BUSY, BUSY, IDLE]),
    )
    for k, (freq, w150, w0c4, status) in enumerate(rows):
        args, memory = case((freq,), [
            *ctx["phy_base"], *rets(w52, 3 + k),
            *phy_hooks.writes(arena, [(phy_hooks.BITS, FREQ, [0, 0]),
                                      (phy_hooks.BITS, CTRL, [0, 0]),
                                      (phy_hooks.MMIO, STATUS, status)], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((FREQ, struct.pack("<I", w150)), (CTRL, struct.pack("<I", w0c4)),
                          (STATUS + 4, struct.pack("<I", 0x80808080)))
        yield args, memory
