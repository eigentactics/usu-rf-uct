#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Upward walk: for each node print direct callers AND address-takers, BFS to depth."""
import json, sys
g=json.load(open(sys.argv[1])); tgt=sys.argv[2]; depth=int(sys.argv[3]) if len(sys.argv)>3 else 99
stop=set(sys.argv[4].split(',')) if len(sys.argv)>4 else set()
seen=set(); frontier=[tgt]; d=0
while frontier and d<depth:
    nf=[]
    for n in frontier:
        if n in seen: continue
        seen.add(n)
        c=g['calls'].get(n,[]); a=g['addr'].get(n,[])
        print('  '*0+f'[{d}] {n}: callers={c} addr={a}')
        if n in stop: continue
        nf+= [x for x in c if x not in seen]
        nf+= [x for x in a if not x.startswith('DATA') and x not in seen]
    frontier=nf; d+=1
