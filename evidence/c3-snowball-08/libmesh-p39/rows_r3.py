#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Row R3 of PROOF-P39.md: where the frame-address slots of esp_mesh_scan_done/_vote are, and every call in
mesh_parent_insert_candidate (a0) and scan_result_print (a1) that passes an address derived from that
argument, with the callee's unknown-offset reads. Uses p39flow's analysis (same inputs as run.sh).
    python3 rows_r3.py LSTDIR"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p39flow as P
fns, bymem, glob, _ = P.load(sys.argv[1], ['libmesh', 'libnet80211', 'libpp', 'libcore', 'libespnow', 'libsmartconfig', 'libwapi'])
A = P.Analyzer(fns, bymem, glob, json.load(open(HERE + '/osi_arity.json')),
               json.load(open(HERE + '/../libnet80211/pointsto/ext/ext_table.json'))['functions'], {('_queue_recv', 1): 184},
               {('_queue_send_to_back', 1): 184, ('_queue_send_to_front', 1): 184})
seen, q = set(), [glob['mesh_nwk_task_main'][0]]
while q:
    f = q.pop()
    if id(f) in seen: continue
    seen.add(id(f))
    for ad, rl in f.rel.items():
        for t, sym in rl:
            if t in ('R_RISCV_CALL', 'R_RISCV_JAL') and not sym.startswith('.L'):
                g = A.resolve(f, sym)
                if g is not None: q.append(g)
P.solve(A, [f for f in fns if id(f) in seen], lambda m: None)
for n in ['esp_mesh_scan_done', 'esp_mesh_scan_done_vote']:
    for fl in sorted(A.SUM[id(glob[n][0])].flags):
        if fl[1] == 'PTR-IN-READ-SLOT': print('SLOT\t%s+0x%x\t%s' % (n, fl[0], fl[2]))
for n, k in [('mesh_parent_insert_candidate', 0), ('scan_result_print', 1)]:
    rec = {}; A.analyse(glob[n][0], rec)
    for (addr, desc, regs, mem) in rec['calls']:
        for r, v in regs.items():
            if any(isinstance(a, tuple) and a[0] == 'P' and a[1] == k for a in v):
                g = glob.get(desc, [None])[0]
                rr = '-' if g is None else ','.join('?:%d' % w for o, w in A.SUM[id(g)].reads[P.ARGS.index(r)] if o is None) or 'none'
                neg = [a for a in v if isinstance(a, tuple) and a[0] == 'P' and a[2] is not None and a[2] < 0]
                print('ARG\t%s+0x%x\t%s\t%s\t%s\tnegative=%s\tcallee-unknown-reads=%s' % (n, addr, desc, r, P.fmt(v)[:120], neg or 'none', rr))
