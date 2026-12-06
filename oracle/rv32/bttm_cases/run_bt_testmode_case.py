# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""run_bt_testmode_case(command, params): the BLE test-mode console dispatcher.  It compares
the command text with 38 names in turn (strcmp) and runs the first match with the parsed
numeric parameters W(0..9) (32-bit words at `params`), mostly by calling one test-mode
routine with them and echoing a status line with phy_printf.

The generic cases return one strcmp result for every comparison, so only the first
command (or none) ran, and with a parameter array of one repeated word: a command that
passed W(2) where retail passes W(3), a byte where retail passes a word, or the wrong
name for a command, matched retail.  These cases select each command k in turn (strcmp
returns non-zero for the first k comparisons, then 0, then non-zero), with a parameter
array of distinct words whose low bytes and halves differ from the words (as a host
types them: power, channel, length, data type, sync word, rate, count, hop flag).
`fcc_le_tx` (k = 0) also runs with the syncw comparison matching, as retail's chain
continues after it, and `fcc_le_tx_syncw` (k = 1) runs with short_log_en 0 and 1 (it
selects the log format).  The memory commands rd, wr and RdMem (k = 32..34) take an
address in W(0): there it is a word-aligned address in an arena buffer, and RdMem's
length W(1) covers four words.  k = 38 matches nothing (return 0)."""
import struct

from bttm_cases import with_writes

ARENA = 0x400000
BUF = [0x2800 + 0x180 * i for i in range(6)]  # case_families/wave53.py bufs (arena offsets)
SHORT_LOG_EN = 6180  # wave53_callbacks.LAYOUT['short_log_en']
NAMES = 38
FILLS = (
    [0x1300 + 0x0201 * i + (i << 20) for i in range(32)],
    [(0xfffe0000 - 0x11000 * i + 7 * i + 3) & 0xffffffff for i in range(32)],
)


def params_for(k, f):
    if k in (32, 33, 34):  # rd, wr, RdMem: an address and a value / byte count
        words = list(FILLS[f])
        words[0] = ARENA + BUF[2] + 0x40 + 8 * f
        words[1] = 16 if k == 34 else 0x5a00a500 + f
        return words
    return FILLS[f]


def cases(base):
    for k in range(NAMES + 1):
        for f in (0, 1):
            if k == 1:
                variants = [(f, [1, 0, 1])]          # short_log_en = f
            elif k == 0:
                variants = [(0, [0, f])]             # syncw comparison matches when f == 1
            else:
                variants = [(0, [1] * k + [0, 1])]
            for short, seq in variants:
                b = base[(2 * k + f) % len(base)]
                args = (ARENA + BUF[0], ARENA + BUF[1])
                writes = [(BUF[1], struct.pack("<32I", *params_for(k, f))),
                          (BUF[0], b"testmode\x00"),
                          (SHORT_LOG_EN, bytes([short]))]
                yield args, with_writes(b[1], writes, {"strcmp": seq})
