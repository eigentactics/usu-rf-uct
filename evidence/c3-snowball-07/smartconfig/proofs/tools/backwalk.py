#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Backward direct-call walk from a target across archives.

    python3 backwalk.py A.a [B.a ...] TARGET

Prints every root reached (a function with no direct callers) and how each root is referenced:
the functions that take its address, or NONE. NONE roots are referenced only from data, such as a
timer table. Direct calls are R_RISCV_CALL/CALL_PLT/JAL relocations. Each root's registration
context (an IPC handler, a registered callback, a ppTask dispatch table) is then checked by hand.
Needs riscv32-esp-elf-objdump on PATH.

Limits (review 36). The tool is not sound on its own:
- it follows only direct calls. A function that has a direct caller is never treated as a root, so
  its own address-taken uses are missed (for example scan_done, which is also the channel manager's
  lock callback);
- it ignores data relocations;
- it models no callback edges.
Its output is evidence only together with a hand classification of every root, and of every
address-taken use of the functions on the chains. Review 36 found the esp_timer root
cnx_obss_scan_timeout in this output, which the author had misfiled."""
import subprocess, sys, re, os, tempfile, collections
archives, target = sys.argv[1:-1], sys.argv[-1]
calls = collections.defaultdict(set)   # callee -> {caller}
addr = collections.defaultdict(set)    # sym -> {function taking its address}
with tempfile.TemporaryDirectory() as d:
    for a in archives:
        out = subprocess.run(["riscv32-esp-elf-objdump", "-dr", a], capture_output=True, text=True).stdout
        f = None
        for line in out.splitlines():
            m = re.match(r'^[0-9a-f]+ <([^.>][^>]*)>:', line)
            if m: f = m.group(1); continue
            m = re.search(r'R_RISCV_(CALL|CALL_PLT|JAL)\s+(\S+)', line)
            if m and f: calls[m.group(2)].add(f); continue
            m = re.search(r'R_RISCV_(HI20|LO12_I|PCREL_HI20|32)\s+([A-Za-z_]\w*)', line)
            if m and f and not m.group(2).startswith('.L'): addr[m.group(2)].add(f)
seen, roots, stack = set(), {}, [target]
while stack:
    n = stack.pop()
    if n in seen: continue
    seen.add(n)
    if calls.get(n): stack.extend(calls[n] - seen)
    else: roots[n] = sorted(addr.get(n, ()))
for r in sorted(roots): print(r, '<- addr:', ', '.join(roots[r][:6]) or 'NONE')
print('functions on chains:', len(seen))
