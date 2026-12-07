#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Replay every named Rust security divergence (targets/esp32c3/rust/divergences.json).

For each entry, rebuild the port's object from the current source and require the Rust
ledger's graded `object_sha256`, so the check runs on the bytes the archive ships. Then run
the witness input on the pinned retail body and on that object, in the verifier's Unicorn
machines, and require exactly what the entry claims:
  - both return, with equal results (same return value and arena), when `results_equal`;
  - retail reads every address in `retail_reads` (its unsafe access, the witness);
  - the Rust port reads none of `rust_reads_none_of`.

    uv run --script oracle/rv32/rust_divergences.py check
"""
import argparse
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = ROOT / "targets/esp32c3/rust/divergences.json"
LEDGER = ROOT / "ledger/esp32c3-rust.json"
ORACLE_NAMES = {"scan_parse_owe_opclass_chan.constprop.0.isra.0": "scan_parse_owe_opclass_chan"}


def load_fuzzer():
    spec = importlib.util.spec_from_file_location("fuzz_rust", HERE / "fuzz_rust.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_entry(entry, F, ledger, work):
    port = entry["port"]
    obj = work / f"{port}.o"
    subprocess.run([sys.executable, "-B", str(ROOT / "targets/esp32c3/rust/build-object.py"), port,
                    "--output", str(obj), "--manifest", str(work / f"{port}.json"),
                    "--expect-object-sha256", ledger[port]["object_sha256"]],
                   check=True, capture_output=True, text=True)
    fuzzer = F.Fuzzer(ORACLE_NAMES.get(port, port), obj, work / port, random.Random(0))
    witness = entry["witness"]
    seed = witness["seed_case"]
    memory = bytearray(fuzzer.cases[seed][1])
    for offset, value in witness["arena_changes"]:
        memory[int(offset, 16)] = int(value, 16)
    args = tuple(int(a, 16) & 0xffffffff for a in witness["args"])
    retail, retail_reads = F.run(fuzzer.retail, fuzzer.retail_reads, args, bytes(memory), seed)
    rust, rust_reads = F.run(fuzzer.rust, fuzzer.rust_reads, args, bytes(memory), seed)
    expect, problems = entry["expect"], []
    absolute = lambda reads: {F.ARENA + offset for offset in reads}
    if expect.get("results_equal") and not (retail[0] == rust[0] == "ok" and retail[1] == rust[1]):
        problems.append(f"results differ: retail {retail[0]}, rust {rust[0]}")
    for address in expect.get("retail_reads", ()):
        if int(address, 16) not in absolute(retail_reads):
            problems.append(f"retail no longer reads {address}: the witness does not show the unsafe access")
    for address in expect.get("rust_reads_none_of", ()):
        if int(address, 16) in absolute(rust_reads):
            problems.append(f"the Rust port reads {address}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check",))
    parser.parse_args()
    record = json.loads(RECORD.read_text())
    ledger = json.loads(LEDGER.read_text())["entries"]
    F = load_fuzzer()
    failures = 0
    with tempfile.TemporaryDirectory() as temporary:
        for entry in record["divergences"]:
            work = Path(temporary) / entry["id"]
            (work / entry["port"]).mkdir(parents=True)
            problems = check_entry(entry, F, ledger, work)
            failures += bool(problems)
            print(f"{entry['id']}: {'ok' if not problems else '; '.join(problems)}")
    print(f"rust divergences: {len(record['divergences'])} replayed, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
