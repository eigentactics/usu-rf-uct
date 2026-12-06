#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Preflight the prepared targets and report their callers and references in a C3 ELF."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
from time import monotonic

from targets import TARGETS

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent.parent / "tools"
TARGET = re.compile(r"<([^+<>]+)>$")
FUNCTION = re.compile(r"^[0-9a-f]+ <([^>]+)>:")
BRANCH = re.compile(r"\s(?:jal|j)\s+")
CLONE_SUFFIX = re.compile(r"(\.(?:constprop|isra|part)\.\d+)+$")


def reviewed_target_pairs(reviewed):
    """Return verifier target/member pairs already represented in the ledger.

    Most ledger keys are verifier target names, but compiler clones retain a
    suffix in the ledger and file-local bodies can use a distinct C source
    name.  Match those aliases only within the same archive member so a local
    body cannot hide an unrelated same-named global.
    """
    pairs = set()
    for key, row in reviewed.items():
        member = row.get("member")
        if not member:
            continue
        base = key.split("@", 1)[0]
        names = {key, base, CLONE_SUFFIX.sub("", base)}
        if source := row.get("source"):
            names.add(Path(source).stem)
        pairs.update((name, member) for name in names)
    return pairs


def references(elf, targets):
    tool = runpy.run_path(str(ANALYSIS / "leaf-campaign/packet.py"))["tool"]
    dump = subprocess.check_output([tool("objdump"), "-d", elf], text=True)
    found = defaultdict(set)
    caller = None
    for line in dump.splitlines():
        if match := FUNCTION.match(line):
            caller = match[1]
        elif caller and (match := TARGET.search(line)):
            callee = match[1]
            if callee in targets and caller != callee:
                if BRANCH.search(line):
                    found[callee].add((caller, "direct"))
                elif "#" in line:
                    found[callee].add((caller, "address"))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, required=True, help="linked retail or cumulative diagnostic")
    parser.add_argument("--output", type=Path, required=True, help="write preflight receipts and ready.json here")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    start = monotonic()
    elf_sha256 = sha256(args.elf.read_bytes()).hexdigest()
    packets = args.output / "packets"
    packets.mkdir(exist_ok=True)
    reviewed = json.loads((ANALYSIS / "replacements.json").read_bytes())["entries"]
    reviewed_pairs = reviewed_target_pairs(reviewed)
    board_candidates = {name: row for name, row in reviewed.items() if row["coverage"] == "candidate"}
    refs = references(args.elf, TARGETS.keys() | board_candidates.keys())

    def references_for(name):
        return [dict(caller=caller, kind=kind) for caller, kind in sorted(refs[name])]

    attempted = {json.loads(line)["function"] for line in (ANALYSIS / "attempts.jsonl").read_text().splitlines() if line}
    ready = []
    errors = []
    for name, (member, _, _, family, _) in TARGETS.items():
        if (name, member) in reviewed_pairs or name in attempted:
            continue
        receipt = args.output / f"{name}.json"
        proc = subprocess.run(["uv", "run", "--script", HERE / "verify.py", name, "--receipt", receipt],
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        if proc.returncode:
            errors.append(name)
            continue
        evidence = json.loads(receipt.read_bytes())
        packet = packets / (name + ".txt")
        content = subprocess.check_output([sys.executable, "-B", HERE / "packet.py", name])
        packet.write_bytes(content)
        body = [evidence["archive_sha256"], member, evidence["section"], 0]
        ready.append(dict(function=name, member=member, body=body, family=family, cases=evidence["cases"],
                          packet=str(packet.relative_to(args.output)), packet_sha256=sha256(content).hexdigest(),
                          linked_references=references_for(name),
                          preflight=receipt.name))
    ready.sort(key=lambda row: (not any(ref["kind"] == "direct" for ref in row["linked_references"]),
                               not row["linked_references"], row["family"], row["function"]))
    backlog = [dict(function=name, source=row.get("source"), evidence=row["evidence"],
                    linked_references=references_for(name)) for name, row in board_candidates.items()]
    backlog.sort(key=lambda row: (not row["linked_references"], row["function"]))
    with tempfile.NamedTemporaryFile(mode="w", dir=args.output, delete=False) as pending:
        json.dump(dict(elf=str(args.elf), elf_sha256=elf_sha256, ready=ready,
                       board_backlog=backlog, preflight_failures=errors, wall_seconds=round(monotonic() - start, 3)), pending, indent=2)
        pending.write("\n")
    Path(pending.name).replace(args.output / "ready.json")
    print(f"{len(ready)} preflighted packets, {sum(row['cases'] for row in ready)} retail cases, {len(errors)} failures")
    raise SystemExit(bool(errors))


if __name__ == "__main__":
    main()
