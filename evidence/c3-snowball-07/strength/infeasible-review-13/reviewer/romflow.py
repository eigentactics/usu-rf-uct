#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 13 (infeasible-review-13); shipped unchanged otherwise.
"""Reviewer's control-flow-aware taint scan of ROM code for uses of a pointer slot.

For each function (symbol region) in an objdump -d listing, run a forward
may-dataflow from the entry with constant propagation and taint tags:
  SLOT(off)  register holds address of the slot (+off)
  FLAG(off)  register holds the value loaded from the slot (+off), i.e. the
             published pointer
Branch successors and in-function jumps are followed; joins union the tags.
Stack spills (sw tagged, off(sp)) are tracked and restored.

Findings:
  LOAD_SLOT       pointer loaded from the slot (informational)
  STORE_THROUGH   store whose base register carries FLAG  (a write to the flag)
  STORE_SLOT      store to the slot itself
  ESCAPE_MEM      tagged value stored to non-stack memory
  ESCAPE_ARG      tagged value live in a0-a7 at a call / tail call
  ESCAPE_RET      tagged value in a0 at ret
  INDIRECT_JUMP   tagged value live at an unresolved jr (switch table)
  DERIVED         tagged value used in non-addi arithmetic
  UNRESOLVED_LO   load/store with the slot's lo12 immediate but unknown base
                  (possible slot access the constant tracker could not prove)
  UNREACHED       instructions in a region not reached from its entry
                  (re-analysed as extra entries with unknown state)
Usage: romflow.py LISTING SLOT_HEX [--json OUT]
"""
import json, re, sys
from collections import defaultdict

LINE = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*(?:#.*)?$')
SYM = re.compile(r'^([0-9a-f]+) <(.+)>:$')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
CALLER = ['ra'] + ['t%d' % i for i in range(7)] + ['a%d' % i for i in range(8)]
ARGS = ['a%d' % i for i in range(8)]
BR2 = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'bgt', 'ble', 'bgtu', 'bleu'}
BR1 = {'beqz', 'bnez', 'bltz', 'bgez', 'blez', 'bgtz'}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}


def parse(path):
    funcs, cur = [], None
    for ln in open(path):
        ln = ln.rstrip('\n')
        m = SYM.match(ln)
        if m and m.group(2).startswith('.L'):
            continue
        if m:
            cur = [m.group(2), int(m.group(1), 16), []]
            funcs.append(cur)
            continue
        m = LINE.match(ln)
        if m and cur is not None:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
            cur[2].append((int(m.group(1), 16), m.group(2), ops))
    return funcs


def norm(r):
    return {'fp': 's0', 'x0': 'zero'}.get(r, r)


def imm(s):
    try:
        return int(s, 0)
    except ValueError:
        return None


def join(a, b):
    regs = {}
    for k in set(a[0]) | set(b[0]):
        x, y = a[0].get(k), b[0].get(k)
        if x == y:
            regs[k] = x
        elif isinstance(x, set) or isinstance(y, set):
            regs[k] = (x if isinstance(x, set) else set()) | (y if isinstance(y, set) else set())
        else:
            regs[k] = None
    stk = {}
    for k in set(a[1]) | set(b[1]):
        stk[k] = a[1].get(k, set()) | b[1].get(k, set())
    return (regs, stk)


