#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Rebuild Rust ports and prove public receipts describe the current source tree."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(rust_dir=HERE, ledger=None, receipts=None, ports=None):
    """Return reproducibility errors after rebuilding PORTS with the pinned toolchain."""
    rust_dir = Path(rust_dir)
    root = rust_dir.parents[2]
    ledger = Path(ledger or root / "ledger/esp32c3-rust.json")
    receipts = Path(receipts or root / "ledger/receipts/esp32c3-rust")
    registry = tuple(runpy.run_path(str(rust_dir / "build-object.py"))["FUNCTIONS"])
    entries = json.loads(ledger.read_text())["entries"]
    selected = tuple(ports or registry)
    problems = []

    unknown = sorted(set(selected) - set(registry))
    if unknown:
        problems.append("unknown Rust port(s): " + ", ".join(unknown))
        return problems
    if ports is None and set(entries) != set(registry):
        problems.append(
            "registry/ledger mismatch: registry-only="
            + ",".join(sorted(set(registry) - set(entries)))
            + " ledger-only="
            + ",".join(sorted(set(entries) - set(registry)))
        )
        return problems

    with tempfile.TemporaryDirectory(prefix="c3-rust-rebuild-") as temporary:
        output_dir = Path(temporary)
        for name in selected:
            receipt_path = receipts / f"{name}.json"
            if name not in entries or not receipt_path.is_file():
                problems.append(f"{name}: missing ledger entry or receipt")
                continue
            receipt = json.loads(receipt_path.read_text())
            expected = (receipt.get("build") or {}).get("object_sha256")
            if expected != entries[name].get("object_sha256"):
                problems.append(f"{name}: ledger and receipt object hashes differ")
                continue
            object_path = output_dir / f"{name}.o"
            manifest_path = output_dir / f"{name}.json"
            result = subprocess.run(
                [sys.executable, str(rust_dir / "build-object.py"), name,
                 "--output", str(object_path), "--manifest", str(manifest_path)],
                cwd=rust_dir, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if result.returncode:
                problems.append(f"{name}: rebuild failed: {result.stderr.strip()}")
                continue
            observed = sha256(object_path)
            if observed != expected:
                problems.append(f"{name}: current source builds {observed}, receipt has {expected}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", action="append", dest="ports",
                        help="check one port (repeatable); default: every published port")
    args = parser.parse_args()
    problems = check(ports=args.ports)
    if problems:
        print(*problems, sep="\n", file=sys.stderr)
        raise SystemExit(1)
    count = len(args.ports) if args.ports else len(
        runpy.run_path(str(HERE / "build-object.py"))["FUNCTIONS"])
    print(f"current C3 Rust source reproduces {count} published objects")


if __name__ == "__main__":
    main()
