# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import re,sys,collections
sym=sys.argv[1]; res=collections.defaultdict(set)
for path in sys.argv[2:]:
    fn=None; base={}; last=None
    for l in open(path):
        m=re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:',l)
        if m: fn=m.group(1); base={}; continue
        r=re.search(r'R_RISCV_(HI20|LO12_I)\s+'+re.escape(sym)+r'(\+0x([0-9a-f]+))?$',l)
        if r and last:
            add=int(r.group(3),16) if r.group(3) else 0
            op,args=last
            if r.group(1)=='LO12_I':
                if op=='lw': res[fn].add(('direct',add+int(re.match(r'(-?\d+)',args[1]).group(1))-0)) if False else res[fn].add(('direct',add))
                else: base[args[0]]=add
            continue
        m=re.match(r'\s+[0-9a-f]+:\s+(\S+)\s+([^#]*)',l)
        if not m: continue
        op=m.group(1); args=[a.strip() for a in m.group(2).split(',')]
        last=(op,args)
        if op=='lw' and len(args)==2:
            q=re.match(r'(-?\d+)\((\w+)\)',args[1])
            if q and q.group(2) in base: res[fn].add(('idx',base[q.group(2)]+int(q.group(1))))
            if args[0] in base: base.pop(args[0])
        elif op=='addi' and len(args)==3 and args[1] in base: base[args[0]]=base[args[1]]+int(args[2])
        elif args and args[0] in base and op not in('sw','sb','sh','beq','bne','beqz','bnez','blt','bge','bltu','bgeu','j','jr','jalr'):
            base.pop(args[0])
for f in sorted(res): print(f, sorted(o for k,o in res[f]))