def analyse(name, insns, slot, findings, entries=None, init=None):
    idx = {a: i for i, (a, _, _) in enumerate(insns)}
    lo = insns[0][0] if insns else 0
    hi = insns[-1][0] if insns else 0
    states = {}
    work = []
    for e in (entries or [lo]):
        st = {'zero': 0}
        if init and e == lo:
            st.update({r: {('FLAG', 0)} for r in init})
        states[e] = (st, {})
        work.append(e)
    seen = set()
    rec = lambda kind, a, detail: findings.add((kind, name, a, detail))
    iters = 0
    while work and iters < 200000:
        iters += 1
        a = work.pop()
        i = idx[a]
        regs, stk = dict(states[a][0]), dict(states[a][1])
        seen.add(a)
        _, mn, ops = insns[i]
        ops = [norm(o) for o in ops]
        succ = []
        nxt = insns[i + 1][0] if i + 1 < len(insns) else None
        fall = True

        def get(r):
            return regs.get(r)

        def tagged(r):
            v = regs.get(r)
            return v if isinstance(v, set) and v else None

        def setr(r, v):
            if r != 'zero':
                regs[r] = v

        if mn in ('lui',) and len(ops) == 2:
            setr(ops[0], (imm(ops[1]) << 12) & 0xffffffff)
        elif mn == 'auipc':
            setr(ops[0], (a + (imm(ops[1]) << 12)) & 0xffffffff)
        elif mn in ('li',):
            v = imm(ops[1])
            setr(ops[0], v & 0xffffffff if v is not None else None)
        elif mn in ('addi', 'mv'):
            rd, rs = ops[0], ops[1]
            k = imm(ops[2]) if mn == 'addi' else 0
            v = get(rs)
            if isinstance(v, set):
                setr(rd, {(t, (o + k) if isinstance(o, int) else o) for t, o in v})
            elif isinstance(v, int) and k is not None:
                setr(rd, (v + k) & 0xffffffff)
            else:
                setr(rd, None)
        elif mn in LOADS:
            rd = ops[0]
            m = MEM.match(ops[1])
            off, base = int(m.group(1)), norm(m.group(2))
            bv = get(base)
            newv = None
            if isinstance(bv, int):
                ea = (bv + off) & 0xffffffff
                if slot <= ea < slot + 4:
                    if mn == 'lw' and ea == slot:
                        newv = {('FLAG', 0)}
                        rec('LOAD_SLOT', a, '%s %s' % (mn, ','.join(ops)))
                    else:
                        rec('PARTIAL_SLOT_LOAD', a, '%s %s' % (mn, ','.join(ops)))
            elif isinstance(bv, set):
                for t, o in bv:
                    if t == 'SLOT':
                        if isinstance(o, int) and o + off == 0 and mn == 'lw':
                            newv = {('FLAG', 0)}
                            rec('LOAD_SLOT', a, 'via SLOT reg: %s %s' % (mn, ','.join(ops)))
                        else:
                            rec('PARTIAL_SLOT_LOAD', a, '%s %s' % (mn, ','.join(ops)))
                    elif t == 'FLAG':
                        rec('READ_THROUGH', a, '%s %s off=%s' % (mn, ','.join(ops), (o + off) if isinstance(o, int) else o))
            elif base == 'sp' and off in stk and stk[off]:
                newv = set(stk[off])
                rec('STACK_RELOAD', a, '%s %s' % (mn, ','.join(ops)))
            elif bv is None and base != 'sp' and off == ((slot & 0xfff) ^ 0x800) - 0x800:
                rec('UNRESOLVED_LO', a, '%s %s' % (mn, ','.join(ops)))
            setr(rd, newv)
        elif mn in STORES:
            src = ops[0]
            m = MEM.match(ops[1])
            off, base = int(m.group(1)), norm(m.group(2))
            bv = get(base)
            sv = tagged(src)
            if isinstance(bv, set):
                for t, o in bv:
                    eo = (o + off) if isinstance(o, int) else o
                    rec('STORE_THROUGH' if t == 'FLAG' else 'STORE_SLOT', a, '%s %s off=%s' % (mn, ','.join(ops), eo))
            elif isinstance(bv, int) and slot <= ((bv + off) & 0xffffffff) < slot + 4:
                rec('STORE_SLOT', a, '%s %s' % (mn, ','.join(ops)))
            elif bv is None and base != 'sp' and off == ((slot & 0xfff) ^ 0x800) - 0x800:
                rec('UNRESOLVED_LO', a, '%s %s' % (mn, ','.join(ops)))
            if sv:
                if base == 'sp':
                    stk[off] = set(sv)
                    rec('STACK_SPILL', a, '%s %s' % (mn, ','.join(ops)))
                else:
                    rec('ESCAPE_MEM', a, '%s %s' % (mn, ','.join(ops)))
            elif base == 'sp' and off in stk:
                stk[off] = set()
        elif mn in BR2 or mn in BR1:
            tgt = int(ops[-1].split()[0], 16)
            succ.append(tgt)
        elif mn in ('j', 'jal') and (mn == 'j' or (len(ops) == 2 and ops[0] == 'zero')):
            tgt = int(ops[-1].split()[0], 16)
            fall = False
            if tgt in idx:
                succ.append(tgt)
            else:
                for r in ARGS:
                    if tagged(r):
                        rec('ESCAPE_ARG', a, 'tailcall %s %s=%s' % (ops[-1], r, sorted(tagged(r), key=str)))
        elif mn in ('jal', 'jalr') and not (mn == 'jalr' and ops and ops[0] == 'zero'):
            # call
            for r in ARGS:
                if tagged(r):
                    rec('ESCAPE_ARG', a, 'call %s %s=%s' % (' '.join(ops), r, sorted(tagged(r), key=str)))
            for r in CALLER:
                if not (KEEP and tagged(r)):
                    regs[r] = None
        elif mn == 'ret':
            fall = False
            if tagged('a0'):
                rec('ESCAPE_RET', a, 'a0=%s' % sorted(tagged('a0'), key=str))
        elif mn in ('jr',) or (mn == 'jalr' and ops and ops[0] == 'zero'):
            fall = False
            live = [r for r in regs if tagged(r)]
            if live:
                rec('INDIRECT_JUMP', a, 'live=%s' % live)
        elif mn in ('csrw', 'csrs', 'csrc') and tagged(ops[-1]):
            rec('DERIVED', a, '%s %s' % (mn, ','.join(ops)))
        else:
            # generic ALU: rd = first operand
            if ops and re.match(r'^[a-z][a-z0-9]*$', ops[0]):
                srcs = [o for o in ops[1:] if tagged(o)]
                if srcs:
                    rec('DERIVED', a, '%s %s' % (mn, ','.join(ops)))
                    tags = set()
                    for o in srcs:
                        tags |= {(t, '?') for t, _ in tagged(o)}
                    setr(ops[0], tags)
                else:
                    if mn in ('mret', 'wfi', 'fence', 'ebreak', 'unimp', 'c.nop', 'nop'):
                        pass
                    else:
                        setr(ops[0], None)
            if mn in ('unimp', 'ebreak', 'mret'):
                fall = False
        if fall and nxt is not None:
            succ.append(nxt)
        for s in succ:
            if s not in idx:
                continue
            ns = (regs, stk)
            if s in states:
                j = join(states[s], ns)
                if j != states[s]:
                    states[s] = j
                    work.append(s)
            else:
                states[s] = (dict(regs), dict(stk))
                work.append(s)
    return seen


