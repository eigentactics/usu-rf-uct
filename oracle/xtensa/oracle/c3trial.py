#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Grade the C3 reconstruction of each same-named target, unchanged, on the S3 oracle.

../phy-map/phy_map.json names the C3 source of every S3 body that has a C3 counterpart.  This
copies that file (and the header directory beside it) into a scratch directory and grades it as a
candidate, unchanged except for `#define`s that give a static in an unnamed S3 section its S3 alias
(the target's `c3_names`).  It records nothing in the ledger or the attempt log: an accepted C3 source is a lead
for the S3 campaign, and a rejected one is a first difference between the chips.  With --validate an
accepted source is recorded as a validation of the fixture it passed (validations.py).

Usage: c3trial.py --family coexist [--json FILE]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import functools
import json
import os
import re
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import layout, ledger, mutants, survey, validations, verify
from .families import c3_mutants
from .targets import TARGETS


def trial(name, record=()):
    """`record`: functions whose whole receipt is returned, for the attempt log."""
    spec = TARGETS[name]
    row = _survey(spec.archive).get(name, {})
    source = row.get("c3_source")
    result = dict(function=name, c3_class=row.get("c3_class"), c3_source=source)
    if not source or not (layout.REPO / source).is_file():
        return dict(result, outcome="no C3 source"), None
    path = layout.REPO / source
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        # the only edits are names: statics the stripped S3 member reaches by section get their S3 alias, and a
        # function the phy-map pairs under another name on the two chips gets its S3 name
        text = path.read_text()
        renames = {old: (new, "static alias") for old, new in spec.c3_names.items()}
        renames.update({c3: pair for c3, pair in _pairs(spec.archive).items() if re.search(rf"\b{re.escape(c3)}\b", text)})
        defines = "".join(f"#define {old} {new}\n" for old, (new, _) in sorted(renames.items()))
        (work / "candidate.c").write_text(defines + text)
        for item in path.parent.iterdir():
            if item.is_dir():
                shutil.copytree(item, work / item.name)
        code, receipt = verify.run(name, work / "candidate.c")
        wrong = {}
        if code == 0 and renames:                 # an adapted source counts only if its wrong-C mutants are rejected
            for label, edits in c3_mutants.MUTANTS.get(name, {}).items():
                (work / "candidate.c").write_text(defines + mutants.mutate(text, edits, label))
                wrong[label] = verify.run(name, work / "candidate.c")[1]["outcome"]
    detail = mutants.describe(receipt) if code else None
    if code in (20, 21):
        detail = str(receipt.get("diagnostic")).strip().splitlines()[0][-160:]
    keep = {key: receipt.get(key) for key in ("outcome", "source_sha256", "engines", "dual_engine")}
    keep["substitutions"] = [f"{old} -> {new} ({origin})" for old, (new, origin) in sorted(renames.items())]
    keep["wrong_c"] = wrong
    if name in record:
        keep["receipt"] = receipt
    return dict(result, outcome=receipt["outcome"], detail=detail, substitutions=keep["substitutions"], adapted_mutants=wrong), keep


def _pairs(archive):
    """{C3 name: (S3 name, "renamed pair" or "version pair")} for functions the phy-map pairs under
    different names on the two chips.  Both are used for names only (integrator decision, 2026-12-04)."""
    path = layout.REPO / "targets" / "esp32s3" / "phy-map" / "phy_map.json"
    if archive not in _PAIRS:
        row = json.loads(path.read_text())["archives"].get(archive, {}) if path.is_file() else {}
        pairs = {c3: (s3, "version pair") for s3, c3 in row.get("version_pairs", {}).items() if c3 != s3}
        pairs.update({c3: (s3, "renamed pair") for s3, c3 in row.get("renamed_pairs", {}).items() if c3 != s3})
        _PAIRS[archive] = pairs
    return _PAIRS[archive]


_PAIRS = {}


_SURVEYS = {}


def _survey(archive):
    if archive not in _SURVEYS:
        _SURVEYS[archive] = {row["name"]: row for row in survey.survey(archive)}
    return _SURVEYS[archive]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--family", action="append", required=True)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--validate", action="store_true",
                        help="record each accepted source in fixture-validations.json (a fixture fact, not a ledger entry)")
    parser.add_argument("--record", nargs="+", default=[], metavar="NAME",
                        help="append the grade of these functions' C3 sources to s3-attempts.jsonl (cohort c3-source); needs --evidence")
    parser.add_argument("--evidence", type=Path, help="evidence directory: the recorded receipts go to DIR/c3-graded/")
    args = parser.parse_args()
    if args.record and not args.evidence:
        parser.error("--record needs --evidence")
    names = [name for name, spec in TARGETS.items() if spec.family in args.family]
    rows, counts, book = [], {}, validations.load()
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for name, (row, receipt) in zip(names, pool.map(functools.partial(trial, record=tuple(args.record)), names)):
            rows.append(row)
            counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1
            if receipt and "receipt" in receipt:            # the grade belongs to the fixture whatever wrote the source
                target = args.evidence.resolve() / "c3-graded" / f"{name}.json"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(receipt["receipt"], indent=1, default=verify._receipt_json) + "\n")
                where = target.relative_to(layout.REPO)
                ledger.append_attempt(ledger.attempt_row(receipt["receipt"], f"{args.evidence.resolve().name}/c3/{name}",
                                                         f"C3 reconstruction ({row['c3_source']})", where, "c3-source"))
            if args.validate and row["outcome"] == "accepted":
                spec = TARGETS[name]
                adapted = bool(receipt["substitutions"])
                wrong = receipt["wrong_c"]
                if adapted and (len(wrong) < 2 or any(outcome == "accepted" for outcome in wrong.values())):
                    row["validation"] = ("not counted: an adapted source needs at least two wrong-C mutants, all rejected "
                                         f"(families/c3_mutants.py has {len(wrong)}"
                                         + (", accepted: " + ", ".join(k for k, v in wrong.items() if v == "accepted") if wrong else "") + ")")
                else:
                    validations.record(book, spec, list(spec.cases()), "c3-adapted" if adapted else "c3-unchanged",
                                       row["c3_source"], receipt, receipt["substitutions"])
            print(f"{name:34s} {row['c3_class'] or '-':18s} {row['outcome']:18s} {(row.get('detail') or row.get('validation') or '')[:150]}")
    if args.validate:
        validations.save(book)
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1) + "\n")
    print(dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
