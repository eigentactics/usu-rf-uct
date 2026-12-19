#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Regenerate the oracles' searched case pools from your own ESP-IDF v6.1.1.

The development tree kept about 30 MB of searched cases next to the oracles: inputs found
by running the retail bodies under emulation, plus what retail did with them. They are
derived from Espressif's archives, so this repository ships only case-manifest.json (which
function, which generator, which seed), this script, and the authored inputs the searches
start from: the hand-written case files (generator "hand", shipped as they are and not
searched) and oracle/rv32/calleeargs_label_sites.json.

usage: oracle/regenerate-cases.py [--target rv32|xtensa] [--only SUBSTRING] [--dry-run] [--no-tables] [--osi-elf ELF]

Every search needs the pinned archives (run sdk/fetch-and-verify.sh first) and Unicorn
for the RV32 side; expect hours, not minutes, for the full set.
LIMITATION: the searches are seeded but stop on wall-clock time budgets, so a regenerated pool
is not the pool the published grades used, and tier 3 on it does not reproduce them. A full
run from a clean checkout (2026-12-06, docs/RELEASE.md "Tier 3 and the case pools") produced
markedly smaller pools for some generators. The grades rest on the development pools, which
embed retail observations and are not published. Deterministic (iteration-budgeted) searches
are planned.
"""
import argparse
import collections
import functools
import json
import shlex
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
RV = HERE / "rv32"
XT = HERE / "xtensa"


@functools.lru_cache(maxsize=1)
def c3_ledger():
    return json.loads((REPO / "ledger" / "esp32c3.json").read_text())


def ledger_entry(name):
    ledger = c3_ledger()
    for key in (name, f"btdm::{name}", f"btdm_flash::{name}", f"ble_mesh::{name}"):
        entry = ledger["entries"].get(key)
        if entry and entry.get("source"):
            return entry
    return None


def ledger_source(name):
    entry = ledger_entry(name)
    return str(REPO / entry["source"]) if entry else None


def table_commands(osi_elf):
    """The generated tables the searches and oracle tests read, in dependency order (oracle/README.md).
    calleeargs_live.py reads a built C3 diagnostic image (tools/check-wifi-workloads.sh, tier 2)."""
    py = [sys.executable, "-B"]
    yield REPO, [*py, str(RV / "calleeargs_live.py"), "--osi-elf", str(osi_elf)]
    yield REPO, [*py, str(RV / "btdm_live_args.py"), "--calleeargs"]
    yield REPO, [*py, str(RV / "table_links.py")]
    yield REPO, [*py, str(REPO / "tools/rom-survey/generate_rom_tables.py")]
    yield REPO, [*py, str(REPO / "tools/rom-survey/generate_rom_functions.py")]
    yield REPO, [*py, str(REPO / "tools/rom-survey/classify_rom_exec.py")]
    yield REPO, [*py, str(REPO / "targets/esp32s3/phy-map/phy_map.py"), "--out",
                 str(REPO / "targets/esp32s3/phy-map/phy_map.json"), "--repo", str(REPO)]
    yield XT, [*py, "oracle/catalog.py", "--rebuild"]


def rv32_commands(entries):
    """Group per generator; one command line per (generator, case directory, seed).

    Hand-written case files are set aside first: they are not searched, carry no seed
    (the manifest may say "seed": null) and are never regenerated."""
    hand = [e for e in entries if e["generator"] == "hand"]
    groups = collections.defaultdict(list)
    extra = {}
    for e in entries:
        if e["generator"] == "hand":
            continue
        seed = e.get("seed", 1)
        if not isinstance(seed, int):
            raise SystemExit(f"case-manifest.json: {e['file']}: generator {e['generator']!r} needs an "
                             f"integer seed, not {seed!r}")
        groups[(e["generator"], str(Path(e["file"]).parent), seed)].append(e["function"])
        if e.get("args"):
            if not (isinstance(e["args"], list) and all(isinstance(a, str) for a in e["args"])):
                raise SystemExit(f"case-manifest.json: {e['file']}: \"args\" must be a list of strings")
            extra[e["function"]] = list(e["args"])
    if hand:
        yield ["#", f"{len(hand)} hand-written RV32 case file(s) are shipped in the tree (not searched)"]
    for (gen, directory, seed), names in sorted(groups.items()):
        out = RV / directory
        py = [sys.executable, "-B"]
        if gen == "case_search.py":
            for n in names:
                # An entry may pin the search budget ("args", e.g. ["--iters", "20000", "--seconds", "1800"]):
                # an iteration-bound search regenerates the same pool on any host (evidence/c3-snowball-02).
                yield [*py, str(RV / gen), n, "--seed", str(seed), "--out", str(out), "--write", *extra.get(n, [])]
        elif gen in ("mesh_cases.py", "sc_cases.py"):
            for n in names:
                src = ledger_source(n)
                if src:
                    # sc_cases.py takes a pinned budget from the manifest too ("--iterations N
                    # --require-iteration-bound"): the pool then does not depend on host speed.
                    yield [*py, str(RV / gen), n, "--source", src, "--seed", str(seed), "--write", *extra.get(n, [])]
                else:
                    yield ["#", f"{n}: no ledger source; {gen} needs one"]
        elif gen == "ble_mesh_search.py":
            # one body per run: FN MEMBER CANDIDATE (its --partial batch mode skips fully covered bodies)
            for n in names:
                entry = ledger_entry(n)
                if entry:
                    yield [*py, str(RV / gen), n, entry["member"], str(REPO / entry["source"]), "--seed", str(seed), "--write"]
                else:
                    yield ["#", f"{n}: no ledger entry; {gen} needs its member and source"]
        elif gen == "btdm_flash_search.py":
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
    if by.get("augment"):
        # the libcoexist sets extend hand-written fixtures (augment.py), they are not searched from a pool
        yield [sys.executable, "-B", "-m", "oracle.augment", "--jobs", "4", *by["augment"]]
    if by.get("hand"):
        yield ["#", f"{len(by['hand'])} hand-written S3 case file(s) are shipped in the tree (not searched)"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("rv32", "xtensa"))
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-tables", action="store_true", help="skip regenerating the generated tables first")
    ap.add_argument("--osi-elf", type=Path, default=REPO / "local/cumulative-check/removed/c3_diagnostic.elf",
                    help="the built C3 diagnostic image calleeargs_live.py reads (tools/check-wifi-workloads.sh)")
    a = ap.parse_args()
    manifest = json.loads((HERE / "case-manifest.json").read_text())
    plan = []
    if not a.no_tables and not a.only:
        if not a.dry_run and not a.osi_elf.is_file():
            raise SystemExit(f"{a.osi_elf}: build it first (tools/check-wifi-workloads.sh), or pass --osi-elf or --no-tables")
        plan += list(table_commands(a.osi_elf))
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
        # A fixed hash seed: set / dict-of-str iteration order must not steer a search
        # (pools are compared by sha256 across hosts, tools/check-case-pools.sh).
        if not a.dry_run and subprocess.run(cmd, cwd=cwd, env={**os.environ, "PYTHONHASHSEED": "0"}).returncode:
            failed += 1
    print(f"{len(plan)} step(s), {failed} failed" + (" (dry run)" if a.dry_run else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
