# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Derived from infeasible-review-14 tools/scan3.py: also starts from an explicit list of table loads
# (env STARTS = tableloads.py output; TABLE rows and ppTask's hoisted-base rows).
import re,sys,collections
# Per table-load site, forward CFG walk tracking registers/stack slots that hold (table+off).
# Reports every memory use through such a register (slot = off+disp), every derivation we can't model, every escape.
TGT=0x3fcdf958
import os
STARTS={(l.split('\t')[0],int(l.split('\t')[1],16)) for l in open(os.environ['STARTS']) if l.split('\t')[4].strip() in ('TABLE',) or 'ENTRY:s' in l.split('\t')[3]}
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$'); insn=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
mem=re.compile(r'^(-?\d+)\((\w+)\)$')
CALLER=set('ra t0 t1 t2 a0 a1 a2 a3 a4 a5 a6 a7 t3 t4 t5 t6'.split())
funcs=collections.OrderedDict(); cur=None
for line in open(sys.argv[1]):
    s=line.rstrip('\n'); m=hdr.match(s.strip())
    if m: cur=m.group(2); funcs[cur]=[]; continue
    m=insn.match(s)
    if m and cur:
        a,op,args=m.groups(); tgt=None
        t=re.search(r'\b([0-9a-f]+) <',args)
        if t and (op.startswith('b') or op in('j','jal','c.j','c.jal')): tgt=int(t.group(1),16)
        args=args.split('#')[0].split('<')[0].strip()
        funcs[cur].append((int(a,16),op,[x.strip() for x in args.split(',')] if args else [],tgt))
def run(fn,ins,report):
    idx={a:i for i,(a,_,_,_) in enumerate(ins)}
    luis=collections.defaultdict(set)
    for a,op,x,_ in ins:
        if op in('lui','c.lui'): luis[x[0]].add((int(x[1],16)<<12)&0xffffffff)
    for i,(a,op,x,_) in enumerate(ins):
        if op in('lw','c.lw') and len(x)==2 and mem.match(x[1]):
            mm=mem.match(x[1]); off=int(mm.group(1)); b=mm.group(2)
            if any(((v+off)&0xffffffff)==TGT for v in luis.get(b,())) or (fn,a) in STARTS:
                walk(fn,ins,idx,i,x[0],report)
def walk(fn,ins,idx,i0,reg,report):
    seen=set(); work=[(i0+1,frozenset({(reg,0)}),frozenset())]
    while work:
        i,st,stk=work.pop()
        key=(i,st,stk)
        if key in seen or i>=len(ins) or not st and not stk: continue
        seen.add(key)
        a,op,x,tgt=ins[i]; regs=dict(st); slots=dict(stk)
        nxt=[i+1]
        def dst_kill(r): regs.pop(r,None)
        # memory uses
        for k,arg in enumerate(x):
            mm=mem.match(arg)
            if mm and mm.group(2) in regs:
                slot=regs[mm.group(2)]+int(mm.group(1))
                report.add((fn,hex(a),'USE %s slot=%d'%(op,slot),' '.join([op]+x)))
        if op in('sw','c.sw','c.swsp') and x[0] in regs:
            mm=mem.match(x[1])
            if mm and mm.group(2)=='sp': slots[int(mm.group(1))]=regs[x[0]]
            else: report.add((fn,hex(a),'ESCAPE-STORE',' '.join([op]+x)))
        elif op in('sw','c.sw','c.swsp'):
            mm=mem.match(x[1])
            if mm and mm.group(2)=='sp': slots.pop(int(mm.group(1)),None)
        if op in('lw','c.lw','c.lwsp'):
            mm=mem.match(x[1])
            if mm and mm.group(2)=='sp' and int(mm.group(1)) in slots: regs[x[0]]=slots[int(mm.group(1))]
            else: dst_kill(x[0])
        elif op in('addi','c.addi') and len(x)==3:
            if x[1] in regs: regs[x[0]]=regs[x[1]]+int(x[2]); report.add((fn,hex(a),'DERIVE',' '.join([op]+x)))
            else: dst_kill(x[0])
        elif op in('mv','c.mv'):
            if x[1] in regs: regs[x[0]]=regs[x[1]]
            else: dst_kill(x[0])
        elif op in('jalr','c.jalr','jal','c.jal'):
            if op in('jalr','c.jalr') and x and x[0] in regs: report.add((fn,hex(a),'CALL-THROUGH-TABLEPTR?',' '.join([op]+x)))
            for r in list(regs):
                if r in CALLER and r in ('a0','a1','a2','a3','a4','a5','a6','a7'):
                    report.add((fn,hex(a),'ARG-ESCAPE %s=%d'%(r,regs[r]),' '.join([op]+x)))
            for r in list(regs):
                if r in CALLER: del regs[r]
        elif op in('ret','jr','c.jr') :
            if op!='ret' and x and x[0]!='ra':
                for r in regs:
                    if r.startswith('a'): report.add((fn,hex(a),'TAILCALL-ARG-ESCAPE %s'%r,' '.join([op]+x)))
            nxt=[]
        elif op.startswith('b') or op in('j','c.j'):
            pass
        elif op.startswith('s') and op in('sb','sh'):
            pass
        else:
            for r in x[1:]:
                if r in regs and not mem.match(r): report.add((fn,hex(a),'OTHER-DERIVE',' '.join([op]+x)))
            if x and not mem.match(x[0]): dst_kill(x[0])
        if op in('ret',): nxt=[]
        if op in('j','c.j'): nxt=[idx[tgt]] if tgt in idx else []
        elif op.startswith('b') and tgt is not None:
            nxt=[i+1]+([idx[tgt]] if tgt in idx else [])
        if op in('jalr','c.jalr') and x and x[0]=='zero': nxt=[]
        for n in nxt: work.append((n,frozenset(regs.items()),frozenset(slots.items())))
rep=set()
for fn,ins in funcs.items(): run(fn,ins,rep)
for r in sorted(rep): print(*r,sep='\t')
