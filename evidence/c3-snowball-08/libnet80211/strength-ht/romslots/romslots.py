#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every read of the net80211_funcs table (strength-ht2 v2, after review 56): a may-dataflow over
each function's control-flow graph. It does not use objdump's `# <symbol>` comments.

Modes:
  rom DIS     `objdump -d` of a C3 ROM ELF. Seeds come from constant tracking over the CFG
              (lui/auipc/li/addi/mv; must-constants, so they join only when equal). A register
              holding 0x3fcdf86c is A (&net80211_funcs); `lw rd,0(A)`, or any `lw` whose address
              is the constant 0x3fcdf86c, gives P (the table pointer). With --lo12seed, an
              over-approximation also seeds `addi rd,rX,-1940` as A and `lw rd,-1940(rX)` as P,
              whatever rX holds.
  flash DIS   `objdump -dr` of a relocatable object. Seeds come from R_RISCV_LO12_I/S naming
              net80211_funcs.

Tags: A, P, P+k (an interior table pointer), S<k> (a slot value). They flow through registers,
`mv`, `addi`, and stack slots. Stack slots are keyed by frame offset, with sp's displacement
tracked. Tags join over both branch arms and loops. Caller-saved registers are cleared at calls.

Events (one line per instruction and kind):
  SEED, SLOT-READ k, CALL-THROUGH (jalr of a tagged register), TAIL-THROUGH, SPILL,
  ESCAPE-STORE (a tag stored to non-stack memory), ESCAPE-ARG-aN (a tag in an argument register at
  a call or tail jump), ESCAPE-RET, COMPUTED (any other arithmetic or load on a tag),
  TABLE-WRITE k, WRITE-GLOBAL, UNKNOWN-SP, NO-CONVERGENCE.

  python3 romslots.py rom|flash DIS [--lo12seed]     prints TSV: function, address, event, detail, insn"""
import re, sys

ADDR = 0x3fcdf86c
INS = re.compile(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
HDR = re.compile(r'^([0-9a-f]+) <([^>]*)>:')
CALLER = {'ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7'}
ARGS = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
LOADS = {'lw', 'lh', 'lhu', 'lb', 'lbu'}; STORES = {'sw', 'sh', 'sb'}
NODEST = STORES | {'j', 'jr', 'ret', 'nop', 'fence', 'fence.i', 'ecall', 'ebreak', 'mret', 'wfi',
                   'csrw', 'csrs', 'csrc', 'csrwi', 'csrsi', 'csrci', 'unimp'}

def ops(s):
    s = re.sub(r'<[^>]*>', '', s.split('#')[0]).strip()
    return [x.strip() for x in s.split(',')] if s else []
def mem(x):
    m = re.fullmatch(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)', x or '')
    return (int(m[1], 0), m[2]) if m else None
def isbranch(op): return op.startswith('b') and op not in ('bclr', 'bset', 'binv', 'bext')
def num(s):
    try: return int(s, 0)
    except ValueError: return None

def parse(path, mode):
    fns, cur = [], None
    for l in open(path):
        if l.startswith('Disassembly of section'):
            cur = None; continue
        m = HDR.match(l)
        if m:
            if m[2].startswith('.L'): continue
            cur = (m[2], []); fns.append(cur); continue
        m = REL.match(l)
        if m and cur and cur[1]: cur[1][-1]['rel'].append((m[2], m[3])); continue
        m = INS.match(l)
        if m and cur is not None:
            cur[1].append(dict(a=int(m[1], 16), op=m[2], o=ops(m[3]), rel=[], raw=l.strip().split('#')[0].strip()))
    return fns

def analyse(fn, I, mode, lo12seed, out):
    idx = {x['a']: k for k, x in enumerate(I)}
    def succs(k):
        x = I[k]; op = x['op']; o = x['o']
        if op in ('ret', 'jr', 'mret'): return []
        if op == 'j':
            t = num('0x' + o[-1]) if o else None
            return [idx[t]] if t in idx else []
        if isbranch(op):
            t = num('0x' + o[-1]); return ([k + 1] if k + 1 < len(I) else []) + ([idx[t]] if t in idx else [])
        return [k + 1] if k + 1 < len(I) else []
    seen = set()
    def E(k, kind, d=''):
        key = (k, kind, str(d))
        if key not in seen:
            seen.add(key); out.append((fn, hex(I[k]['a']), kind, str(d), I[k]['raw']))
    IN = {0: ({}, {}, 0)}; work = [0]; visits = 0
    def join(s1, s2):
        c = {r: v for r, v in s1[0].items() if s2[0].get(r) == v}
        t = {l: s1[1].get(l, frozenset()) | s2[1].get(l, frozenset()) for l in set(s1[1]) | set(s2[1])}
        return (c, t, s1[2] if s1[2] == s2[2] else None)
    while work:
        visits += 1
        if visits > 400000: E(0, 'NO-CONVERGENCE'); return
        k = work.pop(); c, t, sp = IN[k]; c = dict(c); t = dict(t); x = I[k]; op, o = x['op'], x['o']
        T = lambda r: t.get(r, frozenset())
        def setr(r, tags):
            if r == 'zero': return
            if tags: t[r] = frozenset(tags)
            else: t.pop(r, None)
        def setc(r, v):
            if v is None: c.pop(r, None)
            else: c[r] = v & 0xffffffff
        seed = None
        if mode == 'flash':
            for rt, sym in x['rel']:
                if sym == 'net80211_funcs':
                    if rt == 'R_RISCV_LO12_I': seed = 'P' if op == 'lw' else ('A' if op in ('addi', 'mv') else 'other')
                    elif rt == 'R_RISCV_LO12_S': E(k, 'WRITE-GLOBAL', op)
            if seed == 'other': E(k, 'SEED-UNHANDLED', op)
        if op == 'lui' and len(o) == 2 and num(o[1]) is not None:
            setc(o[0], num(o[1]) << 12); setr(o[0], set())
        elif op == 'auipc' and len(o) == 2 and num(o[1]) is not None:
            setc(o[0], x['a'] + (num(o[1]) << 12)); setr(o[0], set())
        elif op == 'li' and len(o) == 2:
            setc(o[0], num(o[1])); setr(o[0], set())
        elif op == 'mv' and len(o) == 2:
            nt = set(T(o[1]))
            if seed == 'A': nt.add('A'); E(k, 'SEED', 'A')
            setc(o[0], c.get(o[1])); setr(o[0], nt)
        elif op == 'addi' and len(o) == 3 and num(o[2]) is not None:
            imm = num(o[2])
            if o[0] == 'sp' and o[1] == 'sp':
                sp = None if sp is None else sp + imm
            else:
                setc(o[0], None if c.get(o[1]) is None else c[o[1]] + imm)
                nt = set()
                for tg in T(o[1]):
                    if tg == 'P': nt.add('P+%d' % imm)
                    elif tg.startswith('P+'): nt.add('P+%d' % (int(tg[2:]) + imm))
                    else: E(k, 'COMPUTED', 'addi on ' + tg); nt.add('?' + tg)
                if c.get(o[0]) == ADDR or seed == 'A' or (mode == 'rom' and lo12seed and imm == -1940):
                    nt.add('A'); E(k, 'SEED', 'A')
                setr(o[0], nt)
        elif op in LOADS and len(o) == 2 and mem(o[1]):
            off, b = mem(o[1]); rd = o[0]; nt = set()
            if b == 'sp':
                if sp is None: E(k, 'UNKNOWN-SP')
                else: nt |= t.get(('sp', sp + off), frozenset())
            addr = None if c.get(b) is None else (c[b] + off) & 0xffffffff
            for tg in T(b):
                if tg == 'A':
                    if off == 0 and op == 'lw': nt.add('P')
                    else: E(k, 'COMPUTED', 'load A%+d' % off)
                elif tg == 'P' or tg.startswith('P+'):
                    s = (0 if tg == 'P' else int(tg[2:])) + off; E(k, 'SLOT-READ', s); nt.add('S%d' % s)
                else: E(k, 'COMPUTED', 'load through ' + tg)
            if op == 'lw' and (addr == ADDR or seed == 'P' or (mode == 'rom' and lo12seed and off == -1940)):
                nt.add('P'); E(k, 'SEED', 'P')
            setc(rd, None); setr(rd, nt)
        elif op in STORES and len(o) == 2 and mem(o[1]):
            off, b = mem(o[1]); v = o[0]
            if b == 'sp' and sp is not None:
                if T(v): t[('sp', sp + off)] = T(v); E(k, 'SPILL', ','.join(sorted(T(v))))
                else: t.pop(('sp', sp + off), None)
            elif T(v): E(k, 'ESCAPE-STORE', ','.join(sorted(T(v))))
            addr = None if c.get(b) is None else (c[b] + off) & 0xffffffff
            if addr == ADDR: E(k, 'WRITE-GLOBAL', op)
            for tg in T(b):
                if tg == 'P' or tg.startswith('P+'): E(k, 'TABLE-WRITE', (0 if tg == 'P' else int(tg[2:])) + off)
                elif tg == 'A': E(k, 'WRITE-GLOBAL', op)
        elif op in ('jalr', 'jal'):
            if op == 'jalr' and o and T(o[0] if '(' not in o[0] else mem(o[0])[1]):
                E(k, 'CALL-THROUGH', ','.join(sorted(T(o[0]))))
            for r in ARGS:
                if T(r): E(k, 'ESCAPE-ARG-' + r, ','.join(sorted(T(r))))
            for r in CALLER: t.pop(r, None); c.pop(r, None)
        elif op == 'jr':
            if o and T(o[0]): E(k, 'TAIL-THROUGH', ','.join(sorted(T(o[0]))))
            for r in ARGS:
                if T(r): E(k, 'ESCAPE-ARG-' + r, ','.join(sorted(T(r))))
        elif op == 'ret':
            if T('a0') or T('a1'): E(k, 'ESCAPE-RET', ','.join(sorted(T('a0') | T('a1'))))
        elif op == 'j':
            tg = num('0x' + o[-1]) if o else None
            if tg not in idx:
                for r in ARGS:
                    if T(r): E(k, 'ESCAPE-ARG-' + r, ','.join(sorted(T(r))))
        elif isbranch(op):
            pass
        else:
            for r in o[1:]:
                if T(r): E(k, 'COMPUTED', op + ' on ' + ','.join(sorted(T(r))))
            if o and op not in NODEST:
                if o[0] == 'sp': sp = None; E(k, 'UNKNOWN-SP')
                else: setr(o[0], set()); setc(o[0], None)
        ns = (c, t, sp)
        for s in succs(k):
            old = IN.get(s); new = ns if old is None else join(old, ns)
            if old is None or new != old: IN[s] = new; work.append(s)

def main():
    mode, path = sys.argv[1], sys.argv[2]
    lo12seed = '--lo12seed' in sys.argv[3:]
    out = []
    for fn, I in parse(path, mode):
        if I: analyse(fn, I, mode, lo12seed, out)
    for e in out: print('\t'.join(e))

if __name__ == '__main__':
    main()
