# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# From the signal-6 verification (coordinator-run private verifier, 2026-12-20); copied unchanged below.
import re,sys
slots={4:'pp_post',128:'lmacTxFrame',172:'ppTxPkt',176:'ppProcessTxQ',284:'ppReSendBar',288:'ppRegressAmpdu',292:'lmacRetryTxFrame',352:'ppFillAMPDUBar',708:'ppMapWaitTxq'}
ins=[];func='?'
for l in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$',l)
    if m: ins.append((m.group(1),m.group(2),m.group(3).split('#')[0].strip(),func))
    else:
        m2=re.match(r'^([0-9a-f]{8}) <(.*)>:',l)
        if m2: func=m2.group(2)
loads=0;hits={}
for i,(a,op,ar,fn) in enumerate(ins):
    p=ar.split(',')
    if op=='lw' and len(p)==2 and p[1].startswith('-1704('):
        loads+=1; base=p[0]
        for j in range(i+1,min(i+40,len(ins))):
            a2,op2,ar2,fn2=ins[j]
            if fn2!=fn: break
            m=re.match(r'(\w+),(-?\d+)\('+base+r'\)$',ar2)
            if op2=='lw' and m:
                off=int(m.group(2))
                hits.setdefault(off,[]).append((fn,a2))
                if m.group(1)==base: break
                continue
            d=ar2.split(',')[0]
            if d==base and op2 not in ('sw','sh','sb') and not op2.startswith('b'): break
            if op2 in('ret','jr') : break
print('loads',loads)
for off in sorted(slots):
    print(off,slots[off],hits.get(off,[]))
