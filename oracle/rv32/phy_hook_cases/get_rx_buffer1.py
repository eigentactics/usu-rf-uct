# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""get_rx_buffer1(mode, key): the RF-test receive loop with a per-frame status line.  It
saves 0x60033084/0x60033080, clears their top bits, then per frame sets 0x60033084 bits 30
and 29 and polls while bit 29 is set (no frame yet): each poll asks GetStopCmd, skips
while bit 30 is still set, and prints "rx_num=" (",fail" after a silent second) every time
the MAC timer 0x60035000 has advanced more than 1000000 us.  For every frame (or the stop)
it prints the RX info, BB info, status byte, hardware status byte and the timer, counts
good frames (status 0) and decodes the RX control record as get_rx_buffer does (see
get_rx_buffer.py), filtered by mode once more than ten reports have passed.

The generic cases passed buffer addresses as mode and key, left the record all zeros and
the registers on wave52's generic read sequence, so the decode, the filters, the status
line and the report timing were never compared.

Values (all as the MAC produces them):
- TICK on the MAC timer, 1000001, 1000000 and 350000 us per read;
- MMIO on 0x60033084: the saved word and the read-modify-write reads carry configuration
  bits (and bits 29..31 the body masks or sets); then pairs of polls (bit 29 = waiting,
  bit 30 = still armed), and bit 29 clear once a frame is in.  Long rows keep bit 29
  set and end with GetStopCmd() == 0 after thirteen reports (more than ten, so the mode
  filter applies to the frame decoded after the stop);
- MMIO per frame on the status registers 0x600330a8 (0 with upper bits set, or an error
  byte), 0x600330ac, 0x60033c3c and 0x6001c06c, so a swapped or mis-masked register shows;
- RET sequences for GetStopCmd and get_rxctrl_addr, per-frame frequencies, and the three
  RX control records of get_rx_buffer.py.

