#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Select unported C3 bodies reached by a workload and admitted by a static link audit."""

import argparse
from collections import defaultdict
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def receipt_pool(c_entries, rust_entries, receipts, workload):
    pool = set()
    for receipt in receipts:
        name = receipt["ledger_key"]
        if (name not in rust_entries and c_entries.get(name, {}).get("coverage") == "whole"
                and any(str(row.get("workload", "")).startswith(workload)
                        for row in receipt.get("observations", []))):
            pool.add(name)
    return pool


def select(c_entries, rust_entries, receipts, preflight, workload="candidates-01/"):
    """Intersect board reach with bodies whose archive-out audit found a static linked path."""
    pool = receipt_pool(c_entries, rust_entries, receipts, workload)
    linked = {name for name, row in preflight.get("functions", {}).items()
              if row.get("linked_path", True)}
    grouped = defaultdict(list)
    for name in pool & linked:
        grouped[c_entries[name]["member"]].append(name)
    return {member: sorted(names) for member, names in
            sorted(grouped.items(), key=lambda item: (-len(item[1]), item[0]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preflight", type=Path,
                        help="privacy-safe or local link-audit JSON from the intended archive-out image")
    parser.add_argument("--limit", type=int, default=0,
                        help="stop after this many bodies, preserving whole-member grouping")
    parser.add_argument("--workload", default="candidates-01/")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    c_entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    rust_entries = json.loads((ROOT / "ledger/esp32c3-rust.json").read_text())["entries"]
    receipts = [json.loads(path.read_text()) for path in
                sorted((ROOT / "tools/reach-receipts").glob("*.json"))]
    grouped = select(c_entries, rust_entries, receipts,
                     json.loads(args.preflight.read_text()), args.workload)
    chosen = {}
    remaining = args.limit
    for member, names in grouped.items():
        if args.limit and remaining <= 0:
            break
        take = names if not args.limit else names[:remaining]
        if take:
            chosen[member] = take
            remaining -= len(take)
    if args.json:
        print(json.dumps({"count": sum(map(len, chosen.values())), "members": chosen}, indent=2))
    else:
        for member, names in chosen.items():
            print(f"{member}: {len(names)}")
            print("  " + " ".join(names))


if __name__ == "__main__":
    main()
