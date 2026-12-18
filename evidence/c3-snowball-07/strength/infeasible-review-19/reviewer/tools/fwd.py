#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 19 (infeasible-review-19); shipped unchanged otherwise.
"""Forward closure over direct CALL relocations (and tail calls) from given roots.
Prints indirect-call-free closure plus which members reference g_osi_funcs_p / do indirect calls (by symbol refs).
Usage: fwd.py ROOT1,ROOT2 [--stop F,..] [--find F,..]"""
import json, os, sys
R = json.load(open(os.environ.get('RCG_DB', os.path.expanduser('~/scratch/infeasible-review-19/reviewer/rcg.json'))))
CALLT = ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL')
out = {}
refs_by = {}
for sym, lst in R.items():
    for obj, fn, typ, sec in lst:
        if typ in CALLT:
            out.setdefault(fn, set()).add(sym)
        refs_by.setdefault(fn, set()).add(sym)
roots = sys.argv[1].split(',')
stop = set(sys.argv[sys.argv.index('--stop') + 1].split(',')) if '--stop' in sys.argv else set()
find = set(sys.argv[sys.argv.index('--find') + 1].split(',')) if '--find' in sys.argv else set()
seen = {r: None for r in roots}
work = list(roots)
while work:
    f = work.pop()
    if f in stop: continue
    for c in sorted(out.get(f, ())):
        if c not in seen:
            seen[c] = f; work.append(c)
def path(x):
    p = [x]
    while seen.get(p[-1]):
        p.append(seen[p[-1]])
    return ' <- '.join(p)
print('CLOSURE', len(seen))
for f in sorted(find):
    print('FOUND' if f in seen else 'absent', f, path(f) if f in seen else '')
if '--list' in sys.argv:
    for f in sorted(seen):
        osi = 'g_osi_funcs_p' in refs_by.get(f, ())
        print('  ', f, '[osi]' if osi else '')
