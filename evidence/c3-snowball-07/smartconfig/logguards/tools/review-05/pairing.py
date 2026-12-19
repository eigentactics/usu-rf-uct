#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 05 (infeasible-review-05); shipped unchanged otherwise.
"""For each class A site, find B sites (anywhere in the body) whose +332 base comes from the same
g_osi_funcs_p load(s); report whether such a B site is in the one-way batch (i.e. was reached)."""
import json, os, sys, collections, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rd
mdir, sites_json, cls_tsv = sys.argv[1:4]
funcs = {}
for f in os.listdir(mdir):
    import subprocess
    for l in subprocess.run(['riscv32-esp-elf-nm', os.path.join(mdir, f)], capture_output=True, text=True).stdout.splitlines():
        p = l.split()
        if len(p) == 3 and p[1] in 'tT': funcs[p[2]] = os.path.join(mdir, f)
batch = {(x['body'], x['site']) for x in json.load(open(sites_json))}
rows = [r for r in csv.DictReader(open(cls_tsv), delimiter='\t')]
def loads_of(ins, IN, a, reg, seen=None):
    """addresses of g_osi lw defs reaching reg at a through mv chains"""
    out = set()
    for kind, da in IN[a].get(reg, ()):
        if kind != 'DEF': continue
        i = ins[da]
        if i['mn'] == 'mv': out |= loads_of(ins, IN, da, i['opsl'][1])
        elif i['mn'] == 'lw' and ('R_RISCV_LO12_I', rd.SYM) in i['rel']: out.add(da)
        elif i['mn'] == 'lw' and i['opsl'][1].startswith('332('): out |= {('B', x) for x in loads_of(ins, IN, da, i['opsl'][1][4:-1])}
    return out
res = collections.Counter(); unpaired = []
for body in sorted({r['body'] for r in rows}):
    ins, IN, *_ = rd.analyse(funcs[body], body)
    A = {}; B = collections.defaultdict(list)
    for a, i in ins.items():
        reg, _ = rd.site_reg(i)
        if not reg or a not in IN: continue
        L = loads_of(ins, IN, a, reg)
        if L and all(not isinstance(x, tuple) for x in L): A[a] = L
        elif L and all(isinstance(x, tuple) for x in L):
            for _, x in L: B[x].append(a)
    for r in rows:
        if r['body'] != body or r['class'] != 'A': continue
        a = int(r['site'], 16)
        bs = sorted({b for x in A[a] for b in B.get(x, [])})
        inb = [b for b in bs if (body, hex(b)) in batch]
        if inb: res['paired B site in batch (reached)'] += 1
        else: res['no reached paired B'] += 1; unpaired.append((body, r['site'], r['null_arm'], [hex(b) for b in bs]))
print(dict(res))
for u in unpaired: print(*u)
