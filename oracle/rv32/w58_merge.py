#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Merge w58_fuzz.py outputs into oracle/rv32/wave58_cases.json.

    python3 -B oracle/rv32/w58_merge.py local/w58fuzz/*.json [--replace]
"""
import argparse
import json
from pathlib import Path

PATH = Path(__file__).resolve().parent / "wave58_cases.json"


def dump(data):
    lines = ["{"]
    names = sorted(data)
    for i, name in enumerate(names):
        lines.append(f" {json.dumps(name)}: [")
        cases = data[name]
        for j, c in enumerate(cases):
            lines.append("  " + json.dumps(c, sort_keys=True, separators=(",", ":")) + ("," if j + 1 < len(cases) else ""))
        lines.append(" ]" + ("," if i + 1 < len(names) else ""))
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--replace", action="store_true", help="replace a function's cases instead of appending")
    args = ap.parse_args()
    data = json.loads(PATH.read_text()) if PATH.exists() else {}
    for path in args.inputs:
        out = json.loads(path.read_text())
        if not out["cases"]:
            continue
        if args.replace:
            data[out["name"]] = out["cases"]
        else:
            data.setdefault(out["name"], []).extend(out["cases"])
    PATH.write_text(dump(data))
    print(f"{PATH.name}: {len(data)} functions, {sum(map(len, data.values()))} cases")


if __name__ == "__main__":
    main()
