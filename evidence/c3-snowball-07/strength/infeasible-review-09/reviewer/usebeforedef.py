#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 09 (infeasible-review-09); shipped unchanged otherwise.
"""Arity check: does FUNC read REG's incoming value before defining it on any path?
Calls (jal/jalr ra) are listed separately: if REG is still incoming at a call,
the nested callee is printed so it can be checked in turn.
Usage: usebeforedef.py LISTING REG FUNC[,FUNC...]
"""
import re, sys
LINE = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*(?:#.*)?$')
SYM = re.compile(r'^([0-9a-f]+) <(.+)>:$')
BR = {'beq','bne','blt','bge','bltu','bgeu','bgt','ble','bgtu','bleu','beqz','bnez','bltz','bgez','blez','bgtz'}
NODEST = {'sw','sh','sb'} | BR | {'jr','ret','csrw','csrs','csrc','fence','ebreak','unimp','wfi','mret','c.nop','nop','j'}


def parse(path):
    funcs, cur = {}, None
    rel = None
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = SYM.match(ln)
        if m and not m.group(2).startswith('.L'):
            cur = []
            funcs.setdefault(m.group(2), []).append(cur)
            continue
        r = re.search(r'R_RISCV_CALL(?:_PLT)?\s+(\S+)', ln)
        if r and cur:
            cur[-1] = cur[-1][:3] + (r.group(1),)
            continue
        m = LINE.match(ln)
        if m and cur is not None:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
            cur.append((int(m.group(1), 16), m.group(2), ops, None))
    return funcs


def regs_in(o):
    m = re.match(r'^-?\d+\((\w+)\)$', o)
    if m:
        return [m.group(1)]
    return [o] if re.match(r'^[a-z][a-z0-9]*$', o) else []


def check(insns, reg):
    idx = {a: i for i, (a, *_) in enumerate(insns)}
    work, seen, uses, calls = [insns[0][0]], set(), [], []
    while work:
        a = work.pop()
        if a in seen:
            continue
        seen.add(a)
        i = idx[a]
        _, mn, ops, tgt = insns[i]
        nxt = insns[i + 1][0] if i + 1 < len(insns) else None
        isdest = mn not in NODEST and not (mn in ('jal', 'jalr') ) and ops
        srcs = ops[1:] if isdest else ops
        if mn in ('jal', 'jalr') and not (mn == 'jalr' and ops and ops[0] == 'zero'):
            if mn == 'jal' and len(ops) == 1 or (mn == 'jal' and ops[0] == 'zero'):
                pass
        rd = []
        for o in srcs:
            rd += regs_in(o)
        if mn in ('jal', 'jalr', 'j', 'jr', 'ret'):
            rd = [r for r in rd if r not in ('ra', 'zero')] if mn in ('jalr', 'jr') else []
        if reg in rd and mn not in ('jal',):
            if mn in ('jalr',) and ops and ops[-1] != reg:
                pass
            else:
                uses.append((a, mn, ','.join(ops)))
        # control
        succ = []
        if mn in BR:
            succ = [int(ops[-1].split()[0], 16), nxt]
        elif mn == 'j' or (mn == 'jal' and ops and ops[0] == 'zero'):
            t = int(ops[-1].split()[0], 16)
            if t in idx:
                succ = [t]
            else:
                calls.append((a, 'tailcall ' + ops[-1]))
        elif mn in ('jal', 'jalr') and not (mn == 'jalr' and ops and ops[0] == 'zero'):
            if not tgt and i > 0 and insns[i - 1][1] == 'auipc':
                tgt = insns[i - 1][3]
            calls.append((a, 'call ' + (tgt or ' '.join(ops))))
            continue  # after a call the incoming value is dead by ABI
        elif mn in ('ret', 'jr') or (mn == 'jalr' and ops and ops[0] == 'zero'):
            succ = []
            if mn == 'jr' and ops and ops[0] != 'ra':
                if i > 0 and insns[i - 1][1] == 'auipc' and insns[i - 1][3]:
                    calls.append((a, 'tailcall ' + insns[i - 1][3]))
                else:
                    calls.append((a, 'jr %s (switch: all insns treated as successors)' % ops[0]))
                    succ = [x[0] for x in insns]
        else:
            succ = [nxt]
        if isdest and ops[0] == reg and mn not in BR:
            continue  # defined: stop following incoming value on this path
        if mn == 'auipc' and ops[0] == 'ra':
            pass
        work += [s for s in succ if s in idx]
    return uses, calls


def main():
    path, reg, names = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
    funcs = parse(path)
    for n in names:
        for k, body in enumerate(funcs.get(n, [])):
            if not body:
                continue
            uses, calls = check(body, reg)
            print('%s[%d] %s: uses_before_def=%s' % (n, k, reg, uses or 'none'))
            for c in calls:
                print('    %s still incoming at %08x %s' % (reg, c[0], c[1]))
        if n not in funcs:
            print('%s: not in listing' % n)


main()
