#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Context-table deltas and run-report extracts for the proofs2 context steps (ctx-fix, 2026-12-22).

    python3 -B ctxdelta.py delta LABEL_A A.ctx.json LABEL_B B.ctx.json NAME...   > delta-*.txt
    python3 -B ctxdelta.py report out.RUN.txt NAME...                            > s*-report.txt
    python3 -B ctxdelta.py changed LABEL_A A.ctx.json LABEL_B B.ctx.json         (every function whose contexts differ)

delta: one count line per table (functions, with ext, no context, single-context-only, ppTask-only) and one row
per NAME (single-task-only: exactly one context, a task). report: the run's DISPATCH, GUARD, REGALIAS and REGWORD lines, the leaky and ONLY count lines, the
CTXWHY/CTXNOLEAK rows of NAME, the FESC first-site groups (reason and first function, counted) and the FESC rows
of NAME."""
import collections
import json
import re
import sys


def load(p):
    return json.load(open(p))['contexts']


def counts(label, c):
    ext = sum(1 for v in c.values() if 'ext' in v)
    none = sum(1 for v in c.values() if not v)
    single = sum(1 for v in c.values() if len(v) == 1 and v[0].startswith('task:'))
    pp = sum(1 for v in c.values() if v == ['task:ppTask'])
    return '%s: functions %d, with ext %d, no context %d, single-task-only %d (ppTask-only %d)' % (label, len(c), ext, none, single, pp)


def main(a):
    if a[0] in ('delta', 'changed'):
        la, ca, lb, cb = a[1], load(a[2]), a[3], load(a[4])
        print(counts(la, ca)); print(counts(lb, cb))
        names = a[5:] if a[0] == 'delta' else sorted(n for n in set(ca) | set(cb) if ca.get(n) != cb.get(n))
        print('function\t%s\t%s' % (la, lb))
        for n in names: print('%s\t%s\t%s' % (n, ','.join(ca.get(n, [])), ','.join(cb.get(n, []))))
        return
    out, names = a[1], set(a[2:])
    groups = collections.Counter(); fesc = []
    for l in open(out):
        l = l.rstrip('\n')
        if l.startswith(('DISPATCH\t', 'GUARD\t', 'REGALIAS\t', 'REGWORD\t', 'DROPPED\t')) or re.match(r'## (leaky|ONLY|CTXNOLEAK:|slot table)', l):
            print(l)
        elif l.startswith(('CTXWHY\t', 'CTXNOLEAK\t')) and l.split('\t')[1] in names:
            print(l)
        elif l.startswith('FESC\t'):
            q = l.split('\t')
            m = re.match(r"\('([^']*)'", q[3])
            groups[(q[2], m[1] if m else q[3])] += 1
            if q[1] in names: fesc.append(l)
    print('# FESC first-site groups:')
    for (why, fn), k in groups.most_common(): print('%7d %s\t%s' % (k, why, fn))
    for l in fesc: print(l)


if __name__ == '__main__':
    main(sys.argv[1:])
