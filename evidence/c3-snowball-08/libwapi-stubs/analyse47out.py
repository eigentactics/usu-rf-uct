# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libwapi stub audit, out-parameters: credited arms whose reaching cases change with the out-buffer
fill (0x00, 0xff, random), and whether any baseline case reaching them had the buffer from a model."""
import json, os, sys, collections
D = sys.argv[1]
bodies = sorted({f.split(".")[0] if not f.startswith("wapi_sm_wpi_crypt") else "wapi_sm_wpi_crypt.part.0"
                 for f in os.listdir(f"{D}/fill") if f.endswith(".edges.json")})
def reach(path):
    out = collections.defaultdict(set)
    for c in json.load(open(path))["cases"]:
        if c["beyond_domain"]: continue
        for site, tgts in c["edges"].items():
            for t in tgts: out[(site, t)].add(c["case"])
    return out
report = {}
for b in bodies:
    base_rc = json.load(open(f"{D}/base/{b}.json")) if os.path.exists(f"{D}/base/{b}.json") else None
    base = reach(f"{D}/base/{b}.json")
    credited = {(s, t) for (s, t), cs in base.items() if cs}
    fills = {f: reach(f"{D}/fill/{b}.{f}.edges.json") for f in ("00", "ff", "rand")}
    logs = {f: json.load(open(f"{D}/fill/{b}.{f}.fills.json")) for f in ("00", "ff", "rand")}
    model_cases = {i for i, cb, how in logs["00"] if how == "model"}
    filled_cases = {i for i, cb, how in logs["00"] if how == "filled"}
    dep = []
    for arm in sorted(credited):
        sets = [frozenset(fills[f].get(arm, set())) for f in fills]
        lost_in = [f for f in fills if not fills[f].get(arm)]
        if len(set(sets)) > 1 or lost_in or sets[0] != frozenset(base[arm]):
            via_model = sorted(base[arm] & model_cases)
            dep.append({"site": arm[0], "arm": arm[1], "baseline_cases": sorted(base[arm]),
                        "lost_under_fill": lost_in, "baseline_cases_with_model_buffer": via_model,
                        "verdict": "credit stands (a modelled buffer reaches it)" if via_model else "argue or lose"})
    callees = collections.Counter(cb for i, cb, how in logs["00"])
    report[b] = {"out_param_calls": dict(callees), "dependent_arms": dep}
json.dump(report, open(f"{D}/w47-dependence-outparams.json", "w"), indent=1)
for b, r in report.items():
    print(f"{b}: calls {r['out_param_calls']}")
    for d in r["dependent_arms"]:
        print(f"   {d['site']}->{d['arm']}: baseline {len(d['baseline_cases'])} cases; lost under {d['lost_under_fill']}; model {d['baseline_cases_with_model_buffer'][:5]} => {d['verdict']}")
