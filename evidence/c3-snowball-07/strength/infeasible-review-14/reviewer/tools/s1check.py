# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 14 (infeasible-review-14); shipped unchanged otherwise.
import re,sys,collections
# For each function: path walk; state=(s1 modified?, saved slot or None). Violations: ret/tail-jr with s1 modified and not restored.
REG=sys.argv[2] if len(sys.argv)>2 else 's1'
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$'); insn=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
mem=re.compile(r'^(-?\d+)\((\w+)\)$')
funcs=collections.OrderedDict(); cur=None
for line in open(sys.argv[1]):
    s=line.rstrip('\n'); m=hdr.match(s.strip())
    if m:
        cur=m.group(2)
        if cur.startswith('.L'): cur=list(funcs)[-1] if funcs else cur  # flash local labels continue function
        else: funcs[cur]=[]
        continue
    if s.startswith('Disassembly of section'): cur=None; continue
    m=insn.match(s)
    if m and cur is not None:
        a,op,args=m.groups(); tgt=None
        t=re.search(r'\b([0-9a-f]+) <',args)
        if t and (op.startswith('b') or op in('j','c.j')): tgt=int(t.group(1),16)
        args=args.split('#')[0].split('<')[0].strip()
        funcs[cur].append((int(a,16),op,[x.strip() for x in args.split(',')] if args else [],tgt))
WR_NONDEST=set('sw sh sb c.sw c.swsp j c.j ret jr c.jr fence ecall ebreak nop c.nop mret wfi'.split())
viol=[];writers=set()
for fn,ins in funcs.items():
    idx={a:i for i,(a,_,_,_) in enumerate(ins)}
    seen=set(); work=[(0,False,None)]
    while work:
        i,mod,slot=work.pop()
        if (i,mod,slot) in seen or i>=len(ins): continue
        seen.add((i,mod,slot))
        a,op,x,tgt=ins[i]; nxt=[i+1]
        if op in('sw','c.swsp','c.sw') and x and x[0]==REG and not mod:
            mm=mem.match(x[1]); 
            if mm and mm.group(2)=='sp': slot=int(mm.group(1))
        elif op in('lw','c.lwsp','c.lw') and x and x[0]==REG:
            mm=mem.match(x[1])
            if mm and mm.group(2)=='sp' and slot is not None and int(mm.group(1))==slot: mod=False
            else: mod=True; writers.add(fn)
        elif op not in WR_NONDEST and not op.startswith('b') and x and x[0]==REG and op not in('jalr','c.jalr','jal'):
            mod=True; writers.add(fn)
        if op=='ret' or (op in('jr','c.jr') and x and x[0]!='zero') or (op in('jalr',) and x and x[0]=='zero'):
            if mod: viol.append((fn,hex(a),op,' '.join(x)))
            nxt=[]
        if op in('j','c.j'):
            if tgt in idx: nxt=[idx[tgt]]
            else:
                nxt=[]
                if mod: viol.append((fn,hex(a),'tail-j-out',str(tgt)))
        elif op.startswith('b') and tgt is not None:
            nxt=[i+1]+([idx[tgt]] if tgt in idx else [])
        for n in nxt: work.append((n,mod,slot))
print('functions',len(funcs),'writers',len(writers),'violations',len(set(viol)),file=sys.stderr)
for v in sorted(set(viol)): print(*v,sep='\t')
