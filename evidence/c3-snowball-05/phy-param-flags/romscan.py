#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM store scan (C3 snowball 05): every store in the C3 ROM ELFs whose base register holds a constant
built by lui(+addi) in the same function (straight-line tracking), with the resulting address range."""
import re, subprocess, sys, glob, os
OD = glob.glob(os.path.expanduser('~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-objdump'))[0]
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
probe_lo, probe_hi = int(sys.argv[3], 16), int(sys.argv[4], 16)
for elf in sorted(glob.glob(os.path.expanduser('~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev*_rom.elf'))):
    out = subprocess.run([OD, '-d', '--no-show-raw-insn', elf], capture_output=True, text=True).stdout
    const, fn, hits, probe, stores = {}, None, [], [], 0
    for line in out.splitlines():
        m = re.match(r'^([0-9a-f]+) <(.+)>:$', line)
        if m: fn = m[2]; const = {}; continue
        m = re.match(r'^\s*([0-9a-f]+):\s+(\S+)\s+(.*)$', line)
        if not m: continue
        addr, op, args = m[1], m[2], [a.strip() for a in m[3].split('#')[0].split(',')]
        if op in ('lui', 'c.lui') and len(args) == 2:
            const[args[0]] = int(args[1], 0) << 12; continue
        if op in ('addi', 'c.addi') and len(args) == 3 and args[1] in const:
            v = (const[args[1]] + int(args[2], 0)) & 0xffffffff; const[args[0]] = v; continue
        if op.startswith(('sb', 'sh', 'sw', 'c.sw')) and len(args) == 2:
            mm = re.match(r'(-?\d+)\((\w+)\)', args[1])
            if mm and mm[2] in const:
                stores += 1
                ea = (const[mm[2]] + int(mm[1])) & 0xffffffff
                if lo <= ea < hi: hits.append((addr, fn, op, hex(ea)))
                if probe_lo <= ea < probe_hi and len(probe) < 3: probe.append((addr, fn, op, hex(ea)))
            continue
        if args and args[0] in const and op not in ('sb','sh','sw','c.sw') and not op.startswith('b'):
            const.pop(args[0], None)
    print(os.path.basename(elf), 'constant-address stores', stores, 'hits in', hex(lo), hex(hi), ':', hits, '| known positive in', hex(probe_lo), hex(probe_hi), ':', probe)
