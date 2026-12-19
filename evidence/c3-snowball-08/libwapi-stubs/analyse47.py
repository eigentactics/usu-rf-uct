# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pilot step 3 (libwapi): credited branch arms whose every in-domain reaching case consumed a stub
return value the real callee cannot produce."""
import json, os, re, collections
D = "evidence/c3-snowball-08/libwapi-stubs/work"
rs = json.load(open(f"{D}/w47-retsets.json"))
def parse(v):
    vals, marks = set(), []
    items = v if isinstance(v, list) else str(v).split()
    for x in items:
        x = str(x)
        if re.fullmatch(r"0x[0-9a-f]+", x): vals.add(int(x, 16))
        else: marks.append(x)
    return vals, marks
SETS = {}
for k, v in (rs.items() if isinstance(rs, dict) else []):
    SETS[k] = parse(v.get("values", v) if isinstance(v, dict) else v)
VOID = {"wapi_get_bssid", "wapi_mk_mic.constprop.0.isra.0", "wapi_neg_complete", "wapi_put_be32", "wapi_set_bssid",
        "wapi_sm_notify_assoc", "wapi_sm_set_header", "wapi_sm_set_own_addr", "wapi_supplicant_key_neg_complete",
        "wapi_txcb", "sms4_crypt", "sms4_key_expansion", "wifi_log"}
report = {}
for f in sorted(os.listdir(f"{D}/dyn")):
    if not f.endswith(".calls.json"): continue
    name = f[:-len(".calls.json")]
    calls = json.load(open(f"{D}/dyn/{f}"))
    edges = json.load(open(f"{D}/dyn/{name}.edges.json"))["cases"]
    receipt = json.load(open(f"{D}/dyn/{name}.receipt.json"))
    credited = receipt.get("conditional_branch_edges") or {}
    bad_case = collections.defaultdict(list); argue = collections.Counter()
    for case, cb, val in calls:
        if cb in VOID or val is None: continue
        if cb not in SETS:
            argue[f"{cb} (no set: table slot / not analysed)"] += 1; continue
        vals, marks = SETS[cb]
        if val in vals: continue
        if marks:
            argue[f"{cb}=0x{val:x} (set {sorted(hex(v) for v in vals)} + {marks})"] += 1; continue
        bad_case[case].append(f"{cb}=0x{val:x}")
    reach = collections.defaultdict(set)
    for c in edges:
        if c["beyond_domain"]: continue
        for site, tgts in c["edges"].items():
            for t in tgts: reach[(site, t)].add(c["case"])
    lose = []
    for site, tgts in credited.items():
        for t in tgts:
            cs = reach.get((site, t), set())
            if cs and all(c in bad_case for c in cs):
                lose.append({"site": site, "arm": t, "cases": sorted(cs),
                             "values": sorted({v for c in cs for v in bad_case[c]})})
    both = sum(1 for s, t in credited.items() if len(t) == 2)
    both_after = sum(1 for s, t in credited.items() if len(t) == 2 and not any(l["site"] == s for l in lose))
    report[name] = {"cases": len(edges), "impossible_cases": len(bad_case), "credited_both_ways": both,
                    "both_ways_if_dropped": both_after, "losing_arms": lose, "argue": dict(argue)}
json.dump(report, open(f"{D}/w47-dependence.json", "w"), indent=1)
hit = {k: v for k, v in report.items() if v["losing_arms"]}
print("bodies:", len(report), "with impossible-value cases:", sum(1 for v in report.values() if v["impossible_cases"]),
      "with credit depending only on them:", len(hit))
for k, v in hit.items():
    print(f" {k}: both-ways {v['credited_both_ways']} -> {v['both_ways_if_dropped']}")
    for l in v["losing_arms"]: print(f"    site {l['site']} arm {l['arm']}: cases {l['cases']} values {l['values']}")
print("argue (marker sets) summary:", collections.Counter(a.split(" ")[0] for v in report.values() for a in v["argue"]).most_common(12))
