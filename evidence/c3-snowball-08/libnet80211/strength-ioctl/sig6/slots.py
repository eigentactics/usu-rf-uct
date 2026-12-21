# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# From the signal-6 verification (coordinator-run private verifier, 2026-12-20); copied unchanged below.
import re,sys
lines=open(sys.argv[1]).read().split('\n')
R={'a0':None}; table={}; pending=None
started=False
for l in lines:
    m=re.match(r'\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*([^#\s]*)',l)
    if m:
        a,op,ar=int(m.group(1),16),m.group(2),m.group(3).split(',')
        if a==0x6e: R['a5']=('T',0); started=True; continue
        if not started: continue
        if op=='lui': R[ar[0]]=('U',None)
        elif op in('mv',) : R[ar[0]]=R.get(ar[1]); pending=(ar[0])
        elif op=='addi':
            s=R.get(ar[1]); 
            if s and s[0]=='T': R[ar[0]]=('T',s[1]+int(ar[2]))
            else: R[ar[0]]=None
            pending=ar[0]
        elif op=='li': R[ar[0]]=('C',int(ar[1],0))
        elif op=='sw':
            mm=re.match(r'(-?\d+)\((\w+)\)',ar[1]); b=R.get(mm.group(2))
            if b and b[0]=='T': table[b[1]+int(mm.group(1))]=R.get(ar[0])
        elif op in ('jalr','ret','j') : pass
        else:
            if ar and re.match(r'^[a-z]\w*$',ar[0]) and not op.startswith('b'): R[ar[0]]=None
        continue
    m=re.search(r'R_RISCV_LO12_I\s+(\S+)',l)
    if m and pending: R[pending]=('S',m.group(1))
for k in sorted(table): print(k,table[k])