KEEP = '--keep-across-calls' in sys.argv


def main():
    path, slot = sys.argv[1], int(sys.argv[2], 16)
    out = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    findings = set()
    unreached_total = 0
    init = sys.argv[sys.argv.index('--entry-taint') + 1].split(',') if '--entry-taint' in sys.argv else None
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    for name, start, insns in parse(path):
        if not insns or (only and name not in only):
            continue
        seen = analyse(name, insns, slot, findings, init=init)
        rest = [a for a, _, _ in insns if a not in seen]
        if rest:
            unreached_total += len(rest)
            # second pass: every unreached instruction that starts a block is an entry
            analyse(name, insns, slot, findings, entries=rest)
    res = sorted(findings, key=lambda f: (f[2], f[0]))
    summ = defaultdict(int)
    for f in res:
        summ[f[0]] += 1
    print('slot=%#x unreached_insns_reanalysed=%d' % (slot, unreached_total))
    for k in sorted(summ):
        print('  %-18s %d' % (k, summ[k]))
    for f in res:
        if f[0] not in ('LOAD_SLOT',):
            print('%-16s %-40s %08x %s' % f)
    if out:
        json.dump({'slot': hex(slot), 'summary': summ,
                   'findings': [dict(kind=k, func=n, addr=hex(a), detail=d) for k, n, a, d in res]},
                  open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
