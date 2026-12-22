#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Interprocedural live-in argument registers (a0..a7) at function entry, over objdump -dr listings.

    python3 -B livein.py LSTDIR FUNC[:REG] ...

A register is live-in if some path from entry reads it before writing it. Per-function CFG from
branch/jump targets (labels resolved by offset); `jalr ra`/`jal ra` calls (R_RISCV_CALL) use the callee's
live-in a-registers (fixpoint over all functions) and clobber a0-a7/t0-t6; calls to unknown or
external functions, function-pointer calls (`jalr rX`) and tail calls through an unknown target use all
a0-a7 (conservative). `ret` uses a0/a1. An indirect `jr` that is not a return or relocated tail call is
treated as using every register (conservative). Calls and tail calls through OS-adapter slots
(`lw rX,K(rB)` with rB loaded from g_osi_funcs_p) use the slot's parameter registers from osi_arity.txt
(C3 layout of wifi_osi_funcs_t; variadic log slots a0..a3). wifi_log's variadic registers count as
not consumed (formatted only; no %n in any pinned archive string). Prints, per query, whether REG is live-in and the
function's live-in a-set.
"""
import collections
import glob
import os
import re
import sys

FUNC = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
INSN = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#]*)')
RELOC = re.compile(r'^\s+([0-9a-f]+): (R_RISCV_\S+)\t(\S+)')
AREGS = ['a%d' % i for i in range(8)]
CLOB = set(AREGS) | {'t%d' % i for i in range(7)} | {'ra'}
REG = re.compile(r'\b(zero|ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7])\b')
STORES = {'sw', 'sh', 'sb', 'c.sw', 'c.swsp'}
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz', 'bgt', 'ble', 'bgtu', 'bleu'}


def parse(d):
    fns = {}
    for p in sorted(glob.glob(os.path.join(d, '*.s'))):
        cur = None
        pend_call = {}
        for ln in open(p, errors='replace'):
            ln = ln.rstrip('\n')
            m = FUNC.match(ln)
            if m:
                if not m.group(2).startswith('.L'):
                    cur = m.group(2)
                    if cur in fns:          # duplicate name (static in two members): keep a union key
                        cur = cur + '@' + os.path.basename(p) + ':' + m.group(1)
                    fns[cur] = []
                continue
            if cur is None:
                continue
            m = RELOC.match(ln)
            if m:
                if m.group(2) in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL'):
                    off = int(m.group(1), 16)
                    fns[cur].append(('RELOC', off, m.group(3)))
                elif m.group(2) == 'R_RISCV_LO12_I' and m.group(3) == 'g_osi_funcs_p':
                    fns[cur].append(('OSI', int(m.group(1), 16), None))
                continue
            m = INSN.match(ln)
            if m:
                fns[cur].append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    return fns


OSI_ARITY = {}
_ar = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'osi_arity.txt')
if os.path.exists(_ar):
    for _l in open(_ar):
        if _l.startswith('#'):
            continue
        _k, _n, _c, _v = _l.split()
        OSI_ARITY[int(_k)] = (int(_c), _v == 'True')


ROMFN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
ROMINS = re.compile(r'^([0-9a-f]{8}):\t(\S+)\t?([^#]*)')
ROMTGT = re.compile(r'([0-9a-f]{8}) <([^>+]+)(\+0x[0-9a-f]+)?>')


def parse_rom(path):
    """objdump -d of a ROM ELF -> {name: (rows, calls)} in the same shape as build(); rows carry absolute
    addresses, `jal X <f>` is a call to f, `j X <g>` with g another function is a tail call to g."""
    fns, cur = {}, None
    for ln in open(path, errors='replace'):
        ln = ln.rstrip('\n')
        m = ROMFN.match(ln)
        if m:
            cur = m.group(2)
            fns[cur] = ([], {})
            continue
        m = ROMINS.match(ln)
        if not m or cur is None:
            continue
        off, op, args = int(m.group(1), 16), m.group(2), m.group(3).strip()
        t = ROMTGT.search(ln)
        rows, calls = fns[cur]
        if op == 'jal' and t:
            calls[off] = ('CALL', t.group(2))
            rows.append((off, 'jal', 'ra'))
            continue
        if op in ('j', 'c.j') and t and t.group(2) != cur:
            calls[off] = ('TAIL', t.group(2))
            rows.append((off, 'jr', '__tail__'))
            continue
        if t:
            args = args.split(' <')[0]
        rows.append((off, op, args))
    for f in fns:
        fns[f][1]['__osi__'] = set()
        fns[f][1]['__rom__'] = True
    return fns


def build(ins):
    calls = {}
    rows = []
    osi = set()
    for x in ins:
        if x[0] == 'OSI':
            osi.add(x[1])
            continue
        if x[0] == 'RELOC':
            calls[x[1]] = x[2]
        else:
            rows.append(x)
    calls['__osi__'] = osi
    return rows, calls


def _rom_osi_base(rows, jj):
    """ROM form: rows[jj] is `lw rB,-1708(rX)` with rX last set by `lui rX,0x3fce0` (g_osi_funcs_p = 0x3fcdf954)."""
    o2, op2, a2 = rows[jj]
    b = [x.strip() for x in a2.split(',')]
    m = re.match(r'-1708\((\w+)\)$', b[1]) if op2 == 'lw' and len(b) == 2 else None
    if not m:
        return False
    rx = m.group(1)
    k = jj - 1
    while k >= 0 and jj - k <= 16:
        _, op3, a3 = rows[k]
        c = [x.strip() for x in a3.split(',')] if a3 else []
        if c and c[0] == rx and op3 not in ('sw', 'sh', 'sb'):
            return op3 == 'lui' and len(c) == 2 and c[1] == '0x3fce0'
        k -= 1
    return False


def osi_slot_args(rows, i, reg, osi):
    """If reg at rows[i] was last set by `lw reg,K(rb)` with rb loaded from g_osi_funcs_p, return the
    argument registers of OS-adapter slot K (variadic log slots: a0..a3), else None."""
    k = None
    j = i - 1
    while j >= 0 and i - j <= 16:
        off, op, args = rows[j]
        a = [x.strip() for x in args.split(',')] if args else []
        if a and a[0] == reg and op != 'sw':
            m = re.match(r'lw$', op) and re.match(r'(-?\d+)\((\w+)\)', a[1] if len(a) > 1 else '')
            if not m:
                return None
            k, base = int(m.group(1)), m.group(2)
            # find def of base
            jj = j - 1
            while jj >= 0 and j - jj <= 16:
                o2, op2, a2 = rows[jj]
                b = [x.strip() for x in a2.split(',')] if a2 else []
                if b and b[0] == base and op2 != 'sw':
                    if op2 == 'lw' and (o2 in osi or _rom_osi_base(rows, jj)) and k in OSI_ARITY:
                        n, var = OSI_ARITY[k]
                        return set(AREGS[:4] if var else AREGS[:n])
                    return None
                jj -= 1
            return None
        j -= 1
    return None


def analyse(name, rows, calls, live_tab):
    """Backward liveness; returns live-in set at entry."""
    idx = {r[0]: i for i, r in enumerate(rows)}
    n = len(rows)
    succ = [[] for _ in range(n)]
    effect = []
    i = 0
    while i < n:
        off, op, args = rows[i]
        a = [x.strip() for x in args.split(',')] if args else []
        regs = REG.findall(args)
        use, defs = set(), set()
        nxt = [i + 1] if i + 1 < n else []
        if op in STORES or op in BR:
            use = set(regs)
        elif op in ('j', 'c.j'):
            use = set()
        else:
            if a and REG.fullmatch(a[0] or ''):
                defs = {a[0]}
                use = set(REG.findall(','.join(a[1:])))
            else:
                use = set(regs)
        if op in BR:
            tgt = int(a[-1].split()[0], 16) if a else None
            if tgt in idx:
                nxt = nxt + [idx[tgt]]
        if op in ('j', 'c.j'):
            tgt = int(a[0].split()[0], 16)
            nxt = [idx[tgt]] if tgt in idx else []
        if calls.get('__rom__') and off in calls:
            kind, callee = calls[off]
            cu = live_tab.get(callee, set(AREGS)) & set(AREGS)
            if kind == 'CALL':
                effect.append((cu, CLOB))
                succ[i] = [i + 1] if i + 1 < n else []
            else:
                effect.append((cu | {'sp', 's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11'}, set()))
                succ[i] = []
            i += 1
            continue
        if op == 'auipc' and off in calls and off != '__osi__':
            # call or tail call: next insn is jalr ra / jr t1
            callee = calls[off]
            if i + 1 < n:
                o2, op2, args2 = rows[i + 1]
                cu = live_tab.get(callee, set(AREGS)) & set(AREGS)
                if op2 == 'jalr' and args2.split(',')[0].strip() in ('ra',) or op2 == 'jalr' and '(' not in args2 and args2.strip().startswith('ra'):
                    effect.append((set(), {'ra'} | set()))   # auipc
                    effect.append((cu, CLOB))                # jalr ra: uses callee args, clobbers
                    succ[i] = [i + 1]
                    succ[i + 1] = [i + 2] if i + 2 < n else []
                    i += 2
                    continue
                else:                                        # tail call
                    effect.append((set(), set()))
                    effect.append((cu | {'sp', 's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11'}, set()))
                    succ[i] = [i + 1]
                    succ[i + 1] = []
                    i += 2
                    continue
        if op == 'ret' or (op == 'jr' and a and a[0] == 'ra'):
            use, defs, nxt = {'a0', 'a1', 'sp', 's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11'}, set(), []
        elif op in ('jr', 'c.jr'):
            sa = osi_slot_args(rows, i, a[0], calls['__osi__']) if a else None
            if sa is not None:
                use, defs, nxt = sa | set(regs) | {'sp', 's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11'}, set(), []
            else:
                use, defs, nxt = set(AREGS) | set(regs) | {'sp'}, set(), []   # unknown indirect jump (switch/tail): conservative
        elif op in ('jalr', 'c.jalr'):
            sa = osi_slot_args(rows, i, a[0], calls['__osi__']) if a else None
            use, defs = (sa if sa is not None else set(AREGS)) | set(regs), CLOB
        effect.append((use - {'zero'}, defs - {'zero'}))
        succ[i] = nxt
        i += 1
    live = [set() for _ in range(n)]
    changed = True
    while changed:
        changed = False
        for k in range(n - 1, -1, -1):
            out = set()
            for s in succ[k]:
                out |= live[s]
            u, dd = effect[k]
            new = u | (out - dd)
            if new != live[k]:
                live[k] = new
                changed = True
    return live[0] if n else set()


def main():
    d = sys.argv[1]
    fns = parse(d)
    built = {f: build(v) for f, v in fns.items()}
    # wifi_log(module, submodule, level, fmt, ...): the variadic registers are only formatted (no %n in any
    # pinned archive's strings), so for write-through purposes it consumes a0..a3 only.
    FIXED = {'wifi_log': {'a0', 'a1', 'a2', 'a3'}}
    # --rom NAMES_FILE: functions bound to mask ROM in retail (linker-script assignments); their flash bodies
    # do not run, so they are treated as using every argument register (conservative).
    romnames, romlists = [], []
    while len(sys.argv) > 3 and sys.argv[2] in ('--rom', '--rom-listing'):
        if sys.argv[2] == '--rom':
            romnames = [x.strip() for x in open(sys.argv[3]) if x.strip()]
        else:
            romlists.append(sys.argv[3])
        del sys.argv[2:4]
    # ROM bodies: liveness per revision (ROM-internal calls by name), fixpoint inside each ROM
    rom_live = collections.defaultdict(set)
    for rl in romlists:
        rf = parse_rom(rl)
        tab = {'wifi_log': {'a0', 'a1', 'a2', 'a3'}}
        for _ in range(30):
            ch = False
            for f, (rows, calls) in rf.items():
                li = analyse(f, rows, calls, tab) & set(AREGS)
                if tab.get(f) != li:
                    tab[f] = li
                    ch = True
            if not ch:
                break
        for f, li in tab.items():
            rom_live[f] |= li
    for nm in romnames:
        if nm == 'wifi_log':
            continue
        if romlists and nm in rom_live:
            FIXED[nm] = rom_live[nm]
        else:
            FIXED[nm] = set(AREGS)      # ROM-bound but no ROM body read: conservative
    live_tab = dict(FIXED)
    for it in range(30):
        ch = False
        for f, (rows, calls) in built.items():
            if f in FIXED:
                continue
            li = analyse(f, rows, calls, live_tab) & set(AREGS)
            if live_tab.get(f) != li:
                live_tab[f] = li
                ch = True
        if not ch:
            break
    for q in sys.argv[2:]:
        f, _, r = q.partition(':')
        li = live_tab.get(f)
        if li is None:
            print(q, 'NOT-IN-ARCHIVES')
        else:
            print(q, ('LIVE' if r in li else 'dead') if r else '', 'live-in:', ' '.join(sorted(li)))


if __name__ == '__main__':
    main()
