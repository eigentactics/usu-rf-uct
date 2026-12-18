#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 13 (infeasible-review-13); shipped unchanged otherwise.
"""Reviewer's listing-level RV32 interpreter for two retail bodies.

Executes the objdump -dr --no-show-raw-insn listing of a single function
(relocations resolved symbolically), with Python stubs for g_osi_funcs_p
slots and direct calls.  Records the direction of every conditional branch.
Purpose: exercise the six claimed one-way sites of
pm_coex_separate_connectionless_window under concrete g_pm states, and drive
pm_coex_recalculate_wifi_time_slice to see what it stores to slice_end.
"""
import re, sys

M32 = 0xffffffff
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*(?:#.*)?$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\w+)\s+(\S+?)(?:\+0x([0-9a-f]+))?$')
LAB = re.compile(r'^([0-9a-f]+) <(.+)>:$')
MEMOP = re.compile(r'^(-?\d+)\((\w+)\)$')

GPM = 0x3fc90000          # &g_pm
OSI_TAB = 0x3fca0000      # *g_osi_funcs_p
OSI_P = 0x3fca1000        # &g_osi_funcs_p
PHASE = 0x3fcb0000        # coex phase struct
STACK = 0x3fcf0000
RET_MAGIC = 0xdead0000


def load(path):
    ins, rel = [], {}
    for ln in open(path):
        m = REL.match(ln)
        if m:
            rel.setdefault(int(m.group(1), 16), []).append((m.group(2), m.group(3), int(m.group(4) or '0', 16)))
            continue
        if LAB.match(ln.strip()):
            continue
        m = INS.match(ln)
        if m and not m.group(2).startswith('R_'):
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
            ins.append((int(m.group(1), 16), m.group(2), ops))
    return ins, rel


class Mem:
    def __init__(self):
        self.b = {}
    def rd(self, a, n):
        v = 0
        for i in range(n):
            v |= self.b.get(a + i, 0) << (8 * i)
        return v
    def wr(self, a, v, n):
        for i in range(n):
            self.b[a + i] = (v >> (8 * i)) & 0xff
    def rd64(self, a):
        return self.rd(a, 4) | (self.rd(a + 4, 4) << 32)
    def wr64(self, a, v):
        self.wr(a, v & M32, 4); self.wr(a + 4, (v >> 32) & M32, 4)


def sx(v):
    v &= M32
    return v - (1 << 32) if v & 0x80000000 else v


SYMS = {'.LANCHOR0': GPM, 'g_pm': GPM, 'g_osi_funcs_p': OSI_P}


def run(path, mem, osi, calls, regs_in=None, trace=None):
    ins, rel = load(path)
    idx = {a: i for i, (a, _, _) in enumerate(ins)}
    R = {r: 0 for r in ['zero', 'ra', 'sp', 'gp', 'tp'] + ['t%d' % i for i in range(7)] + ['s%d' % i for i in range(12)] + ['a%d' % i for i in range(8)]}
    R['sp'] = STACK
    R['ra'] = RET_MAGIC
    for k, v in (regs_in or {}).items():
        R[k] = v & M32
    mem.wr(OSI_P, OSI_TAB, 4)
    for off in range(0, 600, 4):
        mem.wr(OSI_TAB + off, 0x50000000 + off, 4)   # slot tokens
    pc = ins[0][0]
    pending = None
    branches = []
    steps = 0

    def g(r):
        r = {'fp': 's0', 'x0': 'zero'}.get(r, r)
        return 0 if r == 'zero' else R[r]

    def s(r, v):
        r = {'fp': 's0', 'x0': 'zero'}.get(r, r)
        if r != 'zero':
            R[r] = v & M32

    def symval(a, kinds):
        for t, sy, ad in rel.get(a, []):
            if t in kinds:
                if sy not in SYMS:
                    return None
                return SYMS[sy] + ad
        return None

    def callout(target, tail):
        # returns True if function returned (tail) -> stop
        if isinstance(target, str):
            res = calls[target](R, mem)
        else:
            off = target - 0x50000000
            res = osi[off](R, mem)
        if res is not None:
            if isinstance(res, tuple):
                R['a0'], R['a1'] = res[0] & M32, res[1] & M32
            else:
                R['a0'] = res & M32
        for r in ['t%d' % i for i in range(7)]:
            R[r] = 0xbad0bad0
        return tail

    while True:
        steps += 1
        if steps > 100000:
            raise RuntimeError('runaway')
        i = idx[pc]
        a, mn, ops = ins[i]
        nxt = ins[i + 1][0] if i + 1 < len(ins) else None
        if trace is not None:
            trace.append(a)
        newpc = nxt
        if mn == 'lui':
            v = symval(a, ('R_RISCV_HI20',))
            s(ops[0], 0 if v is not None else (int(ops[1], 0) << 12))
            if v is not None:
                R['_hi_' + ops[0]] = v
        elif mn in ('addi', 'mv'):
            v = symval(a, ('R_RISCV_LO12_I',))
            if v is not None:
                s(ops[0], v)
            elif mn == 'mv':
                s(ops[0], g(ops[1]))
            else:
                s(ops[0], g(ops[1]) + int(ops[2], 0))
        elif mn == 'li':
            s(ops[0], int(ops[1], 0))
        elif mn in ('lw', 'lbu', 'lhu', 'lb', 'lh'):
            m = MEMOP.match(ops[1])
            v = symval(a, ('R_RISCV_LO12_I',))
            ea = v if v is not None else (g(m.group(2)) + int(m.group(1))) & M32
            n = {'lw': 4, 'lbu': 1, 'lhu': 2, 'lb': 1, 'lh': 2}[mn]
            s(ops[0], mem.rd(ea, n))
        elif mn in ('sw', 'sh', 'sb'):
            m = MEMOP.match(ops[1])
            v = symval(a, ('R_RISCV_LO12_S',))
            ea = v if v is not None else (g(m.group(2)) + int(m.group(1))) & M32
            n = {'sw': 4, 'sh': 2, 'sb': 1}[mn]
            mem.wr(ea, g(ops[0]), n)
        elif mn == 'add':
            s(ops[0], g(ops[1]) + g(ops[2]))
        elif mn == 'sub':
            s(ops[0], g(ops[1]) - g(ops[2]))
        elif mn == 'neg':
            s(ops[0], -g(ops[1]))
        elif mn == 'sltu':
            s(ops[0], 1 if g(ops[1]) < g(ops[2]) else 0)
        elif mn == 'mul':
            s(ops[0], g(ops[1]) * g(ops[2]))
        elif mn == 'or':
            s(ops[0], g(ops[1]) | g(ops[2]))
        elif mn == 'slli':
            s(ops[0], g(ops[1]) << int(ops[2], 0))
        elif mn == 'srli':
            s(ops[0], g(ops[1]) >> int(ops[2], 0))
        elif mn == 'srai':
            s(ops[0], sx(g(ops[1])) >> int(ops[2], 0))
        elif mn == 'zext.b':
            s(ops[0], g(ops[1]) & 0xff)
        elif mn in ('beqz', 'bnez', 'bgez', 'bltz', 'blez', 'bgtz', 'beq', 'bne', 'bltu', 'bgeu', 'blt', 'bge'):
            tgt = int(ops[-1].split()[0], 16)
            if len(ops) == 2:
                x = g(ops[0]); y = 0
            else:
                x = g(ops[0]); y = g(ops[1])
            c = {'beqz': x == 0, 'bnez': x != 0, 'bgez': sx(x) >= 0, 'bltz': sx(x) < 0,
                 'blez': sx(x) <= 0, 'bgtz': sx(x) > 0, 'beq': x == y, 'bne': x != y,
                 'bltu': x < y, 'bgeu': x >= y, 'blt': sx(x) < sx(y), 'bge': sx(x) >= sx(y)}[mn]
            branches.append((a, c))
            if c:
                newpc = tgt
        elif mn == 'j':
            newpc = int(ops[-1].split()[0], 16)
        elif mn == 'auipc':
            cr = [sy for t, sy, ad in rel.get(a, []) if t == 'R_RISCV_CALL']
            pending = cr[0] if cr else None
        elif mn == 'jalr':
            tgt = g(ops[-1]) if not (pending and ops[-1] == 'ra') else pending
            if ops[-1] == 'ra' and pending:
                callout(pending, False)
            else:
                callout(tgt, False)
            pending = None
        elif mn == 'jr':
            if pending and ins[i - 1][1] == 'auipc':
                callout(pending, True)
            else:
                callout(g(ops[0]), True)
            return branches
        elif mn == 'ret':
            return branches
        else:
            raise NotImplementedError('%x %s %s' % (a, mn, ops))
        if newpc is None:
            raise RuntimeError('fell off')
        pc = newpc
