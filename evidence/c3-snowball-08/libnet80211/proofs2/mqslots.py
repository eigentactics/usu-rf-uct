#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Slot table of `esp_mesh_quick_funcs` (176 bytes, libnet80211 ieee80211_mesh_quick.o .bss) from a fieldflow census.

    fieldflow.py --loads --follow meshq.dis=esp_mesh_quick_funcs,.LANCHOR0,.bss.esp_mesh_quick_funcs \
        all.dis=esp_mesh_quick_funcs,.bss.esp_mesh_quick_funcs 0 176 --json ffmqall.json
    python3 -B mqslots.py ffmqall.json libmesh-mesh_quick.o

Each STORE_FIELD row gives a writer and its offset. The value stored is the symbol of the last LO12_I
relocation before that store in the writer's listing; every writer must be esp_mesh_quick_funcs_init,
storing a function address, or the script stops. Each LOAD_FIELD row is a reader of that offset. A slot
with no store keeps its .bss zero. Any other row kind except INDIRECT_JUMP is printed for review.
Needs riscv32-esp-elf binutils on PATH."""
import collections
import json
import re
import subprocess
import sys

d = json.load(open(sys.argv[1]))
dis = subprocess.run(['riscv32-esp-elf-objdump', '-dr', '--no-show-raw-insn', '--disassemble=esp_mesh_quick_funcs_init',
                      sys.argv[2]], capture_output=True, text=True, check=True).stdout
sym, val = None, {}
for l in dis.splitlines():
    m = re.search(r'R_RISCV_LO12_I\s+(\S+)', l)
    if m:
        sym = m[1]
        continue
    m = re.match(r'\s+([0-9a-f]+):\s+sw\s', l)
    if m:
        val[int(m[1], 16)] = sym
slots, readers, other = {}, collections.defaultdict(list), []
for r in d['findings']:
    off = re.search(r'struct\+(\d+)', r['insn'])
    if r['kind'] == 'STORE_FIELD':
        if r['function'] != 'esp_mesh_quick_funcs_init':
            sys.exit('unexpected writer: %s' % r)
        slots.setdefault(int(off[1]), set()).add(val[int(r['addr'], 16)])
    elif r['kind'] == 'LOAD_FIELD':
        readers[int(off[1])].append('%s+%s' % (r['function'], r['addr']))
    elif r['kind'] != 'INDIRECT_JUMP':
        other.append('%s %s %s %s' % (r['kind'], r['function'], r['addr'], r['insn']))
print('# offset\tcontents (writer esp_mesh_quick_funcs_init)\treaders (function+offset)')
for off in range(0, 176, 4):
    print('+%d\t%s\t%s' % (off, '|'.join(sorted(slots.get(off, ()))) or '(never stored: .bss zero)',
                          ' '.join(sorted(readers.get(off, []))) or '-'))
bad = sorted(k for k in set(slots) | set(readers) if k % 4 or not 0 <= k < 176)
print('# unaligned or out-of-range offsets: %s' % (bad or 'none'))
for o in other:
    print('# other row:', o)
