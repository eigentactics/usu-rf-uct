#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reviewer 38: anchor-aware object-pointer flow scanner (independent of the bundled tools).

Input: `riscv32-esp-elf-objdump -dr --no-show-raw-insn` of one member, plus a map of
symbols of interest (names, .LANCHORn, or section symbols) -> global name.

Forward dataflow over each function's CFG (fallthrough + branch/jump targets).
Abstract values: ('A', g, off)  = address of global g (+off)
                 ('P', g, off)  = value loaded from global g at offset 0, i.e. the object pointer (+off; None = computed)
Calls clobber a0-a7, t0-t6, ra.  Reports:
  STORE  every s{b,h,w} through a 'P' register, with byte range
  GSTORE every store to the global itself (pointer write)
  CALL   every call where any a0-a2 holds a 'P' value (bulk write / escape)
  COMP   every add/sub producing 'P' with unknown offset
"""
import re, sys, collections

INSN = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
RELOC = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)')
SEC = re.compile(r'^Disassembly of section (\S+):')
LABEL = re.compile(r'^([0-9a-f]+) <(.+)>:')
MEMOP = re.compile(r'^(-?\d+)\((\w+)\)$')
SIZE = {'sb': 1, 'sh': 2, 'sw': 4}
LOADS = {'lw', 'lh', 'lhu', 'lb', 'lbu'}
CLOBBER = [f'a{i}' for i in range(8)] + [f't{i}' for i in range(7)] + ['ra']


def parse(path):
    funcs = collections.OrderedDict()
    sec = None
    for line in open(path):
        m = SEC.match(line)
        if m:
            sec = m.group(1)
            funcs.setdefault(sec, {'insns': collections.OrderedDict(), 'relocs': collections.defaultdict(list)})
            continue
        if sec is None:
            continue
        m = RELOC.match(line)
        if m:
            funcs[sec]['relocs'][int(m.group(1), 16)].append((m.group(2), m.group(3)))
            continue
        if LABEL.match(line):
            continue
        m = INSN.match(line)
        if m:
            ops = [o.strip() for o in m.group(3).split('#')[0].split(',')] if m.group(3) else []
            funcs[sec]['insns'][int(m.group(1), 16)] = (m.group(2), ops)
    return funcs


def target_of(f, pc, kinds):
    for k, s in f['relocs'].get(pc, []):
        if k in kinds:
            return s
    return None


def analyse(name, f, interest, out, seed=None):
    insns = f['insns']
    pcs = list(insns)
    nxt = {pcs[i]: (pcs[i + 1] if i + 1 < len(pcs) else None) for i in range(len(pcs))}
    state = {pcs[0]: dict(seed or {})} if pcs else {}
    work = [pcs[0]] if pcs else []
    seen_reports = set()

    def report(*r):
        if r not in seen_reports:
            seen_reports.add(r)
            out.append(r)

    def join(pc, st):
        old = state.get(pc)
        if old is None:
            state[pc] = dict(st)
            work.append(pc)
            return
        changed = False
        for k, v in st.items():
            if k not in old:
                old[k] = v; changed = True
            elif old[k] != v:
                # keep a set-like union by turning into a frozenset of values
                a = old[k] if isinstance(old[k], frozenset) else frozenset([old[k]])
                b = v if isinstance(v, frozenset) else frozenset([v])
                u = a | b
                if u != a:
                    old[k] = u; changed = True
        if changed:
            work.append(pc)

    def vals(st, r):
        v = st.get(r)
        if v is None:
            return []
        return list(v) if isinstance(v, frozenset) else [v]

    while work:
        pc = work.pop()
        st = dict(state[pc])
        op, ops = insns[pc]
        succ = [nxt[pc]]
        hi = target_of(f, pc, {'R_RISCV_HI20'})
        lo = target_of(f, pc, {'R_RISCV_LO12_I'})
        los = target_of(f, pc, {'R_RISCV_LO12_S'})
        call = target_of(f, pc, {'R_RISCV_CALL', 'R_RISCV_CALL_PLT'})
        rd = ops[0] if ops else None
        newv = None
        if op == 'lui' and hi in interest:
            newv = ('A', interest[hi], 0)
        elif op in ('mv', 'addi') and lo in interest:
            newv = ('A', interest[lo], 0)
        elif op in LOADS and lo in interest:
            newv = ('P', interest[lo], 0) if op == 'lw' else None
        elif op in ('sw', 'sh', 'sb') and los in interest:
            report('GSTORE', name, hex(pc), op, ops[0], interest[los])
        elif op == 'mv' and len(ops) == 2:
            v = st.get(ops[1]); newv = v
        elif op == 'addi' and len(ops) == 3:
            vs = vals(st, ops[1])
            res = set()
            for v in vs:
                if v[0] in ('A', 'P'):
                    res.add((v[0], v[1], None if v[2] is None else v[2] + int(ops[2])))
            newv = (frozenset(res) if len(res) > 1 else (res.pop() if res else None))
        elif op in ('add', 'sub') and len(ops) == 3:
            res = set()
            for r in ops[1:]:
                for v in vals(st, r):
                    if v[0] in ('A', 'P'):
                        res.add((v[0], v[1], None))
                        report('COMP', name, hex(pc), op, ','.join(ops), v[1], v[0])
            newv = (frozenset(res) if len(res) > 1 else (res.pop() if res else None))
        elif op in LOADS:
            m = MEMOP.match(ops[1]) if len(ops) > 1 else None
            if m:
                for v in vals(st, m.group(2)):
                    if v[0] == 'A' and v[2] is not None and v[2] + int(m.group(1)) == 0 and op == 'lw':
                        newv = ('P', v[1], 0)
        if op in SIZE and len(ops) == 2:
            m = MEMOP.match(ops[1])
            if m:
                for v in vals(st, m.group(2)):
                    if v[0] == 'P':
                        lo_b = None if v[2] is None else v[2] + int(m.group(1))
                        rng = 'computed' if lo_b is None else f'[{lo_b},{lo_b + SIZE[op] - 1}]'
                        report('STORE', name, hex(pc), op, ','.join(ops), v[1], rng,
                               'src=' + repr(vals(st, ops[0]) or ops[0]))
                    elif v[0] == 'A':
                        report('GSTORE', name, hex(pc), op, ','.join(ops), v[1])
        if op not in SIZE and rd and rd not in ('zero',) and op not in ('j', 'jr', 'ret', 'beqz', 'bnez') and not op.startswith('b'):
            if newv is None:
                st.pop(rd, None)
            else:
                st[rd] = newv
        # control flow
        if op in ('j',):
            succ = [int(ops[0].split()[0], 16)]
        elif op in ('ret',) or (op == 'jr' and ops and ops[0] in ('ra',)):
            succ = []
        elif op == 'jr':  # tail call via t1
            tc = target_of(f, pc - 4, {'R_RISCV_CALL', 'R_RISCV_CALL_PLT'})
            ptrs = [(r, vals(st, r)) for r in ('a0', 'a1', 'a2') if any(v[0] == 'P' for v in vals(st, r))]
            if ptrs:
                report('CALL', name, hex(pc), 'tail', tc, repr(ptrs))
            succ = []
        elif op.startswith('b') and op not in ('bnez', 'beqz') and len(ops) == 3:
            succ.append(int(ops[2].split()[0], 16))
        elif op in ('bnez', 'beqz', 'blez', 'bgez', 'bltz', 'bgtz'):
            succ.append(int(ops[1].split()[0], 16))
        elif op == 'jalr':
            c = target_of(f, pc - 4, {'R_RISCV_CALL', 'R_RISCV_CALL_PLT'}) or 'indirect'
            ptrs = [(r, vals(st, r)) for r in ('a0', 'a1', 'a2') if any(v[0] == 'P' for v in vals(st, r))]
            if ptrs:
                report('CALL', name, hex(pc), c, repr(ptrs))
            for r in CLOBBER:
                st.pop(r, None)
        for s in succ:
            if s is not None and s in insns:
                join(s, st)


def main():
    path = sys.argv[1]
    interest = {}
    seeds = {}
    for a in sys.argv[2:]:
        if a.startswith('seed:'):   # seed:SECTION:reg:global
            _, sec, reg, g = a.split(':')
            seeds.setdefault(sec, {})[reg] = ('P', g, 0)
            continue
        k, v = a.split('=')
        interest[k] = v
    out = []
    for name, f in parse(path).items():
        if f['insns'] and (not seeds or name in seeds):
            analyse(name, f, interest, out, seeds.get(name))
    for r in out:
        print('\t'.join(str(x) for x in r))


if __name__ == '__main__':
    main()
