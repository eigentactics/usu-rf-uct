#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review 56 over-approximation: every `lw rX,K(rY)` (K in 76,92,136,144) whose rX (or an mv copy) is the
target of jalr/jr within 12 instructions, any base register. usage: lwcall56.py DIS..."""
import re, sys
K={76,92,136,144}
for p in sys.argv[1:]:
    L=open(p).read().splitlines(); fn='?'
    I=[]
    for l in L:
        m=re.match(r'^([0-9a-f]+) <([^>]+)>:',l)
        if m and not m.group(2).startswith('.L'): fn=m.group(2); I.append(None); continue
        m=re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$',l)
        if m: I.append((fn,m.group(1),m.group(2),re.sub(r'<[^>]*>','',m.group(3).split('#')[0]).strip()))
    for i,x in enumerate(I):
        if not x or x[2]!='lw': continue
        m=re.fullmatch(r'(\w+),(\d+)\((\w+)\)',x[3].replace(' ',''))
        if not m or int(m.group(2)) not in K: continue
        regs={m.group(1)}
        for y in I[i+1:i+13]:
            if not y: break
            o=[t.strip() for t in y[3].split(',')] if y[3] else []
            if y[2]=='mv' and len(o)==2 and o[1] in regs: regs.add(o[0]); continue
            if y[2] in ('jalr','jr') and o and o[0] in regs:
                print(p.split('/')[-1], x[0], x[1], x[3], '->', y[2], y[1]); break
            if o and o[0] in regs and y[2] not in ('sw','sh','sb') and not y[2].startswith('b'): regs.discard(o[0])
            if not regs: break
