#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier-1 check of the public grading receipts in ledger/receipts/{esp32c3,esp32s3}/.

Each ledger entry has exactly one reduced receipt (schema usu-grade-receipt/1; see ledger/README.md):
body identity, source hashes, oracle and engine identities, fixture digest, case count,
mutation-sweep counts, outcome, evidence strength and date; nothing else. This checks that

  * every C3 and S3 ledger entry has a receipt with its key and body identity, and no receipt is orphaned;
  * S3: the receipt's source_sha256 is the ledger's and the published file's bytes, and its
    closure hash is the ledger's and the published closure's (oracle/xtensa/oracle/bundle.py);
  * C3: the receipt's published_sha256 is the published source's bytes; a receipt without a raw
    grading receipt behind it says so (historical: true, receipt_unavailable) and has no grade fields;
  * receipts carry only the allowed fields (no retail bytes, disassembly, cases or survivor sites).

usage: tools/grade_receipts.py check [--no-closure]      (exit 1 on any problem)
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPTS = ROOT / "ledger" / "receipts"
SCHEMA = "usu-grade-receipt/1"
BODY = {"archive", "archive_sha256", "member", "section", "offset"}
TOP = {"schema", "target", "ledger_key", "body", "source", "oracle", "engines", "fixture", "mutation_sweep", "outcome",
       "evidence_strength", "branch_coverage", "coverage", "date", "historical", "receipt_unavailable"}
SOURCE = {"path", "kind", "sha256", "closure_sha256", "published_sha256"}
ORACLE = {"recorded_in_commit", "oracle_files_sha256", "family"}
ENGINES = {"used", "dual_engine", "identities"}
FIXTURE = {"digest", "case_set_sha256", "validated", "cases", "held", "unclassified_survivors"}
SWEEP = {"tried", "caught", "by_kind", "survivors", "unreviewed_survivors", "survivor_classes", "survivor_approval"}
GRADE_FIELDS = {"oracle", "engines", "fixture", "mutation_sweep", "outcome", "date"}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fname(key):
    return re.sub(r"[^A-Za-z0-9_.@+-]", "_", key) + ".json"


def shape(name, receipt):
    """Problems with the receipt's fields (only the allowed ones, of the allowed kinds)."""
    out = []
    for field, allowed in ((None, TOP), ("body", BODY), ("source", SOURCE), ("oracle", ORACLE), ("engines", ENGINES),
                           ("fixture", FIXTURE), ("mutation_sweep", SWEEP)):
        obj = receipt if field is None else receipt.get(field)
        if obj is None:
            continue
        if not isinstance(obj, dict):
            out.append(f"{name}: {field} is not an object")
            continue
        extra = set(obj) - allowed
        if extra:
            out.append(f"{name}: unexpected field(s) {sorted(extra)} in {field or 'receipt'}")
    ids = (receipt.get("engines") or {}).get("identities") or {}
    if any(not isinstance(v, (str, type(None))) or (isinstance(v, str) and len(v) > 80) for v in ids.values()):
        out.append(f"{name}: engine identities must be short strings")
    if receipt.get("schema") != SCHEMA:
        out.append(f"{name}: schema {receipt.get('schema')!r}")
    return out


def load_bundle():
    spec = importlib.util.spec_from_file_location("oracle_bundle", ROOT / "oracle/xtensa/oracle/bundle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(closure=True):
    problems = []
    bundle = load_bundle() if closure else None
    for target, ledger_file in (("esp32c3", "esp32c3.json"), ("esp32s3", "esp32s3.json")):
        entries = json.loads((ROOT / "ledger" / ledger_file).read_text())["entries"]
        folder = RECEIPTS / target
        wanted = {fname(k) for k in entries}
        for orphan in sorted({p.name for p in folder.glob("*.json")} - wanted):
            problems.append(f"{target}/{orphan}: no ledger entry")
        for key, row in entries.items():
            path = folder / fname(key)
            name = f"{target}/{path.name}"
            if not path.is_file():
                problems.append(f"{name}: missing receipt for ledger entry {key}")
                continue
            r = json.loads(path.read_text())
            problems += shape(name, r)
            if r.get("ledger_key") != key:
                problems.append(f"{name}: ledger_key {r.get('ledger_key')!r}")
            body = r.get("body") or {}
            for f in ("member", "section", "offset"):
                if body.get(f) != row.get(f):
                    problems.append(f"{name}: body {f} {body.get(f)!r} != ledger {row.get(f)!r}")
            if row.get("archive_sha256") and body.get("archive_sha256") != row["archive_sha256"]:
                problems.append(f"{name}: body archive_sha256 differs from the ledger")
            src = r.get("source") or {}
            published = ROOT / src.get("path", "")
            if not src.get("path") or not published.is_file():
                problems.append(f"{name}: source {src.get('path')!r} is not in the tree")
                continue
            ledger_src = row["source"].split(":", 1)[-1] if row["source"].startswith("coordinator-smoke:") else row["source"]
            if ledger_src != src["path"]:
                problems.append(f"{name}: source path {src['path']} != ledger {ledger_src}")
            if target == "esp32s3":
                if not (src.get("sha256") == row.get("source_sha256") == sha(published)):
                    problems.append(f"{name}: source_sha256 does not bind the published bytes")
                if closure and row.get("source_closure_sha256") and not (
                        src.get("closure_sha256") == row["source_closure_sha256"] == bundle.closure_sha256(published)):
                    problems.append(f"{name}: source_closure_sha256 does not bind the published closure")
                if r.get("historical") or not r.get("outcome"):
                    problems.append(f"{name}: an S3 receipt must come from its raw receipt")
            else:
                if src.get("published_sha256") != sha(published):
                    problems.append(f"{name}: published_sha256 does not match {src['path']}")
                if not HEX64.match(src.get("sha256") or ""):
                    problems.append(f"{name}: source sha256 missing")
                if r.get("historical"):
                    if not r.get("receipt_unavailable"):
                        problems.append(f"{name}: historical receipt without receipt_unavailable")
                    if GRADE_FIELDS & set(r):
                        problems.append(f"{name}: historical receipt carries grade fields {sorted(GRADE_FIELDS & set(r))}")
                elif r.get("outcome") != "accepted" or not (r.get("oracle") or {}).get("oracle_files_sha256"):
                    problems.append(f"{name}: a non-historical receipt needs an accepted outcome and its oracle identity")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("check",))
    ap.add_argument("--no-closure", action="store_true", help="skip the S3 closure hashes (needs git)")
    a = ap.parse_args(argv)
    problems = check(closure=not a.no_closure)
    for p in problems[:60]:
        print(p)
    counts = {}
    for target in ("esp32c3", "esp32s3"):
        rs = [json.loads(p.read_text()) for p in (RECEIPTS / target).glob("*.json")]
        counts[target] = (len(rs), sum(bool(r.get("historical")) for r in rs))
    print(f"grade receipts: C3 {counts['esp32c3'][0]} ({counts['esp32c3'][0] - counts['esp32c3'][1]} from a raw receipt, "
          f"{counts['esp32c3'][1]} historical), S3 {counts['esp32s3'][0]}; {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
