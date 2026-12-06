# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""test_tx_frame(frame, rate, count, delay, bandwidth, flag): programs the PLCP1, HT-SIG
and HT40-length words of a TX descriptor for `rate` (legacy rates 0..15, or HT MCS
16.. unless long-range mode is on), the bandwidth and the short-GI flag, then sends
`count` frames: per frame the TX power background loop (when tracking is on), a
temperature print once a second by the MAC timer 0x60035000 (when printing is on), PLL
cap tracking (phy_param[156]) and a delay; it returns what the last delay returned.

In the generic cases the three *AddrGet stubs returned one arena word, so the three
descriptor words were the same word, rate was a buffer address (always the HT path),
the globals were 0 or 1 and the timer a fixed word, so every mask and shift on the
three words, the rate <= 15 split, the 999999 us test and the phy_param index went
unseen.

Here the three getters return their own words (RET hooks) in a case buffer, each
starting from a distinct bit pattern so every AND/OR mask meets both values of each
bit; rates are legacy 0, 11, 15, HT 16, 23, 31 and an HT rate with lr_enable = 1;
bandwidth 0, 1, 2 and flag 0..3 cover both sides of each bit test; the MAC timer is a
TICK starting at tx_temp_time + 999999 with step 1, so the first poll sits exactly on
the "> 999999" boundary and the second passes it (then tx_temp_time is re-read); the
phy_param bytes 155/156 (PLL tracking) are set by an overlay.  count is 0..3 and
delay has bits above 16 (the body passes it as uint16_t).

ram2_rfpll_cap_track takes one argument (both retail call sites set only a0), but
wave52 records two (ARITY lacks it), so its second record word is whatever a1 held.
PLL tracking is on only in rows where a1 at that call is the same in retail and the
C (the frame pointer or the printed temperature); the arity fix belongs in
wave52_callbacks.ARITY."""
import struct

import phy_hooks
from phy_hook_cases import rets
from targets import CaseMemory

MMIO = True

TIMER = 0x60035000

ROWS = (
    # rate, count, delay, bandwidth, flag, lr, track, print, correct, temp_time, pll
    (0, 1, 0x12345, 0, 0, 0, 0, 0, 0, 0, (0, 0)),
    (11, 2, 100, 1, 1, 0, 1, 1, 1, 0x00100000, (7, 1)),
    (15, 3, 0x1ffff, 2, 2, 0, 0, 1, 0, 0xfff00000, (0x9c, 0)),
    (16, 2, 50, 1, 3, 0, 1, 0, 2, 0, (0, 0)),
    (23, 1, 10, 0, 1, 0, 0, 0, 0, 0, (0x55, 0)),
    (31, 3, 0x10001, 1, 0, 0, 1, 1, 0, 0x7fffffff, (1, 0xff)),
    (20, 1, 5, 1, 1, 1, 0, 0, 0, 0, (0, 0)),
    (9, 0, 5, 1, 1, 0, 1, 1, 1, 0, (2, 2)),
)


def cases(ctx):
    w52, case, arena, bufs = ctx["w43"], ctx["case"], ctx["arena"], ctx["bufs"]
    lay = w52.LAYOUT
    words = (bufs[4], bufs[4] + 0x10, bufs[4] + 0x20)
    patterns = ((0x5a5a5a5a, 0xa5a5a5a5, 0x3c3c3c3d), (0xffffffff, 0x00000000, 0xc3c3c3c3),
                (0x0f0f0f0f, 0xf0f0f0f0, 0x12345678))
    for k, (rate, count, delay, bw, flag, lr, track, prnt, corr, tt, pll) in enumerate(ROWS):
        pat = patterns[k % len(patterns)]
        hooks = [
            (phy_hooks.RET, "Plcp1AddrGet", [words[0]]),
            (phy_hooks.RET, "HTsigAddrGet", [words[1]]),
            (phy_hooks.RET, "HT40LenAddrGet", [words[2]]),
            (phy_hooks.TICK, TIMER, phy_hooks.tick(tt + 999999, 1)),
        ]
        args, memory = case((bufs[0], rate, count, delay, bw, flag), [
            *ctx["phy_base"], *rets(w52, 0x40 + k),
            *[(w, struct.pack("<I", p)) for w, p in zip(words, pat)],
            (arena + lay["lr_enable"][1], bytes([lr])),
            (arena + lay["phy_tx_pwr_track_en"][1], bytes([track])),
            (arena + lay["phy_tx_pwr_print_en"][1], bytes([prnt])),
            (arena + lay["phy_tx_pwr_correct_en"][1], bytes([corr])),
            (arena + lay["tx_temp_time"][1], struct.pack("<I", tt)),
            *phy_hooks.writes(arena, hooks, w52.CALLBACKS)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"] + 154, bytes([0xee, pll[0], pll[1], 0x11])),)
        memory.ret_by_cb = {"rom1_tsens_temp_read": [25 + k, (-3 - k) & 0xffffffff, 60]}
        yield args, memory
