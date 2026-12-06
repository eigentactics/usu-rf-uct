#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Summarise case_indep.py records (verifier-audit-02/case-indep.md).

    python3 -B oracle/rv32/case_indep_summary.py DIR [DIR ...] [--json OUT]

Per family and pass: bodies run, bodies with a history-dependent case, of those with a
dependence in a field the pass grades, dependent cases, py-state keys, regions (widemem pages
and arena offsets), and asymmetric-skip attributions (a leftover from a case the candidate
would not run reaches a later case).
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path


def region_of(entry):
    out = set()
    det = entry["detail"]
    w = det.get("widemem")
    if isinstance(w, dict) and "pages" in w:
        for p in w["pages"]:
            out.add("wm:" + p)
    r = det.get("result")
    if isinstance(r, dict) and "arena_bytes" in r:
        for off, n, *_ in r["arena_bytes"]:
            out.add(f"arena+{int(off, 16) & ~0xff:#x}")
    if "mmio_loads" in det:
        out.add("mmio_loads")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    recs = []
    for d in a.dirs:
        for p in sorted(d.rglob("*.json")):
            recs.append(json.loads(p.read_text()))
    fam = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    regions = defaultdict(lambda: defaultdict(int))
    pykeys = defaultdict(lambda: defaultdict(int))
    bodies = defaultdict(list)
    attrib = []
    nondet = []
    errors = []
    secs = 0.0
    cases = 0
    for r in recs:
        if "error" in r:
            errors.append((r["name"], r.get("family"), r["error"][:160]))
            continue
        secs += r.get("seconds", 0)
        cases += r.get("cases", 0)
        f = r["family"]
        for p, x in r["passes"].items():
            s = fam[f][p]
            s["bodies"] += 1
            s["cases_run"] += x["run_cases"]
            s["seconds"] += x["seconds"]
            for k, n in x.get("outcomes", {}).items():
                if k != "ran":
                    s["not_ran:" + k] += n
            if x.get("py_state_cases"):
                s["bodies_py_state"] += 1
                for k in x.get("py_state_keys", {}):
                    pykeys[f"{f}/{p}"][k] += 1
            if x["n_dependent"]:
                s["bodies_dependent"] += 1
                s["cases_dependent"] += x["n_dependent"]
                if x["n_dependent_graded"]:
                    s["bodies_dependent_graded"] += 1
                    s["cases_dependent_graded"] += x["n_dependent_graded"]
                    bodies[f"{f}/{p}"].append((r["name"], x["n_dependent_graded"], x["run_cases"]))
                for e in x["dependent"]:
                    for g in e["graded"]:
                        s["field:" + g] += 1
                    for reg in region_of(e):
                        regions[f"{f}/{p}"][reg] += 1
                    if e.get("nondeterministic"):
                        nondet.append((r["name"], p, e["case"], e["nondeterministic"]))
            for at in x.get("attrib", []):
                if at["leaks_from_skipped"]:
                    attrib.append((r["name"], f, p, at))
    print(f"records {len(recs)}  errors {len(errors)}  cases {cases}  cpu-seconds {secs:.0f}")
    for f in sorted(fam, key=lambda k: (len(k), k)):
        for p, s in sorted(fam[f].items()):
            if s["bodies_dependent"] or s["bodies_py_state"] or any(k.startswith("not_ran") for k in s):
                print(f"{f:12s} {p:8s} " + " ".join(f"{k}={v if isinstance(v, int) else round(v, 1)}"
                                                  for k, v in sorted(s.items())))
    print("\nregions (family/pass -> region: dependent cases, first 20 shown)")
    for k, d in sorted(regions.items()):
        print(" ", k, dict(sorted(d.items(), key=lambda x: -x[1])[:12]))
    print("\npy-state keys that differ seq vs fresh")
    for k, d in sorted(pykeys.items()):
        print(" ", k, dict(d))
    print("\nbodies with graded dependence (family/pass: name, dep cases / run cases)")
    for k, b in sorted(bodies.items()):
        print(" ", k, len(b), sorted(b, key=lambda x: -x[1])[:8])
    print("\nasymmetric-skip attributions (leftover from a candidate-skipped case reaches a graded field)")
    for name, f, p, at in attrib:
        print(" ", name, f, p, json.dumps(at)[:600])
    print("\nnondeterministic (fresh != fresh)", nondet[:20])
    print("\nerrors", errors[:30])
    if a.json:
        a.json.write_text(json.dumps({"families": {f: {p: dict(s) for p, s in d.items()} for f, d in fam.items()},
                                      "regions": {k: dict(d) for k, d in regions.items()},
                                      "py_state": {k: dict(d) for k, d in pykeys.items()},
                                      "bodies": bodies, "attributions": attrib, "nondeterministic": nondet,
                                      "errors": errors, "records": len(recs), "cases": cases,
                                      "cpu_seconds": round(secs)}, indent=1) + "\n")


if __name__ == "__main__":
    main()
