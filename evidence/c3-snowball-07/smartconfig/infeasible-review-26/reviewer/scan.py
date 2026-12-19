#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 26 (infeasible-review-26); shipped unchanged otherwise.
"""Review 26 scanner: forward, path-sensitive (powerset) abstract interpretation over
objdump -dr output of each function section. Fails closed.

Abstract tags per register / stack slot:
  ('HI',)            lui X with R_RISCV_HI20 g_osi_funcs_p (addend 0)
  ('ADDR',)          HI + addi LO12_I g_osi_funcs_p (full address)
  ('G', pc)          word loaded from g_osi_funcs_p by the lw at pc
  ('S', pc)          word loaded at +332 from a G tag whose load was at pc
  ('SLOT', off, pc)  word loaded at +off (off != 332) from G
  ('O',)             anything else
A branch site is class A iff the tested register's tag set is non-empty and all G,
class B iff all S. Anything mixed is a near-miss.

Usage: scan.py out.tsv file.dis [file.dis ...]   (each .dis = objdump -dr --no-show-raw-insn of one member)
"""
import re, sys

SYM = 'g_osi_funcs_p'
O = ('O',)
CALLER = {'ra','t0','t1','t2','a0','a1','a2','a3','a4','a5','a6','a7','t3','t4','t5','t6'}
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$')
REL = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\S+)\s+(\S+)\s*$')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')
SEC = re.compile(r'^Disassembly of section (\S+):$')

BRANCH = {'beqz','bnez','beq','bne','blt','bge','bltu','bgeu','blez','bgez','bltz','bgtz','bgtu','bleu','bgt','ble'}
STORE = {'sw','sh','sb'}
LOADS = {'lw','lh','lhu','lb','lbu'}

def parse(path, member):
    funcs = []
    cur = None
    for line in open(path):
        line = line.rstrip('\n')
        m = SEC.match(line)
        if m:
            cur = {'sec': m.group(1), 'member': member, 'name': None, 'ins': [], 'labels': {}}
            funcs.append(cur); continue
        if cur is None: continue
        m = LAB.match(line)
        if m:
            a, n = int(m.group(1), 16), m.group(2)
            cur['labels'][n] = a
            if cur['name'] is None: cur['name'] = n
            continue
        m = REL.match(line)
        if m:
            cur['ins'][-1]['rel'].append((m.group(2), m.group(3))); continue
        m = INS.match(line)
        if m:
            ops = m.group(3)
            ops = re.sub(r'\s*#.*$', '', ops)
            ops = re.sub(r'\s*<[^>]*>\s*$', '', ops)
            cur['ins'].append({'pc': int(m.group(1), 16), 'mn': m.group(2), 'ops': [o.strip() for o in ops.split(',')] if ops else [], 'rel': []})
    return funcs

def nonrelax(i):
    return [r for r in i['rel'] if r[0] != 'R_RISCV_RELAX']

def memop(s):
    m = re.match(r'^(-?\d+)\((\w+)\)$', s)
    return (int(m.group(1)), m.group(2)) if m else None

class State:
    __slots__ = ('r', 'stk', 'sp')
    def __init__(self, r, stk, sp):
        self.r, self.stk, self.sp = r, stk, sp
    def copy(self):
        return State(dict(self.r), dict(self.stk), self.sp)
    def get(self, reg):
        if reg in ('zero', 'x0'): return frozenset([('ZERO',)])
        return self.r.get(reg, frozenset([O]))

def join(a, b):
    """returns (joined, changed)"""
    if a is None: return b.copy(), True
    ch = False
    for k in set(a.r) | set(b.r):
        v = a.r.get(k, frozenset([O])) | b.r.get(k, frozenset([O]))
        if v != a.r.get(k, frozenset([O])): ch = True
        a.r[k] = v
    # stack: slot known only if known on both sides; else O
    if a.sp != b.sp:
        # inconsistent sp: drop all stack knowledge
        if a.stk: ch = True
        a.stk = {}
        a.sp = None
    else:
        keys = set(a.stk) | set(b.stk)
        for k in keys:
            v = a.stk.get(k, frozenset([O])) | b.stk.get(k, frozenset([O]))
            if v != a.stk.get(k, frozenset([O])): ch = True
            a.stk[k] = v
    return a, ch

