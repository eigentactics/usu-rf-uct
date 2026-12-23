#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Broad class-P screen (small-sweep, 2026-12-22): for every analysis-debt site in census.json, and every class-P site (approved by review 94; its note names the class), is there an
argument register that every call site of the body passes as a constant, such that under each constant
pathconst.py's walk reaches the site only on arms in-domain cases already reach (or not at all)?

Bodies are skipped when public (esp_mesh.h), when callers.py lists a REF or MID row or no call site, or
when a call site's value set for the register is not all integers (callconst.py). Output: one row per
hit: body, site, register, constants, arms the walk reaches, in-domain arms, regress letter.

    python3 -B broadconst.py MEMBERS_ROOT CALLERS_ROWS RESID_JSON CENSUS_JSON
MEMBERS_ROOT as run.sh builds it (mesh/ plus one folder per archive); CALLERS_ROWS: "== BODY" followed
by callers.py rows for that body.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argtests  # noqa: E402
import callconst  # noqa: E402
import pathconst  # noqa: E402

PUBLIC = {'esp_mesh_available_txupQ_num', 'esp_mesh_get_ie_crypto_key', 'esp_mesh_get_rx_pending',
          'esp_mesh_recv_toDS', 'esp_mesh_send'}
LINE = re.compile(r'^(CALL|TAIL) (\S+?):(\S+?):\.text\.(\S+)\+0x([0-9a-f]+)')


def main():
    root, rows_path, resid, census = sys.argv[1:5]
    R = json.load(open(resid))
    cen = json.load(open(census))['bodies']
    blocks, cur = {}, None
    for line in open(rows_path):
        line = line.rstrip()
        if line.startswith('=='):
            cur = line.split()[1]
            blocks[cur] = []
        elif cur and line and not line.startswith('#'):
            blocks[cur].append(line)
    hits = 0
    for body in sorted(blocks):
        lines = blocks[body]
        if body in PUBLIC or body not in cen or any(x.startswith(('REF', 'MID')) for x in lines):
            continue
        calls = [LINE.match(x) for x in lines if x.startswith(('CALL', 'TAIL'))]
        if not calls or any(m is None for m in calls):
            continue
        member = argtests.member_of(os.path.join(root, 'mesh'), body)
        for k in range(8):
            reg = 'a%d' % k
            vals = set()
            for m in calls:
                if not os.path.exists(os.path.join(root, m.group(2), m.group(3))):
                    vals = None     # a caller archive run.sh did not extract: fail closed
                    break
                v = callconst.values_at(os.path.join(root, m.group(2), m.group(3)), m.group(4), int(m.group(5), 16), reg)
                if not all(isinstance(x, int) for x in v):
                    vals = None
                    break
                vals |= set(v)
            if not vals:
                continue
            arms, ok = collections.defaultdict(set), True
            for c in sorted(vals):
                _, _, res = pathconst.walk(member, body, reg, c)
                if res is None:
                    ok = False
                    break
                for s in R[body]:
                    if int(s, 16) in res[1]:
                        arms[s] |= {hex(t) for t in res[1][int(s, 16)]}
            if not ok:
                continue
            for s in R[body]:
                row = cen[body]['sites'].get(s)
                if not row or not (row['class'] == 'analysis debt' or row['note'].startswith('constant-args (path lemma)')):
                    continue
                ind = set(row['outcomes_reached'])
                if arms[s] <= ind:
                    hits += 1
                    print('%s\t%s\t%s\t%s\t%s\t%s\t%s' % (body, s, reg, sorted(vals), sorted(arms[s]) or 'site unreached',
                                                       sorted(ind), row['regress_class']))
    print('# hits: %d' % hits)


if __name__ == '__main__':
    main()
