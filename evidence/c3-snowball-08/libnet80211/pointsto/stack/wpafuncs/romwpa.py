#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM readers of a callback table held at g_ic+HOLDER (pt-wpafuncs; ptapply/romflow.py with three additions:
a word load of g_ic+HOLDER yields T, the table pointer; a load through T is a slot read (row `slot+K`);
a call through a register loaded from slot K is a slot call (row `calls slot K`). Loads of g_ic at an
unknown offset are rows too (`g_ic+? load`), since they may read the holder. The original header follows.)

    python3 -B romwpa.py ROM_LISTING LO HI HOLDER

Flow-sensitive ROM g_ic tracker (adopted from review 68's romflow3.py, 2026-12-22).

ROM_LISTING is `objdump -d --no-show-raw-insn` of a C3 ROM ELF. Per function that contains a
`lui r,0x3fce0`, a forward may-analysis over the function's CFG tracks &g_ic_ptr+k (from lui/addi), and
g_ic+k (a load of word 0 of g_ic_ptr, in either the `lw x,-1952(r)` or the `addi r,r,-1952; lw x,0(r)`
form), through addi/mv, with kills on every other write and caller-saved clobbers at calls. For each
function that derives g_ic it prints: stores whose g_ic byte range overlaps [LO, HI]; stores through
g_ic+unknown; stores of a g_ic-derived value (retention); calls with a g_ic-derived value in a0..a7
(the escape rows). Addresses, mnemonics and g_ic offsets only; no instruction text.

Intraprocedural: a g_ic value that reaches a callee is reported as a call row, to be classed.
Controls: controls/romflow-control.s (controls/run-romflow.sh): three store forms found, a
different-global load through a recycled lui register rejected; on the real ROM listings the known
writers of g_ic+582 (wifi_rf_phy_enable/disable) and +583 (ieee80211_ampdu_start_age_timer) found."""
import re, sys
from collections import defaultdict
GP = 0x3fcdf860
lo, hi = int(sys.argv[2]), int(sys.argv[3])
HOLD = int(sys.argv[4])
FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
body, cur = {}, None
for l in open(sys.argv[1]):
    m = FN.match(l)
    if m: cur = m[2]; body[cur] = []; continue
    m = INS.match(l)
    if m and cur: body[cur].append((int(m[1], 16), m[2], m[3].split('#')[0].strip()))
W = {'sw': 4, 'sh': 2, 'sb': 1, 'c.sw': 4, 'c.swsp': 4}
NOWRITE = set(W) | {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz',
                    'bgt', 'ble', 'bgtu', 'bleu', 'j', 'jr', 'ret', 'fence', 'fence.i', 'ecall', 'ebreak', 'mret',
                    'wfi', 'nop', 'c.nop', 'unimp', 'c.j', 'c.jr', 'c.beqz', 'c.bnez'}
CALLER = ['ra', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6']
ARGS = CALLER[1:9]
MEM = re.compile(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)')
def ops(o): return [x.strip() for x in o.split(',')] if o else []
def target(o):
    m = re.search(r'\b([0-9a-f]{8})\b', o)
    return int(m[1], 16) if m else None
def capped(t, k):
    if t == 'P' and abs(k) > 64: return None
    if t == 'G' and k is not None and abs(k) > 4096: return ('G', None)
    return (t, k)

nf = 0
for f, ins in body.items():
    if not any(mn in ('lui', 'c.lui') and o.endswith(',0x3fce0') for a, mn, o in ins): continue
    idx = {a: i for i, (a, mn, o) in enumerate(ins)}
    def succ(i):
        a, mn, o = ins[i]
        s = []
        if mn in ('j', 'c.j'): t = target(o); return [idx[t]] if t in idx else []
        if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and o.split(',')[0] in ('zero', 'x0')): return []
        if mn.startswith('b') or mn in ('c.beqz', 'c.bnez'):
            t = target(o)
            if t in idx: s.append(idx[t])
        if i + 1 < len(ins): s.append(i + 1)
        return s
    IN = [None] * len(ins); IN[0] = {}
    work = [0]; hits = set()
    def transfer(i, st):
        a, mn, o = ins[i]; p = ops(o); st = {r: set(v) for r, v in st.items()}
        new = set()
        if mn in ('lui', 'c.lui') and len(p) == 2:
            c = int(p[1], 0) << 12
            if abs(c - GP) < 0x1000: new.add(('L', c))
        elif mn in ('addi', 'c.addi', 'addi16sp') and len(p) == 3:
            imm = int(p[2], 0)
            for t, k in st.get(p[1], ()):
                v = None
                if t == 'L': v = capped('P', k + imm - GP)
                elif t == 'P': v = capped('P', k + imm)
                elif t == 'G': v = capped('G', None if k is None else k + imm)
                elif t == 'T': v = ('T', k + imm)
                if v: new.add(v)
        elif mn in ('mv', 'c.mv') and len(p) == 2:
            new |= st.get(p[1], set())
        elif mn in ('add', 'c.add', 'sub', 'or') and len(p) == 3:
            for r in p[1:]:
                if any(t == 'G' for t, k in st.get(r, ())): new.add(('G', None))
        elif mn in ('lw', 'c.lw', 'lh', 'lhu', 'lb', 'lbu') and len(p) == 2:
            m = MEM.fullmatch(p[1])
            if m:
                imm = int(m[1], 0)
                for t, k in st.get(m[2], ()):
                    if mn in ('lw', 'c.lw') and ((t == 'L' and k + imm == GP) or (t == 'P' and k + imm == 0)): new.add(('G', 0))
                    if t == 'G' and k is None: hits.add('%x %s g_ic+? load' % (a, mn))
                    elif t == 'G' and k + imm == HOLD and mn in ('lw', 'c.lw'): hits.add('%x holder load' % a); new.add(('T', 0))
                    elif t == 'G' and k + imm < HOLD + 4 and HOLD < k + imm + 4: hits.add('%x %s holder sub-word load' % (a, mn))
                    if t == 'T': hits.add('%x slot+%d load' % (a, k + imm)); new.add(('F', k + imm))
        elif mn in ('jalr', 'c.jalr', 'jr', 'c.jr') and p:
            r_ = MEM.fullmatch(p[-1])[2] if MEM.fullmatch(p[-1]) else p[-1]
            fs = sorted(k for t, k in st.get(r_, ()) if t == 'F')
            if fs: hits.add('%x calls slot %s' % (a, fs))
        if mn in W and len(p) == 2:
            m = MEM.fullmatch(p[1])
            if m:
                imm = int(m[1], 0)
                for t, k in st.get(m[2], ()):
                    if t != 'G': continue
                    if k is None: hits.add('%x %s g_ic+? (unknown index)' % (a, mn))
                    elif k + imm <= hi and k + imm + W[mn] > lo: hits.add('%x %s g_ic+%d' % (a, mn, k + imm))
                if any(t == 'G' for t, k in st.get(p[0], ())): hits.add('%x %s stores g_ic+%s value to %s' % (a, mn, sorted(str(k) for t, k in st[p[0]] if t == 'G'), p[1]))
            return st
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr', 'call') and not (mn == 'jalr' and p and p[0] in ('zero', 'x0')):
            g = [r for r in ARGS if any(t == 'G' for t, k in st.get(r, ()))]
            if g: hits.add('%x call %s with g_ic in %s' % (a, o.split()[-1], ','.join('%s=%s' % (r, sorted(str(k) for t, k in st[r] if t == 'G')) for r in g)))
            for r in CALLER: st.pop(r, None)
            return st
        if mn not in NOWRITE and p:
            st.pop(p[0], None)
            if new: st[p[0]] = new
        return st
    while work:
        i = work.pop()
        out = transfer(i, IN[i])
        for s in succ(i):
            old = IN[s]
            if old is None: IN[s] = {r: set(v) for r, v in out.items()}; work.append(s); continue
            ch = False
            for r, v in out.items():
                if not v <= old.get(r, set()): old.setdefault(r, set()).update(v); ch = True
            if ch: work.append(s)
    derives = any(st and any(t == 'G' for v in st.values() for t, k in v) for st in IN if st)
    if not derives: continue
    nf += 1
    print('%-32s %s' % (f, '; '.join(sorted(hits)) or '-'))
print('# functions deriving g_ic: %d' % nf)
