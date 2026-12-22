#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pp_wdev_funcs ROM slot census (pp-desk-1, 2026-12-21). usage: rom_wdev_slots.py ROM_OBJDUMP_D [SLOT ...]
Review 56's romslots2_n80.py (itself from ~/scratch/sig6-verify/romslots2.py) with the seed set to the
pp_wdev_funcs pointer (lo12 -1704 off 0x3fce0000),
comment-independent: seeds `lw rB,-1704(rX)` (pointer) and `addi rA,rX,-1704` (address; then `lw rB,0(rA)` anywhere
later in the same function while rA unchanged gives a pointer). Window 120 insns, mv-copies tracked."""
import re,sys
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
seeds=0; hits={}
def ptr(i,base):
    for j,op,p,regs in follow(i,[base]):
        m=re.fullmatch(r'(\w+),?(-?\d+)\((\w+)\)',','.join(p)) if op=='lw' else None
        if op=='lw' and len(p)==2:
            m=re.fullmatch(r'(-?\d+)\((\w+)\)',p[1])
            if m and m.group(2) in regs: hits.setdefault(int(m.group(1)),set()).add((ins[i][3],ins[j][0]))
        if op=='sw' and p[0] in regs: hits.setdefault('SPILL/ESCAPE',set()).add((ins[i][3],ins[j][0]))
for i,(a,op,ar,fn) in enumerate(ins):
    p=[x.strip() for x in ar.split(',')]
    if op=='lw' and len(p)==2 and p[1].startswith('-1704('):
        seeds+=1; ptr(i,p[0])
    if op=='addi' and len(p)==3 and p[2]=='-1704':
        seeds+=1
        for j,op2,p2,regs in follow(i,[p[0]],400):
            if op2=='lw' and len(p2)==2 and re.fullmatch(r'0\((\w+)\)',p2[1]) and p2[1][2:-1] in regs: ptr(j,p2[0])
print('seeds',seeds)
print('escapes',sorted(hits.get('SPILL/ESCAPE',[])))
for k in (sys.argv[2:] or []):
    print('slot',k,sorted(hits.get(int(k),[])))
print('control slot 632 (pm_tbtt_process)',sorted(hits.get(632,[])))
