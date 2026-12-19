# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
"""Tiny RV32 slice interpreter over objdump -dr text, plus region-entry finder.
Reviewer-30 tool. Reads disassembly text; calls dispatch to Python stubs."""
import re, sys
INS = re.compile(r'^\s+([0-9a-f]+):\t(\S+)\t?(.*)$')
REL = re.compile(r'^\t\t\t([0-9a-f]+): (R_RISCV_\w+)\t(\S+)')
LAB = re.compile(r'^([0-9a-f]{8}) <(\S+)>:')
REGS = ['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7',
        's2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
def parse(text, func):
    ins, rel, labels = {}, {}, {}
    on = False
    for line in text.splitlines():
        m = LAB.match(line)
        if m:
            if m.group(2) == func: on = True
            elif not m.group(2).startswith('.L') and on: on = False
            if on: labels[m.group(2)] = int(m.group(1), 16)
            continue
        if not on: continue
        m = INS.match(line)
        if m:
            ops = m.group(3).split('#')[0].split('<')[0].strip()
            ins[int(m.group(1),16)] = (m.group(2), [o.strip() for o in ops.split(',')] if ops else [])
            continue
        m = REL.match(line)
        if m and m.group(2) != 'R_RISCV_RELAX':
            rel[int(m.group(1),16)] = (m.group(2), m.group(3))
    return ins, rel, labels
BR = {'beq','bne','blt','bge','bltu','bgeu','beqz','bnez','j','jal'}
UNCOND = {'j','ret','jr','tail'}
def target(ins, a):
    op, o = ins[a]
    return int(o[-1], 16) if op in BR else None
def entries(ins, lo, hi):
    """branches from outside [lo,hi) into it, plus fallthrough into lo."""
    out = []
    addrs = sorted(ins)
    for a in addrs:
        t = target(ins, a)
        if t is not None and lo <= t < hi and not (lo <= a < hi):
            out.append((a, t))
    prev = [a for a in addrs if a < lo]
    if prev:
        p = prev[-1]; op = ins[p][0]
        if op not in UNCOND and not (op == 'jr'):
            out.append((p, lo, 'fallthrough'))
    return out
def s32(x): x &= 0xffffffff; return x - (1<<32) if x & 0x80000000 else x
class Machine:
    def __init__(s, ins, rel, syms, stubs, mem=None, regs=None):
        s.ins, s.rel, s.syms, s.stubs = ins, rel, syms, stubs
        s.r = {k: 0 for k in REGS}; s.r.update(regs or {}); s.mem = dict(mem or {})
        s.trace = []
        ks = sorted(ins); s.nx = {a: b for a, b in zip(ks, ks[1:])}
    def g(s, n): return 0 if n == 'zero' else s.r[n] & 0xffffffff
    def st(s, n, v):
        if n != 'zero': s.r[n] = v & 0xffffffff
    def ld(s, a, n, sign):
        v = 0
        for i in range(n):
            if (a+i) not in s.mem: raise KeyError('uninit read %#x' % (a+i))
            v |= s.mem[a+i] << (8*i)
        if sign and v & (1 << (8*n-1)): v -= 1 << (8*n)
        return v
    def sto(s, a, n, v):
        for i in range(n): s.mem[a+i] = (v >> (8*i)) & 0xff
    def mem_op(s, o):
        m = re.match(r'(-?\d+)\((\w+)\)', o); return int(m.group(1)) + s.g(m.group(2))
    def run(s, pc, stop, watch=(), maxsteps=10000):
        """run until pc in stop; record (pc, taken) for branches in watch."""
        for _ in range(maxsteps):
            if pc in stop: return pc
            op, o = s.ins[pc]
            nxt = s.nx[pc]
            rl = s.rel.get(pc)
            if op == 'auipc' and rl and rl[0] == 'R_RISCV_CALL':
                s.stubs[rl[1]](s); pc = s.nx[nxt]; continue
            if op in ('li',): s.st(o[0], int(o[1], 0))
            elif op == 'lui':
                s.st(o[0], s.syms[rl[1]] if rl and rl[0]=='R_RISCV_HI20' else int(o[1],16) << 12)
            elif op == 'mv': s.st(o[0], s.g(o[1]))
            elif op == 'addi': s.st(o[0], s.g(o[1]) + int(o[2], 0))
            elif op == 'add': s.st(o[0], s.g(o[1]) + s.g(o[2]))
            elif op == 'sub': s.st(o[0], s.g(o[1]) - s.g(o[2]))
            elif op == 'and': s.st(o[0], s.g(o[1]) & s.g(o[2]))
            elif op == 'or': s.st(o[0], s.g(o[1]) | s.g(o[2]))
            elif op == 'andi': s.st(o[0], s.g(o[1]) & (int(o[2],0) & 0xffffffff))
            elif op == 'slli': s.st(o[0], s.g(o[1]) << int(o[2],0))
            elif op == 'srli': s.st(o[0], s.g(o[1]) >> int(o[2],0))
            elif op == 'srai': s.st(o[0], s32(s.g(o[1])) >> int(o[2],0))
            elif op == 'zext.b': s.st(o[0], s.g(o[1]) & 0xff)
            elif op in ('lbu','lb','lhu','lh','lw'):
                n = {'b':1,'h':2,'w':4}[op[1]]; s.st(o[0], s.ld(s.mem_op(o[1]), n, op in ('lb','lh','lw')))
            elif op in ('sb','sh','sw'):
                n = {'b':1,'h':2,'w':4}[op[1]]; s.sto(s.mem_op(o[1]), n, s.g(o[0]))
            elif op in BR:
                a, b = (s.g(o[0]) if op not in ('j','jal') else 0), 0
                if op in ('beq','bne','blt','bge','bltu','bgeu'): b = s.g(o[1])
                t = {'beq': a == b, 'bne': a != b, 'blt': s32(a) < s32(b), 'bge': s32(a) >= s32(b),
                     'bltu': a < b, 'bgeu': a >= b, 'beqz': a == 0, 'bnez': a != 0, 'j': True, 'jal': True}[op]
                if pc in watch: s.trace.append((pc, t))
                pc = int(o[-1], 16) if t else nxt; continue
            else: raise NotImplementedError('%#x %s %s' % (pc, op, o))
            pc = nxt
        raise RuntimeError('maxsteps')
