# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
import pickle,sys,collections
E_=pickle.load(open('cg.pickle','rb'))
fwd=collections.defaultdict(set)
for t,es in E_.items():
    for k,s,o in es:
        if k=='call': fwd[s].add(t)
src=sys.argv[1]; tg=set(sys.argv[2].split(','))
prev={src:None}; q=collections.deque([src])
while q:
    x=q.popleft()
    if x in tg:
        p=[]
        while x: p.append(x); x=prev[x]
        print(' -> '.join(reversed(p))); break
    for y in sorted(fwd.get(x,())):
        if y not in prev: prev[y]=x; q.append(y)
else: print(src,': no path')
