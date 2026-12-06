#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a raw S3 verify.py receipt to the public grading receipt (schema usu-grade-receipt/1).

The public receipt (ledger/receipts/esp32s3/NAME.json, checked by tools/grade_receipts.py) keeps only
deterministic, privacy-safe fields: body identity, source hashes, oracle and engine identities,
fixture digest, case count, mutation-sweep counts, outcome, strength and date.  It never carries
retail observation bytes, disassembly, case inputs or outputs, or survivor sites.

Run it where the case pools are present (the fixture digest and the case-set hash need the cases),
after `ledger.py record` has made the entry: strength and branch coverage are the ledger's.

  oracle.fixture.digest            validations.fixture_digest(spec, cases): the fixture as graded
  oracle.fixture.case_set_sha256   SHA-256 of the compact JSON of canonical(cases) (below).
                                   (Receipts recorded before this tool used an unrecorded encoding; the
                                   value is an identity of the case set, compared only with itself.)
  oracle.oracle_files_sha256       SHA-256 of the lines "PATH SHA256\\n" of the receipt's oracle_files, sorted
  oracle.recorded_in_commit        the commit of this tree the grade ran on (--commit)
  fixture.result_basis             for a void body, what the void decision rests on: "callers-discard" with the
                                   caller-scan counts, or "declared-void"

Usage: receipt.py NAME --raw RAW.json --commit SHA [--date YYYY-MM-DD] [--out DIR]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path

from . import layout, ledger, validations

SCHEMA = "usu-grade-receipt/1"
OUT = layout.REPO / "ledger" / "receipts" / "esp32s3"


def canonical(value):
    """A JSON-ready form of a case: bytes as hex, tuples as lists, each dict as a list of [repr(key), value]
    pairs sorted by repr(key) (case dicts mix integer and string keys)."""
    if isinstance(value, (bytes, bytearray)):
        return value.hex()
    if isinstance(value, dict):
        return sorted([repr(key), canonical(item)] for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return [canonical(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f"case value of type {type(value).__name__}")


def case_set_sha256(cases):
    return hashlib.sha256(json.dumps(canonical(cases), separators=(",", ":")).encode()).hexdigest()


def oracle_files_sha256(files):
    return hashlib.sha256("".join(f"{path} {digest}\n" for path, digest in sorted(files.items())).encode()).hexdigest()


def result_basis(evidence):
    """The void decision's evidence, reduced to its counts (no caller names or addresses)."""
    keep = ("basis", "calls", "callers_reading_a10", "address_taken")
    return {key: evidence[key] for key in keep if key in evidence}


def identities(emulator):
    """'xtemu sha256:X; ucxt sha256:Y; libunicorn.so.2 sha256:Z; BUILD_INFO sha256:W (commit C, cc V)' -> dict."""
    out = {}
    for part in (emulator or "").split(";"):
        found = re.fullmatch(r"\s*(\S+) sha256:([0-9a-f]+)(.*)", part)
        if found:
            out[found.group(1)] = (found.group(2) + found.group(3)).strip()
    return out


def reduce(name, raw, entry, spec, cases, commit, date):
    sweep = raw["mutation_sweep"]
    held = ledger.is_held_receipt(raw)
    unclassified = sum(1 for row in sweep["survivors"] if "class" not in row) if held else 0
    return {
        "body": {key: raw[key] for key in ("archive", "archive_sha256", "member", "offset", "section")},
        "branch_coverage": entry["branch_coverage"],
        "date": date,
        "engines": {"dual_engine": raw["dual_engine"], "identities": identities(raw.get("emulator")), "used": raw["engines"]},
        "evidence_strength": entry["evidence_strength"],
        "fixture": {"case_set_sha256": case_set_sha256(cases), "cases": raw["cases"],
                    "digest": validations.fixture_digest(spec, cases), "held": held,
                    "unclassified_survivors": unclassified, "validated": bool(raw.get("fixture_validated")),
                    **({"result_basis": result_basis(raw["result_evidence"])} if raw.get("result_evidence") else {})},
        "historical": False,
        "ledger_key": name,
        "mutation_sweep": {"by_kind": sweep["by_kind"], "caught": sweep["caught"],
                           "survivor_approval": sweep["survivor_approval"], "survivor_classes": sweep["survivor_classes"],
                           "survivors": len(sweep["survivors"]), "tried": sweep["tried"],
                           "unreviewed_survivors": sweep.get("unreviewed_survivors", 0)},
        "oracle": {"family": raw["family"], "oracle_files_sha256": oracle_files_sha256(raw["oracle_files"]),
                   "recorded_in_commit": commit},
        "outcome": raw["outcome"],
        "schema": SCHEMA,
        "source": {"closure_sha256": raw["source_closure_sha256"], "kind": entry["source_kind"],
                   "path": ledger.source_path(entry), "sha256": raw["source_sha256"]},
        "target": "ESP32-S3 ESP-IDF v6.1.1",
    }


def main():
    from .targets import lookup
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    raw = json.loads(args.raw.read_text())
    if raw["function"] != args.name:
        raise SystemExit("the raw receipt is for another function")
    entry = ledger.load()["entries"][args.name]
    if entry["source_sha256"] != raw["source_sha256"]:
        raise SystemExit("the ledger entry was not made from this receipt (source_sha256 differs)")
    spec = lookup(args.name, ledger.is_held_receipt(raw))
    cases = list(spec.cases())
    if len(cases) != raw["cases"]:
        raise SystemExit(f"the fixture now has {len(cases)} cases, the receipt {raw['cases']}: grade it again")
    out = reduce(args.name, raw, entry, spec, cases, args.commit, args.date)
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / (re.sub(r"[^A-Za-z0-9_.@+-]", "_", args.name) + ".json")
    path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"{args.name}: {path}")


if __name__ == "__main__":
    main()
