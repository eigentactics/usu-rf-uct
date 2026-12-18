#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Every load/store with displacement in SLOTS in a ROM listing, its base register resolved by a
backward walk over the function's CFG predecessors (all paths) to the instruction(s) defining it.
A base is classified by the definition: lw B,off(G) where G = lui const (+ addi/lo) -> global symbol
'G:<sym>+off'; mv/addi chains are followed; sp-relative; function argument (reaches entry) -> 'ARG';
anything else -> 'OTHER:<insn>'. A path set with more than one class is reported as all of them.
Usage: slotbase.py LISTING ROM_ELF SLOTS(comma) [--table HEX]"""
import re, subprocess, sys, collections
listing, elf, slots = sys.argv[1], sys.argv[2], {int(x) for x in sys.argv[3].split(',')}
TABLE = int(sys.argv[sys.argv.index('--table') + 1], 16) if '--table' in sys.argv else None
syms = {}
for l in subprocess.run(['riscv32-esp-elf-readelf', '-sW', elf], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) >= 8 and p[3] == 'OBJECT':
        syms[int(p[1], 16)] = p[7]
hdr = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:$')
ins = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$')
mem = re.compile(r'^(-?\d+)\((\w+)\)$')
funcs = collections.OrderedDict(); cur = None
for line in open(listing):
    s = line.rstrip('\n'); m = hdr.match(s)
    if m: cur = m.group(2); funcs[cur] = []; continue
    m = ins.match(s)
    if m and cur:
        a, op, args = m.groups()
        tgt = re.search(r'\b([0-9a-f]+) <', args)
        args = args.split('#')[0].split('<')[0].strip()
        x = [t.strip() for t in args.split(',')] if args else []
        funcs[cur].append((int(a, 16), op, x, int(tgt.group(1), 16) if tgt and (op.startswith('b') or op in ('j', 'jal')) else None))
WRITES = lambda op, x: x[0] if x and not (op.startswith(('s', 'b')) and op not in ('sub', 'sll', 'slli', 'srl', 'srli', 'sra', 'srai', 'slt', 'sltu', 'slti', 'sltiu', 'snez', 'seqz', 'sext.b', 'sext.h')) and op not in ('j', 'jr', 'ret', 'ecall', 'ebreak', 'fence', 'nop', 'mret') else None
def preds(fn):
    L = funcs[fn]; idx = {a: i for i, (a, *_ ) in enumerate(L)}; P = collections.defaultdict(set)
    for i, (a, op, x, t) in enumerate(L):
        if t is not None and t in idx: P[idx[t]].add(i)
        if op in ('j', 'jr', 'ret', 'mret') or (op == 'jal' and x and x[0] == 'zero'): continue
        if i + 1 < len(L): P[i + 1].add(i)
    return P
def classify(fn, i, reg, P, depth=0, seen=None):
    """Classes of the value of reg just before instruction i."""
    seen = seen if seen is not None else set()
    L = funcs[fn]; out = set(); work = [(j, reg) for j in P.get(i, ())] or [(None, reg)]
    if not P.get(i): return {'ARG' if reg.startswith('a') else 'ENTRY:' + reg}
    for j, r in work:
        if (j, r) in seen: continue
        seen.add((j, r))
        a, op, x, _ = L[j]
        if op in ('jal', 'jalr') and r in ('ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7'):
            out.add('CALLRET:' + r); continue
        if WRITES(op, x) == r:
            if op in ('lw', 'c.lw') and mem.match(x[1]):
                off, b = int(mem.match(x[1]).group(1)), mem.match(x[1]).group(2)
                if b == 'sp': out.add('SPILL'); continue
                for bc in classify(fn, j, b, P, depth + 1, seen) if depth < 6 else {'DEEP'}:
                    if bc.startswith('K:'):
                        addr = (int(bc[2:], 16) + off) & 0xffffffff
                        out.add('G:' + syms.get(addr, hex(addr)))
                    else: out.add('LOAD[%d](%s)' % (off, bc))
            elif op in ('lui', 'c.lui'): out.add('K:%x' % ((int(x[1], 16) << 12) & 0xffffffff))
            elif op in ('addi', 'c.addi') and len(x) == 3 or op == 'mv':
                src = x[1]; imm = int(x[2]) if op != 'mv' else 0
                for bc in classify(fn, j, src, P, depth + 1, seen) if depth < 6 else {'DEEP'}:
                    out.add('K:%x' % ((int(bc[2:], 16) + imm) & 0xffffffff) if bc.startswith('K:') else (bc if imm == 0 else bc + '+%d' % imm))
            elif op == 'li': out.add('K:%x' % (int(x[1], 0) & 0xffffffff))
            else: out.add('OTHER:' + op + ' ' + ','.join(x))
            continue
        out |= classify(fn, j, r, P, depth, seen)
    return out
def main():
    res = collections.Counter(); rows = []
    for fn, L in funcs.items():
        P = None
        for i, (a, op, x, _) in enumerate(L):
            if op in ('lw', 'c.lw', 'lh', 'lhu', 'lb', 'lbu', 'sw', 'c.sw', 'sh', 'sb') and len(x) == 2 and mem.match(x[1]):
                off, b = int(mem.match(x[1]).group(1)), mem.match(x[1]).group(2)
                if off not in slots: continue
                if b == 'sp': cls = {'sp'}
                else:
                    P = P or preds(fn)
                    cls = classify(fn, i, b, P)
                tbl = TABLE is not None and any(c in ('G:pp_wdev_funcs',) or 'pp_wdev_funcs' in c for c in cls)
                rows.append((fn, hex(a), op, x[0], off, b, '|'.join(sorted(cls)), 'TABLE' if tbl else ''))
    for r in rows: print('\t'.join(map(str, r)))
    
if __name__ == '__main__':
    main()