Not reachable with these hooks: the "failures > 10" sample dump (adctrig and 4096 prints
of 0x3fcb0000) needs more than ten failed reports and then a frame, i.e. more than 16
reads of 0x60033084 with bit 29 first set and then cleared by hardware."""
import struct

import phy_hooks
from phy_hook_cases import rets
from phy_hook_cases.get_rx_buffer import RECORDS, da_key, record_writes, rxctrl_values, sa_key
from targets import CaseMemory

MMIO = True

RXC = 0x60033084
TIMER = 0x60035000
STATUS, INFO, BB, HW = 0x600330a8, 0x600330ac, 0x60033c3c, 0x6001c06c
CFG = 0x8c0f1235  # 0x60033084 configuration bits (bits 29, 30 clear; bit 0 set)

WAIT = CFG | 0x20000000      # bit 29: no frame yet, bit 30 already dropped
ARMED = CFG | 0x60000000     # bits 29 and 30: still armed


def prefix():
    return [CFG | 0x20000000, CFG | 0xe0000000, CFG | 0x80000000, CFG | 0xc0000000]


ROWS = (
    # mode, key, timer step, 0x60033084 reads after the prefix (last repeats),
    # GetStopCmd results, record order, frequencies, status words per frame
    (1, (0, "sa"), 1000001, [WAIT] * 14, [1] * 13 + [0], (0,), [4], [0x0000ab00]),
    (2, (2, "da"), 1000001, [WAIT] * 14, [1] * 13 + [0], (2,), [-2], [0x00001200]),
    (2, (0, "da"), 1000001, [WAIT] * 14, [1] * 13 + [0], (0,), [8], [0x00000000]),
    (1, 0x0badf00d, 1000001, [WAIT] * 14, [1] * 13 + [0], (2,), [3], [0x00000000]),
    (0, (1, "sa"), 1000000, [ARMED, ARMED, WAIT, WAIT, WAIT, WAIT, WAIT, WAIT, CFG],
     [1, 1, 1, 1, 1, 1, 1, 0], (1, 0, 2), [5, -3, 7], [0x00007700, 0x00000031, 0x00000000]),
    (3, (0, "sa"), 350000, [WAIT, WAIT, WAIT, WAIT, WAIT, WAIT, WAIT, WAIT, CFG],
     [1, 1, 1, 1, 1, 1, 0], (0, 2, 1), [-9, 1, 2], [0x00000000, 0x000000ff, 0x00000100]),
    (1, (1, "sa"), 1000001, [ARMED, ARMED, WAIT, WAIT, CFG],
     [1, 1, 1, 1, 1, 0], (2, 1, 0), [11, 12, 13], [0x00000000, 0x00000000, 0x00000080]),
    # a report, a frame, the next frame's arming read-modify-writes, a second report:
    # the second prints ",fail" unless the frame matched the source key
    (1, (0, "sa"), 1000001, [WAIT, WAIT, CFG, CFG, CFG | 0x40000000, WAIT],
     [1, 1, 1, 0], (0, 1), [4, 5], [0x0000ab00, 0x00000000]),
    (1, (1, "sa"), 1000001, [WAIT, WAIT, CFG, CFG, CFG | 0x40000000, WAIT],
     [1, 1, 1, 0], (0, 2), [6, 7], [0x00000000, 0x00000000]),
    # eleven and twelve reports before the stop: the mode filter applies only after
    # more than ten
    (2, 0x0badf00d, 1000001, [WAIT] * 12, [1] * 11 + [0], (2,), [1], [0x00000000]),
    (2, 0x0badf00d, 1000001, [WAIT] * 12, [1] * 12 + [0], (2,), [1], [0x00000000]),
)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, (mode, key, step, polls, stops, order, freqs, status) in enumerate(ROWS):
        if isinstance(key, tuple):
            key = (sa_key if key[1] == "sa" else da_key)(RECORDS[key[0]])
        rxc = (prefix() + polls)[:16]
        n = len(status)
        args, memory = case((mode, key), [
            *ctx["phy_base"], *rets(w52, k & 1), *record_writes(bufs),
            *phy_hooks.writes(arena, [
                (phy_hooks.MMIO, RXC, rxc),
                (phy_hooks.TICK, TIMER, phy_hooks.tick(0x7ff00000 + 0x2222 * k, step)),
                (phy_hooks.MMIO, STATUS, status),
                (phy_hooks.MMIO, INFO, [0x1a2b3c4d + 0x01010101 * i for i in range(n)]),
                (phy_hooks.MMIO, BB, [0x00c0ffee ^ (0x11 << (4 * i)) for i in range(n)]),
                (phy_hooks.MMIO, HW, [0xdead5a00 | (0x3c + 0x41 * i) for i in range(n)]),
                (phy_hooks.RET, "GetStopCmd", stops),
                (phy_hooks.RET, "get_rxctrl_addr", rxctrl_values(bufs, order)),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.ret_by_cb = {"phyfun_slot_220": [f & 0xffffffff for f in freqs]}
        yield args, memory


# The "failures > 10" sample dump (phy_hooks BUSY and RUNS).  Requested mode 1 with a
# key no frame matches, so every report after the first prints ",fail" and counts a
# failure.  0x60033084 keeps what the body writes; BUSY clears bit 29 (frame received)
# on the `bit29`-th read since the body armed it and bit 30 on the second, so the first poll
# loop runs about bit29 / 2 polls, each a timer report (TICK step 1000001 us).  A frame
# follows, then the next arming: with eleven or more failures it triggers adctrig and
# prints the 4096 words at 0x3fcb0000 (here ADC samples from the overlay: 12-bit I/Q
# pairs, I in bits 0..11 and Q in bits 16..27 of each word, a slow ramp plus a per-word
# hash so neighbours differ), then polls again until GetStopCmd() returns 0 (RUNS).
# bit29 = 23, 25, 27 give 10, 11 and 12 failures before the next arming: one row
# below the threshold (no dump) and two above it.

def _samples():
    out = bytearray()
    for i in range(4097):
        h = (i * 0x9E3779B1) & 0xffffffff
        ii = (0x800 + ((i * 37) & 0x3ff) + ((h >> 7) & 0x3f)) & 0xfff
        qq = (0x7ff - ((i * 29) & 0x3ff) + ((h >> 19) & 0x3f)) & 0xfff
        out += (ii | (qq << 16)).to_bytes(4, "little")
    return bytes(out)


SAMPLES = _samples()

DUMP_ROWS = (
    # BUSY reads for bit 29, GetStopCmd calls returning 1 before the 0
    (23, 17),
    (25, 18),
    (27, 19),
)


def dump_cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, (bit29, go) in enumerate(DUMP_ROWS):
        args, memory = case((1, 0x0badf00d), [
            *ctx["phy_base"], *rets(w52, k & 1), *record_writes(bufs),
            *phy_hooks.writes(arena, [
                (phy_hooks.BUSY, RXC, [bit29, 0x20000000]),
                (phy_hooks.BUSY, RXC, [2, 0x40000000]),
                (phy_hooks.TICK, TIMER, phy_hooks.tick(0x00100000 + 0x3333 * k, 1000001)),
                (phy_hooks.MMIO, STATUS, [0x00000000, 0x00000000, 0x00000042]),
                (phy_hooks.MMIO, INFO, [0x0f1e2d3c, 0x4b5a6978]),
                (phy_hooks.MMIO, HW, [0xdead5a3c, 0xdead5a7d]),
                (phy_hooks.RUNS, "GetStopCmd", phy_hooks.runs((go, 1), (1, 0))),
                (phy_hooks.RET, "get_rxctrl_addr", rxctrl_values(bufs, (0, 1, 2))),
            ], w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((RXC, struct.pack("<I", CFG | 0x20000000)),
                          (0x3fcb0000, SAMPLES))
        memory.ret_by_cb = {"phyfun_slot_220": [3, 5, 7]}
        yield args, memory


_row_cases = cases


def cases(ctx):  # noqa: F811
    yield from _row_cases(ctx)
    yield from dump_cases(ctx)
