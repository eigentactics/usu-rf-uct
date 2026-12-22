#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""List ROM functions that form or load g_wifi_menuconfig_ptr (0x3fcdf91c = 0x3fce0000 - 1764).

    python3 -B romscan.py rom_rev0.s rom_rev3.s rom_rev101.s

Input: `objdump -d --no-show-raw-insn` of the esp-rom-elfs C3 ROM ELFs. Per function and flow-insensitive: a
register that ever receives `lui r,0x3fce0` is tracked for the rest of the function; any instruction using
`-1764(r)`, or `addi x,r,-1764`, is a hit. Objdump comments are not read. Over-approximate by design (hits
need triage); it does not follow a copy of the register into another register.
"""
import re
import sys

FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
INS = re.compile(r'^([0-9a-f]{8}):\t(\S+)\t?(.*)$')

for path in sys.argv[1:]:
    cur, regs, hits = None, set(), {}
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = FN.match(ln)
        if m:
            cur, regs = m.group(2), set()
            continue
        m = INS.match(ln)
        if not m or cur is None:
            continue
        op, args = m.group(2), m.group(3).split('#')[0].strip()
        a = [x.strip() for x in args.split(',')]
        if op in ('lui', 'c.lui') and len(a) == 2 and a[1] == '0x3fce0':
            regs.add(a[0])
            continue
        for r in list(regs):
            if '-1764(%s)' % r in args or (op in ('addi', 'c.addi') and len(a) == 3 and a[1] == r and a[2] == '-1764'):
                hits.setdefault(cur, []).append(m.group(1) + ' ' + op + ' ' + args)
    for f, h in hits.items():
        print(path.split('/')[-1], f, len(h), h[:3])
