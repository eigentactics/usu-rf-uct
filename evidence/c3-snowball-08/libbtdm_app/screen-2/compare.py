#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Before/after of the BT screens (ii)/(iii) regrade (bt-screen2).

usage: compare.py BEFORE_REPORT BEFORE_RC AFTER_REPORT AFTER_RC OUT_JSON [--held KEYS_FILE]
  reports: tools/regress.py --report; RC: its --receipts directory. Held keys (one per line) are counted,
  never named: their rows go to OUT_JSON's sibling OUT_JSON.held (keep it in local/embargo).

Per ledger key: outcome, case count, branch coverage (both ways / total), the beyond-domain cases by
screen (stub, global, argument, override), and whether the screens changed the grade.
"""
import collections, json, os, sys


def kind(reason):
    if reason.startswith("arguments "):
        return "arg"
    if reason.startswith("global "):
        return "global"
    if "btdm_ptr_fields.json" in reason:   # bt-ptrscreen: a pointer-field label
        return "ptr"
    if "not one the callee returns" in reason or "returned" in reason:
        return "stub"
    return "other"


def load(report, rc):
    out = {}
    for r in json.load(open(report))["results"]:
        k = r["key"]
        row = dict(outcome=r["outcome"], cases=r.get("cases"), diag=r.get("diagnostic"))
        br = r.get("branches") or {}
        row["cov"] = f"{br['both_ways']}/{br['total']}" if br.get("total") is not None else None
        row["one_way"] = sorted(br.get("one_way_sites", []))
        p = os.path.join(rc, f"{k}.json")
        labels = collections.Counter()
        if os.path.isfile(p):
            d = json.load(open(p))
            for x in d.get("beyond_domain_cases", []):
                labels[kind(x.get("reason", "") if isinstance(x, dict) else str(x))] += 1
        row["labels"] = dict(labels)
        out[k] = row
    return out


def main(argv):
    held = set()
    if "--held" in argv:
        i = argv.index("--held")
        held = {l.strip() for l in open(argv[i + 1]) if l.strip()}
        argv = argv[:i] + argv[i + 2:]
    b, a = load(argv[0], argv[1]), load(argv[2], argv[3])
    rows, hrows = {}, {}
    summary = collections.Counter()
    for k in sorted(set(b) | set(a)):
        x, y = b.get(k, {}), a.get(k, {})
        changed = (x.get("outcome"), x.get("cov"), x.get("one_way")) != (y.get("outcome"), y.get("cov"), y.get("one_way"))
        new = {t: y.get("labels", {}).get(t, 0) - x.get("labels", {}).get(t, 0) for t in ("arg", "global", "stub", "ptr", "other")}
        row = dict(before=dict(outcome=x.get("outcome"), cov=x.get("cov"), cases=x.get("cases")),
                   after=dict(outcome=y.get("outcome"), cov=y.get("cov"), cases=y.get("cases"), diag=y.get("diag")),
                   new_labels={t: n for t, n in new.items() if n}, changed=changed)
        tgt = hrows if k in held else rows
        if changed or any(new.values()):
            tgt[k] = row
        pre = "held_" if k in held else ""
        summary[pre + "graded"] += 1
        summary[pre + "changed"] += int(changed)
        for t, n in new.items():
            if n > 0:
                summary[pre + f"bodies_new_{t}_labels"] += 1
                summary[pre + f"new_{t}_labels"] += n
        if y.get("outcome") == "accepted" and x.get("outcome") != "accepted":
            summary[pre + "now_accepted"] += 1
        if x.get("outcome") == "accepted" and y.get("outcome") != "accepted":
            summary[pre + "now_failing"] += 1
    json.dump(dict(summary=dict(summary), rows=rows), open(argv[4], "w"), indent=1, sort_keys=True)
    if held:
        json.dump(dict(rows=hrows), open(argv[4] + ".held", "w"), indent=1, sort_keys=True)
    print(json.dumps(dict(summary), indent=1, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1:])
