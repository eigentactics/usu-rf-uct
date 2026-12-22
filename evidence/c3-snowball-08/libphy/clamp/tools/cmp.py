# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare two regress.py --receipts directories body by body: two-way sites, cases, outcome, negative
control, labelled cases and beyond-domain sites; prints lost and gained arms.

usage: python3 cmp.py RECEIPTS_BEFORE RECEIPTS_AFTER   (bodies: those in RECEIPTS_AFTER)"""
import json, os, sys
a, b = sys.argv[1], sys.argv[2]
def load(d, k):
    return json.load(open(f"{d}/{k}.json"))
def summ(r):
    e = r.get("conditional_branch_edges", {})
    two = sum(1 for v in e.values() if len(v) >= 2)
    return e, two, len(e), r.get("cases"), r.get("outcome"), r.get("negative_control_case")
diffs = 0
for k in sorted(x[:-5] for x in os.listdir(b)):
    ra, rb = load(a, k), load(b, k)
    ea, ta, na, ca, oa, nca = summ(ra)
    eb, tb, nb, cb, ob, ncb = summ(rb)
    bda = {x["case"] for x in ra.get("beyond_domain_cases", [])}; bdb = {x["case"] for x in rb.get("beyond_domain_cases", [])}
    if (ea != eb) or ca != cb or oa != ob or ra.get("beyond_domain_sites") != rb.get("beyond_domain_sites") or bda != bdb or nca != ncb:
        diffs += 1
        lost = {pc: sorted(set(ea.get(pc, [])) - set(eb.get(pc, []))) for pc in ea if set(ea.get(pc, [])) - set(eb.get(pc, []))}
        gained = {pc: sorted(set(eb.get(pc, [])) - set(ea.get(pc, []))) for pc in eb if set(eb.get(pc, [])) - set(ea.get(pc, []))}
        print(f"{k}: two-way {ta}/{na} -> {tb}/{nb}; cases {ca}->{cb}; outcome {oa}->{ob}; negctl {nca}->{ncb}; labelled {len(bda)}->{len(bdb)}")
        if lost: print("   lost", lost)
        if gained: print("   gained", gained)
        if ra.get("beyond_domain_sites") != rb.get("beyond_domain_sites"):
            print("   bd_sites", ra.get("beyond_domain_sites"), "->", rb.get("beyond_domain_sites"))
print("bodies differing:", diffs)
