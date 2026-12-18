#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 13 (infeasible-review-13); shipped unchanged otherwise.
"""Reviewer's relocation-aware may-dataflow for stores into a global object.

Usage: gpmflow.py OBJ SYM[,SYM2] TARGET_OFF WIDTH [--sections S1,S2] [--entry a0=OFF,...]
                  [--func NAME] [--json OUT]

Tracks registers holding &SYM+off (from HI20/LO12_I relocations, addi/mv
arithmetic, stack spills), across branches and switch jumps (an unresolved jr
propagates to every label in the section).  Reports:
  STORE_HIT      store whose byte range covers [TARGET, TARGET+WIDTH)
  STORE          any other store into SYM (offset, width)
  STORE_UNK      store through a tagged base with unknown offset
  ESCAPE_ARG     tagged value in a0-a7 at a call (callee named from reloc)
  ESCAPE_MEM     tagged value stored to non-stack memory
  ESCAPE_RET     tagged a0 at ret
  DERIVED        tagged value through non-addi arithmetic (offset becomes ?)
"""
import json, re, subprocess, sys
from collections import defaultdict

OBJDUMP = 'riscv32-esp-elf-objdump'
SEC = re.compile(r'^Disassembly of section (\S+):')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*(?:#.*)?$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\w+)\s+(\S+?)(?:([+-])0x([0-9a-f]+))?$')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
CALLER = ['ra'] + ['t%d' % i for i in range(7)] + ['a%d' % i for i in range(8)]
ARGS = ['a%d' % i for i in range(8)]


JT = set()


def jumptable_labels(obj):
    JT.clear()
    out = subprocess.run(['riscv32-esp-elf-readelf', '-rW', obj], capture_output=True, text=True).stdout
    for ln in out.splitlines():
        f = ln.split()
        if len(f) >= 5 and f[2] == 'R_RISCV_32' and f[4].startswith('.L'):
            JT.add(f[4])


def parse(obj):
    jumptable_labels(obj)
    out = subprocess.run([OBJDUMP, '-dr', '--no-show-raw-insn', obj], capture_output=True, text=True).stdout
    secs = {}
    cur = None
    for ln in out.splitlines():
        m = SEC.match(ln)
        if m:
            cur = secs.setdefault(m.group(1), {'ins': [], 'rel': defaultdict(list), 'labels': {}, 'jt': set(JT)})
            continue
        if cur is None:
            continue
        m = LAB.match(ln)
        if m:
            cur['labels'][int(m.group(1), 16)] = m.group(2)
            continue
        m = REL.match(ln)
        if m:
            add = int(m.group(5), 16) if m.group(5) else 0
            if m.group(4) == '-':
                add = -add
            cur['rel'][int(m.group(1), 16)].append((m.group(2), m.group(3), add))
            continue
        m = INS.match(ln)
        if m:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
            cur['ins'].append((int(m.group(1), 16), m.group(2), ops))
    return secs


def norm(r):
    return {'fp': 's0', 'x0': 'zero'}.get(r, r)


def widen(v):
    ps = [t for t in v if t[0] == 'P']
    if len(ps) > 6:
        v = frozenset(t for t in v if t[0] != 'P') | {('P', '?')}
    ls = [t for t in v if isinstance(t, str)]
    if len(ls) > 6:
        v = frozenset(t for t in v if not isinstance(t, str)) | {'*'}
    return frozenset(v)


def join(a, b):
    regs = {}
    for k in set(a[0]) | set(b[0]):
        regs[k] = widen(a[0].get(k, frozenset()) | b[0].get(k, frozenset()))
    stk = {}
    for k in set(a[1]) | set(b[1]):
        stk[k] = widen(a[1].get(k, frozenset()) | b[1].get(k, frozenset()))
    return (regs, stk)


def analyse(secname, sec, syms, target, width, findings, entry=None, start=None):
    ins = sec['ins']
    if not ins:
        return
    idx = {a: i for i, (a, _, _) in enumerate(ins)}
    labels = [a for a, n in sec['labels'].items() if a in idx and n in sec.get('jt', ())]
    rel = sec['rel']
    start = ins[0][0] if start is None else start
    init = {}
    for r, o in (entry or {}).items():
        init[r] = frozenset({('P', o)})
    states = {start: (init, {})}
    work = [start]
    # also every unreached instruction later gets analysed with empty state (no taint)
    rec = lambda kind, a, d: findings.add((kind, secname, a, d))
    pending_call = None
    it = 0
    while work and it < 500000:
        it += 1
        a = work.pop()
        i = idx[a]
        regs, stk = dict(states[a][0]), dict(states[a][1])
        _, mn, ops = ins[i]
        ops = [norm(o) for o in ops]
        rl = rel.get(a, [])
        symrel = [(t, s, ad) for t, s, ad in rl if s in syms]
        callrel = [s for t, s, ad in rl if t in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL')]
        nxt = ins[i + 1][0] if i + 1 < len(ins) else None
        succ, fall = [], True
        T = lambda r: regs.get(r, frozenset())
        P_ = lambda r: regs.get('L:' + r, frozenset())
        newprov = None
        if mn in LOADS:
            mm = MEM.match(ops[1])
            lo_s = [s_ for t_, s_, ad_ in rl if t_ == 'R_RISCV_LO12_I']
            b_ = norm(mm.group(2))
            if lo_s:
                newprov = frozenset({lo_s[0]})
            elif b_ == 'sp':
                newprov = regs.get('L:sp%s' % mm.group(1), frozenset())
            else:
                newprov = frozenset({('%s->%s' % (x, mm.group(1)))[:120] for x in P_(b_)})
        elif mn in ('mv',):
            newprov = P_(norm(ops[1]))
        elif mn in STORES and norm(MEM.match(ops[1]).group(2)) == 'sp':
            regs['L:sp%s' % MEM.match(ops[1]).group(1)] = P_(norm(ops[0]))
        provstr = lambda r: '|'.join(sorted(P_(r))) or '?'
        def setr(r, v):
            if r != 'zero':
                regs[r] = frozenset(v)

        if mn == 'lui':
            hi = [ad for t, s, ad in symrel if t == 'R_RISCV_HI20']
            setr(ops[0], {('HI', ad) for ad in hi})
        elif mn == 'auipc':
            if callrel:
                pending_call = callrel[0]
            setr(ops[0], set())
        elif mn in ('addi', 'mv'):
            lo = [ad for t, s, ad in symrel if t == 'R_RISCV_LO12_I']
            src = T(ops[1])
            if lo:
                setr(ops[0], {('P', ad) for ad in lo})
            else:
                k = int(ops[2], 0) if mn == 'addi' else 0
                nv = set()
                for t, o in src:
                    if t == 'P':
                        nv.add(('P', o + k if isinstance(o, int) else '?'))
                    elif t == 'HI':
                        nv.add(('P', '?'))
                        rec('HI_ADDI_NOREL', a, '%s %s' % (mn, ','.join(ops)))
                setr(ops[0], nv)
        elif mn in LOADS or mn in STORES:
            m = MEM.match(ops[1])
            off, base = int(m.group(1)), norm(m.group(2))
            w = LOADS.get(mn) or STORES.get(mn)
            lo = [ad for t, s, ad in symrel if t in ('R_RISCV_LO12_I', 'R_RISCV_LO12_S')]
            eas = set()
            for ad in lo:
                eas.add(ad)
            for t, o in T(base):
                if t == 'P':
                    eas.add(o + off if isinstance(o, int) else '?')
                elif t == 'HI' and not lo:
                    eas.add('?')
            if mn in STORES:
                for ea in eas:
                    d = '%s %s ea=%s w=%d' % (mn, ','.join(ops), ea, w)
                    if ea == '?':
                        rec('STORE_UNK', a, d)
                    elif ea <= target < ea + w or target <= ea < target + width:
                        rec('STORE_HIT', a, d)
                    else:
                        rec('STORE', a, d)
                sv = T(ops[0])
                if sv:
                    if base == 'sp':
                        stk[off] = sv
                    else:
                        rec('ESCAPE_MEM', a, '%s %s tags=%s' % (mn, ','.join(ops), sorted(sv, key=str)))
                elif base == 'sp':
                    stk.pop(off, None)
            else:
                nv = set()
                if base == 'sp' and off in stk:
                    nv = set(stk[off])
                setr(ops[0], nv)
        elif mn.startswith('b') and mn in ('beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'bgt', 'ble', 'bgtu', 'bleu',
                                          'beqz', 'bnez', 'bltz', 'bgez', 'blez', 'bgtz'):
            succ.append(int(ops[-1].split()[0], 16))
        elif mn == 'j':
            fall = False
            tgt = int(ops[-1].split()[0], 16)
            if callrel:
                for r in ARGS:
                    if T(r):
                        rec('ESCAPE_ARG', a, 'tail %s %s=%s' % (callrel[0], r, sorted(T(r), key=str)))
            elif tgt in idx:
                succ.append(tgt)
        elif mn == 'ret':
            fall = False
            if T('a0'):
                rec('ESCAPE_RET', a, 'a0=%s' % sorted(T('a0'), key=str))
        elif mn in ('jr',) or (mn == 'jalr' and ops and ops[0] == 'zero'):
            fall = False
            if pending_call and (ins[i - 1][1] == 'auipc'):
                for r in ARGS:
                    if T(r):
                        rec('ESCAPE_ARG', a, 'tail %s %s=%s' % (pending_call, r, sorted(T(r), key=str)))
            else:
                live = [r for r in ARGS if T(r)]
                # either an indirect tail call or a switch: be conservative, do both
                for r in live:
                    rec('ESCAPE_ARG', a, 'indirect-tail(jt=%d) %s[%s] %s=%s' % (len(labels), ' '.join(ops), provstr(norm(ops[-1]) if ops else ''), r, sorted(T(r), key=str)))
                succ.extend(labels)
            pending_call = None
        elif mn in ('jal', 'jalr'):
            callee = callrel[0] if callrel else (pending_call if mn == 'jalr' and ins[i - 1][1] == 'auipc' else 'indirect:' + ' '.join(ops) + '[' + provstr(norm(ops[-1]) if ops else '') + ']')
            for r in ARGS:
                if T(r):
                    rec('ESCAPE_ARG', a, 'call %s %s=%s' % (callee, r, sorted(T(r), key=str)))
            for r in CALLER:
                regs[r] = frozenset()
            pending_call = None
        else:
            if ops and re.match(r'^[a-z][a-z0-9]*$', ops[0]):
                srcs = [o for o in ops[1:] if T(o)]
                if srcs:
                    rec('DERIVED', a, '%s %s' % (mn, ','.join(ops)))
                    setr(ops[0], {('P', '?')})
                else:
                    setr(ops[0], set())
        if ops and re.match(r'^[a-z][a-z0-9]*$', ops[0]) and mn not in STORES and not mn.startswith('b') and mn not in ('j', 'jr', 'ret', 'jal', 'jalr'):
            regs['L:' + ops[0]] = newprov or frozenset()
        if mn in ('jal', 'jalr') and not (mn == 'jalr' and ops and ops[0] == 'zero'):
            for r in CALLER:
                regs['L:' + r] = frozenset()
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
                states[s] = ({k: v for k, v in regs.items()}, dict(stk))
                work.append(s)
    unreached = [x for x, _, _ in ins if x not in states]
    if unreached:
        rec('UNREACHED', start, '%d insns from %#x' % (len(unreached), unreached[0]))
        # Unreached code: rescan relocation-direct accesses only (no inherited taint)
        sub = {'ins': [t for t in ins if t[0] in set(unreached)], 'rel': rel, 'labels': sec['labels'], 'jt': sec.get('jt', set())}
        if sub['ins']:
            analyse(secname + '#unreached', sub, syms, target, width, findings)


def main():
    obj, syms = sys.argv[1], set(sys.argv[2].split(','))
    target, width = int(sys.argv[3], 0), int(sys.argv[4], 0)
    only = sys.argv[sys.argv.index('--sections') + 1].split(',') if '--sections' in sys.argv else None
    entry = {}
    if '--entry' in sys.argv:
        for kv in sys.argv[sys.argv.index('--entry') + 1].split(','):
            k, v = kv.split('=')
            entry[k] = int(v, 0)
    secs = parse(obj)
    findings = set()
    for name, sec in secs.items():
        if only and name not in only:
            continue
        if not only:
            if not any(s in syms for rl in sec['rel'].values() for _, s, _ in rl):
                continue
        analyse(name, sec, syms, target, width, findings, entry=entry if only else None)
    res = sorted(findings, key=lambda f: (f[1], f[2], f[0]))
    summ = defaultdict(int)
    for f in res:
        summ[f[0]] += 1
    print('obj=%s syms=%s target=%#x width=%d' % (obj, sorted(syms), target, width))
    for k in sorted(summ):
        print('  %-12s %d' % (k, summ[k]))
    for f in res:
        if f[0] != 'STORE':
            print('%-12s %-55s %6x %s' % f)
    if '--json' in sys.argv:
        json.dump([dict(kind=k, sec=s, addr=hex(a), detail=d) for k, s, a, d in res],
                  open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)


if __name__ == '__main__':
    main()
