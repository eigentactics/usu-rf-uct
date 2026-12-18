# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 14 (infeasible-review-14); shipped unchanged otherwise.
import re,sys,collections
# usage: a1check.py file.dis FUNC SITE_HEX [FUNC SITE_HEX ...]
# Backward walk over CFG predecessors from the call site; report every reaching definition of a1.
hdr=re.compile(r'^([0-9a-f]+) <(.+)>:$'); insn=re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
funcs=collections.OrderedDict(); cur=None
for line in open(sys.argv[1]):
    s=line.rstrip('\n'); m=hdr.match(s.strip())
    if s.startswith('Disassembly of section'): cur=None; continue
    if m:
        n=m.group(2)
        if n.startswith('.L') and cur: continue
        cur=n; funcs.setdefault(cur,[]); continue
    m=insn.match(s)
    if m and cur:
        a,op,args=m.groups(); tgt=None
        t=re.search(r'\b([0-9a-f]+) <',args)
        if t and (op.startswith('b') or op in('j','c.j')): tgt=int(t.group(1),16)
        args=args.split('#')[0].split('<')[0].strip()
        funcs[cur].append((int(a,16),op,[x.strip() for x in args.split(',')] if args else [],tgt))
def check(fn,site):
    ins=funcs[fn]; idx={a:i for i,(a,_,_,_) in enumerate(ins)}
    preds=collections.defaultdict(set)
    for i,(a,op,x,tgt) in enumerate(ins):
        term= op in('ret','j','c.j') or (op in('jr','c.jr')) or (op=='jalr' and x and x[0]=='zero')
        if not term and i+1<len(ins): preds[i+1].add(i)
        if tgt is not None and tgt in idx: preds[idx[tgt]].add(i)
    defs=set(); seen=set(); st=[p for p in preds[idx[site]]]
    if not st and idx[site]==0: defs.add('ENTRY(incoming a1)')
    while st:
        i=st.pop()
        if i in seen: continue
        seen.add(i); a,op,x,_=ins[i]
        if op in('jal','jalr','c.jal','c.jalr') and not (op=='jalr' and x and x[0]=='zero'):
            defs.add('CLOBBERED-by-call@%x'%a); continue
        if x and x[0]=='a1' and not op.startswith('s') and not op.startswith('b'):
            defs.add('%x: %s %s'%(a,op,','.join(x))); continue
        if i==0: defs.add('ENTRY(incoming a1)')
        st.extend(preds[i])
    return defs
args=sys.argv[2:]
for k in range(0,len(args),2):
    fn,site=args[k],int(args[k+1],16)
    d=check(fn,site); ok=all(re.search(r'li a1,1$',x) for x in d) and d
    print(fn,hex(site),'PASS' if ok else 'FLAG',sorted(d),sep='\t')
