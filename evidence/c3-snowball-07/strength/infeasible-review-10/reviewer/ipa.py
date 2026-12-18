#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 10 (infeasible-review-10); shipped unchanged otherwise.
"""Interprocedural driver: follow tagged pointer arguments into callees.
Usage: ipa.py SEEDS.json OUT.json   (seeds: list of [funcname, {reg: off}])"""
import json, os, re, subprocess, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpmflow as G

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ar')
# index defined functions: name -> (obj, section, value)
IDX = {}
for obj in sorted(glob.glob(ROOT + '/*/*.o')) + [p for p in os.environ.get('IPA_EXTRA', '').split(':') if p]:
    out = subprocess.run(['riscv32-esp-elf-objdump', '-t', obj], capture_output=True, text=True).stdout
    for ln in out.splitlines():
        f = ln.split()
        if len(f) >= 6 and f[2] == 'F' and f[1] in ('g', 'l', 'w') or (len(f) >= 6 and 'F' in f[1:3]):
            name, sec, val = f[-1], f[-3], int(f[0], 16)
            IDX.setdefault(name, []).append((obj, sec, val))
CACHE = {}

def secs(obj):
    if obj not in CACHE:
        CACHE[obj] = G.parse(obj)
    return CACHE[obj]

LIB = {'memset', 'memcpy', 'memcmp', 'memmove', '__umoddi3', '__udivdi3', '__floatunsisf', 'wifi_log', 'wifi_gpio_debug'}
seeds = json.load(open(sys.argv[1]))
work = [(f, tuple(sorted(e.items()))) for f, e in seeds]
done = set()
report = []
while work:
    f, e = work.pop()
    if (f, e) in done:
        continue
    done.add((f, e))
    if f in LIB or f not in IDX:
        report.append(dict(func=f, entry=dict(e), status='LIBRARY/UNDEFINED-check-manually' if f not in LIB else 'LIBRARY'))
        continue
    for obj, sec, val in IDX[f]:
        S = secs(obj)
        if sec not in S:
            report.append(dict(func=f, entry=dict(e), status='nosec ' + sec)); continue
        fnd = set()
        G.analyse(sec, S[sec], set(), 0x1d4, 1, fnd, entry=dict(e), start=val)
        items = [dict(kind=k, sec=s, addr=hex(a), detail=d) for k, s, a, d in sorted(fnd, key=lambda x: (x[2], x[0])) if not s.endswith('#unreached') and k != 'UNREACHED']
        report.append(dict(func=f, obj=os.path.relpath(obj, ROOT) if obj.startswith(ROOT) else obj, entry=dict(e), findings=items))
        for it in items:
            if it['kind'] == 'ESCAPE_ARG':
                m = re.match(r'(call|tail) (\S+) (a\d)=\[(.*)\]$', it['detail'])
                if m and not m.group(2).startswith('indirect'):
                    offs = re.findall(r"\('P', (-?\d+|'\?')\)", m.group(4))
                    for o in offs:
                        o = o if o == "'?'" else int(o)
                        work.append((m.group(2), ((m.group(3), o if o != "'?'" else '?'),)))
json.dump(report, open(sys.argv[2], 'w'), indent=1)
for r in report:
    fs = r.get('findings')
    if fs is None:
        print('%-45s %s %s' % (r['func'], r['entry'], r['status']))
        continue
    print('== %s %s %s' % (r['func'], r['obj'], r['entry']))
    for it in fs:
        print('   %-11s %6s %s' % (it['kind'], it['addr'], it['detail']))
