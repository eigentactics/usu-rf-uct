#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Map a C3_COVERAGE board log onto the replacement ledger.

The coverage build instruments every reconstructed source; the probe prints
one "COVER fn=0x... caller=0x..." line per function entered, with the return
address of its first call. This resolves both against the source ELF and
reports which ledger bodies the workload reached, and from which callers.

    python3 -B tools/coverage_report.py local/cumulative-check/removed/c3_diagnostic.elf \\
        local/cumulative-check/capture-*/board/source-serial.log --output local/coverage.json

A "candidate" body reached from a real caller has the board evidence the
project requires for whole-function coverage; this script lists those but
does not edit replacements.json.
"""
import argparse
import bisect
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")
COVER = re.compile(rb"^COVER fn=0x([0-9a-f]+) caller=0x([0-9a-f]+)$")
DONE = re.compile(rb"^COVER done functions=(\d+) overflow=(\d+)$")


def symbols(elf):
    out = subprocess.run([str(TOOLS[-1] / "riscv32-esp-elf-nm"), "-n", "--defined-only", "-S", str(elf)],
                         capture_output=True, text=True, check=True).stdout
    table = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in "tTwW":
            table.append((int(parts[0], 16), int(parts[1], 16), parts[3]))
    table.sort()
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("elf", type=Path)
    parser.add_argument("serial", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    table = symbols(args.elf)
    starts = [start for start, _, _ in table]
    by_address = {start: name for start, _, name in table}

    def containing(address):
        i = bisect.bisect_right(starts, address) - 1
        if i >= 0 and address < table[i][0] + max(table[i][1], 2):
            return table[i][2]
        return None

    entered, done = {}, None
    for line in args.serial.read_bytes().splitlines():
        if (m := COVER.match(line)):
            function, caller = int(m.group(1), 16), int(m.group(2), 16)
            entered[by_address.get(function, f"0x{function:08x}")] = containing(caller - 2) or f"0x{caller:08x}"
        elif (m := DONE.match(line)):
            done = dict(functions=int(m.group(1)), overflow=int(m.group(2)))
    if done is None:
        raise SystemExit("no 'COVER done' line: was the image built with C3_COVERAGE=ON and did the probe finish?")
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    reached, unreached = [], []
    for key, entry in ledger.items():
        name = SUFFIX.sub("", key.split("@")[0])
        caller = entered.get(name) or entered.get(key.split("@")[0])
        row = dict(key=key, member=entry["member"], coverage=entry["coverage"])
        if caller:
            reached.append({**row, "caller": caller})
        else:
            unreached.append(row)
    promotable = [r for r in reached if r["coverage"] == "candidate"]
    report = dict(serial=str(args.serial), elf=str(args.elf), probe=done, entered=len(entered),
                  reached=len(reached), reached_by_status=dict(Counter(r["coverage"] for r in reached)),
                  reached_by_member=dict(Counter(r["member"] for r in reached).most_common()),
                  candidates_with_board_caller=promotable, reached_bodies=reached,
                  unreached_by_status=dict(Counter(r["coverage"] for r in unreached)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(f"probe recorded {done['functions']} functions (overflow {done['overflow']}); "
          f"{len(reached)} of {len(ledger)} ledger bodies reached: {report['reached_by_status']}")
    print(f"{len(promotable)} candidate bodies now have a board caller -> {args.output}")


if __name__ == "__main__":
    main()
