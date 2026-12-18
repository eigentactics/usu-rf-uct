#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 23 (infeasible-review-23); shipped unchanged otherwise.
"""Transitive use-before-def of an incoming register in a flash (relocatable) function.

Given objdump -dr of an archive and (function, register) pairs, decide whether the value that
arrived in the register can be read: any read of it (or of an mv-copy) is USE.  At a call whose
callee is a relocated symbol, every still-live argument register is followed into the callee
(transitively).  Live argument registers at an indirect call/tail jump are reported UNKNOWN_CALLEE.
Usage: flashubd.py LIBDIS FUNC:REG [FUNC:REG ...]
"""
import re, sys
from collections import defaultdict

ARGS = ['a%d' % i for i in range(8)]
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] + ARGS
INS = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#]*)')
REL = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\w+)\t(\S+)')
SYM = re.compile(r'^([0-9a-f]+) <(.+)>:$')
REGS = set(['zero', 'ra', 'sp', 'gp', 'tp', 's0', 's1', 'fp'] + ['t%d' % i for i in range(7)] +
           ['a%d' % i for i in range(8)] + ['s%d' % i for i in range(12)])


labels = {}


def parse(path):
    funcs = {}
    sec = None
    cur = None
    for ln in open(path):
        ln = ln.rstrip('\n')
        if ln.startswith('Disassembly of section'):
            sec = ln.split()[-1].rstrip(':')
            cur = None
            continue
        m = SYM.match(ln)
        if m:
            if m.group(2).startswith('.L'):
                if cur is not None:
                    labels.setdefault(id(cur), set()).add(int(m.group(1), 16))
                continue
            cur = []
            funcs.setdefault(m.group(2), []).append((sec, cur))
            continue
        r = REL.match(ln)
        if r and cur is not None and cur:
            cur[-1][3].append((int(r.group(1), 16), r.group(2), r.group(3)))
            continue
        m = INS.match(ln)
        if m and cur is not None:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
            cur.append([int(m.group(1), 16), m.group(2), ops, []])
    return funcs


def regs_in(op):
    out = []
    m = re.match(r'^-?\d+\((\w+)\)$', op)
    if m:
        return [m.group(1)]
    if op in REGS:
        return [op]
    return []


def check(funcs, fn, reg, depth=0, seen=None, trail=()):
    seen = seen if seen is not None else set()
    key = (fn, reg)
    if key in seen:
        return []
    seen.add(key)
    if fn not in funcs:
        return [('NO_BODY', fn, reg, trail)]
    if len(funcs[fn]) != 1:
        return [('MULTIPLE_BODIES', fn, reg, trail)]
    sec, insns = funcs[fn][0]
    idx = {a: i for i, (a, _, _, _) in enumerate(insns)}
    res = []
    states = {insns[0][0]: frozenset([reg])}
    work = [insns[0][0]]
    while work:
        a = work.pop()
        i = idx[a]
        live = set(states[a])
        _, mn, ops, rel = insns[i]
        ops = ['s0' if o == 'fp' else o for o in ops]
        nxt = insns[i + 1][0] if i + 1 < len(insns) else None
        succ = []
        fall = True
        callee = None
        for _, rt, sym in rel:
            if rt in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT') or (rt == 'R_RISCV_JAL' and not sym.startswith('.L')):
                callee = sym
        if mn == 'auipc':
            # part of a call pair: the call is on the following jalr; auipc writes rd only
            live.discard(ops[0])
        elif mn in ('jalr', 'jr', 'ret') or (mn in ('j', 'jal') and callee):
            if mn == 'ret':
                fall = False
            else:
                # call or tail call
                target_reg = None
                if mn in ('jalr', 'jr'):
                    o = ops[-1]
                    target_reg = regs_in(o)[0] if regs_in(o) else None
                # callee from the auipc+jalr reloc lives on the auipc insn
                if callee is None and i > 0:
                    for _, rt, sym in insns[i - 1][3]:
                        if rt in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT'):
                            callee = sym
                if target_reg in live and callee is None:
                    res.append(('USE_AS_TARGET', fn, reg, trail + ('%x' % a,)))
                tail = mn == 'jr' or (mn == 'jalr' and ops and ops[0] == 'zero') or mn == 'j'
                la = [r for r in live if r in ARGS]
                if la:
                    if callee:
                        for r in la:
                            res += check(funcs, callee, r, depth + 1, seen, trail + ('%s@%x' % (fn, a),))
                    else:
                        res.append(('UNKNOWN_CALLEE', fn, ','.join(la), trail + ('%x' % a,)))
                if tail:
                    fall = False
                    if callee is None and mn in ('jr', 'jalr'):
                        # may be a switch: continue at every local label (conservative)
                        succ.extend(labels.get(id(insns), ()))
                else:
                    for r in CALLER:
                        live.discard(r)
        elif mn == 'j':
            fall = False
            succ.append(int(ops[-1].split()[0], 16))
        elif mn.startswith('b') and mn not in ('bseti',):
            srcs = [r for o in ops[:-1] for r in regs_in(o)]
            if any(r in live for r in srcs):
                res.append(('USE', fn, reg, trail + ('%x %s %s' % (a, mn, ','.join(ops)),)))
            succ.append(int(ops[-1].split()[0], 16))
        elif mn in ('sw', 'sh', 'sb'):
            srcs = regs_in(ops[0]) + regs_in(ops[1])
            if any(r in live for r in srcs):
                res.append(('USE', fn, reg, trail + ('%x %s %s' % (a, mn, ','.join(ops)),)))
        elif mn in ('mv',) and ops[1] in live:
            res.append(('COPY', fn, reg, trail + ('%x %s %s' % (a, mn, ','.join(ops)),)))
            live.add(ops[0])
        else:
            if ops:
                srcs = [r for o in ops[1:] for r in regs_in(o)]
                if any(r in live for r in srcs):
                    res.append(('USE', fn, reg, trail + ('%x %s %s' % (a, mn, ','.join(ops)),)))
                if ops[0] in REGS:
                    live.discard(ops[0])
        if mn in ('unimp', 'ebreak', 'mret'):
            fall = False
        if fall and nxt is not None:
            succ.append(nxt)
        for s in succ:
            if s not in idx:
                continue
            ns = frozenset(live)
            if s in states:
                j = states[s] | ns
                if j != states[s]:
                    states[s] = j
                    work.append(s)
            else:
                states[s] = ns
                work.append(s)
    return res


def main():
    funcs = parse(sys.argv[1])
    for pair in sys.argv[2:]:
        fn, reg = pair.split(':')
        r = check(funcs, fn, reg)
        if not r:
            print('%s:%s\tNOT_READ' % (fn, reg))
        for x in r:
            print('%s:%s\t%s\t%s\t%s' % (fn, reg, x[0], x[1], ' > '.join(x[3])))


if __name__ == '__main__':
    main()
