#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Record again the fixture validations a fixture change left stale, each by the method that first recorded it.

A validation record (fixture-validations.json) is bound to the fixture digest (validations.fixture_digest), so a
change to a fixture (its cases, its declaration, its callee kinds) leaves every earlier record of it stale: the
fixture counts as unvalidated until a known-correct source passes it again.  For each target with records but none
for its current digest, this repeats each record's own method under the current fixture and records only what passes:
  c3-unchanged, c3-adapted   c3trial.trial (the C3 source, its renames; an adapted source also needs its wrong-C
                             mutants rejected, as c3trial --validate requires)
  coordinator-smoke          the smoke source accepted and every wrong-C mutant of mutants.py rejected (pilot.py)
  graded-source              graded_validation.validate (the hash-bound graded source and the mechanical mutants)
Nothing is recorded for a method that fails; the report lists it, and that fixture stays unvalidated.

Usage: revalidate.py [NAME ...] [--archive libphy.a] [--jobs N] [--json FILE] [--record]
"""
if __package__ in (None, ""):
    import sys
    from pathlib import Path
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _here]
    sys.path.insert(0, str(_here.parent))
    __package__ = "oracle"

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import c3trial, graded_validation, layout, mutants, validations
from .targets import TARGETS

REJECTED = ("behavior_failure", "compile_failure", "link_failure")


def stale(archive=None, names=None):
    """{name: [stale rows]} for targets whose records are all for another digest."""
    book = validations.load()["validations"]
    out = {}
    for name, rows in sorted(book.items()):
        spec = TARGETS.get(name)
        if spec is None or (archive and spec.archive != archive) or (names and name not in names):
            continue
        if validations.status(spec)[0]:
            continue
        out[name] = rows
    return out


def again(job):
    """(name, kind, source, result dict) for one stale row; result has outcome, passed, receipt or detail."""
    name, row = job
    kind, source = row["kind"], row["source"]
    try:
        if kind in ("c3-unchanged", "c3-adapted"):
            result, receipt = c3trial.trial(name)
            adapted = bool(receipt and receipt.get("substitutions"))
            wrong = (receipt or {}).get("wrong_c", {})
            passed = result["outcome"] == "accepted" and (not adapted or (len(wrong) >= 2 and all(v != "accepted" for v in wrong.values())))
            c3 = result.get("c3_source") or ""
            c3 = "targets/esp32c3/" + c3 if c3.startswith("baseline/") else c3
            return name, ("c3-adapted" if adapted else "c3-unchanged"), c3, dict(
                outcome=result["outcome"], passed=passed, receipt=receipt if passed else None,
                substitutions=(receipt or {}).get("substitutions"), detail=result.get("detail"))
        if kind == "coordinator-smoke":
            result = mutants.run(name)
            holes = [label for label, r in result["mutants"].items() if r["outcome"] not in REJECTED]
            passed = result["outcome"] == "accepted" and not holes
            receipt = None
            if passed:
                from . import verify
                _, receipt = verify.run(name, TARGETS[name].smoke)
            return name, kind, source, dict(outcome=result["outcome"], passed=passed, receipt=receipt, holes=holes,
                                            detail=result.get("detail"))
        if kind == "graded-source":
            result = graded_validation.validate(name, layout.REPO / source)
            return name, kind, source, dict(outcome=result["base"], passed=result["passed"], result=result,
                                            holes=result["holes"])
        return name, kind, source, dict(outcome="unknown kind", passed=False)
    except (ValueError, KeyError, OSError) as exc:
        return name, kind, source, dict(outcome="error", passed=False, detail=f"{type(exc).__name__}: {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--archive")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    todo = stale(args.archive, set(args.names) or None)
    jobs = [(name, row) for name, rows in todo.items() for row in rows]
    print(f"{len(todo)} fixtures with stale records only, {len(jobs)} records to repeat")
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(again, jobs))
    book = validations.load()
    report = []
    for name, kind, source, result in results:
        spec = TARGETS[name]
        if args.record and result["passed"]:
            if kind == "graded-source":
                graded_validation.record(book, result["result"])
            else:
                validations.record(book, spec, list(spec.cases()), kind, source, result["receipt"], result.get("substitutions"))
        report.append(dict(function=name, kind=kind, source=str(source), outcome=result["outcome"], passed=result["passed"],
                           holes=result.get("holes"), detail=(result.get("detail") or "")[:300] if not result["passed"] else None))
        print(f"{name:34s} {kind:18s} {result['outcome']:18s} {'PASSED' if result['passed'] else 'NOT passed'}")
    if args.record:
        validations.save(book)
    revalidated = sum(1 for name in todo if validations.status(TARGETS[name], path=None)[0]) if args.record else None
    print(f"passed {sum(r['passed'] for r in report)} of {len(report)} records" +
          (f"; {revalidated} of {len(todo)} fixtures validated again" if args.record else ""))
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
