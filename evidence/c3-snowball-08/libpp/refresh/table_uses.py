#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""(gpm-close, 2026-12-22) Uses of a heap-table pointer loaded from a global (CFG may-analysis per function).
   python3 -I table_uses.py LISTING(objdump -dr) SYM
T = a register holding the value loaded from SYM (lw rd,LO12(SYM)); mv/addi from T give T; any other
write to a register kills it; calls clobber a0-a7,t0-t6,ra. Reports: stores through T (STORE-THROUGH),
stores of T (STORES-T), T in a0-a7 at a call (CALL-with-T), T at return in a0 (RET-T)."""
import re,sys
from collections import defaultdict
sym=sys.argv[2]
cur=None; out={}
for line in open(sys.argv[1]):
    m=re.match(r'^([0-9a-f]+) <([^>]+)>:$',line)
    if m and not m.group(2).startswith('.L'): cur=m.group(2); out[cur]=[]; continue
    if cur is None or m: continue
    m=re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)',line)
    if m:
        if out[cur]: out[cur][-1][3].append((m.group(2),m.group(3)))
        continue
    m=re.match(r'^\s+([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*([^#]*)',line)
    if m: out[cur].append([int(m.group(1),16),m.group(2),m.group(3).strip(),[]])
def tgt(a):
    m=re.search(r'([0-9a-f]+)\s*(<|$)',a.split(',')[-1].strip())
    return int(m.group(1),16)
CLOB={'a%d'%i for i in range(8)}|{'t%d'%i for i in range(7)}|{'ra'}
AR=['a%d'%i for i in range(8)]
BR=('beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu')
for fn,ins in out.items():
    if not any(s==sym for i in ins for _,s in i[3]): continue
    idx={x[0]:k for k,x in enumerate(ins)}
    IN=defaultdict(frozenset); work=[0]; hits=set(); seen=set()
    while work:
        k=work.pop()
        o,op,a,rel=ins[k]; T=set(IN[k])
        t=[x for x in re.split(r'[,()\s]+',a) if x]
        succ=[k+1] if k+1<len(ins) else []
        call=op in('jalr','c.jalr') or (op=='auipc' and any(r=='R_RISCV_CALL' for r,_ in rel))
        if op in('sw','sh','sb','c.sw'):
            if t[2] in T: hits.add((o,'STORE-THROUGH',a))
            if t[0] in T: hits.add((o,'STORES-T',a))
        elif op in BR or op.startswith('c.b'):
            tg=tgt(a); succ=[k+1, idx[tg]] if tg in idx else [k+1]
        elif op in('j','c.j'):
            tg=tgt(a)
            succ=[idx[tg]] if tg in idx else []
            if tg not in idx:
                p=[r for r in AR if r in T]
                if p: hits.add((o,'CALL-with-T(tail) %s'%p,a))
        elif op in('ret',) or (op in('jr','c.jr') and t and t[0]=='ra'):
            if 'a0' in T: hits.add((o,'RET-T',a))
            succ=[]
        elif op in('jr','c.jr'):
            p=[r for r in AR if r in T]
            if p: hits.add((o,'CALL-with-T(tail) %s'%p,a))
            succ=[]
        elif call:
            p=[r for r in AR if r in T]
            if p: hits.add((o,'CALL-with-T %s'%p,a))
            if op=='auipc': succ=[k+2] if k+2<len(ins) else []
            T-=CLOB
        elif t:
            rd=t[0]
            if any(s==sym and r=='R_RISCV_LO12_I' for r,s in rel) and op in('lw','c.lw'): T.add(rd)
            elif op in('mv','c.mv') and len(t)>1 and t[1] in T: T.add(rd)
            elif op in('addi','c.addi') and len(t)==3 and t[1] in T: T.add(rd); hits.add((o,'derived',a))
            else: T.discard(rd)
        for s in succ:
            n=IN[s]|frozenset(T)
            if n!=IN[s] or s not in seen:
                IN[s]=n; seen.add(s); work.append(s)
    print(fn, sorted((hex(o),w,a) for o,w,a in hits))
