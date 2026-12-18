#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 23 (infeasible-review-23); shipped unchanged otherwise.
"""Reviewer's whole-ROM, interprocedural dataflow for a ROM pointer slot (pp_wdev_funcs).

Abstract values per register / stack word:
  None             unknown (untainted)
  ('C', v)         known constant (lui/addi/li/auipc folding; loads of ROM-resident words folded)
  ('SP', d)        entry-sp + d
  frozenset(tags)  tainted: ('SLOT',k) address slot+k ; ('TBL',k) table pointer + k ;
                   ('FN',s) word loaded from table slot s ; k/s may be '?' (unknown arithmetic)
Forward may-analysis per entry (symbol starts, direct call/jump targets, unreached runs),
within the entry's symbol region.  Interprocedural: tainted a0-a7 at a call or tail jump seed
the callee entry; tainted a0/a1 at ret seed the callers' post-call state; tainted stores to a
constant address seed a global-memory taint map.  Iterates to a global fixpoint.
Unresolved jr: modelled as tail call AND jump to every 4-byte word in the ELF (any section)
that points inside the region (jump tables).
Usage: slotflow.py ELF LISTING SLOT_HEX OUT.tsv [--offs 196,200,...]
"""
import re, sys
from collections import defaultdict
from elftools.elf.elffile import ELFFile

LINE = re.compile(r'^\s*([0-9a-f]+):\t(\S+)\t?([^#]*)')
SYM = re.compile(r'^([0-9a-f]+) <(.+)>:$')
MEM = re.compile(r'^(-?\d+)\((\w+)\)$')
CALLER = ['ra', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] + ['a%d' % i for i in range(8)]
ARGS = ['a%d' % i for i in range(8)]
BR2 = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'bgt', 'ble', 'bgtu', 'bleu'}
BR1 = {'beqz', 'bnez', 'bltz', 'bgez', 'blez', 'bgtz'}
LOADS = {'lw': 4, 'lh': 2, 'lhu': 2, 'lb': 1, 'lbu': 1}
STORES = {'sw': 4, 'sh': 2, 'sb': 1}
BOOL = {'slt', 'sltu', 'slti', 'sltiu', 'seqz', 'snez', 'sltz', 'sgtz'}
M32 = 0xffffffff


def norm(r):
    return {'fp': 's0', 'x0': 'zero'}.get(r, r)


def imm(s):
    try:
        return int(s, 0)
    except (ValueError, TypeError):
        return None


def tainted(v):
    return isinstance(v, frozenset) and v


def joinv(x, y):
    if x == y:
        return x
    tx, ty = tainted(x), tainted(y)
    if tx or ty:
        return frozenset((tx or frozenset()) | (ty or frozenset()))
    return None


def joinst(a, b):
    ra, sa = a
    rb, sb = b
    regs = {}
    for k in set(ra) | set(rb):
        v = joinv(ra.get(k), rb.get(k))
        if v is not None:
            regs[k] = v
    stk = {}
    for k in set(sa) | set(sb):
        v = joinv(sa.get(k), sb.get(k))
        if v is not None:
            stk[k] = v
    return (regs, stk)


def shift(tags, k):
    out = set()
    for t, o in tags:
        if t in ('SLOT', 'TBL'):
            out.add((t, o + k if isinstance(o, int) and k is not None else '?'))
        else:
            out.add((t, '?') if t != 'FN' else (t, o))
    return frozenset(out)


def unk(tags):
    return frozenset((t, '?') if t != 'FN' else (t, o) for t, o in tags)


