#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which special/user-register and interrupt-level instructions the pinned S3 radio archives use, per
function.  The oracle's entry-state caveat (PS, WindowBase/WindowStart and CCOUNT read-back depend on
how a body is entered; CCOUNT is one count per instruction by convention) matters only for bodies that
read or write these registers, so rerun this whenever new archives are pinned.

Usage: special_reg_uses.py [dis/libphy.dis dis/libcoexist.dis ...]   (listings from build.sh)
Exit status 1 if any listed archive has a function that touches ps, windowbase, windowstart or ccount.
"""
import collections, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY_STATE = re.compile(r"^(rsr|wsr|xsr)\.(ps|windowbase|windowstart|ccount)$|^rsil$")
SPECIAL = re.compile(r"^(rsr|wsr|xsr|rur|wur)\.|^rsil$")
paths = sys.argv[1:] or [str(HERE / "dis/libphy.dis"), str(HERE / "dis/libcoexist.dis")]
flagged = 0
for path in paths:
    fn, uses = None, collections.defaultdict(collections.Counter)
    for line in open(path):
        m = re.match(r"^[0-9a-f]+ <([^>]+)>:", line)
        if m:
            fn = None if re.search(r"-0x[0-9a-f]+$", m.group(1)) else m.group(1)
            continue
        m = re.match(r"^\s*[0-9a-f]+:\s+[0-9a-f]+\s+(\S+)", line)
        if m and fn and SPECIAL.match(m.group(1)):
            uses[fn][m.group(1)] += 1
    total = collections.Counter()
    for counts in uses.values():
        total.update(counts)
    entry = {fn: c for fn, c in uses.items() if any(ENTRY_STATE.match(k) for k in c)}
    flagged += bool(entry)
    print(f"{Path(path).name}: {len(uses)} functions use special/user registers: {dict(total) or 'none'}")
    print(f"   entry-state registers (ps, windowbase, windowstart, ccount, rsil): "
          f"{', '.join(f'{fn} {dict(c)}' for fn, c in entry.items()) or 'none'}")
sys.exit(1 if flagged else 0)
