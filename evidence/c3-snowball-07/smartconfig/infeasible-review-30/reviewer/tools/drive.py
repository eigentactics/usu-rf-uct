# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 30; shipped unchanged otherwise.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rvmini import parse, entries, Machine
R = os.path.expanduser('~/scratch/infeasible-review-30/reviewer/')
def crc8(bs):
    c = 0
    for b in bs:
        c ^= b
        for _ in range(8):
            c = ((c >> 1) ^ 0x8c) if c & 1 else c >> 1
    return c
def rd(m, a, n): return bytes(m.mem.get(a+i, 0) for i in range(n))
def strlen_stub(m):
    a = m.g('a0'); n = 0
    while m.ld(a+n, 1, False): n += 1
    m.st('a0', n)
def memcpy_stub(m):
    d, s_, n = m.g('a0'), m.g('a1'), m.g('a2')
    for i in range(n): m.mem[d+i] = m.mem[s_+i]
def memset_stub(m):
    for i in range(m.g('a2')): m.mem[m.g('a0')+i] = m.g('a1') & 0xff
def crc_stub(m): m.st('a0', crc8(rd(m, m.g('a0'), m.g('a1'))))
def nop(m): pass
def mutate(text, addr, new):
    out = []
    for l in text.splitlines():
        if l.startswith('%8x:' % addr) or l.lstrip().startswith('%x:\t' % addr):
            if new is None: continue
            l = '%8x:\t%s' % (addr, new)
        out.append(l)
    return '\n'.join(out)
