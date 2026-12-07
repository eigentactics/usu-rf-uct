#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Reduce accepted Rust oracle receipts into the public ledger and receipt set.

An unchanged per-function object keeps its existing grade provenance.  The crate is compiled once
per ``port_name``, so the object hash is the stable function identity: adding another cfg-gated
port must not rewrite every older receipt merely because the whole-file ``lib.rs`` hash changed.
"""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LEDGER = ROOT / "ledger/esp32c3-rust.json"
RECEIPTS = ROOT / "ledger/receipts/esp32c3-rust"
SOURCE = "targets/esp32c3/rust/src/lib.rs"
GRADE_LEDGER_FIELDS = (
    "cargo_lock_sha256",
    "cargo_toml_sha256",
    "rust_target",
    "rust_toolchain_sha256",
    "rustc_vV",
    "source_sha256",
    "source_inputs_sha256",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def branch_coverage(raw):
    edges = raw.get("conditional_branch_edges", {})
    return f"{sum(len(destinations) > 1 for destinations in edges.values())}/{len(edges)}"


def source_inputs_sha256(inputs):
    """Digest the complete Rust source closure recorded by the raw build manifest."""
    source_inputs = {
        path: digest for path, digest in inputs.items()
        if path.startswith("targets/esp32c3/rust/src/") and path.endswith(".rs")
    }
    if not source_inputs:
        raise ValueError("build manifest has no Rust source inputs")
    encoded = json.dumps(source_inputs, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def mutation_sweep(raw):
    """The negative control as the raw receipt records it: verify.py tries one empty-body mutant per
    body and accepts only if a case catches it (negative_control_case)."""
    caught = raw.get("negative_control_case") is not None
    return {"caught": int(caught), "survivors": int(not caught), "tried": 1}


def reduced_receipt(name, row, raw, manifest_sha256):
    build = raw["candidate_build"]
    inputs = build["inputs"]
    return {
        "body": {key: row[key] for key in ("archive", "archive_sha256", "member", "offset", "section")},
        "branch_coverage": row["branch_coverage"],
        "build": {
            "cargo_lock_sha256": inputs["targets/esp32c3/rust/Cargo.lock"],
            "cargo_toml_sha256": inputs["targets/esp32c3/rust/Cargo.toml"],
            "manifest_sha256": manifest_sha256,
            "object_bytes": build["object"]["bytes"],
            "object_sha256": build["object"]["sha256"],
            "rust_toolchain_sha256": inputs["targets/esp32c3/rust/rust-toolchain.toml"],
            "rustc_vV": build["rustc_vV"],
            "source_inputs_sha256": source_inputs_sha256(inputs),
            "target": build["target"],
        },
        "coverage": row["coverage"],
        "date": date.today().isoformat(),
        "engines": {
            "dual_engine": False,
            "identities": {"unicorn": raw["emulator"].removeprefix("unicorn ")},
            "used": ["unicorn"],
        },
        "evidence_strength": row["evidence_strength"],
        "fixture": {"cases": raw["cases"], "digest": None},
        "historical": False,
        "language": "rust",
        "ledger_key": name,
        "mutation_sweep": mutation_sweep(raw),
        "oracle": {
            "family": "rv32",
            "oracle_files_sha256": hashlib.sha256(
                json.dumps(raw["oracle_files"], sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
            "recorded_in_commit": None,
        },
        "outcome": raw["outcome"],
        "schema": "usu-grade-receipt/1",
        "source": {"kind": "rust-port", "path": SOURCE, "sha256": inputs[SOURCE]},
        "target": "ESP32-C3 Rust pilot, ESP-IDF v6.1.1 retail oracle",
    }


def reusable_receipt(old, current):
    """Whether ``old`` proves the same object with the same public grade result."""
    if not isinstance(old, dict) or old.get("outcome") != "accepted":
        return False
    return all(old.get(field) == current.get(field) for field in (
        "body", "branch_coverage", "evidence_strength", "fixture", "language",
        "ledger_key", "mutation_sweep", "outcome", "schema", "target",
    )) and all((old.get("build") or {}).get(field) == (current.get("build") or {}).get(field)
               for field in ("object_bytes", "object_sha256", "target"))


def retain_grade_provenance(row, old_row, old_receipt, current_receipt):
    """Keep immutable grade inputs when the cfg-specific object and result did not change."""
    if not reusable_receipt(old_receipt, current_receipt):
        return current_receipt
    for field in GRADE_LEDGER_FIELDS:
        if field in old_row:
            row[field] = old_row[field]
        else:
            row.pop(field, None)
    receipt = dict(old_receipt)
    # Reach can promote an already graded object without changing its grade provenance.
    receipt["coverage"] = row["coverage"]
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "local/c3-rust")
    args = parser.parse_args()
    registry = runpy.run_path(str(HERE / "build-object.py"))["FUNCTIONS"]
    old = json.loads(LEDGER.read_text())["entries"]
    c_entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    entries = {}
    reduced = {}

    for name in registry:
        raw_path = args.raw_dir / f"{name}.receipt.json"
        manifest_path = args.raw_dir / f"{name}.build.json"
        raw = json.loads(raw_path.read_text())
        if raw.get("outcome") != "accepted" or raw.get("function") != name:
            raise SystemExit(f"{raw_path}: not an accepted receipt for {name}")
        if raw.get("negative_control_case") is None:
            raise SystemExit(f"{raw_path}: accepted without a caught empty-body mutant")
        build = raw["candidate_build"]
        inputs = build["inputs"]
        coverage = old.get(name, {}).get("coverage", "candidate")
        branches = branch_coverage(raw)
        both, total = map(int, branches.split("/"))
        c_row = c_entries[name]
        row = {
            "archive": old.get(name, {}).get("archive", c_row.get("archive", "libnet80211.a")),
            "archive_sha256": raw["archive_sha256"],
            "branch_coverage": branches,
            "contract": old.get(name, {}).get(
                "contract", "Rust port at the retail C ABI; " + c_row["contract"]
            ),
            "coverage": coverage,
            "evidence": f"ledger/receipts/esp32c3-rust/{name}.json",
            "evidence_strength": "strong" if both == total else "partial",
            "language": "rust",
            "member": raw["member"],
            "object_bytes": build["object"]["bytes"],
            "object_sha256": build["object"]["sha256"],
            "offset": c_row.get("offset", 0),
            "rust_target": build["target"],
            "rust_toolchain_sha256": inputs["targets/esp32c3/rust/rust-toolchain.toml"],
            "rustc_vV": build["rustc_vV"],
            "section": raw["section"],
            "source": SOURCE,
            "source_sha256": inputs[SOURCE],
            "source_inputs_sha256": source_inputs_sha256(inputs),
            "cargo_lock_sha256": inputs["targets/esp32c3/rust/Cargo.lock"],
            "cargo_toml_sha256": inputs["targets/esp32c3/rust/Cargo.toml"],
        }
        if coverage == "whole":
            row["reach_receipt"] = old[name]["reach_receipt"]
        else:
            row["candidate_class"] = "oracle-only-no-hardware-reach"
        receipt = reduced_receipt(name, row, raw, sha256(manifest_path))
        old_receipt_path = RECEIPTS / f"{name}.json"
        if name in old and old_receipt_path.is_file():
            receipt = retain_grade_provenance(
                row, old[name], json.loads(old_receipt_path.read_text()), receipt
            )
        entries[name] = row
        reduced[name] = receipt

    LEDGER.write_text(json.dumps({"entries": entries, "language": "rust", "target": "esp32c3"}, indent=2) + "\n")
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    for name, receipt in reduced.items():
        (RECEIPTS / f"{name}.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(f"published {len(entries)} accepted Rust receipts")


if __name__ == "__main__":
    main()
