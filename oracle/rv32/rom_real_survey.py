#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""List verify.py targets whose retail body calls an executable mask-ROM function.

For every target in catalog.TARGETS (or the NAMEs given), disassemble the
retail body with relocations, collect its direct-call relocations, and keep the
callees that rom-survey/rom_exec.json classifies as executable. With
--mutation DIR, also report each body's surviving mutants from the sweep
reports there, so bodies whose survivors may hinge on a ROM callee's returned
value can be picked for rom_real.ROM_REAL.

  python3 -B oracle/rv32/rom_real_survey.py [NAME ...] [--mutation local/mutation] [--json OUT]
"""
import argparse
import collections
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools/rom-survey"))
from catalog import TARGETS, archive_for  # noqa: E402
from classify_rom_exec import tool  # noqa: E402

CALL = re.compile(r"R_RISCV_(?:CALL|CALL_PLT|JAL)\s+(\S+)")


def rom_names():
    table = json.loads((ROOT / "tools/rom-survey/rom_exec.json").read_text())["functions"]
    names = {}
    for name, entry in table.items():
        for alias in [name, *entry.get("aliases", [])]:
            names[alias] = (name, entry)
    return names


def body_calls(archive, member, name, cache):
    key = (archive, member)
    if key not in cache:
        with tempfile.TemporaryDirectory() as d:
            obj = Path(d) / member
            obj.write_bytes(subprocess.check_output(["ar", "p", archive, member]))
            cache[key] = subprocess.check_output([tool("objdump"), "-dr", str(obj)], text=True)
    text = cache[key]
    calls, inside = [], False
    for line in text.splitlines():
        m = re.match(r"^[0-9a-f]+ <(.+)>:$", line)
        if m:
            inside = m.group(1) == name
            continue
        if inside:
            c = CALL.search(line)
            if c:
                calls.append(c.group(1).split("+")[0])
    return calls


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*")
    p.add_argument("--mutation", type=Path)
    p.add_argument("--json", type=Path)
    args = p.parse_args()
    roms = rom_names()
    idf = Path.home() / "esp/esp-idf"
    cache, rows = {}, []
    for name in args.names or sorted(TARGETS):
        member, family = TARGETS[name][0], TARGETS[name][3]
        try:
            archive_name, rel, _sha = archive_for(member, family)
        except KeyError:
            continue
        archive = idf / rel if not Path(rel).is_absolute() else Path(rel)
        if not archive.exists():
            continue
        try:
            calls = body_calls(str(archive), member, name, cache)
        except subprocess.CalledProcessError:
            continue
        rom = collections.Counter(c for c in calls if c in roms)
        if not rom:
            continue
        row = {"name": name, "family": family, "archive": archive_name,
               "rom_callees": {c: {"sites": n, "executable": roms[c][1]["executable"],
                                   "subsystem": roms[c][1]["subsystem"]} for c, n in sorted(rom.items())}}
        if args.mutation:
            for suffix in ("-strict", ""):
                report = args.mutation / f"sweep-{name}{suffix}.json"
                if report.exists():
                    data = json.loads(report.read_text())
                    row["survivors"] = data.get("survivors", [])
                    row["mutants"] = data.get("mutants")
                    break
        rows.append(row)
    for row in rows:
        exe = [c for c, v in row["rom_callees"].items() if v["executable"]]
        if exe:
            print(f"{row['name']:44} {row['family']:10} exec={','.join(exe)} survivors={len(row.get('survivors', []))}")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"{len(rows)} bodies call ROM; {sum(any(v['executable'] for v in r['rom_callees'].values()) for r in rows)}"
          " call an executable ROM function", file=sys.stderr)


if __name__ == "__main__":
    main()
