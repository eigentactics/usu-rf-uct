#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""pt-recheck: summarise run.sh outputs and diff the known-offset writes of two runs.

  summarize.py counts OUT NAME...            one row per run: candidate writers per field, ESC size, escape
                                             reasons, first escapes (from PTSTO_DEBUG=esctype)
  summarize.py diff OUT A B [--held FILE]    known-offset writes (global GWRITES and heap/type WRITES, from the
                                             --writes-out JSON) in B and not in A, and in A and not in B; ROM
                                             bodies first. Lines naming a held body or object are counted only."""
import collections, json, os, re, sys

def counts(out, name):
    txt = open(os.path.join(out, name + '.txt')).read().splitlines()
    err = open(os.path.join(out, name + '.err')).read().splitlines()
    fields, cur = collections.OrderedDict(), None
    nesc, reasons, conv = None, 0, ''
    for l in txt:
        if l.startswith('## FIELD') or l.startswith('## GFIELD'):
            cur = ' '.join(l.split()[2:]) if l.startswith('## FIELD') else l.split()[2] + l.split()[-1]
            fields[cur] = [0, 0]
        elif l.startswith(('WRITE\t', 'GWRITE\t')) and cur:
            fields[cur][0] += 1
            if 'off=None' in l: fields[cur][1] += 1
        elif l.startswith('## ESC'):
            nesc = l.count("('"); cur = None
        elif l.startswith('ESCAPE\t'): reasons += 1
        elif l.startswith('## NOT CONVERGED'): conv = l.split(':')[0][3:]
    first = {}
    for l in err:
        m = re.match(r'ESC-TYPE (\S+) first escapes at \((.*)\) (\S+)$', l)
        if m and m[1] in ('vap', 'node', 'ebd.eb') and m[1] not in first: first[m[1]] = '%s %s' % (m[2].replace("'", '').replace(', ', '+'), m[3])
        m = re.match(r'G-ESC (\S+) at \((.*)\) (\S+)$', l)
        if m and m[1] == 'ieee80211.o:.bss.g_ic' and 'g_ic' not in first: first['g_ic'] = '%s %s' % (m[2].replace("'", '').replace(', ', '+'), m[3])
    return fields, nesc, reasons, first, conv

def known(js, held):
    """{(kind, mem, fn, addr, obj, off, width)} of known-offset writes, and the same set for rows naming held material."""
    s, nh = set(), set()
    for k, lst in (('G', js['gwrites']), ('T', js['writes'])):
        for w in lst:
            mem, fn, a, mn, obj, off, width = w[:7]
            if off is None or off == 'None' or str(off).startswith('(') or width is None: continue
            row = (k, mem, fn, '%#x' % a if isinstance(a, int) else str(a), obj, int(off), width)
            if any(h in fn or h in str(obj) for h in held): nh.add(row); continue
            s.add(row)
    return s, nh

def main():
    mode, out = sys.argv[1], sys.argv[2]
    if mode == 'counts':
        names = sys.argv[3:]
        rows = [counts(out, n) for n in names]
        keys = list(rows[0][0])
        print('| run | ' + ' | '.join(keys) + ' | ESC atoms | ESCAPE lines | first escapes |')
        print('|' + '---|' * (len(keys) + 4))
        for n, (f, ne, r, first, conv) in zip(names, rows):
            print('| %s | %s | %s | %d | %s |' % (n, ' | '.join('%d (%d)' % tuple(f.get(k, (0, 0))) for k in keys), ne, r,
                                                  '; '.join('%s: %s' % kv for kv in sorted(first.items()))))
        return
    a, b = sys.argv[3], sys.argv[4]
    held = set()
    if '--held' in sys.argv: held = set(json.load(open(sys.argv[sys.argv.index('--held') + 1])))
    A, ha = known(json.load(open(os.path.join(out, a + '.json'))), held)
    B, hb = known(json.load(open(os.path.join(out, b + '.json'))), held)
    for title, S, H in (('in %s, not in %s' % (b, a), B - A, hb - ha), ('in %s, not in %s' % (a, b), A - B, ha - hb)):
        rom = sorted(x for x in S if x[1] == 'ROM'); fl = sorted(x for x in S if x[1] != 'ROM')
        print('## known-offset writes %s: %d ROM, %d flash; held rows withheld (count only): %d ROM, %d flash'
              % (title, len(rom), len(fl), len([x for x in H if x[1] == 'ROM']), len([x for x in H if x[1] != 'ROM'])))
        for x in rom + fl: print('\t'.join(map(str, x)))

if __name__ == '__main__':
    main()
