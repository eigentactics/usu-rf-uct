#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (i), input 2: the result sets the screen enforces.

    python3 tools/stub_retsets.py $(cat CALLEES.txt) --json RETSETS.json
    python3 tools/mesh_stub_returns.py RETSETS.json oracle/rv32/w5x_stub_returns.json

From tools/stub_retsets.py's output, a callee gets a set only when its result set is exact: every
value a constant, with no marker (load, indirect call, entry value, external callee). Any marker
leaves the callee unconstrained. It is listed under "unconstrained", never guessed."""
import json
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
raw = json.load(open(src))
exact, loose = {}, {}
num = re.compile(r"-?(0x)?[0-9a-f]+")
for fn, vals in sorted(raw.items()):
    nums = [v for v in vals if isinstance(v, int) or num.fullmatch(str(v))]
    marks = [str(v) for v in vals if v not in nums]
    if nums and not marks:
        exact[fn] = sorted({int(str(v), 16) & 0xffffffff if isinstance(v, str) else v & 0xffffffff for v in nums})
    else:
        loose[fn] = marks or ["(no value)"]
json.dump({"about": "libmesh stub result sets (tools/mesh_stub_returns.py from tools/stub_retsets.py): exact sets only",
           "exact": exact, "unconstrained": loose}, open(dst, "w"), indent=0, sort_keys=True)
print(f"exact {len(exact)}, unconstrained {len(loose)}")
