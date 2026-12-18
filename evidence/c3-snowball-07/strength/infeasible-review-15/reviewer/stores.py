#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
"""Reviewer-15 store finder (written independently of review-13's gpmflow).

usage: stores.py OBJ SYM LO HI [--anchor .LANCHORn]
Forward may-analysis per section over objdump -dr output.  Abstract values:
  ('P', k)  address SYM+k        ('H', k)  %hi of SYM+k
  ('P', None) SYM + unknown      None unknown
Stack slots (sp-relative) are tracked.  At a label every predecessor state is
joined (sets of values).  Unresolved indirect jumps (jr not ra/t1 tail) send
state to every label in the section.
Reports stores overlapping [LO,HI), stores with unknown offset into SYM,
tagged args at calls, tagged values stored to memory, tagged ret.
"""
import re, subprocess, sys
from collections import defaultdict

obj, sym, LO, HI = sys.argv[1], sys.argv[2], int(sys.argv[3], 0), int(sys.argv[4], 0)
anchors = {sym}
if '--anchor' in sys.argv:
    anchors.add(sys.argv[sys.argv.index('--anchor') + 1])

out = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn', obj],
                     capture_output=True, text=True).stdout
SEC = re.compile(r'^Disassembly of section (\S+):')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*?)\s*(?:#.*)?$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\w+)\s+(\S+?)(?:\+0x([0-9a-f]+))?$')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
ST = {'sw': 4, 'sh': 2, 'sb': 1}
LD = {'lw', 'lh', 'lhu', 'lb', 'lbu'}
CLOB = ['ra'] + ['t%d' % i for i in range(7)] + ['a%d' % i for i in range(8)]

secs = []  # (name, [ins])
cur = None; fn = None
for ln in out.splitlines():
    m = SEC.match(ln)
    if m:
        cur = [m.group(1), []]; secs.append(cur); continue
    m = LAB.match(ln)
    if m:
        if not m.group(2).startswith('.L'):
            fn = m.group(2)
        continue
    m = REL.match(ln)
    if m and cur and cur[1]:
        cur[1][-1]['rel'].append((m.group(2), m.group(3), int(m.group(4) or '0', 16)))
        continue
    m = INS.match(ln)
    if m and cur is not None:
        ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
        cur[1].append({'a': int(m.group(1), 16), 'op': m.group(2), 'ops': ops, 'rel': [], 'fn': fn})


def tgt(ins):
    for o in ins['ops']:
        mm = re.match(r'^([0-9a-f]+)\s*<', o)
        if mm:
            return int(mm.group(1), 16)
    return None

reports = []
def rep(kind, ins, sec, msg):
    reports.append((kind, sec, ins['fn'], hex(ins['a']), ins['op'] + ' ' + ','.join(ins['ops']), msg))

def symrel(ins, kinds):
    for k, s, add in ins['rel']:
        if k in kinds and s in anchors:
            return add
    return None

def is_tag(v):
    return v is not None and v[0] == 'P'

for name, code in secs:
    if not code:
        continue
    idx = {ins['a']: i for i, ins in enumerate(code)}
    labels = set()
    for ins in code:
        t = tgt(ins)
        if t is not None and t in idx and ins['op'] not in ('jal', 'call'):
            labels.add(t)
    # state: dict reg/slot -> frozenset(values)
    states = defaultdict(dict)
    work = [0]
    states[0] = {}
    seen_in = {}
    def join(i, st):
        old = seen_in.get(i)
        if old is None:
            seen_in[i] = {k: set(v) for k, v in st.items()}
            return True
        ch = False
        keys = set(old) | set(st)
        for k in keys:
            a = old.get(k, {None}); b = st.get(k, {None})
            u = a | b
            ps = [v for v in u if v and v[0] == 'P' and v[1] is not None]
            if len(ps) > 6:
                u = (u - set(ps)) | {('P', None)}
            hs = [v for v in u if v and v[0] in ('H','C')]
            if len(hs) > 6:
                u = (u - set(hs)) | {None}
            if u != old.get(k):
                old[k] = u; ch = True
        return ch
    entry = {}
    if '--entry' in sys.argv:
        fnname, reg = sys.argv[sys.argv.index('--entry') + 1].split(':')
        if code[0]['fn'] != fnname:
            continue
        entry = {reg: {('P', 0)}}
    join(0, entry)
    work = [0]
    reported = set()
    while work:
        i = work.pop()
        st = {k: set(v) for k, v in seen_in[i].items()}
        while True:
            ins = code[i]; op = ins['op']; o = ins['ops']
            def g(r):
                return st.get(r, {None}) if r != 'zero' else {('C', 0)}
            def s(r, vals):
                if r and r != 'zero':
                    st[r] = set(vals)
            hi = symrel(ins, ('R_RISCV_HI20',))
            lo_i = symrel(ins, ('R_RISCV_LO12_I',))
            lo_s = symrel(ins, ('R_RISCV_LO12_S',))
            key = (ins['a'])
            fresh = True
            # generic: check stores
            if op in ST:
                mm = MEM.match(o[1]); w = ST[op]
                imm = int(mm.group(1)); base = mm.group(2)
                if lo_s is not None:
                    bvals = {('P', lo_s + imm)}  # hi part carries same sym
                else:
                    bvals = g(base) if base != 'sp' else set()
                for bv in bvals:
                    if is_tag(bv):
                        off = None if bv[1] is None else bv[1] + (imm if lo_s is None else 0)
                        if off is None:
                            if fresh: rep('STORE_UNK', ins, name, 'unknown offset')
                        elif off < HI and off + w > LO:
                            if fresh: rep('STORE_HIT', ins, name, 'off=%d w=%d' % (off, w))
                if any(is_tag(v) for v in g(o[0])) and base != 'sp':
                    if fresh: rep('ESCAPE_MEM', ins, name, 'value %s' % g(o[0]))
                if base == 'sp':
                    st['sp%d' % imm] = set(g(o[0]))
            elif op in LD:
                mm = MEM.match(o[1]); imm = int(mm.group(1)); base = mm.group(2)
                if base == 'sp':
                    s(o[0], st.get('sp%d' % imm, {None}))
                else:
                    s(o[0], {None})
            elif op == 'lui':
                s(o[0], {('H', hi)} if hi is not None else {None})
            elif op in ('addi', 'mv'):
                src = o[1]; imm = int(o[2]) if op == 'addi' else 0
                if lo_i is not None:
                    s(o[0], {('P', lo_i)})
                else:
                    nv = set()
                    for v in g(src):
                        if v and v[0] == 'P':
                            nv.add(('P', None if v[1] is None else v[1] + imm))
                        elif v and v[0] == 'H':
                            nv.add(('H', v[1]))
                        else:
                            nv.add(None)
                    s(o[0], nv)
            elif op in ('add', 'sub', 'or', 'xor', 'and', 'sh1add', 'sh2add', 'sh3add'):
                vals = g(o[1]) | g(o[2])
                if any(is_tag(v) for v in vals):
                    s(o[0], {('P', None)})
                    if fresh: rep('DERIVED', ins, name, '%s' % vals)
                else:
                    s(o[0], {None})
            elif op in ('jal', 'jalr', 'call') or (op == 'jr' and o and o[0] != 'ra' and i > 0 and any(r[0].startswith('R_RISCV_CALL') for r in code[i-1]['rel'])):
                rels = ins['rel'] + (code[i-1]['rel'] if i > 0 else [])
                callee = [r[1] for r in rels if r[0] in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL')]
                for a in ['a%d' % k for k in range(8)]:
                    if any(is_tag(v) for v in g(a)):
                        if fresh: rep('ESCAPE_ARG', ins, name, '%s=%s -> %s' % (a, g(a), callee or o))
                if op == 'jr':
                    reported.add(key)
                    break
                for r in CLOB:
                    st[r] = {None}
            elif op in ('ret',) or (op == 'jr' and o and o[0] == 'ra'):
                if any(is_tag(v) for v in g('a0')):
                    if fresh: rep('ESCAPE_RET', ins, name, '')
                reported.add(key)
                break
            elif op == 'jr':
                if fresh: rep('INDIRECT', ins, name, 'all labels')
                reported.add(key)
                for L in labels:
                    if join(idx[L], st): work.append(idx[L])
                break
            elif op.startswith('amo') or op.startswith('sc.'):
                if fresh: rep('ATOMIC', ins, name, '')
                if o: s(o[0], {None})
            else:
                if o and re.match(r'^[a-z]\w*$', o[0]) and op not in ('j', 'beqz', 'bnez') and not op.startswith('b'):
                    s(o[0], {None})
            reported.add(key)
            t = tgt(ins)
            if op == 'j':
                if t in idx and join(idx[t], st): work.append(idx[t])
                break
            if op.startswith('b') and t is not None and t in idx:
                if join(idx[t], st): work.append(idx[t])
            i += 1
            if i >= len(code):
                break
            if code[i]['a'] in labels:
                if join(i, st): work.append(i)
                break
    # unreached
    for ins in code:
        if ins['a'] not in reported:
            rep('UNREACHED', ins, name, '')
            break

seen=set()
for r in reports:
    if r in seen: continue
    seen.add(r); print('\t'.join(map(str, r)))
