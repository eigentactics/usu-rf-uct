# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import json,sys,collections
g=json.load(open(sys.argv[1])); src=sys.argv[2]; depth=int(sys.argv[3])
fw=collections.defaultdict(set)
for callee,cs in g['calls'].items():
    for c in cs: fw[c].add(callee)
ad=collections.defaultdict(set)
for s,us in g['addr'].items():
    for u in us: ad[u].add(s)
seen=set(); fr=[src]
for d in range(depth):
    nf=[]
    for n in fr:
        if n in seen: continue
        seen.add(n); print(d,n,'calls:',sorted(fw[n]),'takes-addr-of(funcs):',sorted(x for x in ad[n] if x in g['defs']))
        nf+=list(fw[n])
    fr=nf
