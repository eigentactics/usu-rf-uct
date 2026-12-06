# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""crystal_test(power, tx_base, tx_arg): the crystal/RF burn-in loop: re-initialises the
PHY, sends a 1000-byte test packet at `power` (FillTxPacket, WifiTxStart) and a beacon
at power + 8 (signed byte) whose payload is a 20-byte stack record (counters at bytes
1..3, zeros at 4..17) handed to fill_txbeacon as four pointers into it, then waits for
the beacon to go out and prints the counters until a stop command.  The record's bytes
were shown only as "SP", so its initialisation and counter updates were never
compared, and the generic powers 0..3 never wrapped the signed byte.  SNAP entries
record the 17 bytes from beacon[1] as fill_txbeacon receives them (and the byte behind
its third pointer); powers cover 0, small and negative dBm*4 codes and the wrap."""
import phy_hooks
from phy_hook_cases import rets


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, power in enumerate((0, 20, 0xfffffff8, 120, 0x7c, 0xffffff7f)):
        yield case((power, bufs[2], 3 + k), [
            *ctx["phy_base"], *rets(w52, k & 1),
            *phy_hooks.writes(arena, [(phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(1, 17)),
                                      (phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(2, 1))],
                              w52.CALLBACKS)])


# --- rftest3: timed beacon loop (phy_hooks TICK/BITS/MMIO) --------------------------
#
# The beacon wait reads the MAC timer 0x60035000 against a start reading (400 ms
# timeout per attempt, 200 ms per beacon slot, then (200000 - elapsed) / 1000 waits of
# 1 ms) and polls the TX-done bit 0x80 of 0x60033c3c.  wave52's generic read sequence
# (seed, all ones, 0, 0x01010101, ...) made every elapsed time 0 or huge, so none of the
# 400000/200000/1000 constants or the attempt count was ever tested.  Here the timer
# is a TICK: each read advances it by `step` us (the reads are ~equally spaced in
# time: each attempt costs one poll or one 5 ms delay).  Steps are chosen so the
# elapsed time hits a threshold exactly (100000: 400000 and 200000 at a read; 133333:
# 399999) or leaves a remainder that separates /1000 from /999 and /1001 in the 1 ms
# wait count.  BITS gives the done bit after N reads of 0x60033c3c (never in the
# timeout rows: a beacon that does not go out, the case the counter beacon[1]
# counts).  The watchdog reset count 0x60008050 straddles the 250 clamp; the RX/TX
# status word 0x60033c68 has a non-zero top nibble in some reads (the error print).
# Plcp1AddrGet/Plcp0AddrGet return the fixture's register stand-in word (arena+0x2f80,
# wave52_callbacks), which here holds all ones or a mixed pattern instead of the zero
# fill, so the masks show in the stored word.  SNAP records every pointer fill_txbeacon
# receives.  GetStopCmd: the first call returns ret_by_cb's value, later calls 0 when
# its stub return is non-zero (wave52_callbacks), so a row runs one or two loops.
# (beacon[1]'s 250 clamp needs 251 timed-out loops; the fixture's GetStopCmd model and
# instruction bound do not allow that, so those mutants stay.)

TIMER, DONE, STATUS, WDT = 0x60035000, 0x60033c3c, 0x60033c68, 0x60008050


def _snaps():
    return [(phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(0, 16)),
            (phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(1, 17)),
            (phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(2, 1)),
            (phy_hooks.SNAP, "fill_txbeacon", [0], phy_hooks.snap_spec(4, 14))]


MMIO = True


def _timed_rows():
    # power, step (us per timer read), done after N reads of 0x60033c3c, watchdog
    # readings, status readings, loops (GetStopCmd non-zero this many times)
    return (
        (0, 100000, 100000, [250, 251], [0x10000000, 0], 2),
        (24, 133333, 100000, [249, 0xffffffff], [0, 0xf0000001], 2),
        (0xfffffff0, 100000, 0, [251, 3], [0x30000000], 2),
        (40, 16034, 0, [0, 250], [0], 2),
        (4, 37500, 1, [1000], [0x80000000, 0x0fffffff], 2),
        (8, 66667, 2, [7], [0], 1),
        # 3 polls before done, so the wait count's remainder is 2999 (elapsed 7 * step
        # = 197001): (200000 - e) / 1000 = 2 where 200001 - e gives 3.
        (16, 28143, 3, [5], [0], 1),
    )


def _timed(ctx):
    from targets import CaseMemory
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    for k, (power, step, done, wdt, status, loops) in enumerate(_timed_rows()):
        args, memory = case((power, bufs[2], 5 + k), [
            *ctx["phy_base"], *rets(w52, 1),
            (arena + 0x2f80, b"\xff\xff\xff\xff" if k % 3 != 2 else bytes([0x5a, 0x3c, 0xa5, 0x1e])),
            *phy_hooks.writes(arena, [(phy_hooks.TICK, TIMER, phy_hooks.tick(0x1000 * k, step)),
                                      (phy_hooks.BITS, DONE, [done, 0x80]),
                                      (phy_hooks.MMIO, WDT, wdt),
                                      (phy_hooks.MMIO, STATUS, status)][:4] + _snaps(),
                              w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.ret_by_cb = {"GetStopCmd": [1 if loops > 1 else 0]}
        yield args, memory


def _explicit(ctx):
    """One loop with the timer given read by read (a MMIO entry, 10 reads): the slot
    check sees exactly 199999 us (not yet 200 ms: a third attempt) and then 250000."""
    from targets import CaseMemory
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    t = 0x00f00000
    reads = [t, t + 1500, t + 2000, t + 9000, t + 10000,          # init, TX, beacon start
             t + 10000 + 50000, t + 10000 + 199999, t + 10000 + 250000,  # slot checks
             t + 10000 + 260000, t + 10000 + 270000]               # elapsed, BEA print
    args, memory = case((32, bufs[2], 12), [
        *ctx["phy_base"], *rets(w52, 1), (arena + 0x2f80, b"\xff\xff\xff\xff"),
        *phy_hooks.writes(arena, [(phy_hooks.MMIO, TIMER, reads),
                                  (phy_hooks.BITS, DONE, [0, 0x80]),
                                  (phy_hooks.MMIO, WDT, [2]),
                                  (phy_hooks.MMIO, STATUS, [0])] + _snaps(), w52.CALLBACKS)])
    memory = CaseMemory(memory)
    memory.ret_by_cb = {"GetStopCmd": [0]}
    yield args, memory


_cases_v1 = cases


def cases(ctx):  # noqa: F811  (the first module version's cases come first)
    yield from _cases_v1(ctx)
    yield from _timed(ctx)
    yield from _explicit(ctx)
