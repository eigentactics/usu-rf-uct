#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Reverse reachability to targets, with explicit indirect edges (caller->callee) added.
Prints every function in the reverse closure with its address-takers, marking roots."""
import json,sys
g=json.load(open(sys.argv[1])); targets=sys.argv[2].split(',')
extra=[e.split('>') for e in sys.argv[3].split(',')] if len(sys.argv)>3 and sys.argv[3] else []
calls={k:set(v) for k,v in g['calls'].items()}
for a,b in extra: calls.setdefault(b,set()).add(a)
seen=set(targets); st=list(targets)
while st:
    n=st.pop()
    for c in calls.get(n,()):
        if c not in seen: seen.add(c); st.append(c)
for n in sorted(seen):
    c=sorted(calls.get(n,())); a=g['addr'].get(n,[])
    tag='ROOT' if not c else '    '
    print(tag,n,'| callers:',','.join(c)[:200],'| addr:',','.join(a)[:300])
