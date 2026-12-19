#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 33; shipped unchanged otherwise.
"""Fuzz the region of sc_recv_callback_broadcast from .L150 (0x30e) to the
0x696/0x69a test.  usage: fuzz_rcb.py BC_DIS V2_DIS TRIALS SEED HOOKMODE
HOOKMODE: none | stopstart | stoponly | mixed
Callees sc_get_data_score, sc_try_to_replace_same_pos (from BC_DIS) and
sc_pkg_save, sc_pkg_cmp (from V2_DIS) are interpreted from their own
disassembly; sc_get_data_len and the osi log functions are stubs."""
import sys, random, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import parse, CPU, M32, REGS

bc = parse(open(sys.argv[1]).read())
v2 = parse(open(sys.argv[2]).read())
trials = int(sys.argv[3]); rng = random.Random(int(sys.argv[4])); hookmode = sys.argv[5]
funcs = {}
for n in ('sc_recv_callback_broadcast', 'sc_get_data_score', 'sc_try_to_replace_same_pos'):
    funcs[n] = bc[n]
for n in ('sc_pkg_save', 'sc_pkg_cmp'):
    funcs[n] = v2[n]

GCD = 0x20000000; OSI = 0x20001000; SNIF = 0x20002000; TAG = 0x20003000
SCORE = 0x20004000
SYMS = {'g_config_data': GCD, 'g_osi_funcs_p': OSI, 'SnifGlob': SNIF,
        'SC_TAG': TAG, '.LANCHOR1': SCORE, '.LC6': 0x20005000, '.LC7': 0x20005000,
        '.LC4': 0x20005000, '.LC5': 0x20005000}
SCORE_BYTES = bytes.fromhex('00000000010002000400080008001000' '0f001e0028002800ffff6400')
OSITAB = 0x21000000
FP_TS, FP_LOG = 0x30000010, 0x30000020
SIZE = 2824
stats = dict(trials=0, region=0, reach696=0, taken69a=0, watch_hits=0, hooks=0)
examples = []

def put32(mem, a, v):
    for i in range(4):
        mem[a + i] = (v >> (8 * i)) & 0xff

def one():
    stats['trials'] += 1
    mem = {}
    base = 0x10000000 + rng.randrange(0, 16) * 0x10000
    fill = rng.choice([[0, 1], [0, 1, 2], list(range(256)), [1]])
    for i in range(SIZE):
        mem[base + i] = rng.choice(fill)
    X = rng.choice([0, 1, 0, 1, rng.randint(2, 255)])
    # flags of both slots: X's flag 0 most of the time (so region is entered)
    for s in (0, 1):
        mem[base + 20 * s + 8] = rng.choice([0, 1, 1, 2, 255])
    if rng.random() < 0.85:
        mem[base + 20 * X + 8] = 0
    put32(mem, GCD, base)
    put32(mem, OSI, OSITAB)
    put32(mem, OSITAB + 332, FP_LOG if rng.random() < 0.8 else 0)
    put32(mem, OSITAB + 340, FP_TS)
    mem[SNIF + 24] = rng.choice([0, 1, 1])
    for i, b in enumerate(SCORE_BYTES):
        mem[SCORE + i] = b
    # NULL page contents for the stop-only model (arbitrary bytes, no fault)
    for i in range(0, 4096):
        mem[i] = rng.choice([0, 1, 7])
    frame = 0x3ff10000
    for i in range(24):
        mem[frame + i] = rng.randrange(256)
    mem[frame + 20] = X & 0xff
    L = rng.choice([8, rng.randint(1, 311), 303, 311])
    mode = hookmode if hookmode != 'mixed' else rng.choice(['none', 'stopstart', 'stoponly'])
    state = {'hooked': False}

    def get_len(cpu, r): r['a0'] = L
    def ts(cpu, r): r['a0'] = rng.randrange(1 << 32)
    def log(cpu, r):
        if mode == 'none' or state['hooked']:
            return
        state['hooked'] = True
        stats['hooks'] += 1
        if mode == 'stopstart':      # free, then fresh zeroed allocation
            nb = 0x18000000 + rng.randrange(0, 16) * 0x10000
            for i in range(SIZE):
                cpu.mem[nb + i] = 0
            put32(cpu.mem, GCD, nb)
            cpu.watch |= {nb + 20 * s + 8 for s in (0, 1)}
        elif mode == 'stoponly':     # TOUCH_v2_free_glob stores 0
            put32(cpu.mem, GCD, 0)
            cpu.watch |= {20 * s + 8 for s in (0, 1)}
    cpu = CPU(funcs, SYMS, {'sc_get_data_len': get_len, 'ts': ts, 'log': log}, mem,
              watch={base + 8, base + 28})
    cpu.fptr = {FP_TS: 'ts', FP_LOG: 'log'}
    r = {k: 0 for k in REGS}
    r['sp'] = 0x3ff00000
    sp = r['sp']
    s9 = rng.randint(1, 8)
    b2 = mem[base + 20 * X + 2] if X < 2 else rng.randrange(256)
    r.update(s0=X, s2=GCD, s3=frame, s4=rng.randrange(1 << 16), s1=rng.randrange(1 << 16),
             s6=rng.randrange(1 << 32), s9=s9, s5=b2, s11=(s9 + b2) & 0xffff,
             s10=rng.randrange(1 << 32), s8=rng.choice([0, 1]), s7=s9)
    put32(mem, sp + 28, rng.randrange(1 << 32))
    put32(mem, sp + 36, mem[frame + 21])
    res = cpu.run('sc_recv_callback_broadcast', r, 0x30e,
                  stop_at={0x1b0, 0x1ec, 0x1ea, 0x4fc, 0x6a0})
    inreg = cpu.trace_branch.get(('sc_recv_callback_broadcast', 0x344), [0, 0])[0] > 0
    if inreg:
        stats['region'] += 1
    t = cpu.trace_branch.get(('sc_recv_callback_broadcast', 0x69a))
    if t:
        stats['reach696'] += 1
        if t[0]:
            stats['taken69a'] += 1
            if len(examples) < 3:
                examples.append(dict(X=X, mode=mode, L=L, watch=cpu.watch_hits[:4]))
    # only writes before 0x6a0 count (stop_at ends the run there)
    if inreg and cpu.watch_hits:
        stats['watch_hits'] += 1

for _ in range(trials):
    one()
print(stats)
for e in examples:
    print('example', e)
