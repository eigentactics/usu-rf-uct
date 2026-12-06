# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rx_data_check(descriptor, format): checks a received test frame's payload against the
RF-test pattern (byte k of the payload = k mod 256, read as words from descriptor + 12)
and clears each checked word.  Only the low 16 bits of the descriptor address are used.
The length is the 12-bit field at +2 (halfword; format <= 15, the 11b/11g layout) or the
16-bit field in bits 8..23 of the word at +4 (format > 15, HT).  All whole words but
the last must match; the last word's `length & 3` bytes are compared under a mask
(a multiple of 4 compares no tail).  It returns 1 for a good payload, 0 otherwise.

The generic cases point the descriptor at a zero page, so every check failed on the
first word and the length, the mask and the tail were never used (50 of 59 mutants
survived).  These cases build the descriptor and payload at 0x2000..0x2fff (the
fixture's low page, where the descriptor's low 16 bits point) with an overlay:
lengths 4..0x1f3 with every tail size, both formats (format 15/16 boundary, 0 and a
DRAM pointer), header bits around both length fields set (the other halfword bits,
the word's low byte and top byte), payloads that match fully, that differ in one byte
of word k (each byte position), and that differ in the tail inside or outside the
compared bytes.  Descriptor addresses are DRAM addresses whose low 16 bits land there
(0x3fca2000 + offset), word aligned as the RX descriptor ring is.

The cleared words (stores to 0x2000..) are not in the observation (a fixture gap: only
the return value shows here)."""
import struct

from targets import CaseMemory


def expected(length):
    return bytes(i & 0xff for i in range(length + 8))


def cases(ctx):
    case = ctx["case"]
    # Bad-byte positions: ("w", i, b) = byte b of whole word i; ("in", j) = tail byte j
    # (j < length & 3; an optional third item is the bit pattern flipped, else
    # 0x40 + case); ("out",) = the first byte after the compared ones (the payload
    # is still good).  The words checked whole are 0 .. (length >> 2) - 2; the tail
    # bytes are the first `length & 3` bytes of word (length >> 2) - 1.
    rows = (
        # format, length, bad, header noise
        (0, 4, None, 0),
        (15, 5, None, 1),
        (16, 6, None, 2),
        (0x3fc80000, 7, None, 3),
        (1, 0x1f3, None, 4),
        (0x10, 0x1f0, None, 5),
        (2, 0x40, ("w", 8, 2), 6),
        (0x20, 0x41, ("in", 0), 7),
        (3, 0x42, ("out",), 0),
        (0x11, 0x43, ("in", 2), 1),
        (15, 0x23, ("w", 6, 3), 2),
        (0xffff, 0x2c, ("w", 0, 0), 3),
        (4, 0x2c, ("w", 9, 1), 4),
        (0x12, 0x2d, ("in", 0), 5),
        (7, 0x2e, ("out",), 6),
        (0x13, 0x0b, ("in", 1), 7),
        (6, 0x0c, ("out",), 0),
        (0x14, 0x0c, ("w", 1, 3), 1),
        (5, 0x0d, ("w", 1, 0), 2),
        (0x15, 0x3f, ("out",), 3),
        (9, 0x15, ("in", 0, 0x01), 4),     # odd 11b length: tail byte 0, bit 0
        (0x16, 0x19, ("in", 0, 0x80), 5),  # HT: tail byte 0, bit 7
        (14, 0x1a, ("in", 1, 0x80), 6),    # tail byte 1, bit 7
        (0x17, 0x1b, ("in", 2, 0x01), 7),  # tail byte 2, bit 0
    )
    off = 0
    for k, (fmt, length, bad, noise) in enumerate(rows):
        # each case's descriptor and payload get their own part of the page
        off, at = (off + 12 + length + 8 + 0x1f) & ~0x1f, off
        hw_extra = (0x1000 << (noise % 4)) & 0xf000
        word_low = (0x5a + 37 * noise) & 0xff
        word_top = (0xa5 ^ (noise * 0x11)) & 0xff
        # The field of the other layout holds a longer length, which would run the
        # check past the payload into the next case's header, so reading the wrong
        # field returns 0 on a good payload.
        if fmt <= 15:
            half, word = (length & 0xfff) | hw_extra, ((length + 0x30) << 8) | word_low | (word_top << 24)
        else:
            half, word = ((length + 0x30) & 0xfff) | hw_extra, ((length & 0xffff) << 8) | word_low | (word_top << 24)
        payload = bytearray(expected(length))
        whole = 4 * ((length >> 2) - 1)
        if bad is not None:
            flip = bad[2] if bad[0] == "in" and len(bad) > 2 else 0x40 + k
            pos = {"w": lambda i, b: 4 * i + b, "in": lambda j, *_: whole + j,
                   "out": lambda: whole + (length & 3)}[bad[0]](*bad[1:])
            payload[pos] ^= flip
        header = struct.pack("<HHI", 0x1234 + k, half, word) + struct.pack("<I", 0xc3c3c3c3)
        assert at + 12 + len(payload) <= 0x1000
        args, memory = case((0x3fca2000 + at, fmt), [*ctx["phy_base"]])
        memory = CaseMemory(memory)
        memory.overlay = ((0x2000 + at, header + bytes(payload)),)
        yield args, memory
