# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# flow-insensitive: within any function that loads pp_wdev_funcs (-1704(...)) anywhere, list every non-sp lw at OFF
L=open(sys.argv[1]).read().splitlines(); off=sys.argv[2]
fn=None; funcs={}; 
for l in L:
    m=re.match(r'([0-9a-f]+) <(.*)>:',l)
    if m: fn=m.group(2); funcs.setdefault(fn,[]); continue
    if fn: funcs[fn].append(l)
for f,ls in funcs.items():
    if any('-1704(' in l for l in ls):
        for l in ls:
            if re.search(r'\blw\s+\w+,%s\((?!sp)'%off,l): print(f, l.strip())
