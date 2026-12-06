#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The S3 harness (branch agent/s3-harness, oracle/xtensa/oracle) on both engines, body by body.

The harness's own verify.py already grades on xtemu and Unicorn and refuses a body whose
observation digests differ.  This runs its grade() once per engine for every body of the chosen
families and compares everything each engine reports, not only the digests:
  * every observation digest (retail and candidate, every case, the clean, deep and forced passes);
  * the retail byte-mutation sweep: the mutations tried, which were caught and at which case,
    and the survivors, row for row (stock Unicorn caught none: it kept running the translation
    of the unmutated bytes);
  * conditional-branch edges and outcomes, indirect jump targets, window overflow / underflow /
    forced-spill counts per pass, the preemption points, the instruction counts, the mnemonics
    executed;
  * for a body with coordinator smoke source: the verdict and the same list for the candidate.
A body that the harness itself refuses (a fixture gap) must be refused on both engines for the
same reason.

Nothing in the harness is edited; it is imported from the checkout given.

Usage: harness_xcheck.py HARNESS_CHECKOUT [--family NAME ...] [--jobs N] [--json OUT.json]
"""
import argparse, json, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINES = ("xtemu", "unicorn")


def harness(root):
    sys.path.insert(0, str(Path(root) / "targets/esp32s3"))
    os.environ.setdefault("S3_UCXT", str(HERE / "ucxt.py"))
    from oracle import build as builder, engines, verify
    from oracle.targets import TARGETS
    return builder, engines, verify, TARGETS


def plain(value):
    return json.loads(json.dumps(value, sort_keys=True, default=lambda o: sorted(o) if isinstance(o, (set, frozenset)) else list(o)))


def one(job):
    root, name = job
    builder, engines, verify, TARGETS = harness(root)
    spec = TARGETS[name]
    out = dict(name=name, family=spec.family, roles={})
    with tempfile.TemporaryDirectory() as work:
        for role, candidate in (("preflight", None), ("smoke", spec.smoke)):
            if role == "smoke" and not candidate:
                continue
            rows = {}
            try:
                built = builder.build(Path(work) / role, spec, candidate)
                cases = verify.check_cases(spec)
            except Exception as error:                # the build is engine-independent
                out["roles"][role] = dict(build_error=f"{type(error).__name__}: {error}"[:300])
                continue
            for engine_name in ENGINES:
                fragment = dict(engines=list(ENGINES))
                try:
                    code, table = verify.grade(built, spec, cases, engines.get(engine_name), fragment)
                    rows[engine_name] = dict(code=code, table=table, report=plain(fragment))
                except (ValueError, KeyError) as error:
                    rows[engine_name] = dict(refused=f"{type(error).__name__}: {error}"[:400])
            x, u = rows["xtemu"], rows["unicorn"]
            result = dict(refused=x.get("refused"), same_refusal="refused" not in x and "refused" not in u or x.get("refused") == u.get("refused"))
            if "refused" not in x and "refused" not in u:
                sweep_x, sweep_u = x["report"].get("mutation_sweep", {}), u["report"].get("mutation_sweep", {})
                keys = sorted(set(x["report"]) | set(u["report"]))
                differing = [key for key in keys if x["report"].get(key) != u["report"].get(key)]
                result.update(code=(x["code"], u["code"]), digests=len(x["table"]),
                              digests_same=sum(u["table"].get(key) == value for key, value in x["table"].items()),
                              same_keys=x["table"].keys() == u["table"].keys(),
                              mutations=(sweep_x.get("tried", 0), sweep_x.get("caught", 0), sweep_u.get("tried", 0), sweep_u.get("caught", 0)),
                              survivors=(len(sweep_x.get("survivors", [])), len(sweep_u.get("survivors", []))),
                              sweep_same=sweep_x == sweep_u and x["report"].get("negative_control") == u["report"].get("negative_control"),
                              report_differs=differing, cases=x["report"].get("cases", 0),
                              preempt=(x["report"].get("preempt_points", 0), x["report"].get("candidate_preempt_points", 0)),
                              instructions=x["report"].get("retail_instructions", 0),
                              mnemonics=len(x["report"].get("mnemonics_executed", [])))
            elif not result["same_refusal"]:
                result.update(xtemu=x.get("refused", "graded"), unicorn=u.get("refused", "graded"))
            out["roles"][role] = result
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("harness", type=Path)
    parser.add_argument("--family", action="append")
    parser.add_argument("--jobs", type=int, default=min(16, os.cpu_count() or 1))
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    root = args.harness.resolve()
    builder, engines, verify, TARGETS = harness(root)
    names = [name for name, spec in TARGETS.items() if not args.family or spec.family in args.family]
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(one, [(str(root), name) for name in names]))
    bad = 0
    total = dict(bodies=len(results), graded=0, refused_same=0, digests=0, digests_same=0, tried=0, caught_x=0, caught_u=0,
                 survivors_x=0, survivors_u=0, sweeps_same=0, smoke=0, smoke_same=0, smoke_accepted=0, cases=0, preempt=0,
                 instructions=0)
    for result in results:
        for role, row in result["roles"].items():
            label = f"{result['name']} [{role}]"
            if "build_error" in row:
                print(f"BUILD  {label}: {row['build_error']}")
                bad += role == "preflight"
                continue
            if "code" not in row:
                if row["same_refusal"]:
                    total["refused_same"] += role == "preflight"
                    print(f"same   {label}: the harness refuses it on both engines: {row['refused'][:150]}")
                else:
                    bad += 1
                    print(f"DIFFER {label}: xtemu {row['xtemu'][:200]}\n       unicorn {row['unicorn'][:200]}")
                continue
            ok = (row["code"][0] == row["code"][1] and row["same_keys"] and row["digests_same"] == row["digests"]
                  and row["sweep_same"] and not row["report_differs"])
            bad += not ok
            total["digests"] += row["digests"]
            total["digests_same"] += row["digests_same"]
            if role == "preflight":
                total["graded"] += 1
                total["tried"] += row["mutations"][0]
                total["caught_x"] += row["mutations"][1]
                total["caught_u"] += row["mutations"][3]
                total["survivors_x"] += row["survivors"][0]
                total["survivors_u"] += row["survivors"][1]
                total["sweeps_same"] += row["sweep_same"]
                total["cases"] += row["cases"]
                total["instructions"] += row["instructions"]
            else:
                total["smoke"] += 1
                total["smoke_same"] += ok
                total["smoke_accepted"] += row["code"] == (0, 0)
            total["preempt"] += row["preempt"][0] + row["preempt"][1]
            if not ok:
                print(f"DIFFER {label}: verdicts {row['code']}, digests {row['digests_same']} of {row['digests']} equal, "
                      f"mutation sweep {'same' if row['sweep_same'] else 'DIFFERENT ' + str(row['mutations'])}, "
                      f"report fields that differ: {row['report_differs']}")
    families = sorted({result["family"] for result in results})
    print(f"{total['bodies']} bodies of {', '.join(families)}: {total['graded']} graded by the harness on both engines, "
          f"{total['refused_same']} refused by it on both for the same reason")
    print(f"observation digests: {total['digests_same']} of {total['digests']} identical between xtemu and Unicorn "
          f"({total['cases']} retail cases x 3 window passes, {total['preempt']} preempted runs, {total['instructions']} retail instructions)")
    print(f"retail byte mutations: {total['tried']} tried; caught by xtemu {total['caught_x']}, by Unicorn {total['caught_u']}; "
          f"survivors {total['survivors_x']} / {total['survivors_u']}; sweeps identical row for row on {total['sweeps_same']} of "
          f"{total['graded']} bodies")
    print(f"smoke sources: {total['smoke']} graded on both engines, {total['smoke_accepted']} accepted by both, "
          f"{total['smoke_same']} with every reported field identical")
    print("PASS" if not bad else f"FAIL ({bad})")
    if args.json:
        args.json.write_text(json.dumps(dict(totals=total, results=results), indent=1) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
