# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import json,sys,collections,re
g=json.load(open(sys.argv[1])); R=set(l.split()[1] if l.startswith('ROOT') else l.split()[0] for l in open(sys.argv[2]))
pat=re.compile(sys.argv[3])
fw=collections.defaultdict(set)
for callee,cs in g['calls'].items():
    for c in cs: fw[c].add(callee)
for s in sorted(g['defs']):
    if not pat.match(s): continue
    prev={s:None}; q=collections.deque([s]); hit=None
    while q:
        n=q.popleft()
        if n in R: hit=n; break
        for m in sorted(fw[n]):
            if m not in prev: prev[m]=n; q.append(m)
    if hit:
        p=[];n=hit
        while n: p.append(n); n=prev[n]
        print(s,':',' -> '.join(reversed(p)))
