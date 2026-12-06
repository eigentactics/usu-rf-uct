#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Show each strict-log mismatch next to the C source around its call site.

    python3 -B tools/log_context.py local/regress/strict.json [function ...]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
report = json.loads(Path(sys.argv[1]).read_text())
wanted = set(sys.argv[2:])
for row in report["failed"]:
    if wanted and row["key"] not in wanted:
        continue
    d = row.get("diagnostic_detail") or {}
    R, C, S = d.get("retail_logs") or [], d.get("candidate_logs") or [], d.get("candidate_log_sites") or []
    lines = (ROOT / row["source"]).read_text().split("\n")
    print(f"=== {row['key']}  ({row['source']})")
    for i, (r, c) in enumerate(zip(R, C)):
        if r == c:
            continue
        site = S[i] if i < len(S) else "?"
        print(f"  call {i}: retail {r[0]!r} {r[1]}")
        print(f"          C      {c[0]!r} {c[1]}   at {site}")
        number = int(site.rsplit(":", 1)[-1]) if site.rsplit(":", 1)[-1].isdigit() else 0
        for n in range(max(number - 4, 1), min(number + 1, len(lines)) + 1):
            print(f"     {n:4d}| {lines[n - 1]}")
