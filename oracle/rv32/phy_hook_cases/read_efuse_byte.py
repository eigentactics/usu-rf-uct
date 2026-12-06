# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""read_efuse_byte(block, byte_index, high_bit, low_bit): reads one eFuse read-data word
(0x60008800 + 0x44 for block 1, + 0x5c for block 2, + 0 otherwise; word byte_index / 4
for words 0..6, or the word at +0x1c for word 70) and returns bits low..high of byte
byte_index & 3 (all of them when high - low >= 31; a word index outside those reads 0).

The generic cases held one seed word in every register, used blocks 0..2 with a byte
index set that never reached word 70's neighbours or word 7, and spans of at most 7
bits, so the block offsets, the word-70 special case, the 0 default and the >= 31 test
were not distinguished.  eFuse read registers hold fixed programmed data, so an
overlay gives each word from 0x60008800 to 0x600088ff its own value (every byte
distinct, as calibration and MAC bytes are); each register is read once per call.
The arguments cover blocks 0..3, byte indices around 24..31 and 276..287, every byte
lane, and spans 0, 3, 7, 30, 31 and 33 (high - low as a caller passes them)."""
import struct

from phy_hook_cases import rets
from targets import CaseMemory

BASE = 0x60008800


def _word(i):
    h = (0x9e3779b1 * (i + 7)) & 0xffffffff
    return (h ^ (h >> 13) ^ 0x80808080) & 0xffffffff


def cases(ctx):
    w52, case = ctx["w43"], ctx["case"]
    efuse = b"".join(struct.pack("<I", _word(i)) for i in range(64))
    rows = []
    for block in (0, 1, 2, 3):
        for byte_index in (0, 5, 10, 15, 26, 27, 28, 31, 276, 280, 281, 283, 284):
            rows.append((block, byte_index, 7, 0))
    rows += [(1, 6, 31, 0), (2, 1, 31, 1), (0, 3, 30, 0), (1, 2, 33, 2), (2, 9, 3, 0),
             (0, 13, 6, 3), (1, 282, 5, 5), (2, 7, 0, 0), (0, 22, 31, 4), (2, 285, 31, 0)]
    for block, byte_index, high, low in rows:
        args, memory = case((block, byte_index, high, low), [*ctx["phy_base"], *rets(w52, 0)])
        memory = CaseMemory(memory)
        memory.overlay = ((BASE, efuse),)
        yield args, memory
