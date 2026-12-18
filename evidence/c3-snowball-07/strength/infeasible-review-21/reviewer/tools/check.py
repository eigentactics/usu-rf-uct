#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 21 (infeasible-review-21); shipped unchanged otherwise.
"""Reviewer checks for pm_coex_recalculate_wifi_time_slice 0xae.
  tables OBJ          : every rodata coex_schm_* table has count 1..5 and size 2+4*count
  stores DISFILE      : every 'sw rX,0(a3|a4)' in a status_change-style listing stores a coex_schm_* table address
  refs ARCHIVE...     : objects outside coexist_scheme.o/coexist_param.o that reference coex_schm_env / env_ptr
"""
import re, subprocess, sys
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def tables(obj):
    raw = open(obj, 'rb').read(); bad = []; n = 0
    for m in re.finditer(r'\]\s+\.rodata\.(coex_schm_\S+)\s+PROGBITS\s+\S+\s+(\S+)\s+(\S+)', sh('riscv32-esp-elf-readelf', '-SW', obj)):
        name, off, sz = m.group(1), int(m.group(2), 16), int(m.group(3), 16)
        if name in ('coex_schm_status_bit_set', 'coex_schm_status_bit_clear'): continue  # jump tables
        n += 1; c = raw[off]
        if not (1 <= c <= 5 and sz == 2 + 4 * c): bad.append((name, c, sz))
    print(f'tables: {n} checked, {len(bad)} bad {bad}'); return not bad
def stores(dis):
    L = open(dis).read().splitlines(); last = {}; pending = None; n = 0; bad = []
    for l in L:
        r = re.search(r'R_RISCV_LO12_I\s+(\S+)', l)
        if r and pending: last[pending] = r.group(1); pending = None; continue
        m = re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*(.*)', l)
        if not m: continue
        op, args = m.group(2), m.group(3).split('#')[0].strip()
        ops = [x.strip() for x in args.split(',')]
        if op == 'mv':
            pending = ops[0] if ops[0] == ops[1] else None
            if ops[0] != ops[1]: last[ops[0]] = last.get(ops[1], 'other')
        elif op == 'sw' and re.search(r',0\(a[34]\)', args):
            n += 1; t = last.get(ops[0], 'zero' if ops[0] == 'zero' else 'UNKNOWN')
            if not t.startswith('coex_schm_'): bad.append((m.group(1), ops[0], t))
        elif op != 'lui' and ops and re.match(r'^[a-z]+[0-9]*$', ops[0]) and op not in ('sw','sh','sb','beqz','bnez','j','ret','jr','jalr','bltu','bgeu','beq','bne','blt','bge'):
            last[ops[0]] = 'other'
    print(f'stores: {n} at +0, {len(bad)} non-table {bad}'); return not bad
def refs(archives):
    hits = []
    for a in archives:
        for l in sh('riscv32-esp-elf-nm', '-A', a).splitlines():
            if re.search(r'\b(coex_schm_env|coex_schm_env_ptr)$', l) and not re.search(r'coexist_(scheme|param)\.o', l): hits.append(l)
    print(f'refs: {len(hits)} outside scheme/param {hits}'); return not hits
if __name__ == '__main__':
    ok = {'tables': lambda: tables(sys.argv[2]), 'stores': lambda: stores(sys.argv[2]), 'refs': lambda: refs(sys.argv[2:])}[sys.argv[1]]()
    sys.exit(0 if ok else 1)
