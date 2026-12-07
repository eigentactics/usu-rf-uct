#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 grading receipts: a published source that no longer has its graded bytes must say why.

A C3 receipt (ledger/receipts/esp32c3/KEY.json) records `sha256`, the bytes graded, and `published_sha256`,
this tree's file (the graded bytes plus an SPDX header). A later edit that leaves the RV32 build unchanged,
such as an Xtensa-only `#ifndef __riscv` branch for the S3 port, changes published_sha256 but not what was
graded. Such an edit is never a silent hash change: the receipt carries a `published_rebind` list, one record
per edit, oldest first:

  {"from": old published_sha256, "to": new published_sha256, "commit": the commit that changed the source,
   "rv32_object_sha256": the canonical RV32 object (below), unchanged by the edit, "reason": why}

check (tier 1, hermetic): for every C3 receipt whose published file is not its graded bytes (with or without
the SPDX header), either a rebind chain ends at published_sha256, or the receipt is in the release baseline
(ledger/esp32c3-published-baseline.json: the 61 receipts whose file already differed at the release commit,
with their published_sha256 then, which must still hold).

verify-objects (tier 2, needs riscv32-esp-elf-gcc): compiles every rebound source with the canonical RV32
recipe and fails unless the object equals the last record's rv32_object_sha256; where git history is
available, the source before the first rebind's commit must compile to the same object.

Canonical RV32 object: riscv32-esp-elf-gcc -march=rv32imc_zicsr_zifencei -mabi=ilp32 -Os -ffunction-sections
-fdata-sections, the C3 baseline include directories, compiled by file name from the source's directory
with no -g (so no host path enters the object). The Xtensa-only branch is preprocessed away under __riscv.

usage: tools/c3_published_rebinds.py check | verify-objects
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPTS = ROOT / "ledger/receipts/esp32c3"
BASELINE = ROOT / "ledger/esp32c3-published-baseline.json"
HEADER = re.compile(rb"\A/\*\n \* SPDX-FileCopyrightText:[^\n]*\n \* SPDX-License-Identifier:[^\n]*\n \*/\n")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
RECORD = {"from", "to", "commit", "rv32_object_sha256", "reason"}
CC = os.environ.get("C3_CC", "riscv32-esp-elf-gcc")
FLAGS = ["-march=rv32imc_zicsr_zifencei", "-mabi=ilp32", "-Os", "-ffunction-sections", "-fdata-sections"]
INCLUDES = ["targets/esp32c3/baseline/main/include", "targets/esp32c3/baseline/main/rate_helpers",
            "targets/esp32c3/baseline/main"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def receipts():
    for path in sorted(RECEIPTS.glob("*.json")):
        yield path, json.loads(path.read_text())


def graded_bytes(source, data):
    return source["sha256"] in (sha(data), sha(HEADER.sub(b"", data, 1)))


def check():
    baseline = json.loads(BASELINE.read_text())["receipts"]
    problems, rebound, keys = [], 0, set()
    for path, r in receipts():
        key, s = r["ledger_key"], r["source"]
        keys.add(key)
        data = (ROOT / s["path"]).read_bytes()
        chain = s.get("published_rebind")
        if chain is not None:
            rebound += 1
            if not isinstance(chain, list) or not chain:
                problems.append(f"{key}: published_rebind must be a non-empty list")
                continue
            for i, rec in enumerate(chain):
                if set(rec) != RECORD:
                    problems.append(f"{key}: rebind {i} fields {sorted(rec)} != {sorted(RECORD)}")
                    continue
                if not (HEX64.match(rec["from"]) and HEX64.match(rec["to"]) and HEX64.match(rec["rv32_object_sha256"])
                        and COMMIT.match(rec["commit"]) and len(rec["reason"]) > 20):
                    problems.append(f"{key}: rebind {i} is malformed")
                if i and rec["from"] != chain[i - 1]["to"]:
                    problems.append(f"{key}: rebind {i} does not continue from rebind {i - 1}")
            if chain[-1]["to"] != s["published_sha256"]:
                problems.append(f"{key}: the last rebind does not end at published_sha256")
            if key in baseline and chain[0]["from"] != baseline[key]["published_sha256"]:
                problems.append(f"{key}: the first rebind does not start at the release baseline")
        elif not graded_bytes(s, data):
            if key not in baseline:
                problems.append(f"{key}: {s['path']} is not the graded bytes and has no published_rebind")
            elif baseline[key]["published_sha256"] != s["published_sha256"]:
                problems.append(f"{key}: published_sha256 moved from the release baseline without a published_rebind")
    for key in sorted(set(baseline) - keys):
        problems.append(f"baseline entry {key} has no receipt")
    for p in problems:
        print(p)
    print(f"c3 published rebinds: {rebound} rebound, {len(baseline)} release-baseline, {len(problems)} problem(s)")
    return 1 if problems else 0


def rv32_object(source_text, name):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / name
        src.write_bytes(source_text)
        obj = Path(tmp) / "out.o"
        subprocess.run([CC, *FLAGS, *(f"-I{ROOT / d}" for d in INCLUDES), "-c", name, "-o", str(obj)],
                       cwd=tmp, check=True)
        return sha(obj.read_bytes())


def verify_objects():
    problems, checked = [], 0
    git = (ROOT / ".git").exists()
    shallow = git and subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True,
                                     text=True).stdout.strip() == "true"
    for path, r in receipts():
        chain = r["source"].get("published_rebind")
        if not chain:
            continue
        key, rel = r["ledger_key"], r["source"]["path"]
        name = Path(rel).name
        want = chain[-1]["rv32_object_sha256"]
        got = rv32_object((ROOT / rel).read_bytes(), name)
        if got != want:
            problems.append(f"{key}: RV32 object {got[:12]} != rebind {want[:12]}")
        if git:
            before = subprocess.run(["git", "show", f"{chain[0]['commit']}^:{rel}"], cwd=ROOT, capture_output=True)
            if before.returncode:
                problems.append(f"{key}: cannot read {rel} before {chain[0]['commit'][:10]}"
                                + (" (shallow clone: verify-objects needs full history, e.g. fetch-depth: 0)"
                                   if shallow else ""))
            elif rv32_object(before.stdout, name) != chain[0]["rv32_object_sha256"]:
                problems.append(f"{key}: the source before {chain[0]['commit'][:10]} compiles to another RV32 object")
        checked += 1
    for p in problems:
        print(p)
    print(f"c3 published rebinds: {checked} RV32 objects recompiled{' (and their pre-edit sources)' if git else ''}, "
          f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("check", "verify-objects"))
    args = ap.parse_args()
    sys.exit(check() if args.cmd == "check" else verify_objects())


if __name__ == "__main__":
    main()
