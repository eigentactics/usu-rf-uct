#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every 32-bit word (at any 2-byte alignment) in the allocated, loaded sections of a ROM ELF equal to
one of the given addresses (strength-ht2). Needs pyelftools (ESP-IDF's Python environment has it).

  python3 romwords.py ROM.elf ADDR_HEX ...      prints: section address value, then a count line"""
import struct, sys
from elftools.elf.elffile import ELFFile
elf = ELFFile(open(sys.argv[1], 'rb'))
vals = {int(x, 16) for x in sys.argv[2:]}
n = 0
for sec in elf.iter_sections():
    if not (sec['sh_flags'] & 2) or sec['sh_type'] == 'SHT_NOBITS':
        continue
    d, base = sec.data(), sec['sh_addr']
    for off in range(0, len(d) - 3, 2):
        w = struct.unpack_from('<I', d, off)[0]
        if w in vals:
            print(sec.name, hex(base + off), hex(w)); n += 1
print('words found:', n)
