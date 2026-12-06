# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rxiq_get_pwr(n, out): RX IQ power measurement.  It starts the IQ estimator
(g_phyFuns[20], [21]), then 32 times triggers a 2**n-sample estimate (g_phyFuns[65](1,
1 << n)) and reads the four signed correlator registers 0x60006148 (x), 0x6000614c (y),
0x60006150 (z) and 0x60006154 (w), each arithmetic-shifted right by n - 2; it sums
(x + w)**2 + (y - z)**2 and (z + y)**2 + (x - w)**2 in two 64-bit accumulators (handing
partial sums to g_phyFuns[66]) and stores both sums >> 5 as low/high word pairs in
out[0..3].

The generic cases passed a buffer address as n (so n & 31 was 0 and the shift 30 in
every case), and wave52's generic register sequence gives the four registers the same
value on each read, so x == w and y == z: the differences were 0, the shifts, the
signs and the accumulator high words never showed.  These cases take n = 2..16 (the
estimator's sample-count exponent; 16 leaves the 16-bit mask empty) and give each
register its own per-read sequence (phy_hooks MMIO, 16 reads, the last repeating for
the remaining 16 passes) of signed correlator values of up to 2**(bits) in magnitude,
bits = 6..29, as the estimator's sums grow with the sample count, so the accumulator
high words are 0 in the small cases and non-zero in the large ones.

g_phyFuns[65]'s mask argument is not observed: wave52 answers slot 260 without a call
record (a fixture gap)."""
import phy_hooks
from phy_hook_cases import rets

MMIO = True

REGS = (0x60006148, 0x6000614c, 0x60006150, 0x60006154)


def samples(seed, bits):
    out, v = [], seed * 2654435761 & 0xffffffff
    for _ in range(16):
        v = (v * 1103515245 + 12345) & 0xffffffff
        mag = v % (1 << bits)
        out.append((-mag if v & 0x80000000 else mag) & 0xffffffff)
    return out


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    rows = [(n, bits, k) for k, (n, bits) in enumerate(((2, 29), (3, 24), (4, 8), (5, 20), (8, 28),
                                                         (10, 16), (12, 29), (15, 27), (16, 12), (7, 6)))]
    # Seeds whose second (first) sum ends with low five bits all ones (found offline),
    # so the >> 5 store of out[2] (out[0]) shows a sum that is off by one.
    rows += [(6, 22, 12), (9, 25, 13), (11, 18, 41)]
    for k, (n, bits, seed) in enumerate(rows):
        entries = [(phy_hooks.MMIO, reg, samples(17 * seed + r + 1, bits - (r & 1)))
                   for r, reg in enumerate(REGS)]
        entries.append((phy_hooks.RET, "phyfun_slot_264", [0x100 * k + i for i in range(16)]))
        yield case((n, bufs[1] + 4 * (k & 3)), [
            *ctx["phy_base"], *rets(w52, k),
            *phy_hooks.writes(arena, entries, w52.CALLBACKS)])