def analyse(f, mutate=None):
    ins = f['ins']
    if mutate: ins = mutate(ins)
    idx = {i['pc']: n for n, i in enumerate(ins)}
    labels = f['labels']
    problems = []
    # does the function take the address of sp (escape)?
    sp_escape = False
    for i in ins:
        mn, ops = i['mn'], i['ops']
        if 'sp' in ops[1:] and not (mn == 'addi' and ops[0] == 'sp' and ops[1] == 'sp'):
            sp_escape = True
        if mn == 'mv' and ops[1:] == ['sp']: sp_escape = True

    def succ(n):
        i = ins[n]; mn = i['mn']; ops = i['ops']
        nxt = [n + 1] if n + 1 < len(ins) else []
        def target():
            rels = [r for r in nonrelax(i) if r[0] in ('R_RISCV_BRANCH', 'R_RISCV_RVC_BRANCH', 'R_RISCV_JAL', 'R_RISCV_RVC_JUMP')]
            printed = int(ops[-1], 16)
            if len(rels) == 1:
                lab = rels[0][1]
                if lab not in labels: problems.append(('unresolved-label', i['pc'], lab));
                elif labels[lab] != printed: problems.append(('label-mismatch', i['pc'], lab))
                return idx.get(labels.get(lab, printed))
            problems.append(('no-branch-reloc', i['pc'])); return idx.get(printed)
        if mn in BRANCH:
            t = target(); return nxt + ([t] if t is not None else [])
        if mn == 'j':
            t = target(); return [t] if t is not None else []
        if mn == 'jal':
            if len(ops) == 1 or ops[0] == 'ra': return nxt  # call
            if ops[0] in ('zero', 'x0'):
                t = target(); return [t] if t is not None else []
            return nxt
        if mn in ('ret',): return []
        if mn == 'jr':
            # tail call via auipc t1 + jr t1 (R_RISCV_CALL on the auipc): terminator
            if n > 0 and any(r[0].startswith('R_RISCV_CALL') for r in ins[n-1]['rel']):
                return []
            # otherwise: possible jump table. Successors = every label of this function that is
            # referenced by a relocation from a non-text section (over-approximation).
            jt = f.get('jt', set())
            return [idx[a] for a in jt if a in idx]
        if mn == 'jalr':
            # 'jalr rs' = call; 'jalr zero,..' = jump
            if ops and ops[0] in ('zero', 'x0'): return []
            return nxt
        return nxt

    def transfer(n, s):
        i = ins[n]; mn = i['mn']; ops = i['ops']; pc = i['pc']
        s = s.copy()
        nr = nonrelax(i)
        def setr(reg, v):
            if reg in ('zero', 'x0'): return
            if reg == 'sp':
                return
            s.r[reg] = frozenset(v)
        # calls
        if mn in ('jalr',) or (mn == 'jal' and (len(ops) == 1 or ops[0] == 'ra')) or mn == 'call':
            for r in CALLER: s.r[r] = frozenset([O])
            if sp_escape: s.stk = {k: frozenset([O]) for k in s.stk}; s.stk = {}
            return s
        if mn == 'auipc':
            setr(ops[0], [O]); return s
        if mn == 'lui':
            if len(nr) == 1 and nr[0] == ('R_RISCV_HI20', SYM):
                setr(ops[0], [('HI',)])
            else:
                setr(ops[0], [O])
            return s
        if mn == 'addi' and ops[0] == 'sp' and ops[1] == 'sp':
            c = int(ops[2])
            if s.sp is not None:
                s.sp += c
                s.stk = {k - c: v for k, v in s.stk.items()}
            return s
        if mn in ('addi', 'mv'):
            rd, rs = ops[0], ops[1]
            imm = int(ops[2]) if mn == 'addi' else 0
            src = s.get(rs)
            if nr:
                if len(nr) == 1 and nr[0] == ('R_RISCV_LO12_I', SYM) and src == frozenset([('HI',)]):
                    setr(rd, [('ADDR',)])
                else:
                    setr(rd, [O])
            elif rs == 'sp':
                setr(rd, [O])
            elif imm == 0:
                setr(rd, src)  # pure copy
            else:
                setr(rd, [O])
            return s
        if mn in LOADS:
            rd = ops[0]; mo = memop(ops[1])
            if mo is None: problems.append(('bad-mem', pc)); setr(rd, [O]); return s
            off, base = mo
            if base == 'sp':
                if mn == 'lw' and not nr and s.sp is not None and off in s.stk:
                    setr(rd, s.stk[off])
                else:
                    setr(rd, [O])
                return s
            src = s.get(base)
            out = set()
            for t in src:
                if mn != 'lw': out.add(O); continue
                if nr:
                    if len(nr) == 1 and nr[0] == ('R_RISCV_LO12_I', SYM) and t == ('HI',) and off == 0:
                        out.add(('G', pc))
                    else:
                        out.add(O)
                else:
                    if t == ('ADDR',) and off == 0: out.add(('G', pc))
                    elif t[0] == 'G' and off == 332: out.add(('S', t[1]))
                    elif t[0] == 'G': out.add(('SLOT', off, t[1]))
                    else: out.add(O)
            setr(rd, out); return s
        if mn in STORE:
            mo = memop(ops[1])
            if mo is None: problems.append(('bad-mem', pc)); s.stk = {}; return s
            off, base = mo
            if base == 'sp':
                width = {'sw': 4, 'sh': 2, 'sb': 1}[mn]
                for k in list(s.stk):
                    if k < off + width and off < k + 4: del s.stk[k]
                if mn == 'sw' and not nr and s.sp is not None:
                    s.stk[off] = s.get(ops[0])
            else:
                if sp_escape: s.stk = {}
            return s
        if mn in BRANCH or mn in ('j', 'jr', 'ret', 'nop', 'fence', 'ebreak', 'ecall') or (mn == 'jal' and ops and ops[0] in ('zero','x0')):
            return s
        # generic ALU: first operand is rd
        known_alu = {'li','add','sub','and','or','xor','andi','ori','xori','slli','srli','srai','sll','srl','sra',
                     'slt','sltu','slti','sltiu','seqz','snez','sltz','sgtz','neg','not','mul','mulh','mulhu','mulhsu',
                     'div','divu','rem','remu','zext.b','zext.h','sext.b','sext.h'}
        if mn not in known_alu:
            problems.append(('unknown-mnemonic', pc, mn))
            # fail closed: kill everything
            s.r = {k: frozenset([O]) for k in s.r}; s.stk = {}
            if ops: setr(ops[0], [O])
            return s
        setr(ops[0], [O])
        if ops[0] == 'sp': s.sp = None; s.stk = {}
        return s

    N = len(ins)
    states = [None] * N
    entry = State({}, {}, 0)
    states[0] = entry
    work = [0]
    while work:
        n = work.pop()
        out = transfer(n, states[n])
        for t in succ(n):
            j, ch = join(states[t], out)
            states[t] = j
            if ch and t not in work: work.append(t)
    return ins, states, problems

