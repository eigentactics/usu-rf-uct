#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Flow-sensitive census of the pp TX-callback slots (review 72, PROOF-mt_send_cb-0x24.md).

pp_register_tx_cb(fn, slot, 0) -> ppRegisterTxCallback stores fn at pTxRx + 12 + 4*(212+slot)
(+860 + 4*slot; slot 7 = +888). This finds every load from pTxRx-object offsets [860, 960) (or from an
unknown offset of that object) and says whether the loaded value reaches a jalr target, per function,
with a forward may-analysis over each function's CFG, in the style of review 68's romflow:

- values tracked: the address of `pTxRx` (ROM: lui/addi to 0x3fcdf968; relocatable objects: HI20/LO12
  relocations against pTxRx) and of `TxRxCxt` (the object pTxRx points to, relocations only); P+k, the
  pTxRx object pointer (a `lw` of word 0 of pTxRx) plus a constant, or plus an unknown amount after
  add/sub/or with another register; C(site), a word loaded from P+[860, 960) or P+unknown;
- propagation through addi/mv/add (offsets beyond +-4096 widen to unknown, so loops converge); every other write kills its destination; calls clobber caller-saved
  registers;
- rows printed: `load` (a slot-range or unknown-offset load from P), `jalr` (a jalr whose target holds
  a C value: the invoker sites), `escape-store` (a P-derived value stored to memory) and `escape-call`
  (a call with a P-derived value in a0..a7). Escape rows are the interprocedural residue to class.

    objdump -dr --no-show-raw-insn LIB.a > lib.lst ; objdump -d --no-show-raw-insn ROM.elf > rom.lst
    python3 -B txcbflow.py lib.lst|rom.lst [--only-jalr]

