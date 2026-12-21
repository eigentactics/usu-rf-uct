#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Derived from independent review 29's nvsscan.py (evidence/c3-snowball-07/smartconfig/infeasible-review-29/
# reviewer/tools/nvsscan.py): the only change is that the object, the byte range and the pointer
# variables come from the command line (--obj SYM --range LO:HI [--ptr VAR]) instead of constants,
# and the s_wifi_nvs-specific wifi_nvs_get getter and wifi_nvs_set key report are dropped.
"""Per-function dataflow scan for writes into OBJ[LO..HI-1] (originally s_wifi_nvs[1480..1483]).
Input: objdump -dr --no-show-raw-insn text of one object (stdin or file).
Abstract values: ('hi',sym,add) ('sym',sym,add) ('nvs',off|None) ('c',k); None = TOP.
Reports: STORE hits, UNKNOWN-offset stores via nvs ptr, bulk calls with nvs dest,
calls passing nvs pointer, escapes of nvs pointers to memory, symbol-relative stores
to g_wifi_nvs/s_wifi_nvs."""
import re, sys
LO, HI = 1480, 1484
NVSPTR = set()       # variables holding &OBJ (--ptr)
NVSOBJ = set()       # the object symbol (--obj)
GETTERS = {}
BULK = {'memset': (0, 2), 'memcpy': (0, 2), 'memmove': (0, 2), 'strncpy': (0, 2),
        'bzero': (0, 1), 'esp_rom_memset':(0,2), 'esp_rom_memcpy':(0,2)}
UNBOUNDED = {'strcpy', 'sprintf', 'snprintf', 'strcat', 'strlcpy', 'strncat', 'vsnprintf'}
WIDTH = {'sw': 4, 'sh': 2, 'sb': 1}
CAP = 12

