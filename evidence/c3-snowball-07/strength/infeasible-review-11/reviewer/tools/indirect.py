#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 11 (infeasible-review-11); shipped unchanged otherwise.
"""For each function in a forward direct-call closure, list indirect calls (jalr/jr via non-ra regs)
that are NOT through g_osi_funcs_p, with the backward def chain of the call register.
Usage: indirect.py ROOT[,ROOT..] [--stop F,..]"""
import json, os, re, sys, subprocess, glob
ROOT = os.path.expanduser('~/scratch/infeasible-review-10/reviewer/ar')
R = json.load(open(os.path.expanduser('~/scratch/infeasible-review-11/reviewer/rcg.json')))
CALLT = ('R_RISCV_CALL',)
out = {}; where = {}
for sym, lst in R.items():
    for obj, fn, typ, sec in lst:
        where.setdefault(fn, obj)
        if typ in CALLT: out.setdefault(fn, set()).add(sym)
roots = sys.argv[1].split(',')
stop = set(sys.argv[sys.argv.index('--stop') + 1].split(',')) if '--stop' in sys.argv else set()
seen = set(roots); work = list(roots)
while work:
    f = work.pop()
    if f in stop: continue
    for c in out.get(f, ()):
        if c not in seen: seen.add(c); work.append(c)
# function -> object: search all objects for definition
defs = {}
for obj in glob.glob(ROOT + '/*/*.o'):
    o = subprocess.run(['riscv32-esp-elf-nm', obj], capture_output=True, text=True).stdout
    for ln in o.splitlines():
        p = ln.split()
        if len(p) == 3 and p[1] in 'Tt': defs.setdefault(p[2], obj)
INS = re.compile(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\w+)\s+(\S+)')
for f in sorted(seen):
    obj = defs.get(f)
    if not obj: continue
    txt = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--disassemble=' + f, obj], capture_output=True, text=True).stdout
    lines = [l for l in txt.splitlines() if 'R_RISCV_RELAX' not in l]
    ins = []
    for l in lines:
        m = INS.match(l)
        if m: ins.append([m.group(2), m.group(3).split('#')[0].strip(), []]); continue
        m = REL.match(l)
        if m and ins: ins[-1][2].append(m.group(3))
    for i, (mn, ops, rel) in enumerate(ins):
        reg = None
        if mn in ('jalr', 'jr') :
            o = ops.split(',')
            reg = o[0] if mn == 'jr' else (o[1] if len(o) > 1 else o[0])
            reg = reg.split('(')[-1].rstrip(')') if '(' in reg else reg
            if reg == 'ra' or (mn == 'jalr' and ins[i-1][0] == 'auipc'): continue
            if mn == 'jr' and i and ins[i-1][0] == 'auipc': continue
        else: continue
        # backward chain
        chain = []; r = reg; j = i - 1; osi = False
        while j >= 0 and len(chain) < 4:
            m2, o2, r2 = ins[j]
            dst = o2.split(',')[0]
            if dst == r and m2 not in ('sw','sh','sb','beqz','bnez','j','bne','beq','bltu','bgeu','blt','bge'):
                chain.append('%s %s %s' % (m2, o2, ' '.join(r2)))
                if any('g_osi_funcs_p' in x for x in r2): osi = True
                mm = re.search(r'\((\w+)\)', o2)
                if m2 in ('lw',) and mm: r = mm.group(1)
                elif m2 in ('mv','addi') and len(o2.split(','))>1: r = o2.split(',')[1]
                else: break
            j -= 1
        if osi: continue
        print('%-40s %s %s  <=  %s' % (f, mn, ops, ' | '.join(chain)))
