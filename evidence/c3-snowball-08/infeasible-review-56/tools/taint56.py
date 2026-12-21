#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""review 56: may-dataflow of the net80211_funcs pointer over each function's CFG.
mode rom: objdump -d of ROM ELF; seeds = constant-tracked lui/auipc/addi/lw forming 0x3fcdf86c (+objdump annotation)
mode flash: objdump -dr of .o; seeds = R_RISCV_LO12_I/S net80211_funcs relocs
Tags: A (=&net80211_funcs), P (=table pointer), P+k, S<k> (slot k value). Tracks regs and sp-slots.
Reports every event: SLOT k read (with use), COMPUTED index, ESCAPE (store / call arg / return), WRITE."""
import re, sys
mode, path = sys.argv[1], sys.argv[2]
ADDR = 0x3fcdf86c
INS = re.compile(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\S+)\s+(\S+)')
HDR = re.compile(r'^([0-9a-f]+) <([^>]*)>:')
regions = []  # (name, [ins dict])
cur = None; sec = '?'
for l in open(path):
    if l.startswith('Disassembly of section'):
        sec = l.split()[-1].rstrip(':')
        if mode == 'flash': cur = (sec, []); regions.append(cur)
        continue
    m = HDR.match(l)
    if m:
        if mode == 'rom' or cur is None: cur = (m.group(2), []); regions.append(cur)
        elif not m.group(2).startswith('.L'): cur[1].append({'label': m.group(2)})
        continue
    m = REL.match(l)
    if m and cur and cur[1]:
        cur[1][-1].setdefault('rel', []).append((m.group(2), m.group(3))); continue
    m = INS.match(l)
    if m and cur is not None:
        txt = m.group(3); ann = txt.split('#', 1)[1] if '#' in txt else ''
        a = txt.split('#')[0].strip()
        cur[1].append({'a': int(m.group(1), 16), 'op': m.group(2), 'args': a, 'ann': ann, 'raw': l.rstrip()})

def ops(s):
    s = re.sub(r'<[^>]*>', '', s)
    return [x.strip() for x in s.split(',')] if s.strip() else []
def memop(x):
    m = re.fullmatch(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)', x)
    return (int(m.group(1), 0), m.group(2)) if m else None
CALLER = {'ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7'}
ARGS = ['a0','a1','a2','a3','a4','a5','a6','a7']
events = []
def ev(fn, i, kind, detail): events.append((fn, hex(i['a']), kind, detail, i['raw'].strip()))

for fn, body in regions:
    I = [x for x in body if 'op' in x]
    if not I: continue
    idx = {x['a']: k for k, x in enumerate(I)}
    # constant tracking for ROM seeds (straight-line, cleared at labels is overkill; forward linear w/ reset on redefinition)
    seeds = {}
    const = {}
    for k, x in enumerate(I):
        op, o = x['op'], ops(x['args'])
        tag = None
        if mode == 'flash':
            for (rt, sym) in x.get('rel', []):
                if sym == 'net80211_funcs':
                    if rt == 'R_RISCV_LO12_I': tag = 'P' if op == 'lw' else ('A' if op in ('addi', 'mv') else 'LO12?' + op)
                    elif rt == 'R_RISCV_LO12_S': ev(fn, x, 'WRITE-GLOBAL', op)
                    elif rt in ('R_RISCV_HI20', 'R_RISCV_RELAX'): pass
                    else: ev(fn, x, 'OTHER-RELOC', rt)
        else:
            if op == 'lui': const[o[0]] = (int(o[1], 0) << 12) & 0xffffffff; continue
            if op == 'auipc': const[o[0]] = (x['a'] + (int(o[1], 0) << 12)) & 0xffffffff; continue
            if op == 'addi' and len(o) == 3 and o[1] in const:
                v = (const[o[1]] + int(o[2], 0)) & 0xffffffff
                if v == ADDR: tag = 'A'
                const[o[0]] = v; 
            elif op in ('lw','lh','lhu','lb','lbu') and len(o) == 2 and memop(o[1]) and memop(o[1])[1] in const:
                v = (const[memop(o[1])[1]] + memop(o[1])[0]) & 0xffffffff
                if v == ADDR: tag = 'P' if op == 'lw' else 'PARTIAL-LOAD'
                if 0 < (v - ADDR) & 0xffffffff < 4: ev(fn, x, 'MISALIGNED-PTR-LOAD', hex(v))
                const.pop(o[0], None)
            elif op in ('sw','sh','sb') and len(o) == 2 and memop(o[1]) and memop(o[1])[1] in const:
                v = (const[memop(o[1])[1]] + memop(o[1])[0]) & 0xffffffff
                if v == ADDR: ev(fn, x, 'WRITE-GLOBAL', op)
            else:
                if o and op not in ('sw','sh','sb','j','jr','ret') and not op.startswith('b'): const.pop(o[0], None)
            import os
            if os.environ.get('LO12SEED') and tag is None and len(o) >= 2:
                if op == 'lw' and o[1].startswith('-1940('): tag = 'P'
                elif op == 'addi' and len(o) == 3 and o[2] == '-1940': tag = 'A'
            if '<net80211_funcs>' in x['ann'] and tag is None and op not in ('sw',):
                if op == 'lw': tag = 'P'
                elif op == 'addi': tag = 'A'
                else: ev(fn, x, 'ANNOT-NOT-SEEDED', op)
            if '<net80211_funcs+' in x['ann']: ev(fn, x, 'ANNOT-OFFSET', op)
            if op in ('jal', 'jalr') or 'label' in x: const = {k2: v2 for k2, v2 in const.items() if k2 not in CALLER}
        if tag: seeds[k] = (o[0], tag)
    if not seeds: continue
    # worklist dataflow
    state = {}  # k -> frozenset of (loc, tag)
    work = []
    def push(k, st):
        if k is None or k >= len(I): return
        old = state.get(k, frozenset())
        new = old | st
        if new != old: state[k] = new; work.append(k)
    for k, (r, t) in seeds.items():
        push(k + 1, frozenset({(r, t)}))
        ev(fn, I[k], 'SEED', t)
    seen_ev = set()
    def E(k, kind, d):
        key = (k, kind, d)
        if key not in seen_ev: seen_ev.add(key); ev(fn, I[k], kind, d)
    while work:
        k = work.pop()
        st = state[k]; x = I[k]; op = x['op']; o = ops(x['args'])
        tags = {}
        for loc, t in st: tags.setdefault(loc, set()).add(t)
        def T(r): return tags.get(r, set())
        out = {loc: set(ts) for loc, ts in tags.items()}
        def kill(r): out.pop(r, None)
        def setr(r, ts):
            if ts: out[r] = set(ts)
            else: kill(r)
        succ = [k + 1]
        # uses
        if op in ('lw','lh','lhu','lb','lbu','c.lw') and len(o) == 2 and memop(o[1]):
            off, b = memop(o[1]); rd = o[0]; nt = set()
            if b == 'sp' and ('sp', off) in tags: nt |= tags[('sp', off)]
            for t in T(b):
                if t == 'A':
                    if off == 0: nt.add('P')
                    else: E(k, 'A-OFFSET-LOAD', off)
                elif t == 'P' or t.startswith('P+'):
                    base = 0 if t == 'P' else int(t[2:])
                    s = base + off; E(k, 'SLOT-READ', s); nt.add('S%d' % s)
                elif t.startswith('S'): E(k, 'LOAD-THROUGH-FNPTR', t)
                elif t == 'PCOMP': E(k, 'COMPUTED-SLOT-READ', off)
            setr(rd, nt)
        elif op in ('sw','sh','sb') and len(o) == 2 and memop(o[1]):
            off, b = memop(o[1]); v = o[0]
            if T(v):
                if b == 'sp': out[('sp', off)] = set(T(v)); E(k, 'SPILL', ','.join(sorted(T(v))))
                else: E(k, 'STORE-ESCAPE', ','.join(sorted(T(v))))
            elif b == 'sp': out.pop(('sp', off), None)
            for t in T(b):
                if t in ('P',) or t.startswith('P+'): E(k, 'TABLE-WRITE', (0 if t == 'P' else int(t[2:])) + off)
                elif t == 'A': E(k, 'PTR-WRITE', off)
        elif op == 'mv' and len(o) == 2:
            setr(o[0], T(o[1]))
        elif op == 'addi' and len(o) == 3:
            nt = set()
            for t in T(o[1]):
                if t == 'P': nt.add('P+%d' % int(o[2], 0))
                elif t.startswith('P+'): nt.add('P+%d' % (int(t[2:]) + int(o[2], 0)))
                else: E(k, 'ADDI-ON', t); nt.add(t + '?')
            if o[1] == 'sp' and o[0] == 'sp': pass
            setr(o[0], nt)
        elif op in ('add','sub','or','xor','and','sh1add','sh2add','sh3add') and len(o) == 3:
            nt = set()
            for r in o[1:]:
                for t in T(r):
                    E(k, 'COMPUTED', t); nt.add('PCOMP')
            setr(o[0], nt)
        elif op in ('jalr', 'jal', 'call') or (op == 'jalr'):
            tgt = o[0] if o else 'ra'
            if op == 'jalr' and len(o) == 1 and T(o[0]): E(k, 'CALL-THROUGH', ','.join(sorted(T(o[0]))))
            for r in ARGS:
                if T(r): E(k, 'CALL-ARG-' + r, ','.join(sorted(T(r))))
            for r in CALLER: kill(r)
        elif op == 'jr':
            if T(o[0]): E(k, 'TAIL-THROUGH', ','.join(sorted(T(o[0]))))
            for r in ARGS:
                if T(r): E(k, 'TAIL-ARG-' + r, ','.join(sorted(T(r))))
            succ = []
        elif op == 'ret':
            if T('a0') or T('a1'): E(k, 'RETURN-ESCAPE', ','.join(sorted(T('a0') | T('a1'))))
            succ = []
        elif op == 'j':
            m = re.match(r'([0-9a-f]+)', x['args'])
            t = int(m.group(1), 16)
            if t in idx: succ = [idx[t]]
            else:
                succ = []
                for r in ARGS:
                    if T(r): E(k, 'JTAIL-ARG-' + r, ','.join(sorted(T(r))))
        elif op.startswith('b') and op not in ('bclr','bset','binv','bext'):
            m = re.search(r'([0-9a-f]+)\s*(<|$)', x['args'].split(',')[-1])
            t = int(m.group(1), 16)
            succ = [k + 1] + ([idx[t]] if t in idx else [])
            if t not in idx: E(k, 'BRANCH-OUT', hex(t))
            for r in o[:-1]:
                if T(r) and not any(t2.startswith('S') or t2 == 'P' for t2 in T(r)): pass
        else:
            # any other instruction: if it reads a tainted reg, report; kill dest
            for r in o[1:]:
                if T(r): E(k, 'OTHER-USE-' + op, ','.join(sorted(T(r))))
            if o and op not in ('fence','ecall','ebreak','nop','mret','wfi','csrw','csrs','csrc'): kill(o[0])
        st2 = frozenset((loc, t) for loc, ts in out.items() for t in ts)
        for s in succ: push(s, st2)
for e in events: print('\t'.join(map(str, e)))
