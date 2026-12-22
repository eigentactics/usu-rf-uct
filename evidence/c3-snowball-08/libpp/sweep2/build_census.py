#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build libpp/sweep2/census.json (pp-sweep, 2026-12-22): every one-way branch site of every libpp.a
ledger entry that is `partial`, classified with the 2026-12-22 rulings. Same method and schema as
libnet80211/sweep2/build_census.py, with the pp-sweep brief's classes (case debt, the review-78
guarded-args rule, domain-excluded by an existing ruling, analysis debt).

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC > census.json

KEYS is every libpp.a ledger key with evidence_strength partial at the base commit.

Scope rules, in order:
- held bodies and held sites (the untracked local/embargo/pp-sweep-held.json: claims-audit held names
  plus the site holds of pp-refresh-held.json) appear only as counts ("held");
- bodies with a strength_hold belong to another lane and appear only as counts ("other lane");
- bodies whose terminal disposition is outside the default domain (tools/c3_dispositions.py
  not_default_keys) are classed per site as domain-excluded, citing the disposition, and are
  reported in their own column as the README does.
Every other site must be two-way in RC's receipt, approved in tools/infeasible_sites.json, or named
in CLASSES below; the build fails on an unclassified site, so nothing is classified by default."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import c3_dispositions  # noqa: E402

sys.path.pop(0)

VOCAB = {
    "closed: case": "two-way in the regrade receipt through an in-domain case",
    "approved": "in tools/infeasible_sites.json (independently reviewed)",
    "case debt": "the missing arm is reachable in domain; an in-domain case via the existing targets/wave "
                 "generators would close it",
    "guarded-args (review 78)": "entry NULL test whose callers are all NN under guardnn with [P-abort-PMP] "
                                "(review 70/78); a PROOF-*.md here, for independent review",
    "domain-excluded (ruling)": "the missing arm needs an execution an existing ruling or terminal disposition "
                                "puts out of the default domain (cited in the note)",
    "analysis debt": "no route with an approved rule or a short lemma; the note says what is missing",
}

NOCALLER = ("terminal no-c3-caller disposition (libpp/dispositions.json, 2026-12-19; refresh/ refscan.py "
            "re-run 2026-12-21: 0 outside references, control ppTxPkt 7); README 'Not in the default domain' "
            "column (a1222-fix, revised 2026-12-22)")
CLASSES = {
    "ppAddTimCount": {"*": ("domain-excluded (ruling)", NOCALLER)},
    "wDev_IndicateAmpdu": {"*": ("domain-excluded (ruling)", NOCALLER + "; rom.ld binds the name to a ROM stub "
                                 "that nothing calls; open ROM-equivalence debt (ruling 2026-12-18)")},
}

# Re-checks of the approved sites' premises against the 2026-12-21/22 tools and rulings (README).
RECHECK = {
    ("ppTxPkt", "0x130"): "register-only (kick == 1 at every caller); slot +172 readers re-censused in "
                          "refresh/slots.txt; no global-writer or heap premise, nothing in the 12-22 rulings "
                          "reopens it",
    ("ppTxPkt", "0x16c"): "M' rests on the writers of esp_mesh_quick_funcs+128 (the mesh TX callback slot): "
                          "re-run with the order-independent globflow, census-mqf128.txt (README)",
    ("ppTxPkt", "0x1b0"): "as 0x16c (reached only through 0x16c's taken arm)",
    ("ppRxFragmentProc", "0x66"): "register-only (callers pass a NULL-tested dequeued frame); slot +432 "
                                  "readers re-censused in refresh/slots.txt; nothing in the 12-22 rulings "
                                  "reopens it",
}


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    ledger = json.load(open(ROOT / "ledger/esp32c3.json"))
    entries = ledger["entries"]
    not_default = c3_dispositions.not_default_keys(ledger)
    held = json.load(open(ROOT / "local/embargo/pp-sweep-held.json"))
    held_bodies, held_sites = set(held["held_bodies"]), held["held_sites"]
    withheld, other = collections.Counter(), collections.Counter()
    out, counts, missing = {}, collections.Counter(), []
    scope = collections.Counter()
    for body in sorted(pc):
        e = entries[body]
        if e.get("archive") != "libpp.a" or e.get("evidence_strength") != "partial":
            missing.append(f"{body}: not a partial libpp.a entry")
            continue
        if body in held_bodies:
            withheld["bodies"] += 1
            withheld["sites"] += len(pc[body]["sites"])
            continue
        if e.get("strength_hold"):
            other["bodies"] += 1
            other["sites"] += len(pc[body]["sites"])
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges = rc["conditional_branch_edges"]
        bd = rc.get("beyond_domain_sites") or {}
        approved = {hex(int(r["site"], 16)): r for r in inf.get(body, []) if r.get("archive") == "libpp.a"}
        table = CLASSES.get(body, {})
        rows, nheld = {}, 0
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            if h in held_sites.get(body, []):
                withheld["sites"] += 1
                nheld += 1
                continue
            reached = edges.get(site, edges.get(h))
            if reached is not None and len(reached) == 2 and not (site in bd or h in bd):
                c = {"class": "closed: case", "note": "two-way in RC's receipt"}
            elif h in approved:
                r = approved[h]
                c = {"class": "approved", "note": f"tools/infeasible_sites.json ({r.get('reviewer')}, {r.get('reviewed')})"}
                if (body, h) in RECHECK:
                    c["recheck_2026_12_22"] = RECHECK[(body, h)]
            else:
                t = table.get(h) or table.get("*")
                if t is None:
                    missing.append(f"{body} {h}")
                    continue
                c = {"class": t[0], "note": t[1]}
            row = dict(regress_class=letter, outcomes_reached=reached, **c)
            if site in bd or h in bd:
                row["beyond_domain"] = (bd.get(site) or bd.get(h))["reasons"]
            rows[h] = row
            counts[c["class"]] += 1
        col = "not in the default domain" if body in not_default else "in-domain caller"
        scope[col] += 1
        if not rows:
            withheld["bodies_with_only_held_sites"] += 1
            continue
        rec = dict(readme_column=col, branch_coverage=e.get("branch_coverage"), sites=rows)
        if nheld:
            rec["held_sites"] = nheld
        both = sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)
        if f"{both}/{len(edges)}" != e.get("branch_coverage"):
            missing.append(f"{body}: receipt {both}/{len(edges)} != ledger {e.get('branch_coverage')}")
        out[body] = rec
    if missing:
        raise SystemExit("unclassified or inconsistent: " + ", ".join(missing))
    doc = dict(schema="c3-strength-census/1", archive="libpp.a",
               archive_sha256="cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333",
               lane="claude/pp-sweep", date="2026-12-22",
               scope=("every one-way site of every libpp.a entry with evidence_strength partial at main a6f195e8 "
                      f"({len(pc)} bodies); held bodies and sites as counts; strength_hold bodies (another lane) "
                      "as counts"),
               graded_at="main a6f195e8 (tools/regress.py --keys --case-edges on a build host; 14/14 passed)",
               bodies_by_readme_column=dict(sorted(scope.items())),
               classes=VOCAB, counts=dict(sorted(counts.items())),
               total=sum(counts.values()) + withheld["sites"] + other["sites"],
               held=dict(note="held (private); see coordinator. Counts only.", **withheld),
               other_lane=dict(note="strength_hold bodies owned by another lane (g_pm escape re-review). Counts only.",
                               **other),
               bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
