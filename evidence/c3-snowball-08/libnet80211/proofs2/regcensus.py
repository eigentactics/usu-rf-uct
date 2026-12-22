#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Writer and dispatcher census of one function-pointer table, from fieldflow.py (lemma-Q) JSON.

    python3 -B regcensus.py FIELDFLOW.json ALL.dis [MEMBER.dis ...]

FIELDFLOW.json is `fieldflow.py --loads [--pointer] --follow LISTING=SYMBOLS... FIELD WIDTH --json OUT` over the table
(FIELD..FIELD+WIDTH, anchor aliases given). Output, one line each:

  WRITER   FN+0xADDR  kind  insn     a store into the table (STORE_FIELD, STORE_ANY_OFFSET) or a BULK call
  DISPATCH FN+0xADDR  from FN+0xLOAD  the first jalr/jr in the same function, after a table load (LOAD_FIELD or
                                      LOAD_ANY_OFFSET), whose target register is the loaded register, with no
                                      redefinition of that register in between (linear scan)
  LOADONLY FN+0xLOAD  insn            a table load with no such call (data use, or a call this scan cannot see)
  ESCAPE   ...                        fieldflow's ESCAPE_* and DERIVED rows, for review

A writer site list and the dispatcher sites are the inputs of a dispatch/1 "registered" entry. LOADONLY and ESCAPE
rows need review before the entry is used.
"""
import json
import re
import sys

d = json.load(open(sys.argv[1]))
INS = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#<]*)')
FN = re.compile(r'^[0-9a-f]+ <([^>]+)>:$')
bodies = {}
for path in sys.argv[2:]:
    cur, done = None, set(bodies)   # the first listing that defines a name wins (static names repeat across members)
    for l in open(path):
        m = FN.match(l.rstrip('\n'))
        if m:
            if not m[1].startswith('.L'):
                cur = None if m[1] in done else m[1]
                if cur: bodies.setdefault(cur, [])
            continue
        m = INS.match(l)
        if m and cur:
            bodies[cur].append((int(m[1], 16), m[2], tuple(o.strip() for o in m[3].split(',')) if m[3].strip() else ()))
seen = set()
for r in d['findings']:
    k, fn, a = r['kind'], r['function'], (int(r['addr'], 16) if isinstance(r['addr'], str) else int(r['addr'] or 0))
    if (k, fn, a) in seen:
        continue
    seen.add((k, fn, a))
    if k in ('STORE_FIELD', 'STORE_ANY_OFFSET', 'BULK'):
        print('WRITER\t%s+%#x\t%s\t%s' % (fn, a, k, r['insn']))
    elif k in ('LOAD_FIELD', 'LOAD_ANY_OFFSET'):
        body = sorted(set(bodies.get(fn, [])))
        i = next((j for j, x in enumerate(body) if x[0] == a), None)
        reg = body[i][2][0] if i is not None and body[i][2] else None
        hit = None
        for b, mn, ops in (body[i + 1:] if i is not None else []):
            if mn in ('jalr', 'jr') and ops and ops[0] == reg:
                hit = b
                break
            if ops and ops[0] == reg and mn not in ('sw', 'sh', 'sb') and not mn.startswith('b'):
                break
            if mn in ('ret',) or (mn == 'j' and False):
                break
        if hit is not None:
            print('DISPATCH\t%s+%#x\tfrom %s+%#x' % (fn, hit, fn, a))
        else:
            print('LOADONLY\t%s+%#x\t%s' % (fn, a, r['insn']))
    elif k != 'INDIRECT_JUMP':
        print('ESCAPE\t%s\t%s+%#x\t%s' % (k, fn, a, r['insn']))
