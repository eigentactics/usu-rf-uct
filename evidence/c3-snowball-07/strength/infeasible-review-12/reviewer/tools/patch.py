# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 12 (infeasible-review-12); shipped unchanged otherwise.
import sys
src, dst, secoff, addr, old, new = sys.argv[1:7]
b = bytearray(open(src,'rb').read()); o = int(secoff,16) + int(addr,16)
old = bytes.fromhex(old); new = bytes.fromhex(new)
assert b[o:o+len(old)] == old, (b[o:o+len(old)].hex(), old.hex())
b[o:o+len(new)] = new; open(dst,'wb').write(b)
