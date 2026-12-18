# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import re,sys,glob,collections
# for each function: does it use osi+236 (timer_setfn)? record function-symbol refs (LO12_I) in it
funcs=set()
import pickle
E_=pickle.load(open('cg.pickle','rb'))
allfn=set()
for t,es in E_.items():
    for k,s,o in es: allfn.add(s)
for f in glob.glob('a_*.txt'):
    cur=None; refs=collections.defaultdict(list); uses=set(); osi=collections.defaultdict(bool)
    for ln in open(f):
        p=ln.rstrip('\n').split('\t')
        if len(p)<3: continue
        fn=(p[0],p[1]); body='\t'.join(p[2:])
        if 'g_osi_funcs_p' in body: osi[fn]=True
        if re.search(r'\slw\s+\w+,236\(\w+\)',body) and osi[fn]: uses.add(fn)
        m=re.search(r'R_RISCV_LO12_I\s+([A-Za-z_]\w*)$',body)
        if m: refs[fn].append(m.group(1))
    for fn in sorted(uses):
        print(fn[0],fn[1],'::',' '.join(sorted(set(r for r in refs[fn] if r!='g_osi_funcs_p' and not r.startswith('.')))))
