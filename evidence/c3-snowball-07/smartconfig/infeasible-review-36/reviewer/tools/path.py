#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import json,sys,collections
g=json.load(open(sys.argv[1])); src=sys.argv[2]; targets=set(sys.argv[3].split(','))
extra=[e.split('>') for e in sys.argv[4].split(',')] if len(sys.argv)>4 and sys.argv[4] else []
fw=collections.defaultdict(set)
for callee,cs in g['calls'].items():
    for c in cs: fw[c].add(callee)
for a,b in extra: fw[a].add(b)
avoid=set(sys.argv[5].split(',')) if len(sys.argv)>5 else set()
prev={src:None}; q=collections.deque([src])
while q:
    n=q.popleft()
    if n in targets:
        p=[];
        while n: p.append(n); n=prev[n]
        print(' -> '.join(reversed(p))); break
    for m in sorted(fw[n]):
        if m not in prev and m not in avoid: prev[m]=n; q.append(m)
else: print('no path')