def classify(f, ins, states):
    rows = []
    for n, i in enumerate(ins):
        mn, ops = i['mn'], i['ops']
        if mn not in BRANCH: continue
        if states[n] is None:
            rows.append((i['pc'], mn, ','.join(ops), 'UNREACH', '', '', '')); continue
        s = states[n]
        if mn in ('beqz', 'bnez'):
            regs = [ops[0]]; zero_test = True
        elif mn in ('beq', 'bne') and ('zero' in ops[:2]):
            regs = [ops[0] if ops[1] == 'zero' else ops[1]]; zero_test = True
        else:
            regs = ops[:2]; zero_test = False
        for r in regs:
            tags = s.get(r)
            kinds = {t[0] for t in tags}
            interesting = kinds & {'G', 'S', 'SLOT', 'HI', 'ADDR'}
            if not interesting: continue
            if zero_test and kinds == {'G'}: cls = 'A'
            elif zero_test and kinds == {'S'}: cls = 'B'
            elif zero_test and kinds == {'SLOT'}: cls = 'NEAR-otherslot'
            elif zero_test: cls = 'NEAR-mixed'
            else: cls = 'NEAR-noncompare-zero'
            eqish = 'beqz' if mn in ('beqz', 'beq') else 'bnez'
            null_arm = 'taken' if eqish == 'beqz' else 'fallthrough'
            loads = sorted({t[1] for t in tags if t[0] in ('G', 'S')} | {t[2] for t in tags if t[0] == 'SLOT'})
            desc = ';'.join(sorted(str(t) for t in tags))
            rows.append((i['pc'], mn, ','.join(ops), cls, null_arm if zero_test else '-', ','.join('%x' % l for l in loads), desc))
    return rows

def jumptargets(obj):
    """{section name: set(offsets)} referenced by relocations from non-text sections."""
    import subprocess
    syms = {}
    secs = {}
    for line in subprocess.run(['riscv32-esp-elf-readelf', '-SW', obj], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', line)
        if m: secs[m.group(1)] = m.group(2)
    for line in subprocess.run(['riscv32-esp-elf-readelf', '-sW', obj], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) >= 7 and p[0].endswith(':') and p[6].isdigit():
            name = p[7] if len(p) > 7 else secs.get(p[6], '')
            syms.setdefault(name, []).append((secs.get(p[6]), int(p[1], 16)))
    out = {}
    cur = None
    for line in subprocess.run(['riscv32-esp-elf-readelf', '-rW', obj], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r"^Relocation section '(\S+)'", line)
        if m: cur = m.group(1); continue
        if cur is None or cur.startswith('.rela.text'): continue
        p = line.split()
        if len(p) >= 5 and p[2].startswith('R_RISCV'):
            name = p[4]; add = int(p[6], 16) if len(p) > 6 else 0
            if p[5] == '-' : add = -add
            for sec, val in syms.get(name, []):
                if sec and sec.startswith('.text'):
                    out.setdefault(sec, set()).add(val + add)
    return out

def main():
    out = sys.argv[1]
    allrows = []
    for path in sys.argv[2:]:
        member = path.split('/')[-1].replace('.dis', '.o')
        obj = path[:-4] + '.o'
        jts = jumptargets(obj) if __import__('os').path.exists(obj) else None
        if jts is None: print('PROBLEM no object for', path, file=sys.stderr)
        for f in parse(path, member):
            f['jt'] = jts.get(f['sec'], set()) if jts else set()
            ins, states, problems = analyse(f)
            for p in problems: print('PROBLEM', member, f['name'], p, file=sys.stderr)
            for r in classify(f, ins, states):
                allrows.append((member, f['name']) + r)
    with open(out, 'w') as fh:
        fh.write('member\tbody\tpc\tmn\tops\tclass\tnull_arm\tgload\ttags\n')
        for r in allrows:
            fh.write('\t'.join([r[0], r[1], '%x' % r[2]] + [str(x) for x in r[3:]]) + '\n')
    from collections import Counter
    c = Counter(r[5] for r in allrows)
    print(dict(c))

if __name__ == '__main__':
    main()
