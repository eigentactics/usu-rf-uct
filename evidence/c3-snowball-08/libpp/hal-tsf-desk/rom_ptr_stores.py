# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# usage: rom_ptr_stores.py ROM_OBJDUMP_D LO12 OFFSETS   (e.g. -1800 44,48 for g_pm_ptr; -1804 8,16 for g_pm_cfg_ptr)
"""Comment-free ROM census: seeds `lw rB,LO(rX)` of a ROM data pointer (lo12 given) and `addi rA,rX,LO` then `lw rB,0(rA)`;
then records every sw/sh/sb at given offsets through rB (or mv-copies) within a 120-insn same-function window,
plus addi rC,rB,K (interior pointer) and sw rB (escape)."""
import re,sys
LO=sys.argv[2]; OFFS=set(int(x) for x in sys.argv[3].split(','))
ins=[];func='?'
for l in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$',l)
    if m: ins.append((m.group(1),m.group(2),m.group(3).split('#')[0].strip(),func))
    else:
        m2=re.match(r'^([0-9a-f]{8}) <(.*)>:',l)
        if m2: func=m2.group(2)
def follow(i,regs,W=120):
    regs=set(regs)
    for j in range(i+1,min(i+W,len(ins))):
        a2,op2,ar2,fn2=ins[j]
        if fn2!=ins[i][3]: return
        p=[x.strip() for x in ar2.split(',')]
        yield j,op2,p,regs
        if op2=='mv' and len(p)==2 and p[1] in regs: regs.add(p[0]); continue
        if p and p[0] in regs and op2 not in ('sw','sh','sb','jr','jalr') and not op2.startswith('b'): regs.discard(p[0])
        if op2 in ('jal','jalr'): regs-= {'ra','t0','t1','t2','a0','a1','a2','a3','a4','a5','a6','a7'}
        if not regs: return
seeds=0; out=set()
def ptr(i,base):
    for j,op,p,regs in follow(i,[base]):
        if op in('sw','sh','sb') and len(p)==2:
            m=re.fullmatch(r'(-?\d+)\((\w+)\)',p[1])
            if m and m.group(2) in regs and int(m.group(1)) in OFFS: out.add(('STORE',int(m.group(1)),ins[i][3],ins[j][0],op))
            if p[0] in regs: out.add(('ESCAPE',None,ins[i][3],ins[j][0],op))
        if op=='addi' and len(p)==3 and p[1] in regs and p[0]!=p[1]: out.add(('INTERIOR',int(p[2]),ins[i][3],ins[j][0],op))
        if op=='add' and len(p)==3 and (p[1] in regs or p[2] in regs): out.add(('INTERIOR?',None,ins[i][3],ins[j][0],op))
        if op in('mv',) and len(p)==2 and p[1] in regs and p[0].startswith('a'): out.add(('ARGPASS',None,ins[i][3],ins[j][0],op))
for i,(a,op,ar,fn) in enumerate(ins):
    p=[x.strip() for x in ar.split(',')]
    if op=='lw' and len(p)==2 and p[1].startswith(LO+'('):
        seeds+=1; ptr(i,p[0])
    if op=='addi' and len(p)==3 and p[2]==LO:
        seeds+=1
        for j,op2,p2,regs in follow(i,[p[0]],400):
            if op2=='lw' and len(p2)==2 and re.fullmatch(r'0\((\w+)\)',p2[1]) and p2[1][2:-1] in regs: ptr(j,p2[0])
print('seeds',seeds)
for o in sorted(out,key=str): print(*o)
