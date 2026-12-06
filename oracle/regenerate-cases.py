#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Regenerate the oracles' searched case pools from your own ESP-IDF v6.1.1.

The development tree kept about 30 MB of searched cases next to the oracles: inputs found
by running the retail bodies under emulation, plus what retail did with them. They are
derived from Espressif's archives, so this repository ships only case-manifest.json (which
function, which generator, which seed) and this script.

usage: oracle/regenerate-cases.py [--target rv32|xtensa] [--only SUBSTRING] [--dry-run] [-j N]

Every search needs the pinned archives (run sdk/fetch-and-verify.sh first) and Unicorn
for the RV32 side; expect hours, not minutes, for the full set. Searches are seeded, but
several stop on a time budget, so a regenerated pool can differ in size from the one the
published grades used; the oracle re-grades against whatever pool is present.
Cases marked "hand" were written by people, not searched; they are not regenerated.
Status: the command lines below follow each generator's own usage text, and the dry-run
plan is tested (oracle/test_regenerate_cases.py). The full run has NOT yet been repeated
from a clean checkout, so treat a regenerated pool as unverified until it has been.
"""
import argparse
import collections
import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
RV = HERE / "rv32"
XT = HERE / "xtensa"


def ledger_source(name):
    ledger = json.loads((REPO / "ledger" / "esp32c3.json").read_text())
    for key in (name, f"btdm::{name}", f"btdm_flash::{name}", f"ble_mesh::{name}"):
        entry = ledger["entries"].get(key)
        if entry and entry.get("source"):
            return str(REPO / entry["source"])
    return None


def rv32_commands(entries):
    """Group per generator; one command line per (generator, case directory, seed).

    Hand-written case files are set aside first: they are not searched, carry no seed
    (the manifest may say "seed": null) and are never regenerated."""
    hand = [e for e in entries if e["generator"] == "hand"]
    groups = collections.defaultdict(list)
    for e in entries:
        if e["generator"] == "hand":
            continue
        seed = e.get("seed", 1)
        if not isinstance(seed, int):
            raise SystemExit(f"case-manifest.json: {e['file']}: generator {e['generator']!r} needs an "
                             f"integer seed, not {seed!r}")
        groups[(e["generator"], str(Path(e["file"]).parent), seed)].append(e["function"])
    if hand:
        yield ["#", f"{len(hand)} hand-written RV32 case file(s) are not regenerable"]
    for (gen, directory, seed), names in sorted(groups.items()):
        out = RV / directory
        py = [sys.executable, "-B"]
        if gen == "case_search.py":
            for n in names:
                yield [*py, str(RV / gen), n, "--seed", str(seed), "--out", str(out), "--write"]
        elif gen in ("mesh_cases.py", "sc_cases.py"):
            for n in names:
                src = ledger_source(n)
                if src:
                    yield [*py, str(RV / gen), n, "--source", src, "--write"]
        elif gen in ("ble_mesh_search.py", "btdm_flash_search.py"):
            yield [*py, str(RV / gen), *names, "--seed", str(seed), "--write"]
        else:
            yield ["#", f"{len(names)} case file(s) from {gen!r} in {directory} are not regenerable"]


def xtensa_commands(entries):
    by = collections.defaultdict(list)
    for e in entries:
        by[e["generator"]].append(e["function"])
    if by.get("phy_prepare"):
        yield [sys.executable, "-B", "-m", "oracle.phy_prepare", *by["phy_prepare"]]
    for n in by.get("case_search", []):
        yield [sys.executable, "-B", "-m", "oracle.case_search", n]
    if by.get("hand"):
        yield ["#", f"{len(by['hand'])} hand-written S3 case file(s) are not regenerable"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("rv32", "xtensa"))
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    manifest = json.loads((HERE / "case-manifest.json").read_text())
    plan = []
    if a.target in (None, "rv32"):
        rows = [e for e in manifest["rv32"] if a.only in e["function"]]
        plan += [(RV, c) for c in rv32_commands(rows)]
    if a.target in (None, "xtensa"):
        rows = [e for e in manifest["xtensa"] if a.only in (e["function"] or "")]
        plan += [(XT, c) for c in xtensa_commands(rows)]
    failed = 0
    for cwd, cmd in plan:
        if cmd[0] == "#":
            print(" ".join(cmd))
            continue
        print(f"(cd {cwd.relative_to(REPO)} && {shlex.join(cmd)})")
        if not a.dry_run and subprocess.run(cmd, cwd=cwd).returncode:
            failed += 1
    print(f"{len(plan)} step(s), {failed} failed" + (" (dry run)" if a.dry_run else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
