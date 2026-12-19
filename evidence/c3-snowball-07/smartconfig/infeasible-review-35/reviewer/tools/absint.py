#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 35; shipped unchanged otherwise.
"""Independent reviewer analyzer for sc_try_to_sync_pos (review 35).
Parses objdump -dr --no-show-raw-insn output; builds CFG (fall-through + branch/jump
targets); explores the finite product of abstract facts for s0,s2,s4,ra:
  s0,s2 in {M1 (== -1), N (!= -1)}, s4 in {0,1,T}, ra in {Z, NZ, T}.
Every branch is followed both ways unless its condition is decided by these facts.
Reports whether a given edge (site, 'ft'|'taken') is reachable."""
import re, sys
TRACK = ('s0','s2','s4','ra')
def parse(path):
    ins = {}
    for line in open(path):
        m = re.match(r'\s+([0-9a-f]+):\s+(\S+)\s*(.*)$', line)
        if not m: continue
        if m.group(2).startswith("R_RISCV"): continue
        a = int(m.group(1),16); op = m.group(2); args = m.group(3).split('#')[0].strip()
        ops = [x.strip() for x in args.split(',')] if args else []
        ins[a] = (op, ops)
    return ins
BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','bltz','bgez','blez','bgtz'}
def target(ops): return int(ops[-1].split()[0],16)
def succs(ins, addrs, a):
    op, ops = ins[a]; i = addrs.index(a); nxt = addrs[i+1] if i+1 < len(addrs) else None
    if op == 'ret': return []
    if op == 'j': return [('taken', target(ops))]
    if op in BR: return [('taken', target(ops)), ('ft', nxt)]
    return [('ft', nxt)]
def cls_imm(v): return 'M1' if int(v,0) == -1 else 'N'
def transfer(st, a, op, ops, regs_a4):
    st = dict(st)
    if op in BR or op in ('j','ret') or op.startswith('s') and op in ('sw','sh','sb'):
        return st
    if op == 'jalr':                     # call: callee-saved preserved; ra clobbered
        st['ra'] = 'T'; return st
    if not ops: return st
    d = ops[0]
    if d not in TRACK: return st
    if op == 'li':
        v = int(ops[1],0)
        if d in ('s0','s2'): st[d] = 'M1' if v == -1 else 'N'
        elif d == 's4': st[d] = v if v in (0,1) else 'T'
        elif d == 'ra': st[d] = 'Z' if v == 0 else 'NZ'
    elif op == 'mv' and d in ('s0','s2') and ops[1] in ('s0','s2'):
        st[d] = st[ops[1]]
    elif op == 'mv' and d == 's0' and ops[1] == 't3':
        st[d] = 'N'                      # t3 = 8k, never -1 (multiple of 8)
    elif op == 'mv' and d == 'ra' and ops[1] == 'a2' and a == 0xba:
        st[d] = 'NZ'                     # guarded by bge ra,a2 not taken: a2 > ra >= 0
    else:
        st[d] = 'T'
    return st
def decide(st, op, ops, a4):
    """return set of feasible outcomes {'taken','ft'}"""
    both = {'taken','ft'}
    r = ops[0]
    if op in ('beqz','bnez') and r in TRACK:
        v = st[r]; z = {0:True,1:False,'Z':True,'NZ':False}.get(v)
        if z is None: return both
        t = z if op == 'beqz' else not z
        return {'taken'} if t else {'ft'}
    if op in ('beq','bne') and len(ops) == 3:
        x, y = ops[0], ops[1]
        def cl(r):
            if r == 'a4' and a4 == -1: return 'M1'
            if r in ('s0','s2'): return st[r]
            return None
        cx, cy = cl(x), cl(y)
        if cx in ('M1','N') and cy in ('M1','N'):
            if cx == 'M1' and cy == 'M1': eq = True
            elif cx != cy: eq = False
            else: return both
            t = eq if op == 'beq' else not eq
            return {'taken'} if t else {'ft'}
    return both
def refine(st, op, ops, a4, kind):
    """edge refinement: what an outcome proves about tracked regs"""
    if op in ('beqz','bnez') and ops[0] in ('s4','ra'):
        iszero = (kind == 'taken') == (op == 'beqz')
        r = ops[0]
        if r == 's4' and st[r] == 'T': st[r] = 0 if iszero else 1  # s4 only ever 0/1 here (li 0 / li 1)
        if r == 'ra' and st[r] == 'T': st[r] = 'Z' if iszero else 'NZ'
    if op in ('beq','bne') and len(ops) == 3 and a4 == -1 and 'a4' in ops[:2]:
        r = ops[0] if ops[1] == 'a4' else ops[1]
        if r in ('s0','s2'):
            eq = (kind == 'taken') == (op == 'beq')
            st[r] = 'M1' if eq else 'N'
    return st
def explore(ins):
    addrs = sorted(ins)
    init = (addrs[0], (('s0','T'),('s2','T'),('s4','T'),('ra','T')), None)
    seen = set(); work = [init]; edges = set()
    while work:
        a, stt, a4 = work.pop()
        if (a, stt, a4) in seen: continue
        seen.add((a, stt, a4))
        op, ops = ins[a]; st = dict(stt)
        outs = decide(st, op, ops, a4) if op in BR else None
        nst = transfer(st, a, op, ops, a4)
        na4 = a4
        if ops and ops[0] == 'a4':
            na4 = int(ops[1],0) if op == 'li' else None
        if op == 'jalr': na4 = None
        for kind, t in succs(ins, addrs, a):
            if outs is not None and kind not in outs: continue
            if t is None: continue
            edges.add((a, kind))
            est = refine(dict(nst), op, ops, a4, kind)
            work.append((t, tuple(sorted(est.items())), na4))
    return edges, seen
if __name__ == '__main__':
    ins = parse(sys.argv[1]); edges, seen = explore(ins)
    for spec in sys.argv[2:]:
        a, k = spec.split(':'); a = int(a,16)
        print(f'{a:#x} {k}: {"REACHABLE" if (a,k) in edges else "never taken (in this abstraction)"}')
