#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 29; shipped unchanged otherwise.
"""Check wifi_nvs_load: every raw store of an NVS-read scalar into the item pointer
(lw rp,48(s0); s[bh] rv,0(rp)) must, on every path to the loop latch, pass a branch
comparing rv with the item min (36(s0)) and one with the item max (40(s0)), or be
overwritten by the default (44(s0)) store. Prints UNCLAMPED paths."""
import re, sys
text = open(sys.argv[1]).read()
m = re.search(r'^00000000 <wifi_nvs_load>:\n(.*?)(?=^Disassembly of section|\Z)', text, re.S | re.M)
ins = []
for line in m.group(1).splitlines():
    mm = re.match(r'^\s+([0-9a-f]+):\s+(\S+)\t?([^#]*)', line)
    if mm and not mm.group(2).startswith('R_RISCV'):
        ins.append((int(mm.group(1), 16), mm.group(2), [o.strip() for o in mm.group(3).split(',') if o.strip()], line))
addrs = [a for a, *_ in ins]; idx = {a: k for k, a in enumerate(addrs)}
latch = next(a for a, op, o, _ in ins if op == 'addi' and o == ['s5', 's5', '1'])
BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez'}
def tgt(line):
    t = re.search(r'\b([0-9a-f]+) <', line); return int(t.group(1), 16) if t else None
bad = 0; checked = 0
for k, (a, op, o, line) in enumerate(ins):
    if op not in ('sb', 'sh') or not o[1].startswith('0('): continue
    rp = o[1][2:-1]; rv = o[0]
    # rp must come from lw rp,48(s0) and rv not from 44(s0) (scan back 6)
    back = ins[max(0, k-6):k]
    if not any(op2 == 'lw' and o2[0] == rp and o2[1] == '48(s0)' for _, op2, o2, _ in back): continue
    if any(o2 and o2[0] == rv and o2[-1] == '44(s0)' for _, op2, o2, _ in back): continue
    checked += 1
    # DFS
    stack = [(k + 1, {rv}, {}, frozenset(), ())]
    while stack:
        j, vals, regsrc, seen, path = stack.pop()
        if j >= len(ins): continue
        aj, opj, oj, lj = ins[j]
        if aj == latch or aj in seen:
            if aj == latch:
                if not ('min' in path and 'max' in path):
                    bad += 1; print('UNCLAMPED raw store @%#x reaches latch @%#x; checks on path: %s' % (a, latch, sorted(set(path))))
            continue
        seen = seen | {aj}
        regsrc = dict(regsrc)
        if opj in ('lw', 'lhu', 'lbu', 'lh', 'lb') and len(oj) == 2:
            regsrc[oj[0]] = oj[1]
        if opj in ('sb', 'sh') and regsrc.get(oj[0]) == '44(s0)':
            continue  # default overwrite: clamped
        newpath = path
        if opj in BR and len(oj) == 3:
            x, y = oj[0], oj[1]
            for r in (x, y):
                other = y if r == x else x
                if r in vals and regsrc.get(other) == '36(s0)': newpath = path + ('min',)
                if r in vals and regsrc.get(other) == '40(s0)': newpath = path + ('max',)
        succ = []
        if opj == 'j': succ = [idx[tgt(lj)]]
        elif opj in ('ret',) or (opj == 'jr'): succ = []
        else:
            succ = [j + 1]
            if opj in BR: succ.append(idx[tgt(lj)])
        for s in succ: stack.append((s, vals, regsrc, seen, newpath))
print('raw stores checked: %d, unclamped paths: %d' % (checked, bad))
