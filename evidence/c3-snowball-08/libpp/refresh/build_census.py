#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build libpp/refresh/census.json (pp-refresh, 2026-12-21): every one-way branch site of every
libpp.a `partial` body, with the regress class letter (tools/partial_classes.py), whether
tools/infeasible_sites.json approves it, and the refreshed class. Same method and schema as
libnet80211/refresh/build_census.py.

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC > census.json

KEYS is the list of libpp.a ledger keys with evidence_strength partial at the base commit.
Held bodies and held sites are read from the untracked local/embargo/pp-refresh-held.json and
appear in the output only as counts ("withheld"). A site that is neither two-way, approved, held
nor named in CLASSES below fails the build, so nothing is classified by default."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

VOCAB = {
    "closed: case": "two-way now through an in-domain case (none added in this pass)",
    "approved": "already in tools/infeasible_sites.json (reviewed); the body is partial for other sites",
    "proof for review": "a PROOF-*.md in this directory, submitted for independent review",
    "proof candidate": "a route with today's tools is identified (named in the note); not written here",
    "debt: heap points-to": "needs a heap points-to lemma (still debt per the 2026-12-21 rulings)",
    "debt: global writer census": "needs an anchor-aware all-time writer census of a global field (escape rows open)",
    "open-caller": "entry NULL test with a caller whose own chain is not shown non-NULL",
    "open": "no route found with today's tools; the note says what is missing",
    "disabled-by-esp-idf (body)": "the body's only callers are compiled out in the default build",
    "no-c3-caller (body)": "terminal disposition in libpp/dispositions.json: no caller in any default C3 image",
}


def S(cls, note):
    return {"class": cls, "note": note}


NOCALLER = ("libpp/dispositions.json no-c3-caller (2026-12-19); refscan.py re-run 2026-12-21: 0 outside "
            "references (control ppTxPkt: 7)")
CLASSES = {
    "ppAddTimCount": {"*": S("no-c3-caller (body)", NOCALLER)},
    "wDev_IndicateAmpdu": {"*": S("no-c3-caller (body)", NOCALLER + "; rom.ld binds the name to a ROM stub "
                                  "that nothing calls; open ROM-equivalence debt (ruling 2026-12-18)")},
}

# Cross-checks of the approved sites' caller and slot premises done in this pass (refresh/README.md).
RECHECK = {
    ("ppTxPkt", "0x130"): "slot +172 ROM readers re-censused flow-insensitively (refresh/slots.txt): the two "
                          "readers review 14 names, in rev0/rev3/rev101; no flash reader",
    ("ppRxFragmentProc", "0x66"): "slot +432 ROM readers re-censused flow-insensitively (refresh/slots.txt): "
                                  "ROM ppRxPkt only, in rev0/rev3/rev101; no flash reader",
    ("pm_coex_tbtt_process", "0x7c"): "slot +628 ROM reader re-censused (refresh/slots.txt): ROM "
                                      "pm_tbtt_process only; the coex gate is unaffected by callers",
    ("pm_coex_tbtt_process", "0x11e"): "slot +628 as 0x7c; g_pm+15 direct writers and their "
                                       "contexts re-checked (refresh/gpm-stores.txt, cg.py ctx); g_pm escape "
                                       "census: 48 of 155 escape sites open, 7 candidates "
                                       "(refresh/escapes-gpm.tsv): needs a re-review (strength_hold)",
    ("pm_handle_tbtt_interval", "0x24"): "g_pm+11 direct writers re-checked: the six review 43 "
                                         "lists (refresh/gpm-stores.txt, census-gpm.txt); g_pm escape "
                                         "census: 48 of 155 escape sites open, 7 candidates "
                                         "(refresh/escapes-gpm.tsv): needs a re-review (strength_hold)",
}


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    # Held bodies and sites are never named in tracked text (claims-audit rulings, 2026-12-21).
    held = json.load(open(ROOT / "local/embargo/pp-refresh-held.json"))
    held_bodies, held_sites = set(held["held_bodies"]), held["held_sites"]
    withheld = collections.Counter()
    out, counts, missing = {}, collections.Counter(), []
    for body in sorted(pc):
        if body in held_bodies:
            withheld["bodies"] += 1
            withheld["sites"] += len(pc[body]["sites"])
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges = rc["conditional_branch_edges"]
        bd = rc.get("beyond_domain_sites") or {}
        approved = {hex(int(r["site"], 16)): r for r in inf.get(body, []) if r.get("archive") == "libpp.a"}
        rows = {}
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            if h in held_sites.get(body, []):
                withheld["sites"] += 1
                continue
            reached = edges.get(site, edges.get(h))
            if reached is not None and len(reached) == 2 and not (site in bd or h in bd):
                c = S("closed: case", "two-way in RC's receipt")
            elif h in approved:
                r = approved[h]
                c = S("approved", f"tools/infeasible_sites.json ({r.get('reviewer')}, {r.get('reviewed')})")
                if (body, h) in RECHECK:
                    c["recheck_2026_12_21"] = RECHECK[(body, h)]
            else:
                table = CLASSES.get(body, {})
                c = table.get(h) or table.get("*")
                if c is None:
                    missing.append(f"{body} {h}")
                    continue
            row = dict(regress_class=letter, outcomes_reached=reached, **c)
            if site in bd or h in bd:
                row["beyond_domain"] = (bd.get(site) or bd.get(h))["reasons"]
            rows[h] = row
            counts[c["class"]] += 1
        if not rows:
            withheld["bodies_with_only_held_sites"] += 1
            continue
        both = sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)
        out[body] = dict(branch_coverage=f"{both}/{len(edges)}", sites=rows)
    if missing:
        raise SystemExit("unclassified sites: " + ", ".join(missing))
    doc = dict(schema="c3-strength-census/1", archive="libpp.a",
               archive_sha256="cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333",
               lane="claude/pp-refresh", date="2026-12-21",
               scope="every one-way site of every libpp.a entry with evidence_strength partial at main 046e03f5 "
                     f"({len(pc)} bodies)",
               graded_at="main 046e03f5 (tools/regress.py --keys --case-edges on a build host)",
               classes=VOCAB, counts=dict(sorted(counts.items())), total=sum(counts.values()) + withheld["sites"],
               withheld=dict(note="held (private); see coordinator. Counts only.", **withheld), bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
