#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Rows of a new globflow census that a committed census text lacked (pp-refresh, 2026-12-22).

    python3 -B missed_rows.py NEW.json COMMITTED.txt [TARGET ...] > missed.json

NEW.json is globflow.py --json (its "coverage" block); COMMITTED.txt is report.py output as
committed. Rows are compared per site (kind, archive, function, offset, callee text as report.py
groups it) and per offset: a new row counts as missed when the committed census has no row at that
site, or its rows there do not cover the new offsets. BULK rows are filtered as report.py filters
them. Rows a committed file withheld (held; counts only) show up here as missed: the caller
separates them before anything is tracked."""
import json, re, sys
from collections import defaultdict

def norm_callee(kind, text):
    if kind in ('STORE', 'INDEXED', 'BULK'):
        return text
    c = re.sub(r' a[0-7]$', '', text)
    c = re.sub(r'^(a[0-7]) via (\w+)$', r'indirect via \2', c)
    return c

def rng(s):
    a, b = s.strip('()[] ').split(',')
    f = lambda x: None if x.strip() == 'None' else int(x)
    return (f(a), f(b))

def parse_txt(path):
    """committed report.py text -> {target: {(kind, arch, fn, site, callee): [ranges]}}"""
    out = defaultdict(lambda: defaultdict(list)); tgt = None; grp = None
    for l in open(path):
        m = re.match(r'^== (\S+:\d+-\d+)\s', l)
        if m: tgt = m.group(1); continue
        if l.startswith('## ') and tgt: tgt = None if '17 archives' in l else tgt
        if tgt is None: continue
        m = re.match(r'^  (STORE|INDEXED|BULK)\s+(\S+) (\S+) (0x[0-9a-f]+) (.*) (?:off|range|dest)=(\([^)]*\))', l)
        if m:
            out[tgt][(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5).strip())].append(rng(m.group(6))); continue
        m = re.match(r'^  (ESC_\w+)\s+(.*?)  sites=', l)
        if m: grp = (m.group(1), m.group(2).strip()); continue
        m = re.match(r'^          (\S+) (\S+) (0x[0-9a-f]+) off=(\([^)]*\))', l)
        if m and grp:
            out[tgt][(grp[0], m.group(1), m.group(2), m.group(3), grp[1])].append(rng(m.group(4)))
    return out

BIG = 1 << 62

def merge(rs):
    iv = sorted((-BIG if a is None else a, BIG if b is None else b) for a, b in rs)
    m = []
    for a, b in iv:
        if m and a <= m[-1][1] + 1:
            m[-1][1] = max(m[-1][1], b)
        else:
            m.append([a, b])
    return m

def covered(rs, r):
    lo, hi = (-BIG if r[0] is None else r[0]), (BIG if r[1] is None else r[1])
    return any(a <= lo and hi <= b for a, b in merge(rs))

def bulk_overlaps(text, r, lo, hi):
    m = re.search(r'len=\((-?\d+|None), (-?\d+|None)\)', text)
    ln = int(m.group(2)) if m and m.group(2) != 'None' else None
    a, b = r
    return ln is None or ((a is None or a <= hi) and (b is None or b + ln - 1 >= lo))

def main():
    new = json.load(open(sys.argv[1])); old = parse_txt(sys.argv[2])
    targets = sys.argv[3:] or list(new['coverage'])
    rows = []
    for t in targets:
        lo, hi = (int(x) for x in t.split(':')[1].split('-'))
        for kind, arch, fn, site, text, ivs in new['coverage'].get(t, []):
            if kind == 'BULK' and not any(bulk_overlaps(text, tuple(i), lo, hi) for i in ivs):
                continue
            key = (kind, arch, fn, site, norm_callee(kind, text))
            have = old.get(t, {}).get(key, [])
            for iv in ivs:
                if not covered(have, tuple(iv)):
                    rows.append([t, kind, arch, fn, site, key[4], iv, 'site absent' if not have else 'offsets not covered'])
    json.dump(rows, sys.stdout, indent=0); print()

if __name__ == '__main__':
    main()
