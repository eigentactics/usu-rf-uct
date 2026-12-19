# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Stub audit step 3 (any wave): credited arms whose every in-domain reaching case consumed a stub
result the real callee cannot return. usage: analyse_ret.py RETSETS DYN_DIR OUT_JSON
A callee counts as void when its reconstructed C prototype (rate_helpers/<name>.c) returns void."""
import collections, json, os, re, sys
retsets, dyn, out_path = sys.argv[1:4]
# Optional: a0use.py output; a call whose result the caller never reads is not a consumption.
USE = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
H = "targets/esp32c3/baseline/main/rate_helpers"
def is_void(name):
    p = f"{H}/{name}.c"
    if not os.path.exists(p): return False
    base = re.escape(name.split(".")[0])
    for line in open(p, errors="replace"):
        m = re.match(rf"^\s*(?:static\s+)?([a-z_0-9 \*]+?)\s*\b{base}[\w.]*\s*\(", line)
        if m and not line.rstrip().endswith(";"): return m.group(1).strip() == "void"
    return False
SETS = {}
for k, v in json.load(open(retsets)).items():
    vals = {int(x, 16) for x in v if re.fullmatch(r"0x[0-9a-f]+", x)}
    marks = [x for x in v if not re.fullmatch(r"0x[0-9a-f]+", x)]
    SETS[k] = (vals, marks)
VOID = {k for k in SETS if is_void(k)} | set(filter(None, os.environ.get("EXTRA_VOID", "").split(",")))
report = {}
for f in sorted(os.listdir(dyn)):
    if not f.endswith(".calls.json"): continue
    name = f[:-len(".calls.json")]
    calls = json.load(open(f"{dyn}/{f}"))
    edges = json.load(open(f"{dyn}/{name}.edges.json"))["cases"]
    credited = json.load(open(f"{dyn}/{name}.receipt.json")).get("conditional_branch_edges") or {}
    bad = collections.defaultdict(list); argue = collections.Counter(); impossible = collections.Counter()
    for case, cb, val in calls:
        if cb in VOID or val is None or USE.get(name, {}).get(cb) == "unused": continue
        if cb not in SETS: argue[f"{cb} (no set)"] += 1; continue
        vals, marks = SETS[cb]
        if val in vals: continue
        if marks: argue[f"{cb}=0x{val:x}"] += 1; continue
        bad[case].append(f"{cb}=0x{val:x}"); impossible[f"{cb}=0x{val:x}"] += 1
    reach = collections.defaultdict(set)
    for c in edges:
        if c["beyond_domain"]: continue
        for site, tgts in c["edges"].items():
            for t in tgts: reach[(site, t)].add(c["case"])
    lose = []
    for site, tgts in credited.items():
        for t in tgts:
            cs = reach.get((site, t), set())
            if cs and all(c in bad for c in cs):
                lose.append({"site": site, "arm": t, "cases": sorted(cs), "values": sorted({v for c in cs for v in bad[c]})})
    report[name] = {"cases": len(edges), "impossible_cases": len(bad), "impossible_values": dict(impossible),
                    "losing_arms": lose, "argue": dict(argue)}
json.dump({"void_callees": sorted(VOID), "bodies": report}, open(out_path, "w"), indent=1)
print("bodies:", len(report), "| with impossible-value cases:", sum(1 for v in report.values() if v["impossible_cases"]),
      "| with credit depending only on them:", sum(1 for v in report.values() if v["losing_arms"]))
for k, v in report.items():
    if v["impossible_cases"]: print(f"  {k}: {v['impossible_cases']}/{v['cases']} {v['impossible_values']}")
    for l in v["losing_arms"]: print(f"     LOSES site {l['site']} arm {l['arm']}: cases {l['cases']} {l['values']}")
print("void callees:", len(VOID))
