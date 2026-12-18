#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 15 (infeasible-review-15); shipped unchanged otherwise.
"""Reviewer-15 listing interpreter for pm_coex_separate_connectionless_window.

Runs sep.dis (objdump -dr --no-show-raw-insn --disassemble=NAME output) with
relocations resolved symbolically: .LANCHOR0 -> GPM, g_osi_funcs_p -> OSIP.
OSI slots and direct calls are Python hooks.  Records every branch taken at
0x13a and the exit path.  Scenarios at the bottom.
"""
import re, sys

M = 0xffffffff
GPM, OSIP, OSIT, SP0, RET = 0x3fc90000, 0x3fca0000, 0x3fca1000, 0x3fcf0000, 0xdead0000
INS = re.compile(r'^\s*([0-9a-f]+):\s+(\S+)\s*([^#]*?)\s*(?:#.*)?$')
REL = re.compile(r'^\s*([0-9a-f]+): (R_RISCV_\w+)\s+(\S+?)(?:\+0x([0-9a-f]+))?$')
MEMOP = re.compile(r'^(-?\d+)\((\w+)\)$')
SYM = {'.LANCHOR0': GPM, 'g_osi_funcs_p': OSIP}


def load(path):
    ins, rel, on = {}, {}, False
    order = []
    for ln in open(path):
        if '<pm_coex_separate_connectionless_window>:' in ln:
            on = True; continue
        if on and ln.startswith('Disassembly of section'):
            break
        if not on:
            continue
        m = REL.match(ln)
        if m:
            rel.setdefault(int(m.group(1), 16), []).append((m.group(2), m.group(3), int(m.group(4) or '0', 16)))
            continue
        m = INS.match(ln)
        if m:
            a = int(m.group(1), 16)
            ops = [o.strip() for o in m.group(3).split(',')] if m.group(3) else []
            ins[a] = (m.group(2), ops); order.append(a)
    nxt = {order[i]: order[i + 1] for i in range(len(order) - 1)}
    return ins, rel, nxt


class CPU:
    def __init__(self, hooks, mem):
        self.r = {'zero': 0, 'sp': SP0, 'ra': RET}
        for n in ['s%d' % i for i in range(12)]:
            self.r[n] = 0x5a5a0000 + int(n[1:])   # canaries for callee-saved check
        self.saved = {k: v for k, v in self.r.items() if k.startswith('s')}
        self.mem = mem; self.hooks = hooks; self.trace = []; self.calls = []
        self.pending = None

    def g(self, n):
        return 0 if n == 'zero' else self.r.get(n, 0) & M

    def s(self, n, v):
        if n != 'zero':
            self.r[n] = v & M

    def rd(self, a, w):
        v = 0
        for i in range(w):
            v |= self.mem.get(a + i, 0) << (8 * i)
        return v

    def wr(self, a, v, w):
        for i in range(w):
            self.mem[a + i] = (v >> (8 * i)) & 0xff


def symval(rel, a, kinds):
    for k, s, add in rel.get(a, []):
        if k in kinds:
            if s in SYM:
                return SYM[s] + add
            return ('SYM', s)
    return None


