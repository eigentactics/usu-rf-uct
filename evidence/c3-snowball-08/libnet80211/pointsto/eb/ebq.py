#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Query a ptsto.py --writes-out dump: every recorded write that can touch TYPE+OFF..OFF+SIZE-1.

  ebq.py WRITES.json TYPE:OFF:SIZE [...]

A write matches when its object is TYPE at a known overlapping offset, TYPE at an unknown offset, or a
sub-object of TYPE (ptsto.py --layout) whose byte range overlaps the field. Output: one line per
(function, address, instruction), with the offset recorded and the stored values."""
import json, sys

def main():
    d = json.load(open(sys.argv[1])); sub = {k: tuple(v) for k, v in d['subrange'].items()}
    for spec in sys.argv[2:]:
        t, off, size = spec.split(':'); off, size = int(off), int(size)
        rows = {}
        for mem, fn, a, kind, wt, wo, width, val, txt in d['writes']:
            if wt in sub:
                b, lo, hi = sub[wt]
                if b != t or not (lo < off + size and off < hi): continue
            elif wt != t: continue
            if not (wo is None or width is None or (wo < off + size and off < wo + width)): continue
            k = (mem, fn, a, txt)
            r = rows.setdefault(k, [set(), set(), set()])
            r[0].add(wt); r[1].add(str(wo)); r[2].update(val)
        print('## %s: %d sites' % (spec, len(rows)))
        for (mem, fn, a, txt), (wts, wos, vals) in sorted(rows.items(), key=lambda x: (x[0][0], x[0][1], x[0][2])):
            print('%s\t%s+0x%x\t%s\tobj=%s\toff=%s\tvalue=%s' % (mem, fn, a, txt, ','.join(sorted(wts)), ','.join(sorted(wos)), '|'.join(sorted(vals))))
    print('## ESC', ' '.join(d['esc']))

if __name__ == '__main__':
    main()
