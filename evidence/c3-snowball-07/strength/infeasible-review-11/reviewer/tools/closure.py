#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 11 (infeasible-review-11); shipped unchanged otherwise.
"""Ancestor closure of target functions over direct CALL edges.
Reports frontier: (a) functions whose address is taken (non-CALL reloc) with the referencing site,
(b) functions with no in-archive references at all (called from IDF source/ROM/linker only).
Usage: closure.py T1,T2,... [--stop F1,F2]"""
import json, sys, os
R = json.load(open(os.environ.get('RCG_DB', os.path.expanduser('~/scratch/infeasible-review-11/reviewer/rcg.json'))))
targets = sys.argv[1].split(',')
stop = set(sys.argv[sys.argv.index('--stop') + 1].split(',')) if '--stop' in sys.argv else set()
CALLT = ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL')
anc = {}
work = list(targets)
seen = set(targets)
addr = {}
noref = []
while work:
    f = work.pop()
    refs = R.get(f, [])
    callers = [r for r in refs if r[2] in CALLT]
    others = [r for r in refs if r[2] not in CALLT and r[2] not in ('R_RISCV_LO12_I','R_RISCV_LO12_S')]
    if others:
        addr[f] = sorted(set((r[1], r[2], r[0]) for r in others))
    if not refs:
        noref.append(f)
    if f in stop:
        continue
    for r in callers:
        c = r[1]
        anc.setdefault(f, set()).add(c)
        if c not in seen:
            seen.add(c); work.append(c)
print('ANCESTORS', len(seen))
print('== address-taken frontier')
for f in sorted(addr):
    for site in addr[f]:
        print('ADDR %-45s by %-40s %s %s' % (f, site[0], site[1], site[2]))
print('== no in-archive refs (entry from IDF source / ROM / linker)')
for f in sorted(noref):
    print('NOREF', f)
json.dump(sorted(seen), open(os.path.expanduser('~/scratch/infeasible-review-11/reviewer/closure-last.json'), 'w'))
