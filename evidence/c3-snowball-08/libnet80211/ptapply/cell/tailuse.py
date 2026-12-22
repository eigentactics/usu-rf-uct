#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# for each function in LISTING: loads `lw X,K(B)`; follow X linearly until redefined; report stores through X (offset) and other uses
lst,K=sys.argv[1],int(sys.argv[2])
FN=re.compile(r'^([0-9a-f]{8}) <([^>]+)>:'); INS=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*)')
cur=None; out={}
L=[]
for l in open(lst,errors='replace'):
    m=FN.match(l)
    if m: cur=m[2]; continue
    m=INS.match(l)
    if m and cur: L.append((cur,m[1],m[2],m[3].strip()))
for i,(f,a,mn,o) in enumerate(L):
    p=[x.strip() for x in o.split(',')]
    if mn=='lw' and len(p)==2 and re.fullmatch(r'%d\((\w+)\)'%K,p[1]) and p[1]!='%d(sp)'%K:
        x=p[0]; uses=[]
        for (f2,a2,mn2,o2) in L[i+1:i+40]:
            if f2!=f: break
            q=[y.strip() for y in o2.split(',')]
            mm=re.fullmatch(r'(-?\d+)\((\w+)\)',q[1]) if len(q)==2 else None
            if mn2 in('sw','sh','sb') and mm and mm[2]==x: uses.append('st+%s'%mm[1])
            elif mn2 in('sw','sh','sb') and q[0]==x: uses.append('stored-to:%s'%q[1])
            elif mn2 in('jal','jalr','ret','jr','j'): uses.append(mn2); break
            elif q and q[0]==x and not mn2.startswith(('s','b')): break
            elif x in q[1:]: uses.append('%s'%mn2)
        out.setdefault(f,[]).append('%s:%s(%s) %s'%(a,x,p[1],' '.join(uses)))
for f,v in out.items(): print(f,'|','; '.join(v))
