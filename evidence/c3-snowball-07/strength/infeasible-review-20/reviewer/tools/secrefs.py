# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 20 (infeasible-review-20); shipped unchanged otherwise.
# usage: python3 -I secrefs.py OBJ... ; flags every relocation whose symbol lies in a section named for a target
# function (covers section symbols, local labels, aliases), reporting reloc section, offset, type, symbol, addend.
import re, subprocess, sys
T = re.compile(r'pm_coex_(recalculate_wifi_time_slice|update_wifi_time_slice_state)')
RE = 'riscv32-esp-elf-readelf'
for obj in sys.argv[1:]:
    secs = {}
    for l in subprocess.run([RE, '-SW', obj], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'\s*\[\s*(\d+)\]\s+(\S+)', l)
        if m: secs[int(m.group(1))] = m.group(2)
    tsecs = {i for i, n in secs.items() if T.search(n) and n.startswith('.text')}
    syms = {}
    for l in subprocess.run([RE, '-sW', obj], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'\s*(\d+):\s+([0-9a-f]+)\s+\d+\s+(\S+)\s+\S+\s+\S+\s+(\S+)\s*(\S*)', l)
        if m and m.group(4).isdigit(): syms[int(m.group(1))] = (int(m.group(4)), m.group(5), int(m.group(2), 16))
    cur = None
    for l in subprocess.run([RE, '-rW', obj], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r"Relocation section '(\S+)'", l)
        if m: cur = m.group(1); continue
        f = l.split()
        if len(f) >= 3 and re.fullmatch(r'[0-9a-f]{8}', f[0]) and re.fullmatch(r'[0-9a-f]{8}', f[1]):
            si = int(f[1], 16) >> 8
            if si in syms and syms[si][0] in tsecs:
                own = cur == '.rela' + secs[syms[si][0]]
                print(f"{obj}: {'INTRA' if own else 'EXTERNAL'} {cur} off={f[0]} {f[2]} sym={syms[si][1] or secs[syms[si][0]]} symval={syms[si][2]:#x} {' '.join(f[5:])}")
