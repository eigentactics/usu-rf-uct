# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
L=open(sys.argv[1]).read().splitlines(); want=int(sys.argv[2])
fn=None; ins=[]
for l in L:
    m=re.match(r'([0-9a-f]+) <(.*)>:',l)
    if m: fn=m.group(2); continue
    m=re.match(r'([0-9a-f]+):\s+(\S+)\s*([^#]*)',l)
    if m: ins.append((fn,m.group(1),m.group(2),[a.strip() for a in m.group(3).split(',')] if m.group(3).strip() else []))
hits=[];adds=[]
for i,(fn,a,op,args) in enumerate(ins):
    if op=='lw' and args and args[1].startswith('-1704('):
        R={args[0]:0}
        for fn2,a2,op2,ar2 in ins[i+1:i+40]:
            if fn2!=fn: break
            if op2 in('lw','lbu','lhu','lb','lh') and len(ar2)==2:
                mm=re.match(r'(-?\d+)\((\w+)\)',ar2[1])
                if mm and mm.group(2) in R and R[mm.group(2)] is not None:
                    off=R[mm.group(2)]+int(mm.group(1))
                    if off==want: hits.append((fn,a2,op2,ar2))
            if op2=='addi' and len(ar2)==3 and ar2[1] in R:
                adds.append((fn,a2,ar2)); R[ar2[0]]=R[ar2[1]]+int(ar2[2]); continue
            if op2=='mv' and len(ar2)==2 and ar2[1] in R: R[ar2[0]]=R[ar2[1]]; continue
            if ar2 and ar2[0] in R and op2 not in('sw','sb','sh','beq','bne','beqz','bnez','blt','bge','bltu','bgeu','bltz','bgez','j','jr','jalr'): del R[ar2[0]]
            if op2 in ('jalr','jal','ret','j','jr'): R={k:v for k,v in R.items() if k.startswith('s')}
for h in hits: print('HIT',h)
for h in adds: print('ADDI',h)
