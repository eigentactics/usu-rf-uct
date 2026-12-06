#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-function survey of an objdump -dr listing (Xtensa S3 archives)."""
import re, sys, collections, statistics
path = sys.argv[1]
fn = None; sec = None
funcs = collections.OrderedDict()
ins_re = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
lab_re = re.compile(r"^([0-9a-f]+) <([^>]+)>:")
for line in open(path):
    if line.startswith("Disassembly of section"):
        sec = line.split()[-1].rstrip(":"); fn = None; continue
    m = lab_re.match(line)
    if m:
        name = m.group(2)
        fn = None if re.search(r"-0x[0-9a-f]+$", name) else (sec, name)
        if fn: funcs[fn] = []
        continue
    m = ins_re.match(line)
    if m and fn:
        funcs[fn].append((int(m.group(1), 16), m.group(2), m.group(3), m.group(4)))
n = len(funcs)
sizes = [len(v) for v in funcs.values()]
print("functions (labels with code):", n, "insns:", sum(sizes), "median", statistics.median(sizes), "max", max(sizes))
frames = collections.Counter(); calls = collections.Counter(); leaf = 0; withloop = 0; bytes_fn = collections.Counter()
noentry = []
callsites = []
for (sec, name), ins in funcs.items():
    mn = [i[2] for i in ins]
    if mn and mn[0] == "entry":
        frames[int(ins[0][3].split(",")[1], 0)] += 1
    else:
        noentry.append((name, mn[:3]))
    c = sum(1 for x in mn if x.startswith("call"))
    callsites.append(c)
    if c == 0: leaf += 1
    if any(x.startswith("loop") for x in mn): withloop += 1
    for x in mn:
        if x.startswith("call"): calls[x] += 1
    b = sum(1 for x in mn if x in (".byte", "ill"))
    if b: bytes_fn[name] = b
print("entry frame sizes:", sorted(frames.items()))
print("no-entry labels:", len(noentry), noentry[:12])
print("call kinds:", dict(calls), "leaf functions:", leaf, "max call sites:", max(callsites), "median", statistics.median(callsites))
print("functions with loop insn:", withloop)
print("functions containing .byte/ill:", len(bytes_fn), bytes_fn.most_common(8))
# callx register usage
reg = collections.Counter()
for ins in funcs.values():
    for a, raw, m, ops in ins:
        if m.startswith("callx"): reg[(m, ops.strip())] += 1
print("callx target regs:", reg.most_common(6))
