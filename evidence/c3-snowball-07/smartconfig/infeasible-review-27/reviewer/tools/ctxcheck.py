# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reverse call/address-taken graph from writer functions to roots.
A root is acceptable (wifi-task-only) iff every reference to it is an address-taken
reference inside a function that calls esp_wifi_ipc_internal (the IPC dispatcher).
Direct CALL edges are followed upward. Usage: ctxcheck.py DISDIR writer1,writer2,..."""
import re,sys,glob,os
refs={}  # target -> list of (fromfn, kind, file)
fncalls={} # fn -> set of called symbols
for path in glob.glob(os.path.join(sys.argv[1],'*.dis')):
    fn=None
    for l in open(path):
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:$',l)
        if m and not m.group(1).startswith('.'): fn=m.group(1); continue
        r=re.search(r'R_RISCV_(CALL|CALL_PLT|HI20|LO12_I|LO12_S|JAL)\t([^\s+]+)',l)
        if r and fn:
            kind='call' if r.group(1) in ('CALL','CALL_PLT','JAL') else 'addr'
            refs.setdefault(r.group(2),[]).append((fn,kind,os.path.basename(path)))
            if kind=='call': fncalls.setdefault(fn,set()).add(r.group(2))
writers=sys.argv[2].split(',')
seen=set(); bad=[]; ok=[]
def walk(f,chain):
    if f in seen: return
    seen.add(f)
    rs=[x for x in refs.get(f,[]) if x[0]!=f]
    if not rs:
        bad.append((chain,'ROOT with no in-archive references (public/global entry or external caller)')); return
    for (src,kind,file) in rs:
        if kind=='call': walk(src,chain+[src])
        else:
            if 'esp_wifi_ipc_internal' in fncalls.get(src,()):
                ok.append(chain+[src+' (address passed to esp_wifi_ipc_internal)'])
            else:
                bad.append((chain+[src],'ADDRESS-TAKEN outside an IPC dispatcher (timer/callback/table?)'))
for w in writers:
    seen.clear(); walk(w,[w])
for c in ok: print('IPC-ONLY  :',' <- '.join(c))
for c,why in bad: print('FLAG      :',' <- '.join(c),'::',why)
