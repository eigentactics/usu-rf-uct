# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import re,sys
pairs=[l.split() for l in sys.stdin if l.strip()]
dis={}
for p in sys.argv[1:]:
    fn=None
    for l in open(p):
        m=re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:',l)
        if m: fn=m.group(1); dis.setdefault(fn,[]); continue
        if fn and 'RELAX' not in l: dis[fn].append(l.rstrip())
for tgt,reg in pairs:
    L=dis.get(reg,[]); out=[]
    for i,l in enumerate(L):
        if re.search(r'R_RISCV_LO12_I\s+'+re.escape(tgt)+r'$',l):
            nxt=[x.strip() for x in L[i+1:i+14] if ('CALL' in x or 'jalr' in x or re.search(r'\ssw\s',x))]
            out.append(' | '.join(nxt[:3]))
    print(f'{tgt} <- {reg}:', ' || '.join(out))