def run(ins, rel, nxt, cpu, maxsteps=5000):
    pc = 0
    for _ in range(maxsteps):
        if pc == RET:
            return 'ret'
        op, o = ins[pc]
        g, s = cpu.g, cpu.s
        npc = nxt.get(pc)
        tgt = None
        for x in o:
            mm = re.match(r'^([0-9a-f]+)\s*<', x)
            if mm:
                tgt = int(mm.group(1), 16)
        if op == 'lui':
            v = symval(rel, pc, ('R_RISCV_HI20',))
            s(o[0], 0 if v is not None else int(o[1], 16) << 12)
            if isinstance(v, int):
                s(o[0], v)          # keep full address; LO12 adds 0 below
        elif op == 'auipc':
            v = symval(rel, pc, ('R_RISCV_CALL',))
            cpu.pending = v[1] if isinstance(v, tuple) else None
            s(o[0], 0)
        elif op in ('mv', 'addi'):
            v = symval(rel, pc, ('R_RISCV_LO12_I',))
            if isinstance(v, int):
                s(o[0], v)
            else:
                s(o[0], g(o[1]) + (int(o[2]) if op == 'addi' else 0))
        elif op == 'li':
            s(o[0], int(o[1], 0))
        elif op in ('lw', 'lbu', 'lhu', 'sw', 'sb', 'sh'):
            mm = MEMOP.match(o[1]); imm = int(mm.group(1)); base = mm.group(2)
            v = symval(rel, pc, ('R_RISCV_LO12_I', 'R_RISCV_LO12_S'))
            addr = (v if isinstance(v, int) else g(base) + imm) & M
            w = {'lw': 4, 'sw': 4, 'lbu': 1, 'sb': 1, 'lhu': 2, 'sh': 2}[op]
            if op.startswith('l'):
                s(o[0], cpu.rd(addr, w))
            else:
                cpu.wr(addr, g(o[0]), w)
        elif op == 'add': s(o[0], g(o[1]) + g(o[2]))
        elif op == 'sub': s(o[0], g(o[1]) - g(o[2]))
        elif op == 'or': s(o[0], g(o[1]) | g(o[2]))
        elif op == 'mul': s(o[0], g(o[1]) * g(o[2]))
        elif op == 'sltu': s(o[0], 1 if g(o[1]) < g(o[2]) else 0)
        elif op == 'slli': s(o[0], g(o[1]) << int(o[2], 0))
        elif op == 'srli': s(o[0], g(o[1]) >> int(o[2], 0))
        elif op in ('beqz', 'bnez', 'bgez', 'bltu', 'bgeu', 'bne', 'beq', 'j'):
            a, b = g(o[0]) if op != 'j' else 0, (g(o[1]) if op in ('bltu', 'bgeu', 'bne', 'beq') else 0)
            sa = a - (1 << 32) if a >> 31 else a
            take = {'beqz': a == 0, 'bnez': a != 0, 'bgez': sa >= 0, 'bltu': a < b, 'bgeu': a >= b,
                    'bne': a != b, 'beq': a == b, 'j': True}[op]
            cpu.trace.append((pc, take))
            if take:
                npc = tgt
        elif op in ('jalr', 'jr'):
            reg = o[0]
            if op == 'jalr' and reg == 'ra' and cpu.pending:     # direct call
                name = cpu.pending; cpu.pending = None
                cpu.calls.append((pc, name)); cpu.hooks.call(name, cpu)
            elif op == 'jr' and reg == 't1' and cpu.pending:     # tail call
                cpu.calls.append((pc, cpu.pending)); cpu.hooks.call(cpu.pending, cpu)
                return 'tail:' + cpu.pending
            else:                                               # osi slot
                slot = g(reg) - OSIT
                cpu.calls.append((pc, 'osi+%d' % slot)); cpu.hooks.osi(slot, cpu)
            # caller-saved clobber
            for r in ['t0', 't1', 't2', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']:
                cpu.r[r] = 0xbad0bad0
        elif op == 'ret':
            return 'ret'
        else:
            raise SystemExit('unhandled %s at %x' % (op, pc))
        pc = npc
    return 'steps'


def u64(lo, hi):
    return (lo & M) | ((hi & M) << 32)


class Hooks:
    """now: esp_timer_get_time value; window/timer behaviour configurable."""
    def __init__(self, gpm_init, now, on_arm=None, coex_status=1, period=1, interval=1):
        self.now = now; self.on_arm = on_arm; self.coex_status = coex_status
        self.period = period; self.interval = interval; self.log = []

    def osi(self, slot, cpu):
        if slot == 400:   cpu.s('a0', self.coex_status)                       # coex_status_get
        elif slot == 264:  cpu.s('a0', self.now & M); cpu.s('a1', self.now >> 32)  # esp_timer_get_time
        elif slot == 228:  self.log.append(('disarm', cpu.g('a0') - GPM))
        elif slot == 240:
            self.log.append(('arm', cpu.g('a0') - GPM, cpu.g('a1')))
            if self.on_arm: self.on_arm(cpu)
        elif slot == 440:  cpu.s('a0', self.interval)                         # coex_schm_interval_get
        elif slot == 408:
            self.log.append(('coex_wifi_request', cpu.g('a0'), cpu.g('a1'), cpu.g('a2')))
        else: raise SystemExit('osi slot %d' % slot)

    def call(self, name, cpu):
        self.log.append(('call', name))
        if name == 'pm_coex_schm_overall_period_get': cpu.s('a0', self.period)


def scenario(title, fields, now, on_arm=None):
    ins, rel, nxt = load(sys.argv[1] if len(sys.argv) > 1 else 'sep.dis')
    mem = {}
    cpu = CPU(None, mem)
    for a in range(0x300):
        cpu.wr(OSIT + a * 4, OSIT + a * 4, 4)
    cpu.wr(OSIP, OSIT, 4)
    for off, (val, w) in fields.items():
        cpu.wr(GPM + off, val, w)
    cpu.hooks = Hooks(None, now, on_arm)
    res = run(ins, rel, nxt, cpu)
    br = {pc: t for pc, t in cpu.trace}
    s6s5 = None
    print('==', title)
    print('   exit:', res, ' branch@0x13a:', ('taken(.L358)' if br.get(0x13a) else 'FALL-THROUGH(.L349)') if 0x13a in br else 'not reached')
    print('   calls:', [c for c in cpu.hooks.log if c[0] != 'disarm'])
    ok = all(cpu.g(k) == v for k, v in cpu.saved.items())
    print('   callee-saved restored:', ok)
    return br


if __name__ == '__main__':
    W = lambda v: (v, 8)
    def f(slice_end, window, flag396=0, w398=0, f289=2, w408=0, w416=0, w432=0):
        d = {112: (slice_end & M, 4), 116: (slice_end >> 32, 4),
             424: (window & M, 4), 428: (window >> 32, 4),
             396: (flag396, 1), 398: (w398, 2), 289: (f289, 1),
             408: (w408 & M, 4), 412: (w408 >> 32, 4),
             416: (w416 & M, 4), 420: (w416 >> 32, 4),
             432: (w432 & M, 4), 436: (w432 >> 32, 4)}
        return d
    now = 5_000_000
    # P1: path (i), ordinary: slice_end = now + 1 -> s6:s5 = 1 -> taken
    scenario('P1 path(i) slice_end=now+1', f(now + 1, 1000), now)
    # P2: path (i), slice_end near 2^64 (wrap case), now small -> large diff, taken
    scenario('P2 path(i) slice_end=2^64-1', f((1 << 64) - 1, 1000), now)
    # P3: path (i), slice_end - now = 2^32 exactly (low word zero, high word 1) -> taken
    scenario('P3 path(i) slice_end=now+2^32', f(now + (1 << 32), 1000), now)
    # C1 CONTROL: concurrent writer during timer_arm (inside 0xae..0x10c window)
    #             sets slice_end := now -> reload gives 0 -> fall-through expected
    def writer(cpu):
        cpu.wr(GPM + 112, now & M, 4); cpu.wr(GPM + 116, now >> 32, 4)
    scenario('C1 CONTROL path(i) + injected write slice_end:=now inside window', f(now + 7, 1000), now, writer)
    # C2 CONTROL: injected writer slice_end := now + 2^32 -> low word 0 only -> still taken (or of both words)
    def writer2(cpu):
        v = now + (1 << 32); cpu.wr(GPM + 112, v & M, 4); cpu.wr(GPM + 116, v >> 32, 4)
    scenario('C2 path(i) + injected write slice_end:=now+2^32', f(now + 7, 1000), now, writer2)
    # P4: path (ii): w398!=0, now >= slice_end, X >= Y and 2(X-Y) < W -> .L372 -> j .L396
    #     X = [408]+w398*1000 - now ; Y = [432]+slice_end - now
    se = now - 100
    scenario('P4 path(ii) W=1, d=0', f(se, 1, flag396=1, w398=1, w416=now, w408=now - 1000, w432=100 + 0), now)
    scenario('P5 path(ii) W=2^32-1, d=2^31-1', f(se, (1 << 32) - 1, flag396=1, w398=1, w416=now,
                                                w408=now - 1000 + (1 << 31) - 1, w432=100), now)
    scenario('P6 path(ii) W=3, d=1 (2d<W)', f(se, 3, flag396=1, w398=1, w416=now, w408=now - 1000 + 1, w432=100), now)
