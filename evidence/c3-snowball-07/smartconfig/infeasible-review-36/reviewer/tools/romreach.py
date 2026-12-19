# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Forward reach in ROM from a start fn: direct jal/j/tail to ROM fns + pp_wdev_funcs slot loads (mapped via slots file) + other ROM fn-pointer tables noted."""
import re,sys,collections
dis=sys.argv[1]; slots={int(l.split()[0]):l.split()[1] for l in open(sys.argv[2]) if l.split()[1][0]!='('}
start=sys.argv[3]
fns=collections.defaultdict(list); fn=None
for l in open(dis):
    m=re.match(r'^([0-9a-f]+) <(\S+)>:',l)
    if m: fn=m.group(2); continue
    if fn: fns[fn].append(l)
def edges(f):
    out=set(); regs=set(); other=set()
    for l in fns.get(f,[]):
        m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s+([^#]*)(#.*)?',l)
        if not m: continue
        op,args,cm=m.group(2),m.group(3).strip(),m.group(4) or ''
        mm=re.search(r'<([^+>]+)>',l)
        if op in('jal','j','tail','call') and mm and mm.group(1)!=f: out.add(mm.group(1))
        a=[x.strip() for x in args.split(',')]
        if op=='lw' and 'pp_wdev_funcs' in cm: regs.add(a[0]); continue
        if op=='lw' and len(a)==2:
            q=re.match(r'(-?\d+)\((\w+)\)',a[1])
            if q and q.group(2) in regs:
                o=int(q.group(1)); out.add('SLOT%d:%s'%(o,slots.get(o,'?')))
        if op=='jalr': other.add('JALR')
    return out,other
seen=set(); st=[start]; 
while st:
    f=st.pop()
    if f in seen: continue
    seen.add(f); e,o=edges(f)
    print(f,'->',' '.join(sorted(e)),' '.join(o))
    for x in e:
        if not x.startswith('SLOT') and x in fns: st.append(x)
