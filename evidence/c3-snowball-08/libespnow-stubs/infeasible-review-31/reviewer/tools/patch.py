#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 31 (control mutants); shipped unchanged otherwise.
import sys
src, dst, off, old, new = sys.argv[1], sys.argv[2], int(sys.argv[3],16), bytes.fromhex(sys.argv[4]), bytes.fromhex(sys.argv[5])
b = bytearray(open(src,'rb').read())
assert b[off:off+len(old)] == old, (b[off:off+len(old)].hex(), old.hex())
b[off:off+len(new)] = new
open(dst,'wb').write(b)
print('patched', dst, hex(off), old.hex(), '->', new.hex())
