#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
"""Reverse closure from targets; print frontier needing context classification.
Stops at: ppTask; functions whose address is taken by a function that also calls
ieee80211_ioctl/esp_wifi_ipc_internal (ioctl-posted *_process; still printed as STOP-IOCTL);
timer-table data refs (STOP-TABLE)."""
import pickle,sys,collections
E_=pickle.load(open('cg.pickle','rb'))
calls_of=collections.defaultdict(set)
for t,es in E_.items():
    for k,s,o in es:
        if k=='call': calls_of[s].add(t)
POST={'ieee80211_ioctl','esp_wifi_ipc_internal'}
targets=sys.argv[1:]
seen=set(targets); q=list(targets); out=collections.defaultdict(set)
while q:
    t=q.pop()
    if t=='ppTask': out['STOP-ppTask'].add(t); continue
    es=E_.get(t,())
    if not es: out['ROOT-noref'].add(t)
    for k,s,o in es:
        if k=='data':
            out['DATA'].add(f'{t} <- {s} [{o}]'); continue
        if k=='ref':
            if calls_of.get(s,set()) & POST:
                out['STOP-IOCTL'].add(f'{t} <- {s}'); continue
            out['REF'].add(f'{t} <- {s} [{o}]')
        if s not in seen:
            seen.add(s); q.append(s)
for k in sorted(out):
    print('##',k,len(out[k]))
    for x in sorted(out[k]): print('  ',x)
print('## closure size',len(seen))
