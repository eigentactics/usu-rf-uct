#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Interprocedural reader census of pp TX-callback slot 7 (pTxRx + 888, mt_send_cb): follows the values
txcbflow.py reported as escape rows (espnow-res, 2026-12-22; PROOF-mt_send_cb-0x24.md).

txcbflow.py (review 72's condition) is intraprocedural: each pTxRx-object pointer that leaves a function
(stored, passed, spilled) is an "escape row" to class by hand. This tool follows those values over the
flash listings plus one C3 ROM revision, and prints what it cannot follow.

Abstract values
- P(c, m): TxRxCxt + c + m*k for some integer k (a congruence; m = 0 means exactly +c). `pTxRx` holds
  &TxRxCxt (wdev_data_init), so a word-0 load of pTxRx gives P(0, 0). Adding an integer known to be a
  multiple of n gives P(c, gcd(m, n)); adding anything else gives P(c, 1), i.e. any offset.
- C(site): a word loaded where the address set of the load contains TxRxCxt + 888 (an aligned `lw`).
- integers: K(c) constants and I(n) multiples of n (from li, slli, mul by a constant), only to keep
  array strides (e.g. the 48-byte TX queues at +32) as congruences.
- the frame: sp-relative slots of each function (strong update on exact slots); a frame address passed
  to a call or stored while a slot holds a tracked value is a row (`frame-esc`).
- sets of more than 6 P atoms are merged into one congruence (gcd of strides and differences), which is
  also what makes loops converge; nothing else widens.

Memory and calls
- in-object cells: a tracked value (P or C) stored at TxRxCxt + (c, m) is recorded in that cell; every
  load whose address set meets the cell's also yields the stored values. Global fixpoint.
- a direct call (flash R_RISCV_CALL/JAL relocation, ROM jal to a ROM function start) passes the tracked
  a0..a7 values into the callee's entry state; the callee's a0/a1 return summary flows back. Flash names
  bound to ROM by --rom-ld scripts are analysed on both bodies. Tail calls likewise.

Rows printed (what is not followed): `load888` (a load whose address set contains +888), `jalr`/`jr`
through a C value (an invoker), `esc-store` (a tracked value stored through a base that is not the object
or the frame, or stored as bytes), `esc-ext` (tracked value in a0..a7 of a call to a name with no body
here), `esc-ind` (tracked value in a0..a7 of an indirect call), `frame-esc`, `ret-ent` (returns a tracked
value but is entered from code not followed: ROM body, address taken, or no direct caller), `entry`
(entered with a tracked argument; informational).

    python3 -B txcbflow2.py --flash lst/libpp.s ... [--rom lst/rom_rev3.s --rom-ld esp32c3.rom.ld ...]
    python3 -B txcbflow2.py --self-test

Addresses, names and offsets only; no instruction text is printed.
"""
import argparse
import math
import re
import sys
from collections import defaultdict

PTXRX_ROM = 0x3fcdf968
SLOT = 888
CAP = 6
import os
DEBUG = os.environ.get('TXCB_DEBUG')
ANY = set()
FN = re.compile(r'^([0-9a-f]{8}) <([^>]+)>:')
MEMBER = re.compile(r'^(\S+\.o):\s+file format')
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$')
REL = re.compile(r'^\s*([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)')
MEM = re.compile(r'(-?(?:0x)?[0-9a-f]+)\((\w+)\)')
W = {'sw', 'sh', 'sb', 'c.sw', 'c.swsp'}
WORDLOAD = {'lw', 'c.lw', 'c.lwsp'}
LOADS = WORDLOAD | {'lh', 'lhu', 'lb', 'lbu'}
BR = {'beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu', 'beqz', 'bnez', 'blez', 'bgez', 'bltz', 'bgtz',
      'bgt', 'ble', 'bgtu', 'bleu', 'c.beqz', 'c.bnez'}
NOWRITE = W | BR | {'j', 'jr', 'ret', 'fence', 'fence.i', 'ecall', 'ebreak', 'mret', 'wfi', 'nop', 'c.nop',
                    'unimp', 'c.j', 'c.jr'}
CALLER = ['ra', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 't0', 't1', 't2', 't3', 't4', 't5', 't6']
ARGS = CALLER[1:9]
TRK = ('P', 'C', 'G')


def ops(o):
    return [x.strip() for x in o.split(',')] if o else []


def target(o):
    m = re.search(r'\b([0-9a-f]+)\s*<', o) or re.search(r'\b([0-9a-f]{8})\b', o)
    return int(m[1], 16) if m else None


def P(c, m):
    m = abs(m)
    return ('P', c % m if m else c, m)


def meets(c1, m1, c2, m2):
    g = math.gcd(m1, m2)
    return (c1 - c2) % g == 0 if g else c1 == c2


def canon(vs):
    ps = [v for v in vs if v[0] == 'P']
    rest = {v for v in vs if v[0] != 'P'}
    cong = [v for v in ps if v[2]]
    exact = [v for v in ps if not v[2]]
    exact = [v for v in exact if not any(meets(v[1], 0, w[1], w[2]) for w in cong)]
    ps = set(cong) | set(exact)
    if len(ps) > CAP:
        ps = list(ps)
        g = 0
        for v in ps:
            g = math.gcd(g, v[2])
            g = math.gcd(g, abs(v[1] - ps[0][1]))
        ps = {P(ps[0][1], g)}
    ks = [v for v in rest if v[0] == 'K']
    if len(ks) > CAP:
        g = 0
        for v in ks:
            g = math.gcd(g, abs(v[1]))
        rest = {v for v in rest if v[0] != 'K'} | ({('I', g)} if g else {('K', 0)})
    is_ = [v for v in rest if v[0] == 'I']
    if len(is_) > 1:
        g = 0
        for v in is_:
            g = math.gcd(g, v[1])
        rest = {v for v in rest if v[0] != 'I'} | {('I', g)}
    is_ = [v for v in rest if v[0] == 'I']
    if is_:                                      # I(m) covers every K(c) with m | c (no merge/re-add cycle)
        m = is_[0][1]
        rest = {v for v in rest if not (v[0] == 'K' and v[1] % m == 0)}
    ss = [v for v in rest if v[0] == 'S']
    if len(ss) > CAP or ('S', None) in rest:
        rest = {v for v in rest if v[0] != 'S'} | {('S', None)}
    gs = [v for v in rest if v[0] == 'G']
    if len(gs) > CAP:                            # addresses inside pTxRx's own word only matter at +0
        rest = {v for v in rest if v[0] != 'G'} | ({('G', 0)} if ('G', 0) in rest else set()) | {('G', None)}
    return frozenset(ps) | frozenset(rest)


class Fn:
    def __init__(self, unit, member, name, addr):
        self.unit, self.member, self.name, self.addr = unit, member, name, addr
        self.ins = []
        self.key = (unit, member, name, addr)


def parse(path, unit):
    fns, cur, member, last = [], None, None, None
    for line in open(path, errors='replace'):
        m = MEMBER.match(line)
        if m:
            member = m[1]
            continue
        m = FN.match(line)
        if m:
            if m[2].startswith('.L') and cur is not None:
                continue
            cur = Fn(unit, member, m[2], int(m[1], 16))
            fns.append(cur)
            last = None
            continue
        m = REL.match(line)
        if m and cur is not None and last is not None:
            sym, add = m[3], 0
            if '+' in sym:
                sym, a = sym.split('+', 1)
                add = int(a, 16)
            a, mn, o, rel, ct = cur.ins[last]
            if m[2] in ('R_RISCV_HI20', 'R_RISCV_LO12_I', 'R_RISCV_LO12_S'):
                rel = ('HI' if 'HI20' in m[2] else 'LO', sym, add)
            elif m[2] in ('R_RISCV_CALL', 'R_RISCV_CALL_PLT', 'R_RISCV_JAL') and not sym.startswith('.L'):
                ct = sym                     # a relocation against a local label is an intra-function jump
            cur.ins[last] = (a, mn, o, rel, ct)
            continue
        m = INS.match(line)
        if m and cur is not None:
            o = m[3].split('#')[0].strip()
            ct = None
            if unit != 'flash' and m[2] in ('jal', 'c.jal', 'j', 'c.j'):
                mm = re.search(r'<([^>+]+)>', m[3])
                t = target(m[3])
                if mm and not mm[1].startswith('.L') and t is not None and t != cur.addr:
                    ct = '@%x' % t
            cur.ins.append((int(m[1], 16), m[2], o, None, ct))
            last = len(cur.ins) - 1
    for f in fns:
        for i, (a, mn, o, rel, ct) in enumerate(f.ins):
            if mn == 'auipc' and ct and i + 1 < len(f.ins):
                b, mn2, o2, rel2, ct2 = f.ins[i + 1]
                if mn2 in ('jalr', 'jr', 'c.jalr', 'c.jr'):
                    f.ins[i + 1] = (b, mn2, o2, rel2, ct)
                f.ins[i] = (a, mn, o, rel, None)
    return fns


def fmt(vs):
    out = []
    for v in sorted(vs, key=str):
        if v[0] == 'P':
            out.append('P+%d' % v[1] if not v[2] else 'P+%d+%dk' % (v[1], v[2]) if v[2] > 1 else 'P+any')
        elif v[0] == 'C':
            out.append('C@%x' % v[1])
        elif v[0] == 'G':
            out.append('&pTxRx+%s' % ('?' if v[1] is None else v[1]))
    return '{%s}' % ','.join(out)


class World:
    def __init__(self, fns, rombound, interproc=True):
        self.fns = fns
        self.interproc = interproc
        self.by_name = defaultdict(list)
        self.rom_by_addr = {}
        for f in fns:
            self.by_name[f.name].append(f)
            if f.unit != 'flash':
                self.rom_by_addr[f.addr] = f
        self.rombound = rombound
        self.entry = defaultdict(dict)
        self.ret = defaultdict(dict)
        self.callers = defaultdict(set)
        self.cells = {}                  # (c, m) -> frozenset of tracked values
        self.addr_taken = set()
        for f in fns:
            for a, mn, o, rel, ct in f.ins:
                if rel and rel[0] == 'HI':
                    self.addr_taken.add(rel[1])
        self.dirty = set()
        self.verbose = False
        self._own, self._callees = {}, {}
        self._cfgc = {}
        self.livein, self.liveout = {}, {}
        self.use_live = True
        self.ret_read = {}
        self.ret64 = set()
        self._osic = {}
        self.osi_arity = {}
        self.use_cells = True

    def resolve(self, f, ct):
        if ct.startswith('@'):
            g = self.rom_by_addr.get(int(ct[1:], 16))
            return [g] if g else []
        cands = self.by_name.get(ct, [])
        flash = [g for g in cands if g.unit == 'flash']
        same = [g for g in flash if g.member == f.member]
        out = same or flash
        rom = [g for g in cands if g.unit != 'flash']
        if f.unit == 'flash':
            if ct in self.rombound or not out:
                out = out + rom
        else:
            out = rom
        return out

    def _join_into(self, d, r, v):
        old = d.get(r, frozenset())
        new = canon(old | v)
        if new != old:
            d[r] = new
            return True
        return False

    def source(self, f):
        """A function can hold a tracked value only if it forms one itself (a pTxRx/TxRxCxt relocation, or in ROM
        a lui near pTxRx), is entered with one, or calls a function that returns one (direct or tail call).
        Every other function is skipped: its transfer can create no P, C or G value, so it has no rows."""
        if f.key in self.entry and any(self.entry[f.key].values()):
            return True
        if f.key not in self._own:
            own = False
            for a, mn, o, rel, ct in f.ins:
                if rel and rel[1] in ('pTxRx', 'TxRxCxt'):
                    own = True
                    break
                if f.unit != 'flash' and mn in ('lui', 'c.lui'):
                    pp = ops(o)
                    if len(pp) == 2 and abs((int(pp[1], 0) << 12) - PTXRX_ROM) < 0x1000:
                        own = True
                        break
            self._own[f.key] = own
            self._callees[f.key] = [g for a, mn, o, rel, ct in f.ins if ct for g in self.resolve(f, ct)]
            for g in self._callees[f.key]:
                self.callers[g.key].add(f)
        if self._own[f.key]:
            return True
        return any(self.ret[g.key] for g in self._callees[f.key])

    # ---- OS-adapter slot calls: a jalr/jr whose target holds exactly g_osi_funcs_p->slot[k] on every path ----
    OSI_ROM = 0x3fcdf954

    def osi_sites(self, f):
        if f.key in self._osic:
            return self._osic[f.key]
        ins = f.ins
        succ = self._cfg(f)
        U = frozenset({('U',)})
        IN = [None] * len(ins)
        IN[0] = {}
        work = [0]
        res = {}

        def get(st, r):
            return st.get(r, U)

        def tr(i, st):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') or (mn in ('jr', 'c.jr', 'j', 'c.j') and ct):
                for r in CALLER:
                    st.pop(r, None)
                return st
            if mn in NOWRITE or not p:
                return st
            new = set()
            if mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI' and rel[1] == 'g_osi_funcs_p' and rel[2] == 0:
                    new.add(('OH',))
                elif f.unit != 'flash' and (int(p[1], 0) << 12) == 0x3fce0000:
                    new.add(('ON',))
            elif mn in ('lw', 'c.lw') and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, b = int(m[1], 0), m[2]
                    for v in get(st, b):
                        if v == ('OH',) and rel and rel[0] == 'LO' and rel[1] == 'g_osi_funcs_p' and imm == 0:
                            new.add(('O',))
                        elif v == ('ON',) and 0x3fce0000 + imm == self.OSI_ROM:
                            new.add(('O',))
                        elif v == ('O',):
                            new.add(('OS', imm))
                        else:
                            new.add(('U',))
            elif mn in ('mv', 'c.mv') and len(p) == 2:
                new |= get(st, p[1])
            if not new:
                new = {('U',)}
            st[p[0]] = frozenset(new)
            return st

        while work:
            i = work.pop()
            out = tr(i, IN[i])
            for s_ in succ[i]:
                if IN[s_] is None:
                    IN[s_] = dict(out)
                    work.append(s_)
                    continue
                ch = False
                for r in set(out) | set(IN[s_]):
                    nv = get(out, r) | get(IN[s_], r)
                    if nv != get(IN[s_], r):
                        IN[s_][r] = nv
                        ch = True
                if ch:
                    work.append(s_)
        for i, (a, mn, o, rel, ct) in enumerate(ins):
            p = ops(o)
            if IN[i] is None or ct:
                continue
            if mn in ('jalr', 'c.jalr', 'jr', 'c.jr') and p and p[0] not in ('ra', 'zero', 'x0'):
                tgt = p[0] if len(p) == 1 or mn in ('jr', 'c.jr') else p[1]
                mm = MEM.fullmatch(tgt)
                if mm:
                    tgt = mm[2]
                v = get(IN[i], tgt)
                if len(v) == 1 and next(iter(v))[0] == 'OS' and next(iter(v))[1] in self.osi_arity:
                    res[i] = next(iter(v))[1]
        self._osic[f.key] = res
        return res

    def osi_args(self, f, i):
        k = self.osi_sites(f).get(i)
        if k is None:
            return None
        n, var = self.osi_arity[k]
        return set(ARGS[:4] if var else ARGS[:n])

    # ---- register liveness (a0..a7), interprocedural; per call site --------------------------------------
    REGRE = re.compile(r'\b(ra|sp|gp|tp|t[0-6]|s[0-9]|s1[01]|a[0-7]|zero)\b')

    def _cfg(self, f):
        if f.key in self._cfgc:
            return self._cfgc[f.key]
        ins = f.ins
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}
        succ = []
        for i, (a, mn, o, _, ct) in enumerate(ins):
            p = ops(o)
            if mn in ('j', 'c.j'):
                t = target(o)
                succ.append([] if ct else ([idx[t]] if t in idx else []))
                continue
            if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
                succ.append([])
                continue
            s_ = []
            if mn in BR:
                t = target(o)
                if t in idx:
                    s_.append(idx[t])
            if i + 1 < len(ins):
                s_.append(i + 1)
            succ.append(s_)
        self._cfgc[f.key] = succ
        return succ

    def _usedef(self, f, i):
        a, mn, o, rel, ct = f.ins[i]
        p = ops(o)
        regs = [r for x in p for r in self.REGRE.findall(x)]
        A = set(ARGS)
        if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
            tg = self.resolve(f, ct) if ct else None
            use = set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else A
            if ct and not tg:
                use = A
            if ct is None and self.osi_args(f, i) is not None:
                use = self.osi_args(f, i)
            return use, set(CALLER)
        if mn in ('jr', 'c.jr') and p and p[0] != 'ra':
            if ct:
                tg = self.resolve(f, ct)
                return set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else A, set()
            if self.osi_args(f, i) is not None:
                return self.osi_args(f, i), set()
            return A, set()
        if mn in ('j', 'c.j') and ct:
            tg = self.resolve(f, ct)
            return set().union(*(self.livein.get(g.key, set()) for g in tg)) if tg else A, set()
        if mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra']):
            return ({'a0', 'a1'} if self.ret_read.get(f.key) else {'a0'}), set()
        if mn in W or mn in BR or mn in NOWRITE:
            return set(regs) & A, set()
        if not p:
            return set(), set()
        d = {p[0]} if self.REGRE.fullmatch(p[0]) else set()
        return set(regs[1:]) & A, d & A

    def _liveness(self, f):
        """live-in (a-registers) per instruction for f, using the current callee live-in sets"""
        succ = self._cfg(f)
        n = len(f.ins)
        ud = [self._usedef(f, i) for i in range(n)]
        LIN = [set() for _ in range(n)]
        ch = True
        while ch:
            ch = False
            for i in range(n - 1, -1, -1):
                out = set()
                for s_ in succ[i]:
                    out |= LIN[s_]
                u, d = ud[i]
                li = u | (out - d)
                if li != LIN[i]:
                    LIN[i] = li
                    ch = True
        return LIN

    def compute_liveness(self):
        """a-register liveness. `ret` reads a1 only in functions whose a1 is read after some call to them
        (ret_read): the least fixpoint rooted in real reads. A call site reads the returned a1 if a1 is live
        after it; an indirect call site that does so marks every address-taken function; a tail call passes
        the caller's ret_read to the callee; outside entries declared in ESP-IDF with a 64-bit return
        (--ret64) are roots. This is the per-call-site check of the 2026-12-21 ruling (A-RET32 is a fact
        checked per call site, not an assumption)."""
        self.ret_read = {}
        for f in self.fns:
            if f.name in self.ret64:
                self.ret_read[f.key] = True
        taken = [f for f in self.fns if f.name in self.addr_taken or f.unit != 'flash']
        outer = True
        while outer:
            outer = False
            ch = True
            while ch:
                ch = False
                for f in self.fns:
                    if not f.ins:
                        continue
                    li = self._liveness(f)[0] & set(ARGS)
                    if li != self.livein.get(f.key, set()):
                        self.livein[f.key] = li
                        ch = True
            for f in self.fns:
                if not f.ins:
                    continue
                LIN = None
                succ = self._cfg(f)
                for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                    call = mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and ops(o)[:1] in (['zero'], ['x0']))
                    tail = (mn in ('jr', 'c.jr') and ops(o)[:1] != ['ra'] and ct) or (mn in ('j', 'c.j') and ct)
                    if not (call or tail):
                        continue
                    tg = self.resolve(f, ct) if ct else None
                    if tail:
                        if self.ret_read.get(f.key):
                            for g in tg or []:
                                if not self.ret_read.get(g.key):
                                    self.ret_read[g.key] = outer = True
                        continue
                    if LIN is None:
                        LIN = self._liveness(f)
                    if not any('a1' in LIN[s_] for s_ in succ[i]):
                        continue
                    if tg is None and self.osi_args(f, i) is not None:
                        continue            # OS-adapter slot: its target is ESP-IDF code, outside the set
                    if DEBUG and tg is None:
                        ANY.add(('a1read-ind', f.name, a))
                    if DEBUG and tg:
                        ANY.add(('a1read', f.name, a, tuple(g.name for g in tg)))
                    for g in (tg if tg is not None else taken):
                        if not self.ret_read.get(g.key):
                            self.ret_read[g.key] = outer = True
        self.liveout = {}
        for f in self.fns:
            if not f.ins:
                continue
            LIN = self._liveness(f)
            succ = self._cfg(f)
            for i, (a, mn, o, rel, ct) in enumerate(f.ins):
                if mn in ('jal', 'jalr', 'c.jal', 'c.jalr'):
                    out = set()
                    for s_ in succ[i]:
                        out |= LIN[s_]
                    self.liveout[(f.key, i)] = out

    def analyse(self, f, rows=None):
        ins = f.ins
        if not ins or not self.source(f):
            return
        idx = {a: i for i, (a, mn, o, r, c) in enumerate(ins)}

        def row(s):
            if rows is not None:
                rows.add(s)

        def succ(i):
            a, mn, o, _, ct = ins[i]
            p = ops(o)
            if mn in ('j', 'c.j'):
                if ct:
                    return []
                t = target(o)
                return [idx[t]] if t in idx else []
            if mn in ('ret', 'jr', 'c.jr', 'mret') or (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
                return []
            s = []
            if mn in BR:
                t = target(o)
                if t in idx:
                    s.append(idx[t])
            if i + 1 < len(ins):
                s.append(i + 1)
            return s

        def trk(st, r):
            return frozenset(v for v in st.get(r, ()) if v[0] in TRK)

        def slots_tracked(st):
            return any(isinstance(k, int) and any(x[0] in TRK for x in v) for k, v in st.items())

        def argrow(st):
            return ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if trk(st, r))

        def do_call(a, st, ct, i=None):
            frame = [r for r in ARGS if any(v[0] == 'S' for v in st.get(r, ()))]
            if frame and slots_tracked(st):
                row('%x frame-esc to %s via %s' % (a, ct or 'indirect', ','.join(frame)))
            tg = self.resolve(f, ct) if ct else None
            if tg is None:
                oa = self.osi_args(f, i) if i is not None else None
                if oa is not None:
                    hit = ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if r in oa and trk(st, r))
                    if hit:
                        row('%x esc-osi +%d %s' % (a, self.osi_sites(f)[i], hit))
                elif argrow(st):
                    row('%x esc-ind %s' % (a, argrow(st)))
            elif not tg:
                if argrow(st):
                    row('%x esc-ext %s %s' % (a, ct, argrow(st)))
            elif self.interproc:
                for g in tg:
                    self.callers[g.key].add(f)
                    lin = self.livein.get(g.key, set(ARGS)) if self.use_live else set(ARGS)
                    for r in ARGS:
                        v = trk(st, r)
                        if v and r not in lin:
                            continue        # dead at the callee's entry (per-callee liveness)
                        if v and self._join_into(self.entry[g.key], r, v):
                            self.dirty.add(g)
            for r in CALLER:
                st.pop(r, None)
            if tg and self.interproc:
                lo = self.liveout.get((f.key, i), set(ARGS)) if (self.use_live and i is not None) else set(ARGS)
                for g in tg:
                    for r, v in self.ret[g.key].items():
                        if r in lo:         # returned register read after this call site
                            st[r] = canon(st.get(r, frozenset()) | v)
            return st

        def tailret(ct):
            for g in self.resolve(f, ct) or []:
                self.callers[g.key].add(f)
                for r, v in self.ret[g.key].items():
                    if self._join_into(self.ret[f.key], r, v):
                        self.ret_changed.add(f.key)

        def addr_set(st, base, imm, rel):
            """address atoms for imm(base): ('P',c,m) / ('G',k) / ('S',k)"""
            out = set()
            for v in st.get(base, ()):
                if v[0] == 'P':
                    out.add(P(v[1] + imm, v[2]))
                elif v[0] == 'G':
                    out.add(('G', None if v[1] is None else v[1] + imm))
                elif v[0] == 'S' and base != 'sp':
                    out.add(('S', None if v[1] is None else v[1] + imm))
                elif v[0] == 'H' and rel and rel[0] == 'LO':
                    if v[1] == 'pTxRx':
                        out.add(('G', rel[2] + imm))
                    elif v[1] == 'TxRxCxt':
                        out.add(P(rel[2] + imm, 0))
                    else:
                        out.add(('X',))
                elif v[0] == 'N':
                    if v[1] + imm - PTXRX_ROM == 0:
                        out.add(('G', 0))
                    else:
                        out.add(('X',))
                else:
                    out.add(('X',))
            if base == 'sp':
                out.add(('S', imm))
            if not st.get(base) and base != 'sp':
                out.add(('X',))
            return out

        def transfer(i, st):
            a, mn, o, rel, ct = ins[i]
            p = ops(o)
            st = dict(st)
            new = set()
            if mn in ('li', 'c.li') and len(p) == 2:
                try:
                    new.add(('K', int(p[1], 0)))
                except ValueError:
                    pass
            elif mn in ('lui', 'c.lui') and len(p) == 2:
                if rel and rel[0] == 'HI':
                    new.add(('H', rel[1], rel[2]))
                elif f.unit != 'flash':
                    c = int(p[1], 0) << 12
                    if abs(c - PTXRX_ROM) < 0x1000:
                        new.add(('N', c))
            elif mn in ('addi', 'c.addi', 'mv', 'c.mv', 'addi16sp', 'c.addi4spn') and len(p) in (2, 3):
                src = p[1]
                imm = int(p[2], 0) if len(p) == 3 else 0
                if src == 'sp' and p[0] != 'sp':
                    new.add(('S', imm))
                for v in st.get(src, ()):
                    if v[0] == 'H' and rel and rel[0] == 'LO':
                        if v[1] == 'pTxRx':
                            new.add(('G', rel[2] + imm))
                        elif v[1] == 'TxRxCxt':
                            new.add(P(rel[2] + imm, 0))
                    elif v[0] == 'N' and v[1] + imm == PTXRX_ROM:
                        new.add(('G', 0))
                    elif v[0] == 'N':
                        pass
                    elif v[0] == 'G':
                        new.add(('G', None if v[1] is None else v[1] + imm))
                    elif v[0] == 'P':
                        new.add(P(v[1] + imm, v[2]))
                    elif v[0] == 'K':
                        new.add(('K', v[1] + imm))
                    elif v[0] == 'I':
                        new.add(('I', math.gcd(v[1], abs(imm))) if imm else v)
                    elif v[0] == 'C' and imm == 0:
                        new.add(v)
                    elif v[0] == 'S' and src != 'sp':
                        new.add(('S', None if v[1] is None else v[1] + imm))
            elif mn in ('slli', 'c.slli') and len(p) == 3:
                k = int(p[2], 0)
                vs = st.get(p[1], ())
                got = False
                for v in vs:
                    if v[0] == 'K':
                        new.add(('K', (v[1] << k) & 0xffffffff)); got = True
                    elif v[0] == 'I':
                        new.add(('I', v[1] << k)); got = True
                    elif v[0] in ('P', 'G', 'S'):
                        new.add(P(0, 1)) if v[0] == 'P' else None
                if not got:
                    new.add(('I', 1 << k))
            elif mn == 'mul' and len(p) == 3:
                x, y = st.get(p[1], ()), st.get(p[2], ())
                kx = [v[1] for v in x if v[0] == 'K']
                ky = [v[1] for v in y if v[0] == 'K']
                if kx and len(kx) == len(x):
                    for c in kx:
                        new |= {('K', c * w[1]) for w in y if w[0] == 'K'} | \
                            {('I', abs(c) * w[1]) for w in y if w[0] == 'I'}
                        if not [w for w in y if w[0] in ('K', 'I')] or any(w[0] not in ('K', 'I') for w in y):
                            new.add(('I', abs(c)) if c else ('K', 0))
                elif ky and len(ky) == len(y):
                    for c in ky:
                        new |= {('K', c * w[1]) for w in x if w[0] == 'K'} | \
                            {('I', abs(c) * w[1]) for w in x if w[0] == 'I'}
                        if not [w for w in x if w[0] in ('K', 'I')] or any(w[0] not in ('K', 'I') for w in x):
                            new.add(('I', abs(c)) if c else ('K', 0))
                if any(v[0] in ('P', 'G') for v in list(x) + list(y)):
                    new.add(P(0, 1))
            elif mn in ('add', 'c.add', 'sub') and len(p) in (2, 3):
                x, y = (p[1], p[2]) if len(p) == 3 else (p[0], p[1])
                X, Y = st.get(x, frozenset()), st.get(y, frozenset())
                for A_, B_, neg in ((X, Y, False), (Y, X, True)):
                    if mn == 'sub' and neg:
                        # integer - pointer: not a pointer into the object
                        if any(v[0] in ('P', 'G') for v in A_):
                            new.add(P(0, 1))
                        continue
                    for v in A_:
                        if v[0] == 'G':
                            new.add(('G', None))
                        elif v[0] == 'P':
                            base_c, m0 = v[1], v[2]
                            ints = [w for w in B_ if w[0] in ('K', 'I')]
                            if not B_ or len(ints) < len(B_):
                                new.add(P(base_c, 1))
                                if DEBUG and rows is None:
                                    ANY.add((f.name, a))
                            for w in ints:
                                if w[0] == 'K':
                                    new.add(P(base_c + (-w[1] if mn == 'sub' else w[1]), m0))
                                else:
                                    new.add(P(base_c, math.gcd(m0, w[1])))
                        elif v[0] == 'S':
                            new.add(('S', None))
                        elif v[0] == 'C':
                            new.add(v)
                kx = [v for v in X if v[0] in ('K', 'I')]
                ky = [v for v in Y if v[0] in ('K', 'I')]
                if kx and ky and len(kx) == len(X) and len(ky) == len(Y):
                    for v in kx:
                        for w in ky:
                            if v[0] == 'K' and w[0] == 'K':
                                new.add(('K', v[1] - w[1] if mn == 'sub' else v[1] + w[1]))
                            else:
                                g = math.gcd(v[1] if v[0] == 'I' else abs(v[1]), w[1] if w[0] == 'I' else abs(w[1]))
                                new.add(('I', g) if g else ('K', 0))
            elif mn in ('or', 'xor', 'and', 'andi', 'ori', 'xori', 'c.or', 'c.and', 'c.andi', 'c.xor') and p:
                if any(v[0] in ('P', 'G') for r in p[1:] for v in st.get(r, ())):
                    new.add(P(0, 1))
                if any(v[0] == 'C' for r in p[1:] for v in st.get(r, ())):
                    new |= {v for r in p[1:] for v in st.get(r, ()) if v[0] == 'C'}
            elif mn in LOADS and len(p) == 2:
                m = MEM.fullmatch(p[1])
                if m:
                    imm, base = int(m[1], 0), m[2]
                    for ad in addr_set(st, base, imm, rel):
                        if ad[0] == 'S':
                            if mn in WORDLOAD:
                                if ad[1] is None:
                                    for k2, vv in st.items():
                                        if isinstance(k2, int):
                                            new |= {x for x in vv if x[0] in TRK}
                                else:
                                    new |= st.get(ad[1], frozenset())
                        elif ad[0] == 'G':
                            if ad[1] in (0, None) and mn in WORDLOAD:
                                new.add(P(0, 0))
                        elif ad[0] == 'P':
                            c, mm = ad[1], ad[2]
                            if mn in WORDLOAD:
                                if meets(c, mm, SLOT, 0):
                                    row('%x load888 %s' % (a, fmt({ad})))
                                    new.add(('C', a))
                                for (cc, cm), vv in self.cells.items():
                                    if meets(c, mm, cc, cm):
                                        new |= vv
                if mn not in WORDLOAD:
                    new = set()
            if mn in W and len(p) == 2:
                val = trk(st, p[0])
                m = MEM.fullmatch(p[1])
                if not m:
                    return st
                imm, base = int(m[1], 0), m[2]
                ads = addr_set(st, base, imm, rel)
                if any(v[0] == 'S' for v in st.get(p[0], ())) and slots_tracked(st) and \
                        any(x[0] != 'S' for x in ads):
                    row('%x frame-esc frame address stored' % a)
                for ad in ads:
                    if ad[0] == 'S':
                        if ad[1] is None:
                            if val:
                                row('%x frame-esc store to unknown frame slot' % a)
                        elif mn in ('sw', 'c.sw', 'c.swsp') and val and len([x for x in ads if x[0] == 'S']) == 1 \
                                and len(ads) == 1:
                            st[ad[1]] = val
                        elif mn in ('sw', 'c.sw', 'c.swsp') and val:
                            st[ad[1]] = canon(st.get(ad[1], frozenset()) | val)
                        elif len(ads) == 1:
                            st.pop(ad[1] - ad[1] % 4, None)
                    elif ad[0] == 'P' and val:
                        if mn not in ('sw', 'c.sw', 'c.swsp'):
                            row('%x esc-store sub-word %s' % (a, fmt(val)))
                        if not self.use_cells:
                            row('%x cell-store %s at %s' % (a, fmt(val), fmt({ad})))
                            continue
                        key = (ad[1], ad[2])
                        old = self.cells.get(key, frozenset())
                        nv = canon(old | val)
                        if nv != old:
                            self.cells[key] = nv
                            self.cells_changed = True
                    elif ad[0] == 'G' and val:
                        row('%x store-to-pTxRx+%d %s' % (a, ad[1], fmt(val)))
                    elif ad[0] == 'X' and val:
                        row('%x esc-store %s' % (a, fmt(val)))
                return st
            if mn in ('jal', 'jalr', 'c.jal', 'c.jalr') and not (mn == 'jalr' and p[:1] in (['zero'], ['x0'])):
                if ct is None and mn in ('jalr', 'c.jalr'):
                    tgt = p[0] if len(p) == 1 else p[1]
                    mm = MEM.fullmatch(tgt)
                    if mm:
                        tgt = mm[2]
                    cs = sorted('%x' % v[1] for v in st.get(tgt, ()) if v[0] == 'C')
                    if cs:
                        row('%x jalr through load(s) %s' % (a, ','.join(cs)))
                    return do_call(a, st, None, i)
                if ct is None:
                    row('%x esc-unresolved-jal' % a)
                    for r in CALLER:
                        st.pop(r, None)
                    return st
                return do_call(a, st, ct, i)
            if mn in ('jr', 'c.jr') and p and p[0] != 'ra':
                if ct:
                    do_call(a, st, ct)
                    tailret(ct)
                    return st
                cs = sorted('%x' % v[1] for v in st.get(p[0], ()) if v[0] == 'C')
                if cs:
                    row('%x jr (tail) through load(s) %s' % (a, ','.join(cs)))
                oa = self.osi_args(f, i)
                if oa is not None:
                    hit = ' '.join('%s=%s' % (r, fmt(trk(st, r))) for r in ARGS if r in oa and trk(st, r))
                    if hit:
                        row('%x esc-osi (tail) +%d %s' % (a, self.osi_sites(f)[i], hit))
                elif argrow(st):
                    row('%x esc-ind (tail) %s' % (a, argrow(st)))
                return st
            if mn in ('j', 'c.j') and ct:
                do_call(a, st, ct)
                tailret(ct)
                return st
            if mn == 'ret' or (mn in ('jr', 'c.jr') and p[:1] == ['ra']):
                for r in ('a0', 'a1'):
                    v = trk(st, r)
                    if r == 'a1' and self.use_live and not self.ret_read.get(f.key):
                        continue
                    if DEBUG and r == 'a1' and v and rows is None:
                        ANY.add(('reta1', f.name, a))
                    if v and self._join_into(self.ret[f.key], r, v):
                        self.ret_changed.add(f.key)
                return st
            if mn not in NOWRITE and p:
                st.pop(p[0], None)
                if new:
                    st[p[0]] = canon(new)
                    if DEBUG and p[0] == 'a1' and rows is None and any(v[0] in TRK for v in new):
                        ANY.add(('defa1', f.name, a))
            return st

        IN = [None] * len(ins)
        IN[0] = dict(self.entry[f.key])
        work = [0]
        while work:
            i = work.pop()
            out = transfer(i, IN[i])
            for s in succ(i):
                if IN[s] is None:
                    IN[s] = dict(out)
                    work.append(s)
                    continue
                ch = False
                for r, v in out.items():
                    if self._join_into(IN[s], r, v):
                        ch = True
                if ch:
                    work.append(s)

    def run(self):
        if self.use_live:
            self.compute_liveness()
        rounds = 0
        while True:
            rounds += 1
            self.cells_changed = False
            self.dirty = set(self.fns)
            steps = 0
            while self.dirty:
                f = self.dirty.pop()
                steps += 1
                if self.verbose and steps % 2000 == 0:
                    print('# round %d steps %d dirty %d cells %d' % (rounds, steps, len(self.dirty), len(self.cells)),
                          file=sys.stderr, flush=True)
                self.ret_changed = set()
                self.analyse(f)
                for k in self.ret_changed:
                    self.dirty |= self.callers[k]
                if steps > 100 * len(self.fns) + 10000:
                    raise SystemExit('no fixpoint')
            if not self.cells_changed:
                break
        self.rounds = rounds
        out = {}
        self.ret_changed = set()
        for f in self.fns:
            rows = set()
            self.analyse(f, rows)
            e = {r: v for r, v in self.entry[f.key].items() if v}
            if e:
                rows.add('0 entry %s' % ' '.join('%s=%s' % (r, fmt(v)) for r, v in sorted(e.items())))
            rv = {r: v for r, v in self.ret[f.key].items() if v and (r == 'a0' or self.ret_read.get(f.key) or not self.use_live)}
            if rv and (f.name in self.addr_taken or f.unit != 'flash' or not self.callers[f.key]):
                rows.add('0 ret-ent %s' % ' '.join('%s=%s' % (r, fmt(v)) for r, v in sorted(rv.items())))
            if rows:
                out[f] = rows
        return out


SELF_TEST = """
x.o:     file format elf32-littleriscv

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
			0: R_RISCV_HI20	other
   8:	lw	a5,0(a5)
			8: R_RISCV_LO12_I	other
   c:	lw	a5,888(a5)
  10:	jalr	a5
  14:	ret
00000000 <ipass>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a0,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	addi	a0,a0,800
   c:	auipc	ra,0x0
			c: R_RISCV_CALL	icallee
  10:	jalr	ra
  14:	ret
00000000 <icallee>:
   0:	lw	a5,88(a0)
   4:	jalr	a5
   8:	ret
00000000 <spill>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	sw	a5,12(sp)
   c:	auipc	ra,0x0
			c: R_RISCV_CALL	unrelated
  10:	jalr	ra
  14:	lw	a4,12(sp)
  18:	lw	a4,888(a4)
  1c:	jalr	a4
  20:	ret
00000000 <cellw>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	addi	a4,a5,800
   c:	sw	a4,40(a5)
  10:	ret
00000000 <cellr>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	lw	a4,40(a5)
   c:	lw	a4,88(a4)
  10:	jalr	a4
  14:	ret
00000000 <retp>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a0,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	ret
00000000 <useret>:
   0:	auipc	ra,0x0
			0: R_RISCV_CALL	retp
   4:	jalr	ra
   8:	lw	a0,888(a0)
   c:	jalr	a0
  10:	ret
00000000 <dead>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	auipc	ra,0x0
			8: R_RISCV_CALL	killa5
   c:	jalr	ra
  10:	ret
00000000 <killa5>:
   0:	li	a5,0
   2:	lw	a5,888(a5)
   4:	jalr	a5
   6:	ret
00000000 <stride>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a3,48
   c:	mul	a3,a0,a3
  10:	add	a4,a4,a3
  14:	lw	a5,32(a4)
  18:	jalr	a5
  1c:	lw	a5,40(a4)
  20:	jalr	a5
  24:	ret
00000000 <stridehit>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	li	a3,48
   c:	mul	a3,a0,a3
  10:	add	a4,a4,a3
  14:	lw	a5,24(a4)
  18:	jalr	a5
  1c:	ret
00000000 <anyidx>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a4,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	add	a4,a4,a0
   c:	lw	a5,0(a4)
  10:	jalr	a5
  14:	ret
00000000 <jallocal>:
   0:	lui	a5,0x0
			0: R_RISCV_HI20	pTxRx
   4:	lw	a5,0(a5)
			4: R_RISCV_LO12_I	pTxRx
   8:	j	10 <.L9>
			8: R_RISCV_JAL	.L9
   c:	ret
  10:	lw	a5,888(a5)
  14:	jalr	a5
  18:	ret
00000000 <unrelated>:
   0:	ret
"""


def self_test(interproc=True):
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
        fh.write(SELF_TEST)
    w = World(parse(fh.name, 'flash'), set(), interproc)
    res = {f.name: rows for f, rows in w.run().items()}
    out = {n: sorted(int(r.split()[0], 16) for r in res.get(n, ()) if 'jalr through' in r) for n in
           ('pos', 'neg', 'icallee', 'spill', 'cellr', 'useret', 'killa5', 'stride', 'stridehit', 'anyidx', 'jallocal')}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flash', nargs='*', default=[])
    ap.add_argument('--rom', default=None)
    ap.add_argument('--rom-ld', nargs='*', default=[])
    ap.add_argument('--no-interproc', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--verbose', action='store_true')
    ap.add_argument('--osi-arity', default=None, help='proofs2/osi_arity.txt: OS-adapter slot offsets and argument counts')
    ap.add_argument('--ret64', default=None, help='names declared in ESP-IDF with a 64-bit return (outside callers read a1)')
    ap.add_argument('--no-liveness', action='store_true', help='control: pass every a-register and every returned register')
    ap.add_argument('--no-cells', action='store_true', help='report stores into the object as cell-store rows instead of following them')
    a = ap.parse_args()
    if a.self_test:
        on, off = self_test(True), self_test(False)
        # stride: 32+48k and 40+48k never meet 888 (856 and 848 are not multiples of 48);
        # stridehit: 24+48k does (864 = 48*18), so it must be an invoker row.
        want = {'pos': [0xc], 'neg': [], 'icallee': [4], 'spill': [0x1c], 'cellr': [0x10], 'useret': [0xc],
                'killa5': [], 'stride': [], 'stridehit': [0x18], 'anyidx': [0x10], 'jallocal': [0x14]}
        ok = on == want and off['icallee'] == [] and off['useret'] == [] and off['spill'] == [0x1c]
        print('self-test', 'pass' if ok else 'FAIL', 'interproc', on, 'no-interproc', off)
        return 0 if ok else 1
    fns = []
    for p in a.flash:
        fns += parse(p, 'flash')
    if a.rom:
        fns += parse(a.rom, 'rom')
    bound = set()
    for ld in a.rom_ld:
        for line in open(ld):
            m = re.match(r'\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_]\w*)\s*=\s*0x', line)
            if m:
                bound.add(m[1])
    w = World(fns, bound, not a.no_interproc)
    w.verbose = a.verbose
    w.use_cells = not a.no_cells
    w.use_live = not a.no_liveness
    if a.osi_arity:
        for x in open(a.osi_arity):
            if x.strip() and not x.startswith('#'):
                k_, nm_, n_, v_ = x.split()
                w.osi_arity[int(k_)] = (int(n_), v_ == 'True')
    if a.ret64:
        w.ret64 = {x.split()[0] for x in open(a.ret64) if x.strip() and not x.startswith('#')}
    res = w.run()
    print('# txcbflow2: %d functions (%d flash, %d rom); %d cell rounds; cells: %s' % (
        len(fns), sum(f.unit == 'flash' for f in fns), sum(f.unit != 'flash' for f in fns), w.rounds,
        ' '.join('%s=%s' % ('+%d' % c if not m else '+%d+%dk' % (c, m), fmt(v)) for (c, m), v in sorted(w.cells.items()))))
    kinds = defaultdict(int)
    for f in sorted(res, key=lambda f: (f.unit, f.member or '', f.name, f.addr)):
        rows = sorted(res[f], key=lambda r: int(r.split()[0], 16))
        for r in rows:
            kinds[r.split()[1]] += 1
        print('%s %s %-34s %s' % (f.unit, f.member or '-', f.name, '; '.join(rows)))
    print('# rows by kind: %s' % dict(sorted(kinds.items())))
    if DEBUG:
        print('# P+any sources:', sorted(ANY), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
