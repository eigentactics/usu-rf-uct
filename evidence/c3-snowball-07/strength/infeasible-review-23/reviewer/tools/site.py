# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 23 (infeasible-review-23); shipped unchanged otherwise.
import sys,re
lines=open(sys.argv[1]).read().split('\n')
for spec in sys.argv[2:]:
    fn,off=spec.split(':'); off=int(off,16)
    f=False; buf=[]
    for l in lines:
        if l==('00000000 <%s>:'%fn): f=True; continue
        if f and l.startswith('Disassembly'): break
        if f and 'RELAX' not in l: buf.append(l)
    out=[]
    for l in buf:
        m=re.match(r'\s+([0-9a-f]+):',l)
        if m and int(m.group(1),16)>off: break
        if m: out.append((int(m.group(1),16),l))
        elif out: out.append((out[-1][0],l))
    print('==',spec); print('\n'.join(l for a,l in out if a>=off-0x1a))
