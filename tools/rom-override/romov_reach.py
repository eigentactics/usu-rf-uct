#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pool board reach of the ROM-bound bodies over several C3_COVERAGE runs.

    romov_reach.py --run NAME=ELF:SERIAL [--run ...] [--bt] --output reached.json

Each run is a coverage-instrumented C3_ROM_OVERRIDE image (ELF) and the serial log of one board
run of it (COVER lines from leaf-campaign/probe.c or rom-override/app_coverage.c). A body counts as
reached in a run when the probe recorded its entry; the caller is the function containing the
first call's return address (a ROM address when ROM called it, e.g. through a RAM-table slot).
The output has the shape of fixtures/rom-override-01/reached.json ({symbol: {caller_NAME: caller}})
under "reached", plus "unreached" and per-run totals. Bodies come from bodies.json (Wi-Fi) or,
with --bt, bodies-bt.json.
"""
import argparse
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from coverage_report import COVER, DONE, symbols  # noqa: E402
import bisect  # noqa: E402

SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")


def entered(elf, serial):
    table = symbols(elf)
    starts = [start for start, _, _ in table]

    def name_at(address, exact):
        i = bisect.bisect_right(starts, address) - 1
        if i >= 0 and (address == table[i][0] or (not exact and address < table[i][0] + max(table[i][1], 2))):
            return SUFFIX.sub("", table[i][2])
        return f"0x{address:08x}"

    seen, done = {}, None
    for line in Path(serial).read_bytes().splitlines():
        if (m := COVER.match(line)):
            fn, caller = int(m.group(1), 16), int(m.group(2), 16)
            seen.setdefault(name_at(fn, True), name_at(caller - 2, False))
        elif (m := DONE.match(line)):
            done = dict(functions=int(m.group(1)), overflow=int(m.group(2)))
    if done is None:
        raise SystemExit(f"{serial}: no 'COVER done' line")
    return seen, done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="append", required=True, help="NAME=ELF:SERIAL")
    parser.add_argument("--bt", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    listing = "bodies-bt.json" if args.bt else "bodies.json"
    bodies = sorted(b["symbol"] for b in json.loads((HERE / listing).read_text())["bodies"])
    reached, runs = {}, {}
    for spec in args.run:
        name, paths = spec.split("=", 1)
        elf, serial = paths.split(":", 1)
        seen, done = entered(elf, serial)
        hit = [b for b in bodies if b in seen]
        runs[name] = dict(elf=elf, serial=serial, probe=done, reached=len(hit))
        for b in hit:
            reached.setdefault(b, {})[f"caller_{name}"] = seen[b]
    report = dict(listing=listing, bodies=len(bodies), reached_count=len(reached), runs=runs,
                  reached=dict(sorted(reached.items())), unreached=[b for b in bodies if b not in reached])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(reached)} of {len(bodies)} reached over {len(runs)} runs -> {args.output}")
    for name, run in runs.items():
        print(f"  {name}: {run['reached']} (probe {run['probe']})")


if __name__ == "__main__":
    main()
