#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Summarise a globflow.py --json result per target range.

    python3 -B report.py OUT.json [TARGET ...]

Per target: direct STORE rows, INDEXED rows (range overlaps the target, or is unbounded), BULK rows whose
destination range [lo, hi + len - 1] can overlap (unknown length or unbounded destination counts as
overlapping), and the escapes grouped by (kind, callee or slot text, offset range) with their sites.
Escapes are not filtered by offset: a callee may write anywhere through an interior pointer, so each
group needs an argument (see the CENSUS-*.md files).
"""
import json
import re
import sys
from collections import defaultdict


def overlaps(rng, w, lo, hi):
    a, b = rng
    return (a is None or a <= hi) and (b is None or b + w - 1 >= lo)


def main():
    d = json.load(open(sys.argv[1]))
    want = sys.argv[2:]
    for key, rows in d['targets'].items():
        if want and key not in want:
            continue
        name, rng = key.split(':')
        lo, hi = (int(x) for x in rng.split('-'))
        stores, indexed, bulk = [], [], []
        esc = defaultdict(list)
        for kind, arch, fn, off, text, r, hint in rows:
            r = tuple(r)
            if kind == 'STORE':
                stores.append((arch, fn, off, text, r))
            elif kind == 'INDEXED':
                indexed.append((arch, fn, off, text, r, hint))
            elif kind == 'BULK':
                m = re.search(r'len=\((-?\d+|None), (-?\d+|None)\)', text)
                ln = int(m.group(2)) if m and m.group(2) != 'None' else None
                if ln is None or overlaps(r, ln, lo, hi):
                    bulk.append((arch, fn, off, text, r, hint))
            else:
                callee = re.sub(r' a[0-7]$', '', text)
                callee = re.sub(r'^(a[0-7]) via (\w+)$', r'indirect via \2', callee)
                esc[(kind, callee)].append((arch, fn, off, r, hint))
        print('== %s  STORE %d  INDEXED %d  BULK %d  escape groups %d (sites %d)' % (
            key, len(stores), len(indexed), len(bulk), len(esc), sum(len(v) for v in esc.values())))
        for s in stores:
            print('  STORE   %s %s %s %s off=%s' % s)
        for s in indexed:
            print('  INDEXED %s %s %s %s range=%s base=%s' % s)
        for s in bulk:
            print('  BULK    %s %s %s %s dest=%s base=%s' % s)
        for (kind, callee), sites in sorted(esc.items()):
            offs = sorted(set(str(x[3]) for x in sites))
            print('  %-7s %s  sites=%d  offsets=%s' % (kind, callee, len(sites), ' '.join(offs[:8]) + (' ...' if len(offs) > 8 else '')))
            for (arch, fn, off, r, hint) in sites:
                print('          %s %s %s off=%s' % (arch, fn, off, r))
    print('== limits/coarse:', d.get('limits'))
    print('== interesting objects:', len(d.get('interesting_objects', [])))


if __name__ == '__main__':
    main()
