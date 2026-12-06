#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Regenerate the EFR32MG21 grading receipts from the pinned mutation sweep.

A receipt's `oracle.oracle_files_sha256` says which oracle files produced its
measurements.  This tool is the only writer of that digest: it reruns the
sweep of every receipt body with the files in this tree, checks that the files
did not change while it ran, and writes the measured fields and the digest
together.  A measurement that no longer matches its receipt is reported and
nothing is written, because a changed survivor set needs its review records
revisited first.  Name such a body with --accept-drift once that is done: its
counts are then rewritten from the sweep and the verdict registry.  A body
never changes strength here; promotion and demotion stay explicit edits.

usage: SIMPLICITY_SDK_PATH=<pinned SDK> tools/efr32_receipts.py [--jobs N]
           [--survivors-dir DIR] [--record FILE] [--accept-drift SYMBOL ...]

Put --survivors-dir and --record under ignored local/: they hold exact
mutation positions and timings.
"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

from grade_receipts import survivor_positions_sha256

ROOT = Path(__file__).resolve().parent.parent
RECEIPTS = ROOT / "ledger/receipts/efr32mg21"
VERDICTS = ROOT / "ledger/efr32mg21-survivor-verdicts.json"
MEASURED = ("tried", "caught", "survivors", "survivor_positions_sha256")


def oracle_files_sha256(root=ROOT):
    """Digest of the lines "PATH SHA256" for oracle/armv8m/*.py, sorted by path."""
    files = sorted((root / "oracle/armv8m").glob("*.py"))
    manifest = "".join(f"{path.relative_to(root).as_posix()} {hashlib.sha256(path.read_bytes()).hexdigest()}\n"
                       for path in files)
    return hashlib.sha256(manifest.encode()).hexdigest()


def drift(receipt, report):
    """Name the measurements in a sweep report that differ from the receipt."""
    found = []
    if report.get("empty_body_rejected") is not True:
        found.append("empty-body negative control")
    if report["cases"] != receipt["fixture"]["cases"]:
        found.append("cases")
    if report["branch_coverage"] != receipt["branch_coverage"]:
        found.append("branch_coverage")
    found += [key for key in MEASURED if report["mutations"][key] != receipt["mutation_sweep"][key]]
    return found


def regenerated(receipt, report, digest, *, survivors=None, upheld=()):
    """Return the receipt rebound to a sweep.

    The sweep must reproduce the receipt unless `survivors` gives the exact
    (byte offset, bit) positions of an accepted new measurement.  The review
    counts then follow from the `upheld` registry rows of the body.
    """
    found = drift(receipt, report)
    if found and (survivors is None or "empty-body negative control" in found):
        raise ValueError("sweep disagrees with the receipt: " + ", ".join(found))
    result = json.loads(json.dumps(receipt))
    if found:
        survivors = set(survivors)
        if (len(survivors) != report["mutations"]["survivors"]
                or survivor_positions_sha256(survivors) != report["mutations"]["survivor_positions_sha256"]):
            raise ValueError("the survivor list does not match the sweep report")
        rules = {(offset, bit): rule for offset, bit, rule, _ in upheld}
        if stale := sorted(set(rules) - survivors):
            raise ValueError(f"upheld verdicts at positions that no longer survive: {stale}")
        unreviewed = len(survivors) - len(rules)
        if bool(unreviewed) is not result["fixture"]["held"]:
            raise ValueError("the new measurement would change the body's strength")
        sweep = result["mutation_sweep"]
        sweep["unreviewed_survivors"] = result["fixture"]["unclassified_survivors"] = unreviewed
        if rules:
            sweep["survivors_reviewed"].update(count=len(rules), rules=dict(sorted(Counter(rules.values()).items())))
    result["oracle"]["oracle_files_sha256"] = digest
    result["engines"]["identities"]["unicorn"] = report["engine"]
    result["fixture"]["cases"] = report["cases"]
    result["branch_coverage"] = report["branch_coverage"]
    result["mutation_sweep"].update({key: report["mutations"][key] for key in MEASURED})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sdk", default=os.environ.get("SIMPLICITY_SDK_PATH"),
                        help="pinned Simplicity SDK checkout (or SIMPLICITY_SDK_PATH)")
    parser.add_argument("--jobs", type=int, default=4, help="bodies to sweep concurrently")
    parser.add_argument("--survivors-dir", type=Path, help="write private mutation positions per body")
    parser.add_argument("--record", type=Path, help="write the private sweep record (reports and timings)")
    parser.add_argument("--accept-drift", nargs="+", default=(), metavar="SYMBOL",
                        help="bodies whose changed measurement was reviewed (needs --survivors-dir)")
    args = parser.parse_args()
    if not args.sdk:
        parser.error("provide --sdk or set SIMPLICITY_SDK_PATH")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if args.accept_drift and not args.survivors_dir:
        parser.error("--accept-drift needs the exact positions from --survivors-dir")

    sys.path.insert(0, str(ROOT))
    from oracle.armv8m.__main__ import grade_accessors
    from oracle.armv8m.objects import archives

    paths = sorted(RECEIPTS.glob("*.json"))
    before = oracle_files_sha256()
    batch = grade_accessors(archives(args.sdk), [path.stem for path in paths], args.survivors_dir, args.jobs)
    if oracle_files_sha256() != before:
        raise SystemExit("the oracle files changed during the sweep; nothing written")
    if args.record:
        args.record.write_text(json.dumps({"oracle_files_sha256": before, "bodies": batch}, indent=2) + "\n")

    upheld = json.loads(VERDICTS.read_text())["upheld"]
    updates, problems = {}, []
    for path in paths:
        survivors = None
        if path.stem in args.accept_drift:
            listed = json.loads((args.survivors_dir / f"{path.stem}.json").read_text())
            survivors = [(site["byte_offset"], site["bit"]) for site in listed]
        try:
            updates[path] = regenerated(json.loads(path.read_text()), batch[path.stem]["report"], before,
                                        survivors=survivors, upheld=upheld.get(path.stem, ()))
        except ValueError as error:
            problems.append(f"{path.stem}: {error}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        raise SystemExit(f"{len(problems)} receipt(s) need review before regeneration; nothing written")
    for path, receipt in updates.items():
        path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"efr32_receipts: {len(updates)} receipts regenerated from the sweep; oracle_files_sha256 {before}")


if __name__ == "__main__":
    main()
