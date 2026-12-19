#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 33; shipped unchanged otherwise.
"""Fuzz sc_try_to_sync_pos (A: 0x10c, B: 0x14c) on a disassembly file.
usage: fuzz_sync_pos.py DISFILE TRIALS SEED"""
import sys, random, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import parse, CPU, M32, REGS

dis = open(sys.argv[1]).read()
trials = int(sys.argv[2]); seed = int(sys.argv[3])
rng = random.Random(seed)
funcs = parse(dis)
BASE = 0x10000000
SYMS = {'g_config_data': 0x20000000}
hits = {0x10c: 0, 0x14c: 0}
reach = {0x10c: 0, 0x14c: 0}
maxra = 0

def run_one():
    global maxra
    L = rng.choice([8, rng.randint(1, 311), rng.randint(1, 24), 311, 303])
    def get_len(cpu, r):
        r['a0'] = L
    def memset(cpu, r):
        for i in range(r['a2']):
            cpu.mem[(r['a0'] + i) & M32] = r['a1'] & 0xff
    mem = {}
    mode = rng.random()
    span = 4096 + 2048
    if mode < 0.35:
        v = rng.choice([1, 2, 3])
        for i in range(span):
            mem[BASE + i] = v
    else:
        vals = rng.choice([[0, 1], [1, 2], [0, 1, 2], list(range(256))])
        for i in range(span):
            mem[BASE + i] = rng.choice(vals)
    for i, b in enumerate(BASE.to_bytes(4, 'little')):
        mem[SYMS['g_config_data'] + i] = b
    a4 = rng.choice([-1, -1, rng.randint(-20, 330), rng.randint(0, 40),
                     0x7fffffff, 0x7ffffff7, -0x80000000, -0x7ffffffd,
                     rng.randint(-2**31, 2**31 - 1)])
    cpu = CPU(funcs, SYMS, {'sc_get_data_len': get_len, 'memset': memset}, mem)
    r = {k: 0 for k in REGS}
    r['sp'] = 0x3ff00000
    r['a0'] = rng.choice([0, 1]); r['a1'] = rng.randint(0, 255)
    r['a2'] = rng.randint(0, 255); r['a3'] = rng.randint(0, 255)
    r['a4'] = a4 & M32
    cpu.run('sc_try_to_sync_pos', r, 0)
    for a in hits:
        t = cpu.trace_branch.get(('sc_try_to_sync_pos', a))
        if t:
            reach[a] += 1
            if t[0]:
                hits[a] += 1

for _ in range(trials):
    run_one()
print('trials', trials, 'reached', {hex(k): v for k, v in reach.items()},
      'taken', {hex(k): v for k, v in hits.items()})
