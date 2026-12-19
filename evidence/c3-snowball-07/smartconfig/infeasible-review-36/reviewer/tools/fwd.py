# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
import json,sys,collections
g=json.load(open(sys.argv[1])); R=set(l.split()[1] if l.startswith('ROOT') else l.split()[0] for l in open(sys.argv[2]))
fw=collections.defaultdict(set)
for callee,cs in g['calls'].items():
    for c in cs: fw[c].add(callee)
for s in sys.argv[3].split(','):
    seen=set();st=[s]
    while st:
        n=st.pop()
        if n in seen: continue
        seen.add(n); st+=list(fw[n])
    print(s,'closure',len(seen),'hits R:',sorted(seen&R)[:20])
