#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Grade Rust pilot objects in parallel under the oracle's pinned Python environment."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from pinned_python import reexec_uv_script  # noqa: E402

if __name__ == "__main__":
    reexec_uv_script(__file__)


ORACLE_NAMES = {
    "scan_add_ssid.isra.0": "scan_add_ssid",
    "scan_add_ssid_do.constprop.0": "scan_add_ssid_do",
    "scan_set_global_scan_times.constprop.0": "scan_set_global_scan_times",
    "scan_parse_owe_opclass_chan.constprop.0.isra.0": "scan_parse_owe_opclass_chan",
}


def verifier_command(name, object_dir, receipt_dir):
    oracle_name = ORACLE_NAMES.get(name, name)
    manifest_suffix = ".oracle.build.json" if oracle_name != name else ".build.json"
    return [
        sys.executable,
        "-B",
        str(ROOT / "oracle/rv32/verify.py"),
        oracle_name,
        "--candidate-object",
        str(object_dir / f"{name}.o"),
        "--candidate-manifest",
        str(object_dir / f"{name}{manifest_suffix}"),
        "--receipt",
        str(receipt_dir / f"{name}.receipt.json"),
    ]


def prepare_oracle_manifest(name, object_dir):
    """Give canonical oracle targets a manifest without losing the retail body name."""
    oracle_name = ORACLE_NAMES.get(name)
    if oracle_name is None:
        return None
    source = object_dir / f"{name}.build.json"
    destination = object_dir / f"{name}.oracle.build.json"
    content = json.loads(source.read_text())
    content["function"] = oracle_name
    destination.write_text(json.dumps(content, indent=2) + "\n")
    return destination


def restore_retail_identity(name, object_dir, receipt_dir):
    """Bind an accepted canonical run back to its exact compiler-suffixed object."""
    if name not in ORACLE_NAMES:
        return
    manifest_path = object_dir / f"{name}.build.json"
    receipt_path = receipt_dir / f"{name}.receipt.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["function"] = name
    receipt["section"] = ".text." + name
    receipt["candidate_build"] = json.loads(manifest_path.read_text())
    receipt["candidate_build_manifest_sha256"] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("functions", nargs="*", help="default: every function in build-object.py")
    parser.add_argument("-j", "--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--object-dir", type=Path, default=ROOT / "local/c3-rust")
    parser.add_argument("--receipt-dir", type=Path, default=ROOT / "local/c3-rust")
    args = parser.parse_args()
    registry = runpy.run_path(str(HERE / "build-object.py"))["FUNCTIONS"]
    names = args.functions or registry
    unknown = sorted(set(names) - set(registry))
    if unknown:
        parser.error("unknown Rust pilot functions: " + ", ".join(unknown))
    args.receipt_dir.mkdir(parents=True, exist_ok=True)

    temporary_manifests = [
        path for name in names if (path := prepare_oracle_manifest(name, args.object_dir)) is not None
    ]
    failures = []
    try:
        with ThreadPoolExecutor(max_workers=args.jobs) as executor:
            running = {
                executor.submit(subprocess.run, verifier_command(name, args.object_dir, args.receipt_dir)): name
                for name in names
            }
            for future in as_completed(running):
                name = running[future]
                if future.result().returncode:
                    failures.append(name)
                else:
                    restore_retail_identity(name, args.object_dir, args.receipt_dir)
    finally:
        for path in temporary_manifests:
            path.unlink(missing_ok=True)
    if failures:
        print("failed: " + ", ".join(sorted(failures)), file=sys.stderr)
        raise SystemExit(1)
    print(f"accepted {len(names)} Rust objects")


if __name__ == "__main__":
    main()
