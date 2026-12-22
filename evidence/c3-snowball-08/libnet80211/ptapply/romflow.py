#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Flow-sensitive ROM g_ic tracker (adopted from review 68's romflow3.py, 2026-12-22, unchanged except
this header; it replaces pt-apply's romgic.py, which review 68 showed unsound).

    python3 -B romflow.py ROM_LISTING LO HI [CELL_ADDR_HEX] [--elf ROM_ELF]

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
import os, re, sys
from collections import defaultdict
_ELF = None
if '--elf' in sys.argv:   # romjr (2026-12-22): the ROM ELF for jump-table words; removed before the positional args
    _k = sys.argv.index('--elf'); _ELF = sys.argv[_k + 1]; del sys.argv[_k:_k + 2]
GP = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x3fcdf860   # optional 4th arg: another ROM pointer cell (espnow-res: g_chm 0x3fcdf864)
lo, hi = int(sys.argv[2]), int(sys.argv[3])
# romjr fix (2026-12-22): a `jr rX` other than `jr ra` used to end the path with no row. It is now
# classified by ../globals/romjr.py: a proven local jump table continues at the table's targets (before,
# the switch cases were never analysed); anything else is an indirect tail call and gets a call row
# ("tail jr") like jal/jalr. --elf ROM_ELF supplies the table words; without it no jr is a proven table, so
# every one is reported as a tail call and its path also continues at every instruction (fails closed).
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location('romjr', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'globals', 'romjr.py'))
romjr = _ilu.module_from_spec(_sp); _sp.loader.exec_module(romjr)
_img = romjr.RomImage(_ELF) if _ELF else None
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
        if mn in ('jr', 'c.jr') and ops(o) and ops(o)[0] != 'ra':
            c, tg = jrclass(i)
            if c == 'table': return [] if tg is None else sorted(idx[t] for t in tg if t in idx)
            return [] if _img is not None else list(range(len(ins)))
        if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and o.split(',')[0] in ('zero', 'x0')): return []
        if mn.startswith('b') or mn in ('c.beqz', 'c.bnez'):
            t = target(o)
            if t in idx: s.append(idx[t])
        if i + 1 < len(ins): s.append(i + 1)
        return s
    _jr = {}
    def jrclass(i):
        if i not in _jr:
            _jr[i] = romjr.classify(ins[:i + 1], ins[0][0], ins[-1][0], _img.read_word if _img else (lambda a: None))
        return _jr[i]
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
                if v: new.add(v)
        elif mn in ('mv', 'c.mv') and len(p) == 2:
            new |= st.get(p[1], set())
        elif mn in ('add', 'c.add', 'sub', 'or') and len(p) == 3:
            for r in p[1:]:
                if any(t == 'G' for t, k in st.get(r, ())): new.add(('G', None))
        elif mn in ('lw', 'c.lw') and len(p) == 2:
            m = MEM.fullmatch(p[1])
            if m:
                imm = int(m[1], 0)
                for t, k in st.get(m[2], ()):
                    if (t == 'L' and k + imm == GP) or (t == 'P' and k + imm == 0): new.add(('G', 0))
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
        if mn in ('jr', 'c.jr') and p and p[0] != 'ra' and jrclass(i)[0] == 'tail':
            g = [r for r in ARGS if any(t == 'G' for t, k in st.get(r, ()))]
            if g: hits.add('%x tail jr %s with g_ic in %s' % (a, p[0], ','.join('%s=%s' % (r, sorted(str(k) for t, k in st[r] if t == 'G')) for r in g)))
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
