#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Archive-out milestone table (tools/archive-out/archives.json) and the default out-list.

    python3 -B tools/archive-out/archives.py out-list    # ;-list for C3_ARCHIVE_OUT
    python3 -B tools/archive-out/archives.py table       # status of every pinned archive

out-list is every archive with status "out", plus any extra archives in $C3_ARCHIVE_OUT (a
;-list, e.g. the archive a milestone is testing), minus those in $C3_ARCHIVE_IN. C3_ARCHIVE_IN is a
debugging escape hatch: it prints a loud warning to stderr, and verify_tip.py refuses to run
with it set, so a merge gate always builds with every 'out' archive out.
"""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TABLE = HERE / "archives.json"
PINNED = HERE.parent / "c3-radio-archives.sha256"
STATUSES = ("out", "pending", "blocked", "not-pursued", "hardware-blocked")


def pinned_keys(path=PINNED):
    keys = []
    for line in path.read_text().splitlines():
        if line.strip():
            name = line.split()[1]
            base = name.split("/")[-1]
            keys.append("log_compressed/" + base if "log_compressed" in name else base)
    return keys


def load(path=TABLE):
    return json.loads(Path(path).read_text())["archives"]


def split(value):
    return [item for item in (value or "").replace(",", ";").split(";") if item.strip()]


def out_list(table, extra="", back_in="", warn=sys.stderr):
    out = [name for name, row in table.items() if row["status"] == "out"]
    for name in split(extra):
        if name not in out:
            out.append(name)
    back = split(back_in)
    if back:
        print("=" * 78, file=warn)
        print(f"WARNING: C3_ARCHIVE_IN={';'.join(back)}: retail archive(s) marked 'out' are linked back in.",
              file=warn)
        print("This image does not meet the archive-out milestones. Debugging only; verify_tip refuses it.",
              file=warn)
        print("=" * 78, file=warn)
    return [name for name in out if name not in back]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    command = argv[0] if argv else "out-list"
    table = load()
    if command == "out-list":
        print(";".join(out_list(table, os.environ.get("C3_ARCHIVE_OUT", ""), os.environ.get("C3_ARCHIVE_IN", ""))))
        return 0
    if command == "table":
        for name, row in table.items():
            print(f"{name:30} {row['status']:17} {row.get('since', ''):11} {row.get('evidence', row.get('note', ''))}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
