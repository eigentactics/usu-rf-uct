#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run a pilot over one or more fixture families and keep the evidence.

For every target of the families: preflight on the pinned retail body; for those with coordinator
smoke source: grade it, then grade its wrong-C mutants.  Writes under --evidence:
  survey-<archive>.json        survey.py rows of the families' archives
  preflight/<name>.json        preflight receipts
  graded/<name>.json           receipts of the graded smoke sources
  mutants.json                 one row per wrong-C mutant
  summary.json                 the counts and the time split (build, oracle, wall)
With --record, accepted smoke sources are entered in s3-replacements.json and every grade in
s3-attempts.jsonl, labelled as coordinator smoke.

Usage: pilot.py --evidence DIR --family coexist [--family phy_demo] [--jobs N] [--record]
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
import os
import platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic

from . import engines, layout, ledger, mutants, survey, survivors, validations, verify
from .targets import TARGETS


def _preflight(name):
    return name, verify.run(name)


def _grade(name):
    return name, verify.run(name, TARGETS[name].smoke)


def _mutants(name):
    return mutants.run(name)


def dump(path, value):
    path.write_text(json.dumps(value, indent=1, default=verify._receipt_json) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--family", action="append", required=True)
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--only", action="append", help="only these functions of the families")
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    for sub in ("preflight", "graded"):
        (evidence / sub).mkdir(parents=True, exist_ok=True)
    names = [name for name, spec in TARGETS.items() if spec.family in args.family and (not args.only or name in args.only)]
    smoke = [name for name in names if TARGETS[name].smoke]
    started = monotonic()
    archives = sorted({TARGETS[name].archive for name in names})
    surveyed = {}
    for archive in archives:
        surveyed[archive] = rows = survey.survey(archive)
        dump(evidence / f"survey-{archive}.json", rows)
    summary = dict(families=args.family, host=platform.node(), engines=[e.name for e in engines.select()[0]],
                   dual_engine=engines.select()[1],
                   surveyed={archive: dict(bodies=len(rows), fp=sum(bool(r["fp"]) for r in rows),
                                           entry_state=sum(bool(r["entry_state"]) for r in rows),
                                           special_registers=sum(bool(r["special_registers"]) for r in rows),
                                           unmodelled=sum(bool(r["unmodelled"]) for r in rows)) for archive, rows in surveyed.items()})
    build_seconds = grade_seconds = 0.0
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        preflights = dict(pool.map(_preflight, names))
        # a smoke source is graded only under a fixture that passes its own preflight: one held by unclassified
        # survivors is not ready, and a grade under it would be an infrastructure failure, not a verdict
        smoke_held = [name for name in smoke if preflights[name][0] != 0]
        smoke = [name for name in smoke if preflights[name][0] == 0]
        graded = dict(pool.map(_grade, smoke))
        wrong = list(pool.map(_mutants, [name for name in smoke if mutants.mutants_of(name)]))
    book_v = validations.load()
    holes = {result["function"] for result in wrong for row in result["mutants"].values() if row["outcome"] == "accepted"}
    for name, (code, receipt) in graded.items():       # accepted coordinator smoke C validates the fixture it passed,
        if code == 0 and name not in holes:            # unless the same fixture accepts one of its wrong-C mutants
            spec = TARGETS[name]
            validations.record(book_v, spec, list(spec.cases()), "coordinator-smoke",
                               Path(spec.smoke).resolve().relative_to(layout.REPO), receipt)
    if any(code == 0 for code, _ in graded.values()):
        validations.save(book_v)
    for name, (code, receipt) in list(preflights.items()) + list(graded.items()):
        receipt["fixture_validated"], receipt["fixture_validation"] = validations.status(TARGETS[name])
    passed, branchy, sweep = [], [], dict(tried=0, caught=0, survivors=0, equivalent=0, outside_domain=0, approval_pending=0,
                                          unclassified=0, by_kind={})
    held, pending_bodies = {}, []
    for name, (code, receipt) in preflights.items():
        dump(evidence / "preflight" / f"{name}.json", receipt)
        build_seconds += receipt.get("build_seconds", 0)
        grade_seconds += receipt.get("grade_seconds", 0)
        swept = receipt.get("mutation_sweep") or {}
        for kind, row in (swept.get("by_kind") or {}).items():
            total = sweep["by_kind"].setdefault(kind, dict(tried=0, caught=0, survivors=0, unclassified=0))
            for key in ("tried", "caught", "survivors"):
                total[key] += row[key]
        for row in swept.get("survivors", ()):
            if "class" not in row:
                sweep["by_kind"][row["kind"]]["unclassified"] += 1
        if swept.get("unreviewed_survivors"):
            held[name] = swept["unreviewed_survivors"]
            sweep["unclassified"] += swept["unreviewed_survivors"]
        if code == 0 and swept.get("survivor_approval") == "pending":
            pending_bodies.append(name)
        if code == 0:
            passed.append(name)
            if receipt["branch_outcomes"]:
                branchy.append(name)
            row = receipt["mutation_sweep"]
            sweep["tried"] += row["tried"]
            sweep["caught"] += row["caught"]
            sweep["survivors"] += len(row["survivors"])
            sweep["equivalent"] += row["survivor_classes"]["equivalent"]
            sweep["outside_domain"] += row["survivor_classes"]["outside-domain"]
            sweep["approval_pending"] += sum(survivor["approval"] == "pending" for survivor in row["survivors"])
    # classified survivors by the rule their argument cites; R4-loop (the loop/loopnez clause) apart from R4
    sweep["by_rule"] = {rule: dict(survivors=total, approval_pending=waiting)
                        for rule, (total, waiting) in survivors.rule_counts([receipt for _, receipt in preflights.values()]).items()}
    accepted = []
    for name, (code, receipt) in graded.items():
        dump(evidence / "graded" / f"{name}.json", receipt)
        build_seconds += receipt.get("build_seconds", 0)
        grade_seconds += receipt.get("grade_seconds", 0)
        if code == 0:
            accepted.append(name)
    rows = [dict(function=result["function"], mutant=label, **row) for result in wrong for label, row in result["mutants"].items()]
    partial = bool(args.only)                 # a run over a few functions leaves the directory's summary files alone
    if not partial:
        dump(evidence / "mutants.json", rows)
    summary.update(
        targets=len(names), preflight_pass=len(passed), preflight_fail=sorted(set(names) - set(passed)),
        held_by_unclassified_survivors=dict(sorted(held.items())), approval_pending_bodies=sorted(pending_bodies),
        ready_fixtures=sum(1 for name in passed if name not in pending_bodies and preflights[name][1]["fixture_validated"]),
        fixture_validated=sum(bool(preflights[name][1]["fixture_validated"]) for name in passed),
        fixture_unvalidated=sorted(name for name in passed if not preflights[name][1]["fixture_validated"]),
        bodies_with_conditional_branches=len(branchy), retail_cases=sum(preflights[name][1].get("cases", 0) for name in passed),
        retail_mutation_sweep=sweep, smoke_sources=len(smoke) + len(smoke_held), smoke_not_graded_fixture_not_ready=sorted(smoke_held),
        smoke_accepted=len(accepted),
        smoke_rejected=sorted(set(smoke) - set(accepted)), wrong_c_mutants=len(rows),
        wrong_c_rejected=sum(row["outcome"] in ("behavior_failure", "compile_failure", "link_failure") for row in rows),
        wrong_c_rejected_by=dict(sorted(_count(row["detail"].split(":")[0].split()[-1] if row["detail"] else "?" for row in rows).items())),
        wrong_c_accepted=[f"{row['function']}: {row['mutant']}" for row in rows if row["outcome"] == "accepted"],
        seconds=dict(build=round(build_seconds, 1), oracle=round(grade_seconds, 1), wall=round(monotonic() - started, 1)))
    if not partial:
        # a body that left these families (its fixture is held now) keeps no preflight receipt here: the sheets and the
        # standing tests read this directory.  Its graded receipt stays: a held ledger entry cites it.
        for stale in sorted((evidence / "preflight").glob("*.json")):
            if stale.stem not in names:
                stale.unlink()
        dump(evidence / "summary.json", summary)
        (evidence / "survivors-review.md").write_text(survivors.review(
            [receipt for _, receipt in preflights.values() if receipt.get("mutation_sweep")], survivors.closed_gaps(args.family),
            survivors.held_by_search(args.family)))
    if args.record:
        book = ledger.load()
        relative = evidence.relative_to(layout.REPO)
        for name in smoke:
            code, receipt = graded[name]
            source = Path(TARGETS[name].smoke).resolve().relative_to(layout.REPO)
            where = relative / "graded" / f"{name}.json"
            ledger.append_attempt(ledger.attempt_row(receipt, f"{relative.name}/{name}", "coordinator smoke (claude-fable-5-2)",
                                                     where, "coordinator-smoke"))
            # a worker's entry wins over coordinator smoke for the same function (integrator rule): it is never replaced here
            if code == 0 and book["entries"].get(name, {}).get("source_kind") != "worker":
                book["entries"][name] = ledger.entry_from_receipt(receipt, source, where, TARGETS[name].contract, smoke=True,
                                                                  notes=TARGETS[name].notes)
        for name in smoke_held:                      # graded before the gate was extended: the entry says so
            if name in book["entries"]:
                ledger.hold(book["entries"][name], f"{held.get(name, '?')} unclassified survivor(s), {relative.name}")
        for name, entry in book["entries"].items():  # an entry of these archives whose body has no fixture now (the case search holds it)
            if entry["archive"] in archives and name not in TARGETS:
                ledger.hold(entry, f"no ready fixture, {relative.name}")
        ledger.save(book)
    print(json.dumps({key: summary[key] for key in ("targets", "preflight_pass", "bodies_with_conditional_branches", "retail_cases",
                                                    "retail_mutation_sweep", "smoke_sources", "smoke_accepted", "wrong_c_mutants",
                                                    "wrong_c_rejected", "wrong_c_rejected_by", "seconds")}, indent=1))
    # fixtures held by unclassified survivors are reported, not an error of the run; anything else that fails is
    other = [name for name in summary["preflight_fail"] if name not in held]
    print(json.dumps(dict(held_by_unclassified_survivors=len(held), unclassified_survivors=sweep["unclassified"],
                          approval_pending_bodies=len(pending_bodies), ready_fixtures=summary["ready_fixtures"],
                          fixture_validated=summary["fixture_validated"], smoke_not_graded=len(smoke_held),
                          other_preflight_failures=other)))
    raise SystemExit(bool(other or summary["smoke_rejected"] or summary["wrong_c_accepted"]))


def _count(items):
    out = {}
    for item in items:
        out[item] = out.get(item, 0) + 1
    return out


if __name__ == "__main__":
    main()