class Prog:
    def __init__(self, elf, listing, slot):
        self.slot = slot
        self.f = ELFFile(open(elf, 'rb'))
        self.romwords = {}
        self.allwords = []  # (addr, value) for every 4-aligned word in PROGBITS sections
        for s in self.f.iter_sections():
            if s['sh_type'] != 'SHT_PROGBITS' or not s['sh_addr']:
                continue
            d = s.data()
            base = s['sh_addr']
            for i in range(0, len(d) - 3, 2):
                v = int.from_bytes(d[i:i + 4], 'little')
                if i % 4 == 0:
                    self.allwords.append((base + i, v))
                if 0x40000000 <= base < 0x40080000 and i % 4 == 0:
                    self.romwords[base + i] = v
        self.insns = []
        self.regions = []  # (name, lo, hi_exclusive)
        cur = None
        for ln in open(listing):
            ln = ln.rstrip('\n')
            m = SYM.match(ln)
            if m:
                cur = [m.group(2), int(m.group(1), 16), None]
                self.regions.append(cur)
                continue
            if ln.startswith('Disassembly of section'):
                cur = None
                continue
            m = LINE.match(ln)
            if m and cur is not None:
                ops = [norm(o.strip()) for o in m.group(3).split(',')] if m.group(3).strip() else []
                a = int(m.group(1), 16)
                self.insns.append((a, m.group(2), ops, cur))
        self.idx = {a: i for i, (a, _, _, _) in enumerate(self.insns)}
        for r in self.regions:
            r[2] = None
        # region end = address of last insn + size; use next insn addr
        last = {}
        for i, (a, mn, ops, reg) in enumerate(self.insns):
            last[id(reg)] = i
        self.rend = {}
        for r in self.regions:
            if id(r) in last:
                i = last[id(r)]
                self.rend[id(r)] = self.insns[i + 1][0] if i + 1 < len(self.insns) else self.insns[i][0] + 4
        self.jt = defaultdict(set)
        for r in self.regions:
            if id(r) not in self.rend:
                continue
            lo, hi = r[1], self.rend[id(r)]
            self.jt[id(r)] = None  # computed lazily
        self.words_sorted = sorted(v for _, v in self.allwords)

    def jt_targets(self, reg):
        import bisect
        lo, hi = reg[1], self.rend[id(reg)]
        i = bisect.bisect_left(self.words_sorted, lo)
        out = set()
        while i < len(self.words_sorted) and self.words_sorted[i] < hi:
            if self.words_sorted[i] in self.idx:
                out.add(self.words_sorted[i])
            i += 1
        return out


def run(P, offs):
    slot = P.slot
    entry_taint = defaultdict(dict)   # entry addr -> reg -> tags
    ret_taint = defaultdict(dict)     # entry addr -> reg -> tags
    gmem = {}                         # const addr -> tags
    entries = set()
    for r in P.regions:
        if id(r) in P.rend:
            entries.add(r[1])
    for a, mn, ops, reg in P.insns:
        if mn in ('jal', 'j') and ops:
            t = imm('0x' + ops[-1].split()[0])
            if t in P.idx:
                entries.add(t) if not (reg[1] <= t < P.rend[id(reg)]) else None
    extra = set()
    rounds = 0
    while True:
        rounds += 1
        F = set()
        visited = set()
        snap = (repr(sorted((k, sorted(v.items())) for k, v in entry_taint.items())),
                repr(sorted((k, sorted(v.items())) for k, v in ret_taint.items())), repr(sorted(gmem.items())))
        for e in sorted(entries | extra):
            analyse(P, e, entry_taint, ret_taint, gmem, F, visited, offs)
        while True:
            # unreached runs -> extra entries (first unvisited insn after a visited one or a region start)
            new = set()
            prev = None
            for a, mn, ops, reg in P.insns:
                if a not in visited and (prev is None or prev[0] in visited or prev[1] is not reg):
                    if a not in entries and a not in extra:
                        new.add(a)
                prev = (a, reg)
            if not new:
                break
            extra |= new
            for e in sorted(new):
                analyse(P, e, entry_taint, ret_taint, gmem, F, visited, offs)
        snap2 = (repr(sorted((k, sorted(v.items())) for k, v in entry_taint.items())),
                 repr(sorted((k, sorted(v.items())) for k, v in ret_taint.items())), repr(sorted(gmem.items())))
        if snap == snap2:
            return F, rounds, entry_taint, ret_taint, gmem, visited
        if rounds > 30:
            raise SystemExit('no fixpoint')


def region_of(P, a):
    return P.insns[P.idx[a]][3]


def fmt(tags):
    return '{' + ','.join('%s%s' % (t, o) for t, o in sorted(tags, key=str)) + '}'


