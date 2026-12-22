#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Join a ptsto.py --channels run's writer census with its contexts (pt-apply, 2026-12-21).

    python3 -B ctxjoin.py OUT.txt CTX.json [--fields] [--show CLASS...] [--fn F...] [--seeds ENTRIES.txt]

OUT.txt is ptsto.py's stdout (`## FIELD` / `## GFIELD` sections of WRITE/GWRITE lines, FESC lines);
CTX.json is its --contexts-out file. Output carries function names, offsets and context sets only,
never instruction text, so it may be tracked.

--fields       per field: writer functions and write sites grouped by context class
               (ppTask-only | isr | esp_timer | ext | other tasks | unreached). Block writes whose start
               offset is known and lies above the field's last byte are dropped (`above-field`): a
               memcpy/memset/OS-adapter write starting there cannot reach lower addresses.
--show CLASS   list the functions of that class (substring match on the class name)
--fn F         contexts of F (and its call-chain evidence when it is task-only)
--seeds FILE   with --fn: say whether F is a context seed (external entry in FILE, or FESC/leaky)
"""
import argparse, collections, json, re

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('ctx')
ap.add_argument('--fields', action='store_true')
ap.add_argument('--show', nargs='*', default=[])
ap.add_argument('--fn', nargs='*', default=[])
ap.add_argument('--seeds')
A = ap.parse_args()
J = json.load(open(A.ctx)); C = J['contexts']

def cls(cs):
    cs = sorted(cs)
    if not cs: return 'unreached'
    if cs == ['task:ppTask']: return 'ppTask-only'
    return '+'.join(cs)

sec = None; W = collections.OrderedDict(); fesc = {}
for l in open(A.out):
    if l.startswith('## FIELD') or l.startswith('## GFIELD'):
        m = re.search(r'\+(\d+)\.\.\+(\d+)', l); sec = (l.strip(), int(m[1]), int(m[2])); W[sec] = collections.defaultdict(list); continue
    if l.startswith('FESC\t'):
        p = l.rstrip('\n').split('\t'); fesc[p[1]] = (p[2], p[3]); continue
    if l.startswith('##'): sec = None; continue
    if sec and (l.startswith('WRITE\t') or l.startswith('GWRITE\t')):
        p = l.rstrip('\n').split('\t'); fn, a = p[2].rsplit('+', 1)
        kind = p[3].split()[0]; off = p[4][4:]; width = p[5][6:]
        W[sec][fn].append((a, kind, off, width))

if A.fields:
    for (name, lo, hi), fns in W.items():
        keep = collections.defaultdict(list); dropped = 0
        for fn, sites in fns.items():
            for a, kind, off, width in sites:
                if width == 'None' and off != 'None' and int(off) > hi: dropped += 1; continue
                keep[fn].append((a, kind, off, width))
        print('%s: %d writer functions, %d sites (%d above-field block writes dropped)' % (
            name, len(keep), sum(map(len, keep.values())), dropped))
        g = collections.defaultdict(list)
        for fn, s in keep.items(): g[cls(C.get(fn, []))].append((fn, s))
        for c, v in sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            print('  %-48s %5d functions %6d sites' % (c, len(v), sum(len(s) for _, s in v)))
            if any(x in c for x in A.show):
                for fn, s in sorted(v):
                    print('      %-44s %s' % (fn, ' '.join('%s:%s@%s' % (a, k, o) for a, k, o, w in s[:8]) + (' ...' if len(s) > 8 else '')))
seeds = set()
if A.seeds:
    seeds = {l.split()[0] for l in open(A.seeds) if l.strip() and not l.startswith('#')}
for f in A.fn:
    cs = C.get(f)
    print('%s: %s%s%s' % (f, cls(cs or []), ' [entry]' if f in seeds else '', (' [FESC %s %s]' % fesc[f]) if f in fesc else ''))
    if f in J.get('evidence', {}): print('    chain:', ' -> '.join(J['evidence'][f]))
