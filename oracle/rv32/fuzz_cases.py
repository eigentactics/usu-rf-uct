#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Standing fuzzer-found oracle cases: oracle/rv32/fuzz_cases/<target>.json.

Every robustness-fuzzer finding that shows a fixture hole becomes a permanent case here, so the
differential oracle itself (not only the fuzzer) would catch the defect again. targets.cases()
appends these after a target's family cases, as sparse byte diffs on one of them, exactly like
the searched-case directories. Each entry records where it came from.

    # one case: base case 7, IE length byte at arena 0x1201 set to 0xfe
    python3 -B oracle/rv32/fuzz_cases.py add ieee80211_parse_wapi --base 7 --args 0x401000 \\
        --set 0x1201=fe --origin "fuzz_rust campaign 3, differs (notify length)"
    # the findings of one class and scope from a fuzz_rust.py report (after triage)
    python3 -B oracle/rv32/fuzz_cases.py from-report REPORT.json --scope frame --kind differs --limit 8 \\
        --origin "fuzz_rust campaign N"
"""
import argparse
import json
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent / "fuzz_cases"


def number(text):
    return int(text, 0) & 0xffffffff


def add_cases(name, entries, directory=DIRECTORY):
    """Append entries ({base, args, diff, origin}), skipping exact duplicates. Returns the count added."""
    path = Path(directory) / f"{name}.json"
    record = json.loads(path.read_text()) if path.is_file() else {"target": name, "cases": []}
    seen = {json.dumps([c["base"], c["args"], c["diff"]]) for c in record["cases"]}
    added = 0
    for entry in entries:
        key = json.dumps([entry["base"], entry["args"], entry["diff"]])
        if key in seen:
            continue
        seen.add(key)
        record["cases"].append(entry)
        added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1) + "\n")
    return added


def entry(base, args, changes, origin):
    """changes: [(arena offset, bytes)]."""
    return {"base": base, "args": [number(a) if isinstance(a, str) else a for a in args],
            "diff": [[offset, data.hex()] for offset, data in changes], "origin": origin}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("add")
    one.add_argument("name")
    one.add_argument("--base", type=int, required=True)
    one.add_argument("--args", nargs="*", default=[])
    one.add_argument("--set", action="append", default=[], metavar="OFFSET=HEX")
    one.add_argument("--origin", required=True)
    report = sub.add_parser("from-report")
    report.add_argument("report", type=Path)
    report.add_argument("--scope", default="frame")
    report.add_argument("--kind", required=True)
    report.add_argument("--limit", type=int, default=8)
    report.add_argument("--origin", required=True)
    args = parser.parse_args()
    if args.command == "add":
        changes = []
        for item in args.set:
            offset, _, data = item.partition("=")
            changes.append((int(offset, 0), bytes.fromhex(data)))
        added = add_cases(args.name, [entry(args.base, args.args, changes, args.origin)])
        print(f"{args.name}: {added} case added")
        return
    data = json.loads(args.report.read_text())
    entries = [entry(example["seed_case"], example["args"],
                     [(int(o, 16), bytes([int(v, 16)])) for o, v in example["arena_changes"]],
                     f"{args.origin}: {args.scope}/{args.kind}")
               for example in data["examples"][args.scope][args.kind][:args.limit]]
    print(f"{data['name']}: {add_cases(data['name'], entries)} cases added")


if __name__ == "__main__":
    main()
