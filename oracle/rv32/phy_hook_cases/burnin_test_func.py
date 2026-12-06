# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""burnin_test_func(): the burn-in check.  It times phy_init + chip_v7_set_chan(14) and a
1000-byte test packet against the MAC timer 0x60035000 (printing WifiInit_TIME and
TX_TIME), builds a beacon (fill_txbeacon with a 14-byte zeroed stack record), then on
channel 1 sends it up to four times: each send sets the PLCP registers (Plcp1AddrGet(10)
= 0x600342f8 bits 12..16 = 1, bits 25/26 cleared; Plcp0AddrGet(10) = 0x60033d08 |=
0xc0000000) and polls TX-done bit 7 of 0x60033c3c, giving up after 399999 us (counting
an un-sent beacon); prints 0x60033c68 when its top nibble is set; waits 5 ms; and stops
once 199999 us have passed after a retry.  It then pads the beacon slot to 200 ms with
1 ms delays, prints BEA_TIME, and the watchdog reset count 0x60008050 (clamped to 250).

What let mutants through: the timer came from wave52's generic read sequence (seed,
0xffffffff, 0, a byte counter), so the printed times were constant-like, no timeout,
retry-stop or padding boundary was ever met and the padding loop never ran; the PLCP
words were the arena's zero fill (both getters return arena + 0x2f80); the watchdog
count was never 250/251; and the beacon record was shown only as "SP".

These cases give the timer an explicit monotonic per-read MMIO sequence in microseconds
(from a non-zero start, with every 5 ms delay advancing it by at least 5000): boundary
rows land a retry-stop check exactly on 199999 / 200000, a poll exactly on 399999 /
400000 (a beacon that never goes out), and the elapsed time on 20000 / 20001 so the
1 ms padding count (180) shows a rounding change.  TX-done is an MMIO sequence (other
status bits set; done at once or at the second poll of each send, cleared when the
next send starts).  The PLCP getters return their real registers (RET), which keep what was
written (BITS mask 0) from power-on words with every masked bit set or mixed.
0x60033c68 has its top nibble set or clear per read, and the watchdog count is 0, 7,
250, 251 or large.  A SNAP of the beacon record checks its zero initialiser."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

TIMER, DONE, STAT, WDT = 0x60035000, 0x60033c3c, 0x60033c68, 0x60008050
PLCP1, PLCP0 = 0x600342f8, 0x60033d08


def timer_reads(t0, init, tx, loop, elapsed, bea):
    """Absolute timer values for the reads retail makes, in order: start, WifiInit
    print, start, TX print, beacon start, the loop's reads (as offsets from the beacon
    start), the elapsed read and the BEA_TIME print."""
    start = t0 + init + 37 + tx + 11
    seq = [t0, t0 + init, t0 + init + 37, t0 + init + 37 + tx, start]
    seq += [start + d for d in loop] + [start + elapsed, start + bea]
    assert len(seq) <= phy_hooks.HOOK_VALUES and seq == sorted(seq), seq
    return [v & 0xffffffff for v in seq]


def cases(ctx):
    w52, case, arena = ctx["w43"], ctx["case"], ctx["arena"]
    n = 0x01000000
    rows = (
        # t0, init, tx, loop reads, elapsed, bea, done reads, plcp1 word, plcp0 word, extra
        # done at once; retry-stop checks at 60000 (attempt 0), 199999 (no stop), 200000 (stop)
        (0x12345678, 1834, 3021, [60000, 199999, 200000], 200500, 201000,
         [0x81 | 0x500], 0xffffffff, 0x3fffffff, "wdt250"),
        # stop at the second check (200000 after a retry)
        (0x0000_1000, 2210, 2999, [100000, 200000], 200001, 200002,
         [0x80 | 0x7f00], 0x5a5af5a5, 0x00000000, "wdt251"),
        # the beacon never goes out: polls at 133333, 266666, 399999 and 400000 (timeout)
        (0x7fff_0000, 1500, 3500, [133333, 266666, 399999, 400000, 405000], 410000, 410100,
         [0x7f], 0xffffffff, 0x12345678, "stat"),
        # timeout at 399999 + 1 only for a '>= 400000' mutant: polls at 100000 .. 400000
        (0xfff0_0000, 1777, 3333, [100000, 200000, 300000, 400000, 400001], 400002, 400003,
         [0x0], 0xa5a5a5a5, 0xc0000001, "wdt7"),
        # four quick sends (done at the second poll of each): elapsed 20000 -> 180 x 1 ms
        (0x0000_0000, 1000, 3000, [10, 5000, 5010, 10000, 10010, 15000, 15010, 20000],
         20000, 220000, [0, 0x80] * 4, 0x0001f000, 0xffffffff, "snap"),
        # elapsed 20001 -> 179 x 1 ms (and 180 for a 200001 mutant)
        (0x4000_0000, 900, 2800, [5000, 10000, 15000, 20000], 20001, 220500,
         [0x80], 0xffffefff, 0x40000000, "wdtbig"),
        # elapsed 0x... exactly 199999: padding count 0
        (0x0bad_0000, 1200, 3100, [50000, 100000, 150000, 199998], 199999, 200100,
         [0x8000_0080], 0x06001000, 0x80000000, "stat"),
    )
    for k, (t0, init, tx, loop, elapsed, bea, done, w1, w0, extra) in enumerate(rows):
        entries = [
            (phy_hooks.MMIO, TIMER, timer_reads(t0, init, tx, loop, elapsed, bea)),
            (phy_hooks.MMIO, DONE, done),
            (phy_hooks.RET, "Plcp1AddrGet", [PLCP1]),
            (phy_hooks.RET, "Plcp0AddrGet", [PLCP0]),
            (phy_hooks.BITS, PLCP1, [0, 0]),
            (phy_hooks.BITS, PLCP0, [0, 0]),
        ]
        if extra.startswith("wdt"):
            wdt = {"wdt250": 250, "wdt251": 251, "wdt7": 7, "wdtbig": 0x12345}[extra]
            entries.append((phy_hooks.MMIO, WDT, [wdt]))
            entries.append((phy_hooks.MMIO, STAT, [0x2000_0001, 0x2000_0001, 0x0fff_ffff]))
        elif extra == "stat":
            entries.append((phy_hooks.MMIO, STAT, [0x0fff_ffff, 0xf000_0000, 0xf000_0000,
                                                   0x1000_0abc, 0x1000_0abc, 0]))
            entries.append((phy_hooks.MMIO, WDT, [0]))
        else:
            entries.append((phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(4, 14)))
            entries.append((phy_hooks.MMIO, WDT, [3]))
        args, memory = case((ctx["bufs"][0], ctx["bufs"][1]), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((PLCP1, struct.pack("<I", w1)), (PLCP0, struct.pack("<I", w0)))
        yield args, memory
