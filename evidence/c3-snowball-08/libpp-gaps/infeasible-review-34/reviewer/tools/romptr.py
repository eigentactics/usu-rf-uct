# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys
# usage: romptr.py rom.dis LOADOFF TARGETOFF ; find ptr loads lw R,LOADOFF(x) and then any access at TARGETOFF (load/store), addi-derived bases, and escapes of R
L=open(sys.argv[1]).read().splitlines(); lo=sys.argv[2]; want=int(sys.argv[3])
fn=None; ins=[]
for l in L:
    m=re.match(r'([0-9a-f]+) <(.*)>:',l)
    if m: fn=m.group(2); continue
    m=re.match(r'([0-9a-f]+):\s+(\S+)\s*([^#]*)',l)
    if m: ins.append((fn,m.group(1),m.group(2),[a.strip() for a in m.group(3).split(',')] if m.group(3).strip() else []))
funcs=set()
for i,(fn,a,op,args) in enumerate(ins):
    if op=='lw' and len(args)==2 and args[1].startswith(lo+'('):
        funcs.add(fn); R={args[0]:0}
        for fn2,a2,op2,ar2 in ins[i+1:i+80]:
            if fn2!=fn: break
            if op2 in('lw','lbu','lhu','lb','lh','sb','sh','sw') and len(ar2)==2:
                mm=re.match(r'(-?\d+)\((\w+)\)',ar2[1])
                if mm and mm.group(2) in R:
                    off=R[mm.group(2)]+int(mm.group(1)); w={'sb':1,'sh':2,'sw':4,'lbu':1,'lb':1,'lhu':2,'lh':2,'lw':4}[op2]
                    if off<=want<off+w: print('ACCESS',fn,a2,op2,ar2,'off',off)
                if op2.startswith('s') and ar2[0] in R: print('ESCAPE-stored',fn,a2,op2,ar2)
            if op2=='addi' and len(ar2)==3 and ar2[1] in R: R[ar2[0]]=R[ar2[1]]+int(ar2[2]); print('ADDI',fn,a2,ar2); continue
            if op2=='mv' and len(ar2)==2 and ar2[1] in R: R[ar2[0]]=R[ar2[1]]; continue
            if op2 in('add','sub','sh1add','sh2add') and any(x in R for x in ar2[1:]): print('INDEXED',fn,a2,op2,ar2)
            if op2 in('jal','jalr'):
                live=[r for r in R if r.startswith('a')]
                if live: print('ESCAPE-call',fn,a2,op2,live)
                R={k:v for k,v in R.items() if k.startswith('s')}; continue
            if ar2 and ar2[0] in R and not op2.startswith(('s','b','j')): del R[ar2[0]]
print('functions loading ptr:',len(funcs),sorted(funcs))
