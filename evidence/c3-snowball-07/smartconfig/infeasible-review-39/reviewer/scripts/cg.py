# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import re,sys,glob,collections
# parse objdump -dr outputs; edges: caller -> callee via CALL, and address-taken refs
calls=collections.defaultdict(set); addr=collections.defaultdict(set); defs={}
for f in sys.argv[1:]:
    cur=None
    for line in open(f):
        m=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
        if m and not m.group(1).startswith('.L'):
            cur=m.group(1); defs[cur]=f; continue
        m=re.search(r'R_RISCV_(CALL|CALL_PLT|JAL)\s+(\S+)',line)
        if m and cur: calls[cur].add(m.group(2)); continue
        m=re.search(r'R_RISCV_(HI20|PCREL_HI20|32)\s+(\S+)',line)
        if m and cur: addr[cur].add(m.group(2))
rev=collections.defaultdict(set)
for a,bs in calls.items():
    for b in bs: rev[b].add(('call',a))
for a,bs in addr.items():
    for b in bs:
        if b in defs: rev[b].add(('addr',a))
import json
json.dump({'defs':defs,'rev':{k:sorted(v) for k,v in rev.items()}},open(sys.stdout.fileno(),'w'),indent=0)
