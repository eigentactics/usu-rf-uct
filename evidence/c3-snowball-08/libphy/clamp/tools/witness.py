# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per two-way arm of every body with a logged model callee: did the arm's in-domain witnesses at the
base tree all carry an impossible callee result, and is the arm still reached under the models?

usage: python3 witness.py LOG CE_BASE CE_MODEL RC_MODEL OUT.json
  LOG       the concatenated instr.py log of the base run (one JSON row per call)
  CE_BASE   --case-edges directory of the base run; CE_MODEL / RC_MODEL the model run's case edges
            and receipts.  A row's verdict is its fourth field (result == model)."""
import collections, json, sys

log, ce_base, ce_model, rc_model, out_path = sys.argv[1:6]
bad = collections.defaultdict(lambda: collections.defaultdict(set))
seen = collections.defaultdict(set)
for line in open(log):
    cb, body, case, ok = json.loads(line)[:4]
    seen[body].add(cb)
    if not ok:
        bad[body][cb].add(case)


def arms(path):
    out = collections.defaultdict(set)
    for c in json.load(open(path))["cases"]:
        if c["beyond_domain"]:
            continue
        for pc, ts in c["edges"].items():
            for t in ts:
                out[(pc, t)].add(c["case"])
    return out


out = {}
for body in sorted(seen):
    base, model = arms(f"{ce_base}/{body}.json"), arms(f"{ce_model}/{body}.json")
    edges = json.load(open(f"{rc_model}/{body}.json")).get("conditional_branch_edges", {})
    twoway = {pc for pc, v in edges.items() if len(v) >= 2}
    badcases = set().union(*bad[body].values()) if bad[body] else set()
    rows = []
    for (pc, t), w in sorted(base.items()):
        if pc in twoway:
            rows.append({"site": pc, "arm": t, "witnesses_base": len(w), "impossible_base": len(w & badcases),
                         "only_impossible_base": not (w - badcases), "witnesses_model": len(model.get((pc, t), ()))})
    out[body] = {"callees": sorted(seen[body]),
                 "cases_with_impossible_result": {cb: len(v) for cb, v in sorted(bad[body].items())},
                 "two_way_sites": len(twoway),
                 "arms_only_impossible_at_base": [f"{r['site']}->{r['arm']}" for r in rows if r["only_impossible_base"]],
                 "arms_lost_under_model": [f"{r['site']}->{r['arm']}" for r in rows if r["witnesses_model"] == 0]}
json.dump(out, open(out_path, "w"), indent=1, sort_keys=True)
for body, r in out.items():
    print(body, r["callees"], "two-way", r["two_way_sites"], "only-impossible arms at base",
          len(r["arms_only_impossible_at_base"]), "lost under models", len(r["arms_lost_under_model"]))
