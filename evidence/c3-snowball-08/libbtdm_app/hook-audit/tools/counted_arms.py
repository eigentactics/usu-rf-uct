#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Counted arms of strong libbtdm_app bodies that no generic (base) case reaches.

    python3 counted_arms.py SOURCES.json EDGES_DIR RECEIPTS_DIR HELD.json OUT.json
SOURCES: case_sources.py output; EDGES_DIR: tools/regress.py --case-edges; RECEIPTS_DIR: --receipts.
Only in-body sites (0 <= offset < body_size) and cases not labelled beyond domain count."""
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SHA = "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7"
src, edges, receipts, held_path, out = sys.argv[1:6]
P = json.loads(Path(src).read_text())
held = json.loads(Path(held_path).read_text())
L = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
rows = []
for key, e in L.items():
    name = key.split("::")[-1].split("@")[0]
    if e.get("archive_sha256") != SHA or e.get("evidence_strength") != "strong" or name not in P:
        continue
    if e["member"] in held["members"] or name in held["bodies"] or any(s in name for s in held["substrings"]):
        continue
    size = json.loads((Path(receipts) / (re.sub(r"[^A-Za-z0-9_.-]", "_", key) + ".json")).read_text()).get("body_size")
    arms = collections.defaultdict(lambda: collections.defaultdict(set))
    for c in json.loads((Path(edges) / f"{name}.json").read_text())["cases"]:
        if c.get("beyond_domain"):
            continue
        for site, outs in c["edges"].items():
            if 0 <= int(site, 16) and (size is None or int(site, 16) < size):
                for o in outs:
                    arms[site][o].add(P[name][c["case"]])
    for site, by_arm in arms.items():
        if len(by_arm) == 2:
            for arm, sources in by_arm.items():
                if "base" not in sources:
                    rows.append(dict(body=name, site=site, arm=arm, sources=sorted(sources)))
Path(out).write_text(json.dumps(rows, indent=1) + "\n")
print(len(rows), "arms in", len({r["body"] for r in rows}), "bodies")
