#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Written by independent review 36; shipped unchanged otherwise.
"""Build call + address-taken graph across archives (text and data relocations).
Outputs JSON: calls[callee]=[callers], addr[sym]=[(referrer, kind)] where referrer is a function
(text reloc, non-call) or 'DATA:<obj>:<section>+off' for data relocations.
Section symbols .text.X resolve to X (function-sections)."""
import subprocess, sys, re, json, collections
out = sys.argv[1]; archives = sys.argv[2:]
calls = collections.defaultdict(set); addr = collections.defaultdict(set); defs = collections.defaultdict(set)
def norm(s):
    s = s.split('+')[0].strip()
    if s.startswith('.text.'): return s[6:]
    return s
for a in archives:
    dis = subprocess.run(["riscv32-esp-elf-objdump","-dr",a],capture_output=True,text=True).stdout
    obj=None; f=None
    for line in dis.splitlines():
        m = re.match(r'^(\S+\.o):\s+file format', line)
        if m: obj=m.group(1); continue
        m = re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:', line)
        if m: f=m.group(1); defs[f].add(a+':'+obj); continue
        m = re.search(r'R_RISCV_(CALL|CALL_PLT|JAL)\s+(\S+)', line)
        if m and f: calls[norm(m.group(2))].add(f); continue
        m = re.search(r'R_RISCV_(HI20|LO12_I|PCREL_HI20|32|LO12_S)\s+(\S+)', line)
        if m and f:
            s = norm(m.group(2))
            if not s.startswith('.L'): addr[s].add(f)
    # data relocations
    rel = subprocess.run(["riscv32-esp-elf-readelf","-rW",a],capture_output=True,text=True).stdout
    obj=None; sec=None
    for line in rel.splitlines():
        m = re.match(r'^File: \S+\((\S+)\)', line)
        if m: obj=m.group(1); continue
        m = re.match(r"^Relocation section '\.rela(\S+)'", line)
        if m: sec=m.group(1); continue
        if sec and not sec.startswith('.text') and 'R_RISCV_32' in line:
            parts=line.split()
            sym=' '.join(parts[4:]) if len(parts)>4 else ''
            s=norm(parts[4]) if len(parts)>4 else '?'
            addr[s].add('DATA:%s:%s@%s'%(obj,sec,parts[0]))
json.dump({'calls':{k:sorted(v) for k,v in calls.items()},'addr':{k:sorted(v) for k,v in addr.items()},'defs':{k:sorted(v) for k,v in defs.items()}},open(out,'w'))