Addresses, mnemonics and offsets only; no instruction text. Controls: ppProcTxCallback in flash libpp
and in ROM rev3/rev101 must each print a `jalr` row (positive control), and a load of pTxRx+888 through a
register reloaded from another global must not be tracked (`--self-test`).
"""
import re
import sys

PTXRX_ROM = 0x3fcdf968
LO_CB, HI_CB = 860, 960
FN = re.compile(r'^([0-9a-f]{8}) <([^.>][^>]*)>:')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)')
MEM = re.compile(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)')
W = {'sw', 'sh', 'sb', 'c.sw', 'c.swsp'}
NOWRITE = W | {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz',
               'bgt', 'ble', 'bgtu', 'bleu', 'j', 'jr', 'ret', 'fence', 'fence.i', 'ecall', 'ebreak', 'mret',
               'wfi', 'nop', 'c.nop', 'unimp', 'c.j', 'c.jr', 'c.beqz', 'c.bnez'}
CALLER = ['ra', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6']
ARGS = CALLER[1:9]
SYMS = ('pTxRx', 'TxRxCxt')


def parse(path):
    body, cur, last = {}, None, None
    for line in open(path):
        m = FN.match(line)
        if m:
            cur = m[2]
            body[cur] = []
            continue
        m = REL.match(line)
        if m and cur and last is not None:
            sym = m[3].split('+')[0]
            if sym in SYMS:
                kind = 'HI' if 'HI20' in m[2] else 'LO'
                add = int(m[3].split('+')[1], 16) if '+' in m[3] else 0
                body[cur][last] = body[cur][last][:3] + ((kind, sym, add),)
            continue
        m = INS.match(line)
        if m and cur:
            body[cur].append((int(m[1], 16), m[2], m[3].split('#')[0].strip(), None))
            last = len(body[cur]) - 1
    return body


def ops(o):
    return [x.strip() for x in o.split(',')] if o else []


def target(o):
    m = re.search(r'\b([0-9a-f]+)\s*<', o) or re.search(r'\b([0-9a-f]{8})\b', o)
    return int(m[1], 16) if m else None


def analyse(name, ins):
    idx = {a: i for i, (a, mn, o, r) in enumerate(ins)}

    def succ(i):
        a, mn, o, _ = ins[i]
        if mn in ('j', 'c.j'):
            t = target(o)
            return [idx[t]] if t in idx else []
        if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and ops(o)[:1] in (['zero'], ['x0'])):
            return []
        s = []
        if mn.startswith('b') or mn in ('c.beqz', 'c.bnez'):
            t = target(o)
            if t in idx:
                s.append(idx[t])
        if i + 1 < len(ins):
            s.append(i + 1)
        return s

    rows = set()

    def transfer(i, st):
        a, mn, o, rel = ins[i]
        p = ops(o)
        st = {r: set(v) for r, v in st.items()}
        new = set()
        if mn in ('lui', 'c.lui') and len(p) == 2:
            if rel and rel[0] == 'HI':
                new.add(('H', rel[1], rel[2]))
            else:
                c = int(p[1], 0) << 12
                if abs(c - PTXRX_ROM) < 0x1000:
                    new.add(('N', c))
        elif mn in ('addi', 'c.addi', 'mv') and (len(p) == 3 or (mn == 'mv' and len(p) == 2)):
            src = p[1]
            imm = int(p[2], 0) if len(p) == 3 else 0
            for v in st.get(src, ()):
                if v[0] == 'H' and rel and rel[0] == 'LO':
                    new.add(('A', rel[1], rel[2]))
                elif v[0] == 'N' and v[1] + imm == PTXRX_ROM:
                    new.add(('A', 'pTxRx', 0))
                elif v[0] == 'A':
                    k = v[2] + imm
                    new.add(('A', v[1], k) if abs(k) <= 4096 else ('P', None))
                elif v[0] == 'P':
                    k = None if v[1] is None else v[1] + imm
                    new.add(('P', k if k is not None and abs(k) <= 4096 else None))
                elif v[0] == 'C' and imm == 0:
                    new.add(v)
        elif mn in ('add', 'c.add', 'sub', 'or') and len(p) == 3:
            for r in p[1:]:
                if any(v[0] in ('P', 'A') for v in st.get(r, ())):
                    new.add(('P', None))
        elif mn in ('lw', 'c.lw', 'c.lwsp') and len(p) == 2:
            m = MEM.fullmatch(p[1])
            if m:
                imm = int(m[1], 0)
                for v in st.get(m[2], ()):
                    off = None
                    if v[0] == 'H' and rel and rel[0] == 'LO' and rel[1] == 'pTxRx' and rel[2] == 0:
                        new.add(('P', 0))
                    elif v[0] == 'N' and v[1] + imm == PTXRX_ROM:
                        new.add(('P', 0))
                    elif v[0] == 'A' and v[1] == 'pTxRx' and v[2] + imm == 0:
                        new.add(('P', 0))
                    elif v[0] == 'A' and v[1] == 'TxRxCxt':
                        off = v[2] + imm
                    elif v[0] == 'H' and rel and rel[0] == 'LO' and rel[1] == 'TxRxCxt':
                        off = rel[2] + imm
                    elif v[0] == 'P':
                        off = None if v[1] is None else v[1] + imm
                        if off is None:
                            rows.add('%x load P+? (unknown offset)' % a)
                            new.add(('C', a))
                            continue
                    else:
                        continue
                    if off is not None and LO_CB <= off < HI_CB:
                        rows.add('%x load P+%d' % (a, off))
                        new.add(('C', a))
        if mn in W and len(p) == 2:
            if any(v[0] in ('P', 'A') for v in st.get(p[0], ())):
                rows.add('%x escape-store %s' % (a, sorted(str(v[1] if v[0] == 'P' else v[1:]) for v in st[p[0]])))
            return st
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr', 'call') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
            if mn in ('jalr', 'c.jalr'):
                tgt = p[0] if len(p) == 1 else (p[1] if len(p) >= 2 else None)
                if tgt and '(' in tgt:
                    tgt = MEM.fullmatch(tgt)[2] if MEM.fullmatch(tgt) else tgt
                cs = sorted('%x' % v[1] for v in st.get(tgt, ()) if v[0] == 'C')
                if cs:
                    rows.add('%x jalr through load(s) %s' % (a, ','.join(cs)))
            g = [r for r in ARGS if any(v[0] in ('P', 'A') for v in st.get(r, ()))]
            if g:
                rows.add('%x escape-call %s with P-derived in %s' % (a, o.split()[-1], ','.join(g)))
            for r in CALLER:
                st.pop(r, None)
            return st
        if mn == 'jr' and p:
            cs = sorted('%x' % v[1] for v in st.get(p[0], ()) if v[0] == 'C')
            if cs:
                rows.add('%x jr (tail) through load(s) %s' % (a, ','.join(cs)))
        if mn not in NOWRITE and p:
            st.pop(p[0], None)
            if new:
                st[p[0]] = new
        return st

    if not ins:
        return rows
    IN = [None] * len(ins)
    IN[0] = {}
    work = [0]
    while work:
        i = work.pop()
        out = transfer(i, IN[i])
        for s in succ(i):
            if IN[s] is None:
                IN[s] = {r: set(v) for r, v in out.items()}
                work.append(s)
                continue
            ch = False
            for r, v in out.items():
                if not v <= IN[s].get(r, set()):
                    IN[s].setdefault(r, set()).update(v)
                    ch = True
            if ch:
                work.append(s)
    return rows


SELF_TEST = """
00000000 <pos>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	lw	a5,888(a5)
   c:	jalr	a5
  10:	ret
00000000 <neg>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lui	a5,0x0
			4: R_RISCV_HI20	other
   8:	lw	a5,0(a5)
			8: R_RISCV_LO12_I	other
   c:	lw	a5,888(a5)
  10:	jalr	a5
  14:	ret
"""


def main():
    if sys.argv[1:] == ['--self-test']:
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as f:
            f.write(SELF_TEST)
        b = parse(f.name)
        pos, neg = analyse('pos', b['pos']), analyse('neg', b['neg'])
        ok = any('jalr' in r for r in pos) and not neg
        print('self-test', 'pass' if ok else 'FAIL', sorted(pos), sorted(neg))
        return 0 if ok else 1
    only = '--only-jalr' in sys.argv
    body = parse(sys.argv[1])
    n = 0
    for f, ins in body.items():
        rows = analyse(f, ins)
        if only:
            rows = {r for r in rows if 'jalr' in r or 'jr ' in r}
        if rows:
            n += 1
            print('%-36s %s' % (f, '; '.join(sorted(rows))))
    print('# functions with rows: %d' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
