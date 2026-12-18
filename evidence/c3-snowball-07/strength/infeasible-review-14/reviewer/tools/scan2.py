# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 14 (infeasible-review-14); shipped unchanged otherwise.
import re,sys,collections
# flow-insensitive per-function scan. A "base" register is any register ever given lui 0x3fce0 (or 0x3fcdf/0x3fce0 combos) in the function.
# A table load is lw rX, off(base) with lui_val+off == 0x3fcdf958, or lw rX,0(r) where r = full address (lui+addi).
TGT=0x3fcdf958
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$'); insn=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
funcs=collections.OrderedDict(); cur=None
for line in open(sys.argv[1]):
    m=hdr.match(line.strip())
    if m: cur=m.group(2); funcs[cur]=[]; continue
    m=insn.match(line)
    if m and cur:
        a,op,args=m.groups(); args=args.split('#')[0].strip()
        funcs[cur].append((a,op,[x.strip() for x in args.split(',')] if args else []))
mem=re.compile(r'(-?\d+)\((\w+)\)')
for fn,ins in funcs.items():
    luis=collections.defaultdict(set); full=set()
    for a,op,x in ins:
        if op in('lui','c.lui'): luis[x[0]].add((int(x[1],16)<<12)&0xffffffff)
    for a,op,x in ins:
        if op in('addi',) and len(x)==3 and x[1] in luis:
            for v in luis[x[1]]:
                if (v+int(x[2]))&0xffffffff==TGT: full.add(x[0]); print(fn,a,'ADDR-OF table in',x[0],sep='\t')
    tregs=set(); sites=[]
    for a,op,x in ins:
        if op in('lw','c.lw') and len(x)==2:
            mm=mem.match(x[1]); off=int(mm.group(1)); b=mm.group(2)
            if any(((v+off)&0xffffffff)==TGT for v in luis.get(b,())) or (b in full and off==0):
                tregs.add(x[0]); sites.append(a); print(fn,a,'TABLE-LOAD into',x[0],sep='\t')
    if not tregs: continue
    for a,op,x in ins:
        for arg in x:
            mm=mem.match(arg)
            if mm and mm.group(2) in tregs:
                print(fn,a,'USE',op,','.join(x),sep='\t')
        if op in('addi','mv','add','c.mv','c.add','c.addi','sw','c.sw') and len(x)>=2 and any(r in tregs for r in x[1:] if not mem.match(r)) :
            print(fn,a,'DERIVE/ESCAPE',op,','.join(x),sep='\t')
        if op in('sw','c.sw') and x[0] in tregs:
            print(fn,a,'STORE-of-treg?',op,','.join(x),sep='\t')
