#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 33; shipped unchanged otherwise.
"""Tiny RV32IMC interpreter over `objdump -dr --no-show-raw-insn` text.

Reviewer tool (infeasible-review-33). It is a control/fuzz harness, not the
proof: the proofs are the hand derivations in REVIEW.md.  It interprets the
decoded instruction text of whole functions (with relocations) so that a
mutated copy of the .o, re-disassembled, is exercised by exactly the same
harness.
"""
import re, sys, random

M32 = 0xffffffff
def s32(x):
    x &= M32
    return x - (1 << 32) if x & 0x80000000 else x

REGS = ['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3',
        'a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11',
        't3','t4','t5','t6']

def parse(dis_text):
    """Return {func: {addr: (mn, ops, [relocs])}} plus order lists."""
    funcs = {}
    cur = None
    last = None
    for line in dis_text.splitlines():
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:$', line)
        if m:
            name = m.group(2)
            if not name.startswith('.'):
                cur = funcs.setdefault(name, {})
            last = None
            continue
        if line.startswith('Disassembly of section'):
            cur = None
            continue
        m = re.match(r'^\s+([0-9a-f]+):\s+(R_RISCV_\w+)\s+(\S+)', line)
        if m and cur is not None and last is not None:
            cur[last][2].append((m.group(2), m.group(3)))
            continue
        m = re.match(r'^\s+([0-9a-f]+):\t(\S+)\t?([^#]*)', line)
        if m and cur is not None:
            a = int(m.group(1), 16)
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3).strip() else []
            # branch targets look like "8c <.L72>"
            ops = [re.sub(r'\s*<.*>$', '', o) for o in ops]
            cur[a] = (m.group(2), ops, [])
            last = a
    return funcs

class Stop(Exception):
    pass

