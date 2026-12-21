#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM uses of the net80211_funcs table (strength-ht2, 2026-12-20). Modelled on review 51's slot2.py.

Input: `riscv32-esp-elf-objdump -d` of a C3 ROM ELF (symbols annotated, e.g. `# 3fcdf86c <net80211_funcs>`).
For every load of the table pointer (`lw rB, ...  <net80211_funcs>`), follow rB forward in straight-line
order inside the same function, through `mv` copies, until rB is redefined, a branch/jump target label
is crossed into another function, or 60 instructions pass. Every `lw rX, K(rB')` with rB' holding the
pointer is a slot read of offset K. Then follow rX the same way to its use: `jalr rX` (call), `jr rX`
(tail), `sw rX` (escape), or anything else.

Output (TSV): rom function, pointer-load address, slot offset, slot-load address, use kind, use address.
Pointer loads whose register reaches a store, a call argument move or the window end before any slot read
are listed as `UNRESOLVED` so that nothing is dropped silently.

  python3 romslots.py ROM.dis [OFFSET ...]   (offsets filter the slot rows; UNRESOLVED rows always print)"""
import re, sys

INS = re.compile(r'^([0-9a-f]{8}):\s+[0-9a-f]+\s+(\S+)\s*(.*)$')
FN = re.compile(r'^([0-9a-f]{8}) <(.*)>:')
want = {int(x) for x in sys.argv[2:]}
ins, func = [], '?'
for l in open(sys.argv[1]):
    m = FN.match(l)
    if m: ins.append((m.group(1), 'FUNC', m.group(2), '')); continue
    m = INS.match(l)
    if m: ins.append((m.group(1), m.group(2), m.group(3).split('#')[0].strip(), m.group(3)))

def ops(s): return [o.strip() for o in re.sub(r'<[^>]*>', '', s).split(',')] if s else []
DEFLESS = ('sw', 'sh', 'sb', 'j', 'jr', 'ret', 'nop', 'fence', 'ecall', 'ebreak', 'mret', 'wfi')
def dest(op, o):
    if op in DEFLESS or op.startswith('b') and op not in ('bclr', 'bset', 'binv', 'bext'): return None
    if op == 'jalr': return 'ra' if len(o) == 1 else o[0]
    return o[0] if o else None

def follow(i, regs, maxn=60):
    """yield (j, op, o) of instructions after i that read any of regs, tracking mv copies"""
    regs = set(regs)
    for j in range(i + 1, min(i + 1 + maxn, len(ins))):
        a, op, ar, _ = ins[j]
        if op == 'FUNC': return
        o = ops(ar)
        uses = [r for r in regs if any(r == x or x.endswith('(' + r + ')') for x in o[1:] if x)] + \
               ([o[0]] if op in ('sw', 'sh', 'sb', 'jr', 'jalr') and o and o[0] in regs else [])
        if op == 'mv' and len(o) == 2 and o[1] in regs: regs.add(o[0]); continue
        if uses: yield j, op, o, regs
        d = dest(op, o)
        if d in regs:
            regs.discard(d)
            if not regs: return

func = '?'
for i, (a, op, ar, full) in enumerate(ins):
    if op == 'FUNC': func = ar; continue
    if op != 'lw' or '<net80211_funcs>' not in full: continue
    base = ops(ar)[0]; got = False
    for j, op2, o2, regs in follow(i, [base]):
        m = re.fullmatch(r'(-?\d+)\((\w+)\)', o2[1]) if op2 == 'lw' and len(o2) == 2 else None
        if m and m.group(2) in regs:
            got = True; k = int(m.group(1)); x = o2[0]; use = ('none', '-')
            for j2, op3, o3, _ in follow(j, [x]):
                if op3 in ('jalr', 'jr') and o3 and o3[0] in (x,) or op3 in ('jalr', 'jr') and o3 and o3[0] in _:
                    use = ('call' if op3 == 'jalr' else 'tail', ins[j2][0]); break
                use = ('other:' + op3, ins[j2][0]); break
            if not want or k in want:
                print('\t'.join((func, a, str(k), ins[j][0], use[0], use[1])))
        elif op2 in ('sw', 'sh', 'sb') and o2[0] in regs or op2 in ('jalr',):
            if not got: print('\t'.join((func, a, 'UNRESOLVED', ins[j][0], op2, ''))); got = True
    if not got: print('\t'.join((func, a, 'UNRESOLVED', '-', 'no slot read in window', '')))
