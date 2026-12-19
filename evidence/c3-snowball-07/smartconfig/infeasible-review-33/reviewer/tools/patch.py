#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 33; shipped unchanged otherwise.
"""patch.py IN OUT SECTION_FILE_OFFSET_HEX INSN_ADDR_HEX OLD_HEX NEW_HEX
Writes a copy of IN with the instruction at section+addr replaced. OLD/NEW are
the instruction words as objdump prints them (2- or 4-byte, big-endian text)."""
import sys
src, dst, secoff, addr, old, new = sys.argv[1:7]
data = bytearray(open(src, 'rb').read())
off = int(secoff, 16) + int(addr, 16)
n = len(old) // 2
ob = int(old, 16).to_bytes(n, 'little')
nb = int(new, 16).to_bytes(n, 'little')
assert data[off:off + n] == ob, (data[off:off + n].hex(), ob.hex())
data[off:off + n] = nb
open(dst, 'wb').write(data)
print('patched %s @%#x: %s -> %s' % (dst, off, old, new))