class CPU:
    def __init__(self, funcs, syms, stubs, mem=None, watch=None):
        self.funcs = funcs          # name -> {addr: insn}
        self.syms = syms            # symbol -> absolute address
        self.stubs = stubs          # name -> python fn(cpu) (sets a0)
        self.mem = mem if mem is not None else {}
        self.watch = watch or set() # absolute byte addresses
        self.watch_hits = []
        self.trace_branch = {}      # (func, addr) -> [taken, not]
        self.fptr = {}              # absolute addr -> stub name
        self.steps = 0

    # memory
    def ld(self, a, n, signed=False):
        v = 0
        for i in range(n):
            v |= self.mem.get((a + i) & M32, 0) << (8 * i)
        if signed and v & (1 << (8 * n - 1)):
            v -= 1 << (8 * n)
        return v & M32
    def st(self, a, n, v, where):
        for i in range(n):
            b = (a + i) & M32
            if b in self.watch:
                self.watch_hits.append((where, b, (v >> (8 * i)) & 0xff))
            self.mem[b] = (v >> (8 * i)) & 0xff

    def call(self, name, regs):
        if name in self.stubs:
            self.stubs[name](self, regs)
            return
        if name not in self.funcs:
            raise Stop('no body for ' + name)
        self.run(name, regs, 0)

    def run(self, fname, r, pc, stop_at=()):
        code = self.funcs[fname]
        pending = None
        ret_ra = r['ra']
        r['ra'] = 0xdead0000
        while True:
            self.steps += 1
            if self.steps > 2_000_000:
                raise Stop('step limit')
            if pc in stop_at:
                return ('stop', pc)
            mn, ops, rel = code[pc]
            nxt = min(a for a in code if a > pc) if any(a > pc for a in code) else None
            def R(x):
                return 0 if x == 'zero' else r[x]
            def W(x, v):
                if x != 'zero':
                    r[x] = v & M32
            def imm(x):
                return int(x, 0)
            def memop(o):
                m = re.match(r'(-?\w+)\((\w+)\)', o)
                return (R(m.group(2)) + imm(m.group(1))) & M32
            relsym = None
            for kind, sym in rel:
                if kind in ('R_RISCV_HI20', 'R_RISCV_CALL', 'R_RISCV_LO12_I', 'R_RISCV_LO12_S'):
                    relsym = (kind, sym)
            br = None
            if mn == 'lui':
                if relsym and relsym[0] == 'R_RISCV_HI20':
                    base = relsym[1].split('+')[0]
                    W(ops[0], self.syms[base])
                else:
                    W(ops[0], imm(ops[1]) << 12)
            elif mn == 'auipc':
                if relsym and relsym[0] == 'R_RISCV_CALL':
                    pending = relsym[1]
                W(ops[0], 0)
            elif mn in ('jalr', 'jr'):
                tgt = ops[-1] if mn == 'jr' else ops[0]
                if mn == 'jalr' and len(ops) == 1 and tgt == 'ra' and pending:
                    self.call(pending, r); pending = None
                elif mn == 'jr' and tgt == 't1' and pending:
                    self.call(pending, r); pending = None
                    r['ra'] = ret_ra
                    return ('ret', None)
                elif mn == 'jalr':
                    a = R(tgt)
                    if a not in self.fptr:
                        raise Stop('indirect call to unknown %#x at %s+%#x' % (a, fname, pc))
                    self.stubs[self.fptr[a]](self, r)
                else:
                    raise Stop('jr ' + tgt)
            elif mn == 'ret':
                r['ra'] = ret_ra
                return ('ret', None)
            elif mn == 'li':
                W(ops[0], imm(ops[1]))
            elif mn == 'mv':
                W(ops[0], R(ops[1]))
            elif mn == 'addi':
                W(ops[0], R(ops[1]) + imm(ops[2]))
            elif mn == 'add':
                W(ops[0], R(ops[1]) + R(ops[2]))
            elif mn == 'sub':
                W(ops[0], R(ops[1]) - R(ops[2]))
            elif mn == 'and':
                W(ops[0], R(ops[1]) & R(ops[2]))
            elif mn == 'andi':
                W(ops[0], R(ops[1]) & (imm(ops[2]) & M32))
            elif mn == 'or':
                W(ops[0], R(ops[1]) | R(ops[2]))
            elif mn == 'ori':
                W(ops[0], R(ops[1]) | (imm(ops[2]) & M32))
            elif mn == 'mul':
                W(ops[0], R(ops[1]) * R(ops[2]))
            elif mn == 'div':
                a, b = s32(R(ops[1])), s32(R(ops[2]))
                q = -1 if b == 0 else (abs(a) // abs(b)) * (1 if (a < 0) == (b < 0) else -1)
                W(ops[0], q)
            elif mn == 'rem':
                a, b = s32(R(ops[1])), s32(R(ops[2]))
                if b == 0:
                    W(ops[0], a)
                else:
                    q = (abs(a) // abs(b)) * (1 if (a < 0) == (b < 0) else -1)
                    W(ops[0], a - q * b)
            elif mn == 'slli':
                W(ops[0], R(ops[1]) << imm(ops[2]))
            elif mn == 'srli':
                W(ops[0], R(ops[1]) >> imm(ops[2]))
            elif mn == 'srai':
                W(ops[0], s32(R(ops[1])) >> imm(ops[2]))
            elif mn == 'zext.b':
                W(ops[0], R(ops[1]) & 0xff)
            elif mn == 'snez':
                W(ops[0], int(R(ops[1]) != 0))
            elif mn == 'seqz':
                W(ops[0], int(R(ops[1]) == 0))
            elif mn == 'sltu':
                W(ops[0], int(R(ops[1]) < R(ops[2])))
            elif mn in ('lw', 'lhu', 'lbu', 'lb', 'lh'):
                n = {'lw': 4, 'lhu': 2, 'lh': 2, 'lbu': 1, 'lb': 1}[mn]
                W(ops[0], self.ld(memop(ops[1]), n, mn in ('lb', 'lh')))
            elif mn in ('sw', 'sh', 'sb'):
                n = {'sw': 4, 'sh': 2, 'sb': 1}[mn]
                self.st(memop(ops[1]), n, R(ops[0]), (fname, pc))
            elif mn in ('beq', 'bne', 'blt', 'bge', 'bltu', 'bgeu'):
                a, b = R(ops[0]), R(ops[1])
                c = {'beq': a == b, 'bne': a != b, 'blt': s32(a) < s32(b),
                     'bge': s32(a) >= s32(b), 'bltu': a < b, 'bgeu': a >= b}[mn]
                br = (c, int(ops[2], 16))
            elif mn in ('beqz', 'bnez', 'bgez', 'bltz', 'blez', 'bgtz'):
                a = s32(R(ops[0]))
                c = {'beqz': a == 0, 'bnez': a != 0, 'bgez': a >= 0, 'bltz': a < 0,
                     'blez': a <= 0, 'bgtz': a > 0}[mn]
                br = (c, int(ops[1], 16))
            elif mn == 'j':
                pc = int(ops[0], 16)
                continue
            else:
                raise Stop('unhandled %s at %s+%#x' % (mn, fname, pc))
            if br is not None:
                t = self.trace_branch.setdefault((fname, pc), [0, 0])
                t[0 if br[0] else 1] += 1
                if br[0]:
                    pc = br[1]
                    continue
            pc = nxt
