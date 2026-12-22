#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re, sys
"""cellread.py (pt-apply, 2026-12-22) LISTING SYM ROMADDR(hex|-) FIELD : per function, loads of word FIELD of the object *SYM points to,
then every use of the loaded value (stores through it with offset, stores of it, calls with it in a0-a7),
linear in address order with kills (cross-check, not a CFG analysis)."""
lst, sym, romaddr, field = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
FN=re.compile(r'^([0-9a-f]{8}) <([^>]+)>:'); INS=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*)'); REL=re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
body={}; cur=None
for l in open(lst, errors='replace'):
    m=FN.match(l)
    if m:
        cur=m[2] if not m[2].startswith('.L') else cur
        if not m[2].startswith('.L'): body[cur]=[]
        continue
    if cur is None: continue
    m=REL.match(l)
    if m: body[cur].append(('rel',m[1],m[2],m[3])); continue
    m=INS.match(l)
    if m: body[cur].append(('ins',m[1],m[2],m[3].strip()))
ra = int(romaddr,16) if romaddr!='-' else None
hits={}
for f,items in body.items():
    G=set(); F=set(); out=[]; luiv={}
    lo12={it[1] for it in items if it[0]=='rel' and it[3]==sym and it[2]=='R_RISCV_LO12_I'}
    for it in items:
        if it[0]=='rel': continue
        _,a,mn,o=it; pend=a if a in lo12 else None; p=[x.strip() for x in o.split(',')] if o else []
        mm=re.fullmatch(r'(-?\d+)\((\w+)\)',p[1]) if len(p)==2 else None
        dst=p[0] if p else None
        if mn=='lui' and ra is not None and len(p)==2:
            luiv[dst]=int(p[1],0)<<12
        newG=newF=False
        if mn=='lw' and mm:
            if pend==a and int(mm[1])==0: newG=True
            elif ra is not None and mm[2] in luiv and luiv[mm[2]]+int(mm[1])==ra: newG=True
            elif mm[2] in G and int(mm[1])==field: newF=True
        if pend==a: pend=None
        if mn in ('sw','sh','sb') and mm:
            if mm[2] in F: out.append('%s store via field value at +%s'%(a,mm[1]))
            if p[0] in F: out.append('%s stores the field value to %s'%(a,p[1]))
            if p[0] in G: out.append('%s stores the object pointer to %s'%(a,p[1]))
            continue
        if mn in ('jal','jalr') or (mn=='auipc' and False):
            gargs=[r for r in ['a0','a1','a2','a3','a4','a5','a6','a7'] if r in G]
            if gargs: out.append('%s call with the object pointer in %s (%s)'%(a,','.join(gargs),o))
            args=[r for r in ['a0','a1','a2','a3','a4','a5','a6','a7'] if r in F]
            if args: out.append('%s call with field value in %s (%s)'%(a,','.join(args),o))
            for r in ['ra','a0','a1','a2','a3','a4','a5','a6','a7','t0','t1','t2','t3','t4','t5','t6']: G.discard(r); F.discard(r); luiv.pop(r,None)
            continue
        if mn in ('mv',) and len(p)==2:
            if p[1] in F: F.add(dst); G.discard(dst); continue
            if p[1] in G: G.add(dst); F.discard(dst); continue
        if mn=='addi' and len(p)==3 and p[1] in F:
            F.discard(dst); out.append('%s field value + %s into %s'%(a,p[2],dst)); continue
        if dst and not mn.startswith(('b','j','s')) or mn in ('sub','slli','srli','srai','sltu','slt','seqz','snez','sll','srl','sra'):
            if dst: G.discard(dst); F.discard(dst); luiv.pop(dst,None) if mn!='lui' else None
        if newG: G.add(dst)
        if newF: F.add(dst)
    if out: hits[f]=out
for f,o in hits.items(): print(f, '; '.join(o))
print('# functions with uses:', len(hits))
