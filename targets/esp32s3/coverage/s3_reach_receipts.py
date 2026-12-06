#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Write S3 reach receipts (esp32s3-reach-receipt/1) from board coverage reports, and make those entries `whole`.

Input: one or more s3_coverage_report.py reports. Each comes from one coverage image and one workload, with the
image's .bin SHA-256 and a fixture-relative evidence path given per report as IMAGE_SHA256=EVIDENCE.
An entry becomes `whole` only if:
  * it is `strong` in ledger/esp32s3.json, and its source_sha256 is the one the ledger had at --compiled-at, the
    commit the coverage images were built from (build_phy.py and build_coex.py compile exactly the strong entries'
    sources of the ledger they run with), so the bytes graded are the bytes that ran, and
  * at least one report holds an accepted observation of it: our instrumented code ran, entered from a call site
    that the linked-caller audit verified (a call8/callx8 ending at the return address, inside a function of the
    image or the ROM).
Each receipt keeps at most three observations (distinct callers first). Callers are function names (input-section
names for code without a symbol). Entries the reports do not reach stay `candidate`.

    s3_reach_receipts.py --report R.json=IMAGE_SHA256=evidence/s3-reach-01/R.json ... --compiled-at COMMIT --date D

Linked is not reached: nothing here looks at what is linked, only at what ran.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCHEMA = "esp32s3-reach-receipt/1"
RECEIPTS = REPO / "tools/reach-receipts/esp32s3"
LEDGER = REPO / "ledger/esp32s3.json"
MAX_OBSERVATIONS = 3


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", action="append", required=True, metavar="REPORT=IMAGE_SHA256=EVIDENCE")
    parser.add_argument("--compiled-at", required=True, metavar="COMMIT",
                        help="the commit the coverage images were built from: build_phy.py and build_coex.py compile "
                             "exactly the ledger's sources there, so its ledger names the source bytes each image ran")
    parser.add_argument("--date", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        parser.error("--date YYYY-MM-DD")
    ledger = json.loads(LEDGER.read_text())
    entries = ledger["entries"]
    import subprocess
    then = json.loads(subprocess.run(["git", "-C", str(REPO), "show", f"{args.compiled_at}:ledger/esp32s3.json"],
                                     capture_output=True, text=True, check=True).stdout)["entries"]
    compiled = {key: e["source_sha256"] for key, e in then.items() if e["evidence_strength"] == "strong"}
    found = {}
    for item in args.report:
        path, image_sha, evidence = item.split("=", 2)
        if not re.fullmatch(r"[0-9a-f]{64}", image_sha) or not evidence.startswith("evidence/"):
            parser.error(f"--report {item}: IMAGE_SHA256 must be 64 hex digits and EVIDENCE start with evidence/")
        report = json.loads(Path(path).read_text())
        for key, row in report["reached"].items():
            for obs in row["observations"]:
                found.setdefault(key, []).append(dict(
                    method="coverage", image_sha256=image_sha,
                    caller=obs["caller"] if not obs["in_rom"] else obs["site"],
                    site=obs["site"], workload=report["workload"], result="reached; call site verified (call8/callx8)",
                    date=args.date, evidence=evidence))
    made, skipped = [], {}
    for key, observations in sorted(found.items()):
        entry = entries.get(key)
        if not entry or entry["evidence_strength"] != "strong":
            skipped[key] = "not strong"
            continue
        if compiled.get(key) != entry["source_sha256"]:
            skipped[key] = "the coverage image did not compile the ledger's source bytes"
            continue
        distinct, seen = [], set()
        for obs in observations:
            mark = (obs["caller"], obs["workload"])
            if mark not in seen:
                seen.add(mark)
                distinct.append(obs)
        receipt = {"schema": SCHEMA, "ledger_key": key,
                   "body": {k: entry[k] for k in ("archive", "archive_sha256", "member", "section", "offset")},
                   "source_sha256": entry["source_sha256"],
                   "observations": distinct[:MAX_OBSERVATIONS], "observations_total": len(distinct)}
        name = re.sub(r"[^A-Za-z0-9_.@+-]", "_", key) + ".json"
        if not args.dry_run:
            RECEIPTS.mkdir(parents=True, exist_ok=True)
            (RECEIPTS / name).write_text(json.dumps(receipt, indent=2) + "\n")
            entry["coverage"] = "whole"
            entry["reach_receipt"] = f"tools/reach-receipts/esp32s3/{name}"
        made.append(key)
    if not args.dry_run:
        LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
    print(f"whole: {len(made)}; skipped {len(skipped)}: " + ", ".join(f"{k} ({v})" for k, v in sorted(skipped.items())))


if __name__ == "__main__":
    main()
