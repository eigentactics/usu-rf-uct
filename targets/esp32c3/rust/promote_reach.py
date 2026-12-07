#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Promote Rust ports a published caller audit shows reached on a board.

Reads one reduced public link audit (schema c3-rust-link-audit/1, under evidence/) whose paired
run passed, and for every port with an attributed `observed_caller`:

  * writes tools/reach-receipts/esp32c3-rust/<port>.json (schema c3-rust-reach-receipt/1), keeping
    an existing receipt's earlier observations of the same graded object and appending this one
    (newest last, at most three); observations of a since-changed object are dropped;
  * marks a `candidate` Rust ledger entry `whole`, pointing `reach_receipt` at that receipt and
    dropping its `candidate_class`, and sets the same `coverage` in its reduced grade receipt
    (ledger/receipts/esp32c3-rust/<port>.json), which otherwise stays byte-for-byte unchanged.

The audit's object hash must equal the ledger's, so a receipt never binds a port whose graded
object has since changed. Nothing else in the ledger changes. Run tools/grade_receipts.py check
afterwards.

    python3 -B targets/esp32c3/rust/promote_reach.py evidence/c3-rust-21/link-audit.json --date 2026-12-06
"""

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "ledger/esp32c3-rust.json"
RECEIPTS = ROOT / "tools/reach-receipts/esp32c3-rust"
GRADES = ROOT / "ledger/receipts/esp32c3-rust"
SCHEMA = "c3-rust-reach-receipt/1"
BODY = ("archive", "archive_sha256", "member", "section", "offset")
MAX_OBSERVATIONS = 3


def fname(key):
    return re.sub(r"[^A-Za-z0-9_.@+-]", "_", key) + ".json"


def observed_object(root, observation, key):
    """The graded object hash an earlier observation's link audit recorded for KEY (None if absent).

    An observation of a since-changed object no longer says anything about the shipped port, so a
    re-earned receipt keeps only observations of the current object."""
    path = root / observation["evidence"]
    if not path.is_file():
        return None
    return ((json.loads(path.read_text()).get("functions") or {}).get(key) or {}).get("object_sha256")


def promote(audit_path, date, ledger_path=LEDGER, receipts=RECEIPTS, root=ROOT, grades=GRADES):
    audit_path = Path(audit_path)
    rel = audit_path.resolve().relative_to(Path(root).resolve()).as_posix()
    if not rel.startswith("evidence/"):
        raise ValueError("the link audit must be published under evidence/")
    audit = json.loads(audit_path.read_text())
    if audit.get("schema") != "c3-rust-link-audit/1":
        raise ValueError("not a c3-rust-link-audit/1 file")
    if any((audit.get("outcomes") or {}).get(role) != "pass" for role in ("retail", "source")):
        raise ValueError("the paired run did not pass")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise ValueError("date must be YYYY-MM-DD")
    ledger = json.loads(Path(ledger_path).read_text())
    entries = ledger["entries"]
    promoted, observed = [], []
    for key, function in sorted(audit["functions"].items()):
        if not function.get("observed_caller"):
            continue
        row = entries[key]
        if function.get("object_sha256") != row["object_sha256"]:
            raise ValueError(f"{key}: audit object hash differs from the ledger")
        if function.get("member") != row["member"]:
            raise ValueError(f"{key}: audit member differs from the ledger")
        receipt_path = Path(receipts) / fname(key)
        observation = {
            "method": "trace",
            "image_sha256": audit["application_sha256"],
            "caller": function["observed_caller"],
            "site": function["call_address"],
            "workload": audit["workload"],
            "result": "pass",
            "date": date,
            "evidence": rel,
        }
        previous = []
        if receipt_path.is_file():
            previous = [o for o in json.loads(receipt_path.read_text())["observations"]
                        if o["evidence"] != rel and observed_object(Path(root), o, key) == row["object_sha256"]]
        observations = (previous + [observation])[-MAX_OBSERVATIONS:]
        receipt = {
            "schema": SCHEMA,
            "ledger_key": key,
            "body": {field: row[field] for field in BODY},
            "observations": observations,
            "observations_total": len(observations),
        }
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        observed.append(key)
        if row["coverage"] != "whole":
            row["coverage"] = "whole"
            row.pop("candidate_class", None)
            row["reach_receipt"] = f"tools/reach-receipts/esp32c3-rust/{fname(key)}"
            promoted.append(key)
            grade_path = Path(grades) / fname(key)
            grade = json.loads(grade_path.read_text())
            grade["coverage"] = "whole"
            grade_path.write_text(json.dumps(grade, indent=2) + "\n")
    Path(ledger_path).write_text(json.dumps(ledger, indent=2) + "\n")
    return promoted, observed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    promoted, observed = promote(args.audit, args.date)
    print(f"{len(observed)} reached ports recorded; {len(promoted)} promoted to whole")
    for key in promoted:
        print(f"  whole {key}")


if __name__ == "__main__":
    main()
