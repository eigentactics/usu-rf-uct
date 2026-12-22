#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Slot offsets read through the ROM cell `net80211_funcs` (0x3fcdf86c = 0x3fce0000 - 1940) in C3 ROM listings.

    python3 -B romslotscan.py [--cell DISP] rom_rev0.s rom_rev3.s rom_rev101.s

--cell DISP scans another pointer cell at 0x3fce0000 + DISP instead (e.g. -1808 for
`g_esp_mesh_quick_funcs_ptr`, 0x3fcdf8f0).

Per function, in listing order: a register set by `lui r,0x3fce0` and then `lw t,-1940(r)` holds the table
pointer until redefined; every `lw x,K(t)` is reported as a read of slot +K. Objdump comments are not read.
Linear (not path-sensitive) and it does not follow copies of the table register: a cross-check, not a census.
"""
import re
import sys

FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
INS = re.compile(r'^([0-9a-f]{8}):\t(\S+)\t?(.*)$')
args = sys.argv[1:]
CELL = '-1940'
if args[:1] == ['--cell']:
    CELL, args = args[1], args[2:]
for path in args:
    cur, lui, tab = None, set(), set()
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = FN.match(ln)
        if m:
            cur, lui, tab = m.group(2), set(), set()
            continue
        m = INS.match(ln)
        if not m or cur is None:
            continue
        op, args = m.group(2), m.group(3).split('#')[0].strip()
        a = [x.strip() for x in args.split(',')]
        if op == 'lui' and len(a) == 2 and a[1] == '0x3fce0':
            lui.add(a[0])
            tab.discard(a[0])
            continue
        mm = re.match(r'(-?\d+)\((\w+)\)$', a[1]) if op == 'lw' and len(a) == 2 else None
        if mm and mm.group(2) in lui and mm.group(1) == CELL:
            tab.add(a[0])
            lui.discard(a[0])
            continue
        if mm and mm.group(2) in tab:
            print(path.split('/')[-1], cur, m.group(1), '+' + mm.group(1))
        if a and op not in ('sw', 'sh', 'sb') and not op.startswith('b') and op not in ('j', 'jr', 'ret'):
            tab.discard(a[0])
            lui.discard(a[0])