def parse(text, alias):
    funcs = {}; cur = None; sec = None; last = None
    global labels; labels = {}
    for line in text.splitlines():
        m = re.match(r'^Disassembly of section (\S+):', line)
        if m: sec = m.group(1); continue
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', line)
        if m:
            name = m.group(2)
            if not name.startswith('.L'):
                cur = (sec, name); funcs[cur] = []
            elif cur is not None:
                labels.setdefault(cur, set()).add(int(m.group(1), 16))
            continue
        if cur is None: continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', line)
        if m:
            if m.group(2) != 'R_RISCV_RELAX' and last is not None:
                sym = m.group(3); add = 0
                mm = re.match(r'(.+?)([+-]0x[0-9a-f]+)$', sym)
                if mm: sym, add = mm.group(1), int(mm.group(2), 16)
                sym = alias.get(sym, sym)
                last['rel'] = (m.group(2), sym, add)
            continue
        m = re.match(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#]*)', line)
        if m:
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
            last = {'a': int(m.group(1), 16), 'op': m.group(2), 'ops': ops, 'rel': None, 'txt': line.strip()}
            funcs[cur].append(last)
    return funcs

def mem(o):
    m = re.match(r'(-?\d+)\((\w+)\)', o)
    return (int(m.group(1)), m.group(2)) if m else (None, None)

def target(ins):
    for o in ins['ops']:
        if re.fullmatch(r'[0-9a-f]+', o): pass
    m = re.search(r'\b([0-9a-f]+) <', ins['txt'])
    return int(m.group(1), 16) if m else None

BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','blez','bgez','bltz','bgtz','bgt','ble','bgtu','bleu'}
CLOB = ['a0','a1','a2','a3','a4','a5','a6','a7','t0','t1','t2','t3','t4','t5','t6','ra']

def join(x, y):
    if x is None or y is None: return None
    s = x | y
    return None if len(s) > CAP else s

def has_nvs(v):
    return v is not None and any(t[0] == 'nvs' or (t[0]=='sym' and t[1] in NVSOBJ) for t in v)

def nvs_offs(v):
    out = []
    for t in v or ():
        if t[0] == 'nvs': out.append(t[1])
        elif t[0] == 'sym' and t[1] in NVSOBJ: out.append(t[2])
    return out

def analyze(fname, ins, report, LABELS=(), init=None):
    idx = {i['a']: k for k, i in enumerate(ins)}
    state_in = {0: dict(init or {})}
    work = [0]
    visits = 0
    def get(st, r):
        if r == 'zero': return frozenset({('c', 0)})
        return st.get(r)
    def emit(kind, i, msg):
        report.add((fname, i['a'], kind, msg, i['txt']))
    while True:
      if not work:
        un = [k for k in range(len(ins)) if k not in state_in]
        if not un: break
        emit('UNVISITED', ins[un[0]], '%d insns unreached; seeded TOP' % len(un))
        state_in[un[0]] = {}; work.append(un[0])
      while work:
        k = work.pop(); visits += 1
        if visits > 20000: emit('GIVEUP', ins[0], 'fixpoint'); return
        st = dict(state_in[k])
        i = ins[k]; op = i['op']; o = i['ops']; rel = i['rel']
        succ = [k + 1] if k + 1 < len(ins) else []
        def setr(r, v):
            if r != 'zero': st[r] = v
        rt = rel[0] if rel else None
        if op == 'lui':
            if rt == 'R_RISCV_HI20': setr(o[0], frozenset({('hi', rel[1], rel[2])}))
            else: setr(o[0], frozenset({('c', int(o[1], 0) << 12)}))
        elif op == 'auipc':
            setr(o[0], None)
            if rt in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT'):
                pend = rel[1]
                st['__call'] = frozenset({('call', pend, 0)})
        elif op in ('addi', 'mv'):
            src = get(st, o[1]); imm = int(o[2], 0) if op == 'addi' else 0
            if rt == 'R_RISCV_LO12_I':
                v = frozenset({('sym', t[1], t[2]) for t in src if t[0] == 'hi'}) if src else None
                if not v: v = None
                setr(o[0], v)
            elif src is None: setr(o[0], None)
            else:
                nv = set()
                for t in src:
                    if t[0] == 'c': nv.add(('c', t[1] + imm))
                    elif t[0] == 'nvs': nv.add(('nvs', None if t[1] is None else t[1] + imm))
                    elif t[0] == 'sym': nv.add(('sym', t[1], t[2] + imm))
                    else: nv = None; break
                setr(o[0], frozenset(nv) if nv is not None else None)
            if o[0] == 'sp': pass
        elif op == 'li':
            setr(o[0], frozenset({('c', int(o[1], 0))}))
        elif op == 'add':
            a, b = get(st, o[1]), get(st, o[2])
            if has_nvs(a) or has_nvs(b):
                p, q = (a, b) if has_nvs(a) else (b, a)
                nv = set()
                for t in p:
                    if t[0] in ('nvs','sym') and (t[0]=='nvs' or t[1] in NVSOBJ):
                        base = t[1] if t[0]=='nvs' else t[2]
                        if q is not None and all(x[0]=='c' for x in q):
                            for x in q: nv.add(('nvs', None if base is None else base + x[1]))
                        else: nv.add(('nvs', None))
                setr(o[0], frozenset(nv))
            elif a is not None and b is not None and all(t[0]=='c' for t in a|b) and len(a)*len(b) <= CAP:
                setr(o[0], frozenset(('c', x[1]+y[1]) for x in a for y in b))
            else: setr(o[0], None)
        elif op in ('lw', 'lh', 'lhu', 'lb', 'lbu'):
            off, base = mem(o[1]); bv = get(st, base)
            v = None
            if rt == 'R_RISCV_LO12_I' and op == 'lw':
                if rel[1] in NVSPTR and rel[2] == 0: v = frozenset({('nvs', 0)})
            elif base == 'sp' and op == 'lw':
                v = st.get('sp%d' % off)
            elif op == 'lw' and bv is not None and any(t[0]=='sym' and t[1] in NVSPTR and t[2]+off==0 for t in bv):
                v = frozenset({('nvs', 0)})
            setr(o[0], v)
        elif op in WIDTH:
            off, base = mem(o[1]); bv = get(st, base); val = get(st, o[0])
            w = WIDTH[op]
            if rt == 'R_RISCV_LO12_S':
                if rel[1] in NVSPTR: emit('PTRVAR-WRITE', i, 'store to %s+%d' % (rel[1], rel[2]))
                if rel[1] in NVSOBJ:
                    s0 = rel[2]  # displayed imm duplicates the RELA addend
                    if s0 < HI and s0 + w > LO: emit('HIT', i, 'direct s_wifi_nvs+%d w%d' % (s0, w))
            elif base == 'sp':
                st['sp%d' % off] = val if op == 'sw' else None
            else:
                if has_nvs(bv):
                    for b in nvs_offs(bv):
                        if b is None: emit('UNK-STORE', i, 'store via nvs+? +%d' % off)
                        elif b + off < HI and b + off + w > LO: emit('HIT', i, 'nvs+%d w%d' % (b + off, w))
                        else: report.add((fname, i['a'], 'store', 'nvs+%d w%d' % (b+off, w), i['txt']))
                if bv is not None and any(t[0]=='sym' and t[1] in NVSPTR for t in bv):
                    emit('PTRVAR-WRITE', i, 'store via &g_wifi_nvs')
            if has_nvs(val) and base != 'sp':
                emit('ESCAPE', i, 'nvs ptr %s stored to memory' % nvs_offs(val))
        elif op in ('jalr', 'jr', 'jal') or (op == 'j' and False):
            call = st.pop('__call', None)
            callee = None
            if call: callee = next(iter(call))[1]
            if op == 'jr' and not call:
                if o and o[0] == 'ra': succ = []
                else:
                    emit('INDIRECT-JUMP', i, 'jr'); succ = [idx[a] for a in LABELS if a in idx]
                    for r in ('a0','a1','a2','a3','a4','a5'):
                        if has_nvs(get(st, r)): emit('ARG', i, 'indirect-tail(%s=nvs+%s)' % (r, nvs_offs(get(st, r))))
            else:
                if op == 'jal' and rel: callee = rel[1]
                args = {r: get(st, r) for r in ('a0','a1','a2','a3','a4','a5')}
                if callee in BULK:
                    d, n = BULK[callee]; dv = args['a%d' % d]; nv = args['a%d' % n]
                    if has_nvs(dv):
                        for b in nvs_offs(dv):
                            ns = [t[1] for t in (nv or ()) if t[0]=='c'] if nv is not None else None
                            if b is None or ns is None or not ns or len(ns) != len(nv):
                                emit('BULK-UNK', i, '%s dst nvs+%s len %s' % (callee, b, nv))
                            else:
                                for n_ in ns:
                                    if b < HI and b + n_ > LO: emit('BULK-HIT', i, '%s nvs+%d len %d' % (callee, b, n_))
                                    else: report.add((fname, i['a'], 'bulk', '%s nvs+%d len %d' % (callee, b, n_), i['txt']))
                elif callee in UNBOUNDED and has_nvs(args['a0']):
                    emit('UNBOUNDED', i, '%s dst nvs+%s' % (callee, nvs_offs(args['a0'])))
                else:
                    for r, v in args.items():
                        if has_nvs(v): emit('ARG', i, '%s(%s=nvs+%s)' % (callee or 'indirect', r, nvs_offs(v)))
                for r in CLOB: st.pop(r, None)
                if callee in GETTERS: st['a0'] = frozenset({('nvs', GETTERS[callee])})
                if op == 'jr' or (op=='jalr' and o and o[0] in ('t1',) and call and False):
                    succ = []
                if op == 'jr': succ = []
        elif op == 'ret':
            if has_nvs(st.get('a0')): emit('RETURNS-NVS', i, 'a0=nvs+%s' % nvs_offs(st.get('a0')))
            succ = []
        elif op == 'j':
            t = target(i); succ = [idx[t]] if t in idx else []
        elif op in BR:
            t = target(i)
            if t in idx: succ.append(idx[t])
        else:
            if o and re.fullmatch(r'[a-z][a-z0-9]*', o[0]) and op not in ('fence','ecall','ebreak','nop','csrw','csrs','csrc'):
                setr(o[0], None)
        for s in succ:
            old = state_in.get(s)
            if old is None:
                state_in[s] = dict(st); work.append(s)
            else:
                new = {}
                for r in set(old) | set(st):
                    if r in old and r in st: v = join(old[r], st[r])
                    else: v = None
                    if v is not None: new[r] = v
                if new != old:
                    state_in[s] = new; work.append(s)

def main():
    alias = {}
    args = sys.argv[1:]
    ENTRY = {}
    global LO, HI
    while args and args[0] in ('--alias', '--getter', '--entry', '--obj', '--range', '--ptr'):
        if args[0] == '--obj':
            NVSOBJ.add(args[1])
        elif args[0] == '--ptr':
            NVSPTR.add(args[1])
        elif args[0] == '--range':
            LO, HI = (int(x, 0) for x in args[1].split(':'))
        elif args[0] == '--entry':
            f, ro = args[1].split('='); r, off = ro.split(':')
            ENTRY.setdefault(f, {})[r] = frozenset({('nvs', None if off == '?' else int(off))})
        elif args[0] == '--alias':
            a, b = args[1].split('='); alias[a] = b
        else:
            a, b = args[1].split('='); GETTERS[a] = None if b == '?' else int(b)
        args = args[2:]
    text = open(args[0]).read()
    funcs = parse(text, alias)
    report = set()
    for (sec, name), ins in funcs.items():
        if ENTRY and name not in ENTRY: continue
        if ins: analyze('%s[%s]' % (name, sec), ins, report, labels.get((sec, name), set()), ENTRY.get(name))
    show_all = '--all' in args
    for r in sorted(report):
        if show_all or r[2] not in ('store', 'bulk'):
            print('\t'.join(str(x) for x in (r[2], r[0], hex(r[1]), r[3], r[4])))
main()
