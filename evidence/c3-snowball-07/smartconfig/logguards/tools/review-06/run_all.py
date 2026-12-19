# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 06 (infeasible-review-06); shipped unchanged otherwise.
import sys, json, collections
sys.path.insert(0, sys.argv[1])
import bslice
m = {}
for l in open('fn2obj.txt'):
    n, o = l.split(); m[n] = o
sites = json.load(open('../blind/sites-neutral.json'))
want = {(s['body'], int(s['site'], 16)): s for s in sites}
# all beqz/bnez in all functions
allrows = []
errs = []
for n, o in sorted(m.items()):
    try:
        f = bslice.get_func(o, n)
    except Exception as e:
        errs.append((n, repr(e))); continue
    for i in f.ins:
        if i.mn in ('beqz', 'bnez'):
            v, r, arm, why = bslice.check_site(f, i.pc)
            allrows.append((n, i.pc, i.text, v, r, arm, why, (n, i.pc) in want))
print('errors', errs)
with open('all-branches.tsv', 'w') as fh:
    for row in allrows:
        fh.write('\t'.join([row[0], hex(row[1]), row[2], row[3], str(row[4]), str(row[5]), str(row[7]), row[6]]) + '\n')
c = collections.Counter((r[3], r[7]) for r in allrows)
print(c)
# blind set
found = {(r[0], r[1]) for r in allrows}
print('missing blind sites', [k for k in want if k not in found])
for r in allrows:
    if r[7]:
        t = want[(r[0], r[1])]['test']
        if t.split()[0] != r[2].split()[0] or t.split()[1].split(',')[0] != r[4]:
            print('TEST MISMATCH', r[0], hex(r[1]), t, r[2])
