# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""beacon_print(duration): the beacon RSSI monitor.  It sets the MAC filter, takes the MAC
timer 0x60035000 as the start, arms 0x60033c40 and then, until the timer has advanced by
more than `duration` us, polls the RX status 0x60033c3c: on bit 2 (frame received) with
an RX status byte 0x600330a8 of 0 it reads the frame's info word 0x600330ac and the RX
control block (get_rxctrl_addr) and prints a line for a beacon (frame control 0x80,
broadcast DA, info bits 0x00df0000 clear) with the timer, the source MAC, the RSSI
(signed top byte plus a correction from 0x6001c018 bits 5..14) and the last AGC gain
byte; on bit 3 it latches the gain 0x6001c06c.

Under wave52's generic register sequence the timer read 0xffffffff on its second read,
so the loop ran once and no register value reached the output.  These cases give the
timer a TICK (start, step in us), the status, RX-status, info and gain registers
per-read MMIO sequences (frames, errors, gain updates as a receiver produces them),
the calibration word an overlay, and get_rxctrl_addr a control block holding a beacon
(or a near miss: frame control 0x7f).  Durations are whole multiples of the step in
some cases, so the `<=` exit boundary is reached exactly."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

TIMER, STATUS, RXST, INFO, GAIN = 0x60035000, 0x60033c3c, 0x600330a8, 0x600330ac, 0x6001c06c


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = (
        # duration, timer start, step, frame ctl, DA word, mac_hi, mac_lo, calibration
        (1000, 0x00001000, 50, 128, 0xffffffff, 0xabcdffff, 0x12345678, 0x0005a5a5),
        (999, 0xfffffe00, 37, 128, 0xffffffff, 0x0102ffff, 0x89abcdef, 0x00007fe0),
        (600, 0x10000000, 30, 127, 0xffffffff, 0x5555ffff, 0x0a0b0c0d, 0x00000020),
        (750, 0x00000000, 50, 128, 0xfffffffe, 0x7777ffff, 0x01010101, 0x0003ffe0),
        (800, 0x00400000, 40, 128, 0xffffffff, 0x9999fffe, 0x31415926, 0xfff8001f),
        (1200, 0x00000100, 60, 128, 0xffffffff, 0xc3c3ffff, 0x27182818, 0x00041234),
    )
    statuses = ([4, 8, 4, 4, 0, 8, 4, 12, 4, 4, 4, 0, 4, 8, 4, 4],
                [8, 4, 0, 4, 4, 4, 8, 4, 4, 0, 4, 4, 4, 4, 12, 4])
    rx_statuses = ([0, 1, 0, 0x100, 0, 0x80, 0, 0, 2, 0, 0, 0, 0, 0, 0x41, 0],
                   [0, 0, 0x101, 0, 0, 0xff, 0, 0, 0, 0x200, 0, 1, 0, 0, 0, 0])
    infos = ([0xc5000000, 0x00200000, 0x00010000, 0x7f000001, 0x80000000, 0x20400000,
              0xd8000000, 0x00800000, 0x01000000, 0xff000000, 0x10080000, 0x3c000000],
             [0x00000001, 0xb0000000, 0x00020000, 0x60000000, 0x81100000, 0x00200000,
              0xe0000000, 0x00040000, 0x0f000000, 0x7e000000, 0x00000100, 0xa0000000])
    gains = ([0x1234, 0x1ff, 0x80, 0x3c, 0x7f, 0x100], [0x55, 0x2aa, 0xffffffff, 0x01, 0x1fe, 0x40])
    for k, (duration, start, step, fc, da, mac_hi, mac_lo, cal) in enumerate(rows):
        s = k & 1
        block = bytes(48) + struct.pack("<IIII", fc, da, mac_hi, mac_lo) + bytes(16)
        args, memory = case((duration,), [
            *ctx["phy_base"], *rets(w52, 0),
            (bufs[5], block),  # get_rxctrl_addr returns bufs[5] (arena + 0x2f80)
            *phy_hooks.writes(arena, [
                (phy_hooks.TICK, TIMER, phy_hooks.tick(start, step)),
                (phy_hooks.MMIO, STATUS, statuses[s]),
                (phy_hooks.MMIO, RXST, rx_statuses[s]),
                (phy_hooks.MMIO, INFO, infos[s]),
                (phy_hooks.MMIO, GAIN, gains[s]),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((0x6001c018, struct.pack("<I", cal)),)
        yield args, memory