def analyse(P, entry, entry_taint, ret_taint, gmem, F, visited, offs):
    slot = P.slot
    reg = region_of(P, entry)
    lo, hi = reg[1], P.rend[id(reg)]
    fname = reg[0] if entry == lo else '%s@%x' % (reg[0], entry)
    st0 = {'sp': ('SP', 0), 'zero': ('C', 0)}
    for r, t in entry_taint.get(entry, {}).items():
        st0[r] = t
    states = {entry: (st0, {})}
    work = [entry]
    jtcache = None

    def rec(kind, a, detail):
        F.add((kind, fname, a, detail))

    def callcheck(a, regs, stk, target, how):
        tname = ''
        if isinstance(target, int):
            tname = '%x' % target
            if target in P.idx:
                tname += '<%s>' % region_of(P, target)[0]
        elif tainted(target):
            tname = fmt(target)
        else:
            tname = '?'
        for r in ARGS:
            v = regs.get(r)
            if tainted(v):
                ptr = frozenset(x for x in v if x[0] != 'FN')
                fnt = frozenset(x for x in v if x[0] == 'FN')
                if ptr:
                    if isinstance(target, int) and target in P.idx:
                        cur = entry_taint[target].get(r, frozenset())
                        if not ptr <= cur:
                            entry_taint[target][r] = cur | ptr
                        rec('ESCAPE_ARG', a, '%s %s %s=%s' % (how, tname, r, fmt(ptr)))
                    else:
                        rec('ESCAPE_ARG_UNRESOLVED', a, '%s %s %s=%s' % (how, tname, r, fmt(ptr)))
                if fnt:
                    rec('FN_AS_ARG', a, '%s %s %s=%s' % (how, tname, r, fmt(fnt)))
            elif isinstance(v, tuple) and v[0] == 'C' and slot - 0x800 <= v[1] < slot + 4 and v[1] != slot - 1704:
                rec('NEAR_SLOT_CONST_ARG', a, '%s %s %s=%#x' % (how, tname, r, v[1]))
            elif isinstance(v, tuple) and v[0] == 'SP':
                tst = [d for d, x in stk.items() if tainted(x)]
                if tst:
                    rec('STACK_PTR_ESCAPE', a, '%s %s %s=sp%+d tainted_slots=%s' % (how, tname, r, v[1], tst))
        spd = regs.get('sp')
        if isinstance(spd, tuple) and spd[0] == 'SP':
            for d, x in stk.items():
                if tainted(x) and spd[1] <= d < spd[1] + 32:
                    # could be an outgoing stack argument
                    rec('TAINT_NEAR_SP_AT_CALL', a, '%s %s sp%+d slot=sp%+d %s' % (how, tname, spd[1], d - spd[1], fmt(x)))
        if tainted(target):
            for t, o in target:
                if t == 'FN':
                    rec('CALL_SLOT', a, '%s slot=%s' % (how, o))
                else:
                    rec('CALL_THROUGH_PTR', a, '%s %s' % (how, fmt(target)))

    it = 0
    while work:
        it += 1
        if it > 400000:
            rec('ITER_LIMIT', entry, '')
            break
        a = work.pop()
        i = P.idx[a]
        regs, stk = dict(states[a][0]), dict(states[a][1])
        visited.add(a)
        _, mn, ops, _r = P.insns[i]
        nxt = P.insns[i + 1][0] if i + 1 < len(P.insns) else None
        succ = []
        fall = True
        G = lambda r: regs.get(r)

        def S(r, v):
            if r == 'zero':
                return
            if v is None:
                regs.pop(r, None)
            else:
                if isinstance(v, tuple) and v[0] == 'C':
                    v = ('C', v[1] & M32)
                    if slot <= v[1] < slot + 4:
                        v = frozenset({('SLOT', v[1] - slot)})
                regs[r] = v

        if mn == 'lui':
            S(ops[0], ('C', (imm(ops[1]) << 12)))
        elif mn == 'auipc':
            S(ops[0], ('C', a + (imm(ops[1]) << 12)))
        elif mn in ('li', 'c.li'):
            v = imm(ops[1])
            S(ops[0], ('C', v) if v is not None else None)
        elif mn in ('addi', 'mv'):
            rd, rs = ops[0], ops[1]
            k = imm(ops[2]) if mn == 'addi' else 0
            v = G(rs)
            if tainted(v):
                S(rd, shift(v, k))
            elif isinstance(v, tuple) and k is not None:
                S(rd, (v[0], v[1] + k))
            else:
                S(rd, None)
        elif mn in LOADS:
            w = LOADS[mn]
            rd = ops[0]
            m = MEM.match(ops[1])
            off, base = int(m.group(1)), norm(m.group(2))
            bv = G(base)
            newv = None
            if isinstance(bv, tuple) and bv[0] == 'C':
                ea = (bv[1] + off) & M32
                if ea < slot + 4 and ea + w > slot:
                    if mn == 'lw' and ea == slot:
                        newv = frozenset({('TBL', 0)})
                        rec('LOAD_PTR', a, '%s %s' % (mn, ','.join(ops)))
                    else:
                        rec('PARTIAL_SLOT_LOAD', a, '%s %s' % (mn, ','.join(ops)))
                elif ea in gmem:
                    newv = gmem[ea]
                    rec('GMEM_RELOAD', a, '%#x %s' % (ea, fmt(newv)))
                elif w == 4 and ea in P.romwords:
                    newv = ('C', P.romwords[ea])
            elif isinstance(bv, tuple) and bv[0] == 'SP':
                d = bv[1] + off
                x = stk.get(d)
                if w == 4:
                    newv = x
                elif tainted(x):
                    newv = unk(x)
                    rec('PARTIAL_STACK_RELOAD', a, '%s %s' % (mn, ','.join(ops)))
                # overlapping-but-unaligned reads of tainted words
                for dd, xx in stk.items():
                    if dd != d and tainted(xx) and dd < d + w and d < dd + 4:
                        rec('PARTIAL_STACK_RELOAD', a, '%s %s' % (mn, ','.join(ops)))
                        newv = joinv(newv, unk(xx))
            elif tainted(bv):
                res = set()
                for t, o in bv:
                    if t == 'SLOT':
                        if o == '?' or o + off != 0 or mn != 'lw':
                            if o == '?' or (o + off < 4 and o + off + w > 0):
                                rec('PARTIAL_SLOT_LOAD', a, '%s %s via %s' % (mn, ','.join(ops), fmt(bv)))
                        else:
                            res.add(('TBL', 0))
                            rec('LOAD_PTR', a, 'via SLOT reg %s %s' % (mn, ','.join(ops)))
                    elif t == 'TBL':
                        if o == '?':
                            rec('INDEXED_READ', a, '%s %s base=%s' % (mn, ','.join(ops), fmt(bv)))
                            res.add(('FN', '?'))
                        else:
                            s = o + off
                            hit = [x for x in offs if x < s + w and s < x + 4]
                            rec('READ', a, '%d w%d %s %s%s' % (s, w, mn, ','.join(ops), ' HIT' if hit else ''))
                            if mn == 'lw':
                                res.add(('FN', s))
                            else:
                                res.add(('FN', '?'))
                    elif t == 'FN':
                        rec('READ_THROUGH_FN', a, '%s %s %s' % (mn, ','.join(ops), fmt(bv)))
                newv = frozenset(res) if res else None
            elif bv is None and base not in ('sp',) and off == ((slot & 0xfff) ^ 0x800) - 0x800:
                rec('UNRESOLVED_LO', a, '%s %s' % (mn, ','.join(ops)))
            S(rd, newv)
        elif mn in STORES:
            w = STORES[mn]
            src = ops[0]
            m = MEM.match(ops[1])
            off, base = int(m.group(1)), norm(m.group(2))
            bv = G(base)
            sv = G(src)
            if isinstance(bv, tuple) and bv[0] == 'SP':
                d = bv[1] + off
                for dd in list(stk):
                    if dd < d + w and d < dd + 4:
                        del stk[dd]
                if w == 4 and sv is not None:
                    stk[d] = sv
                elif tainted(sv):
                    stk[d] = unk(sv)
                    rec('PARTIAL_STACK_SPILL', a, '%s %s' % (mn, ','.join(ops)))
            else:
                if isinstance(bv, tuple) and bv[0] == 'C':
                    ea = (bv[1] + off) & M32
                    if ea < slot + 4 and ea + w > slot:
                        rec('STORE_SLOT', a, '%s %s' % (mn, ','.join(ops)))
                    if tainted(sv):
                        old = gmem.get(ea, frozenset())
                        if not sv <= old:
                            gmem[ea] = old | sv
                        rec('ESCAPE_MEM_CONST', a, '%#x %s %s' % (ea, mn, fmt(sv)))
                elif tainted(bv):
                    for t, o in bv:
                        if t == 'TBL':
                            rec('STORE_TABLE', a, '%s %s slot=%s' % (mn, ','.join(ops), (o + off) if o != '?' else '?'))
                        elif t == 'SLOT':
                            rec('STORE_SLOT', a, '%s %s' % (mn, ','.join(ops)))
                        else:
                            rec('STORE_THROUGH_FN', a, '%s %s' % (mn, ','.join(ops)))
                    if tainted(sv):
                        rec('ESCAPE_MEM', a, '%s %s src=%s' % (mn, ','.join(ops), fmt(sv)))
                else:
                    if bv is None and off == ((slot & 0xfff) ^ 0x800) - 0x800:
                        rec('UNRESOLVED_LO', a, '%s %s' % (mn, ','.join(ops)))
                    if tainted(sv):
                        rec('ESCAPE_MEM', a, '%s %s src=%s' % (mn, ','.join(ops), fmt(sv)))
                if isinstance(sv, tuple) and sv[0] == 'C' and slot - 0x800 <= sv[1] < slot + 4 and sv[1] != slot - 1704:
                    rec('NEAR_SLOT_CONST_STORE', a, '%s %s %#x' % (mn, ','.join(ops), sv[1]))
                if isinstance(sv, tuple) and sv[0] == 'SP' and any(tainted(x) for x in stk.values()):
                    rec('STACK_PTR_ESCAPE', a, 'store %s' % ','.join(ops))
        elif mn in BR2 or mn in BR1:
            succ.append(int(ops[-1].split()[0], 16))
        elif mn == 'j' or (mn == 'jal' and len(ops) == 2 and ops[0] == 'zero'):
            tgt = int(ops[-1].split()[0], 16)
            fall = False
            if lo <= tgt < hi:
                succ.append(tgt)
            else:
                callcheck(a, regs, stk, tgt, 'tailj')
                for r in ('a0', 'a1'):
                    if tainted(G(r)) and tgt in P.idx:
                        pass  # callee's return handled via its own ret
        elif mn == 'jal':
            tgt = int(ops[-1].split()[0], 16)
            callcheck(a, regs, stk, tgt, 'call')
            for r in CALLER:
                regs.pop(r, None)
            for r, t in ret_taint.get(tgt, {}).items():
                regs[r] = t
        elif mn == 'jalr':
            # forms: 'jalr rs' | 'jalr off(rs)' | 'jalr rd,rs' | 'jalr rd,off(rs)'
            rd = 'ra'
            o = ops
            if len(o) == 2:
                rd = o[0]
                o = o[1:]
            m = MEM.match(o[0])
            off, rs = (int(m.group(1)), norm(m.group(2))) if m else (0, o[0])
            tv = G(rs)
            target = None
            if isinstance(tv, tuple) and tv[0] == 'C':
                target = (tv[1] + off) & M32
            elif tainted(tv):
                target = shift(tv, off) if off else tv
            if rd == 'zero':
                fall = False
                callcheck(a, regs, stk, target, 'tailjr')
            else:
                callcheck(a, regs, stk, target, 'calljr')
                for r in CALLER:
                    regs.pop(r, None)
                if isinstance(target, int):
                    for r, t in ret_taint.get(target, {}).items():
                        regs[r] = t
        elif mn == 'jr':
            fall = False
            m = MEM.match(ops[0])
            off, rs = (int(m.group(1)), norm(m.group(2))) if m else (0, ops[0])
            tv = G(rs)
            target = None
            if isinstance(tv, tuple) and tv[0] == 'C':
                target = (tv[1] + off) & M32
            elif tainted(tv):
                target = tv
            if isinstance(target, int) and lo <= target < hi:
                succ.append(target)
            else:
                callcheck(a, regs, stk, target, 'tailjr')
                if target is None or not isinstance(target, int):
                    if jtcache is None:
                        jtcache = P.jt_targets(reg)
                    live = [r for r in regs if tainted(regs[r])] + ['stk%+d' % d for d in stk if tainted(stk[d])]
                    if live:
                        rec('JR_UNRESOLVED_LIVE', a, 'live=%s jt=%d' % (live, len(jtcache)))
                    succ.extend(jtcache)
        elif mn == 'ret':
            fall = False
            for r in ('a0', 'a1'):
                v = G(r)
                if tainted(v):
                    ptr = frozenset(x for x in v if x[0] != 'FN')
                    if ptr:
                        cur = ret_taint[entry].get(r, frozenset())
                        if not ptr <= cur:
                            ret_taint[entry][r] = cur | ptr
                        rec('ESCAPE_RET', a, '%s=%s' % (r, fmt(ptr)))
                elif isinstance(v, tuple) and v[0] == 'C' and slot - 0x800 <= v[1] < slot + 4 and v[1] != slot - 1704:
                    rec('NEAR_SLOT_CONST_RET', a, '%s=%#x' % (r, v[1]))
        elif mn in ('mret', 'unimp', 'ebreak', '.insn', '.short', '.word', '.byte'):
            if mn in ('.insn', '.short') and any(tainted(v) for v in regs.values()):
                rec('DATA_INSN_LIVE', a, mn)
            fall = False
        elif mn in ('csrw', 'csrs', 'csrc', 'csrwi', 'csrsi', 'csrci', 'fence', 'wfi', 'c.nop', 'nop', 'fence.i'):
            if ops and tainted(G(ops[-1])):
                rec('TAINT_TO_CSR', a, '%s %s' % (mn, ','.join(ops)))
        else:
            # generic: rd = op0, sources = remaining register operands
            if ops and re.match(r'^[a-z][a-z0-9]*$', ops[0]):
                rd = ops[0]
                srcs = ops[1:]
                tv = [G(s) for s in srcs if tainted(G(s))]
                if tv:
                    if mn in BOOL:
                        S(rd, None)
                    else:
                        tags = set()
                        for x in tv:
                            tags |= unk(x)
                        S(rd, frozenset(tags))
                        rec('DERIVED', a, '%s %s' % (mn, ','.join(ops)))
                else:
                    vals = [G(s) if not re.match(r'^-?(0x)?[0-9a-f]+$', s) else ('C', imm(s)) for s in srcs]
                    res = None
                    if all(isinstance(x, tuple) and x[0] == 'C' and x[1] is not None for x in vals) and vals:
                        x = [v[1] for v in vals]
                        try:
                            res = {'add': lambda: x[0] + x[1], 'sub': lambda: x[0] - x[1],
                                   'or': lambda: x[0] | x[1], 'ori': lambda: x[0] | x[1],
                                   'and': lambda: x[0] & x[1], 'andi': lambda: x[0] & x[1],
                                   'xor': lambda: x[0] ^ x[1], 'xori': lambda: x[0] ^ x[1],
                                   'slli': lambda: x[0] << x[1], 'sll': lambda: x[0] << x[1],
                                   'srli': lambda: (x[0] & M32) >> x[1]}.get(mn, lambda: None)()
                        except Exception:
                            res = None
                    elif mn in ('add',) and len(vals) == 2:
                        # SP + const or const + SP
                        if isinstance(vals[0], tuple) and vals[0][0] == 'SP' and isinstance(vals[1], tuple) and vals[1][0] == 'C' and vals[1][1] is not None:
                            res = ('SP', vals[0][1] + vals[1][1])
                    if isinstance(res, tuple):
                        S(rd, res)
                    else:
                        S(rd, ('C', res) if res is not None else None)
                    if rd == 'sp' and not (isinstance(regs.get('sp'), tuple) and regs['sp'][0] == 'SP'):
                        rec('SP_LOST', a, '%s %s' % (mn, ','.join(ops)))
            else:
                rec('UNKNOWN_INSN', a, '%s %s' % (mn, ','.join(ops)))
        if fall and nxt is not None:
            if nxt < hi:
                succ.append(nxt)
            else:
                callcheck(a, regs, stk, nxt, 'fallthrough')
        for s in succ:
            if s not in P.idx:
                if not (lo <= s < hi):
                    callcheck(a, regs, stk, s, 'branch-out')
                continue
            if not (lo <= s < hi):
                callcheck(a, regs, stk, s, 'branch-out')
                continue
            ns = (regs, stk)
            if s in states:
                j = joinst(states[s], ns)
                if j != states[s]:
                    states[s] = j
                    work.append(s)
            else:
                states[s] = (dict(regs), dict(stk))
                work.append(s)


def main():
    elf, listing, slot, out = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
    offs = [196, 200, 216, 224, 344]
    if '--offs' in sys.argv:
        offs = [int(x) for x in sys.argv[sys.argv.index('--offs') + 1].split(',')]
    P = Prog(elf, listing, slot)
    F, rounds, et, rt, gm, visited = run(P, offs)
    with open(out, 'w') as fo:
        for k, n, a, d in sorted(F, key=lambda f: (f[2], f[0], f[3])):
            fo.write('%s\t%s\t%08x\t%s\n' % (k, n, a, d))
    summ = defaultdict(int)
    for f in F:
        summ[f[0]] += 1
    print('rounds=%d insns=%d visited=%d entries_tainted=%d rets_tainted=%d gmem=%d' % (
        rounds, len(P.insns), len(visited), len(et), len(rt), len(gm)))
    for k in sorted(summ):
        print('  %-24s %d' % (k, summ[k]))


if __name__ == '__main__':
    main()
