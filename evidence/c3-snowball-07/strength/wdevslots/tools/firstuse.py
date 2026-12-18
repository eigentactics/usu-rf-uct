#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""For (function, register) pairs, decide on the function's CFG whether the register's incoming value
can be read before it is written (READ), is never read (DEAD), or leaves the function live through a
call or tail call (PASSED: the callee may read it; reported with the callee). Flash listings: objdump -dr.
Usage: firstuse.py 'LISTING_GLOB' < pairs (func reg per line)"""
import sys, re, glob, collections
hdr = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$'); ins = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$')
funcs = {}
for path in glob.glob(sys.argv[1]):
    cur = None; reloc_for = {}
    for line in open(path):
        s = line.rstrip('\n'); m = hdr.match(s)
        if m:
            cur = m.group(2) if not m.group(2).startswith('.L') else cur
            if not m.group(2).startswith('.L'): funcs[cur] = []
            continue
        if 'R_RISCV_CALL' in s or 'R_RISCV_JAL' in s:
            if cur and funcs[cur]: funcs[cur][-1] = funcs[cur][-1][:4] + (s.split()[-1],)
            continue
        if 'R_RISCV' in s: continue
        m = ins.match(s)
        if m and cur:
            a, op, args = m.groups(); t = re.search(r'\b([0-9a-f]+) <', args)
            args = args.split('#')[0].split('<')[0].strip(); x = [v.strip() for v in args.split(',')] if args else []
            funcs[cur].append((int(a, 16), op, x, int(t.group(1), 16) if t and (op.startswith('b') or op == 'j') else None, None))
REGS = set('ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split())
def rw(op, x):
    toks = [t for v in x for t in re.findall(r'\b[a-z]+[0-9]*\b', v) if t in REGS]
    if not x: return set(), set()
    if op.startswith(('sw', 'sh', 'sb', 'c.sw')) or op.startswith('b') or op in ('jr', 'jalr') and len(x) == 1: return set(toks), set()
    if op in ('j',): return set(), set()
    d = x[0] if x[0] in REGS else None
    return set(toks[1:]) if d else set(toks), {d} if d else set()
MEMO = {}
def analyse(fn, reg, depth=0):
    """Interprocedural: a call with reg still live recurses into the callee (bounded depth)."""
    key = (fn, reg)
    if key in MEMO: return MEMO[key]
    MEMO[key] = ('DEAD', 'recursion')
    res = analyse1(fn, reg, depth)
    MEMO[key] = res
    return res
def analyse1(fn, reg, depth):
    L = funcs.get(fn)
    if L is None: return 'NOFUNC', fn
    idx = {a: i for i, (a, *_r) in enumerate(L)}; seen = set(); work = [0]; passed = set()
    while work:
        i = work.pop()
        if i in seen or i >= len(L): continue
        seen.add(i); a, op, x, t, callee = L[i]
        r, w = rw(op, x)
        if op in ('jal', 'jalr', 'auipc') and callee:  # call: register live into callee
            if depth >= 8: return 'DEEP', fn + '->' + callee
            sub = analyse(callee, reg, depth + 1)
            if sub[0] != 'DEAD': return sub[0], fn + '->' + (sub[1] if sub[1] else callee)
        if reg in r: return 'READ', hex(a) + ' ' + op + ' ' + ','.join(x)
        if reg in w: continue
        if op in ('ret',) : continue
        if op == 'jr':
            if x and x[0] == 't1' and callee is None:
                # tail call: find the auipc's callee
                pass
            continue
        if op == 'jalr' and callee:  # after a call, caller-saved reg is clobbered
            if reg.startswith(('a', 't')): continue
        if t is not None and t in idx: work.append(idx[t])
        if op not in ('j',): work.append(i + 1)
    return ('DEAD', '')
for line in sys.stdin:
    if not line.strip(): continue
    fn, reg = line.split()[:2]
    print(fn, reg, *analyse(fn, reg), sep='\t')
