#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Claims audit 2026-12-19 (libmesh searched pools): apply the coordinator's demotion by tool.

Reads evidence/c3-snowball-08/claims-audit/rows.json: each libmesh body graded in two trees from
main, DEV (with the unpublished mesh_cases search pools) and CLEAN (without them). A strong body is
demoted to partial when it does not grade CLEAN, or grades CLEAN with fewer both-ways sites than
DEV: its counted arms need the unpublished, unscreened pools. The ledger entry gets:
- evidence_strength "partial";
- strength_hold, the reason, which ledger_sync honours (it never sets such an entry strong);
- a notes line that names the audit and the change, as grade_receipts' claim check requires.
Coverage (whole/candidate) is untouched: reach is a separate axis. The five behaviour-failure
unreproduced bodies get a notes line only.

    python3 tools/claims_audit_demote.py [--apply]
Without --apply it prints what it would change."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROWS = ROOT / "evidence/c3-snowball-08/claims-audit/rows.json"
LEDGER = ROOT / "ledger/esp32c3.json"
REASON = ("counted arms depend on unpublished, unscreened mesh_cases search pools (2026-12-19 audit); "
          "restore after pool pinning + domain screen")
NOTE = ("2026-12-19 claims audit (libmesh search pools): evidence_strength strong -> partial: " + REASON
        + " (evidence/c3-snowball-08/claims-audit/).")
BEHAVIOUR = {"scan_result_print", "mesh_select_router", "mesh_parent_select_done",
             "_mesh_roots_process_conflict_table", "esp_mesh_parse_conflict_assoc_ie"}
BEHAVIOUR_NOTE = ("2026-12-19 claims audit (libmesh search pools): with the unpublished pools this body is a "
                  "behavior_failure (the candidate differs from retail on searched inputs); it stays "
                  "unreproduced until the libmesh domain screen decides whether those inputs are in domain.")


def demote_set(rows):
    out = []
    for r in rows:
        if r["strength"] != "strong":
            continue
        dev, clean = r["dev"], r["clean"]
        if clean["outcome"] != "accepted" or (clean["both_ways"] or 0) < (dev["both_ways"] or 0):
            out.append(r["body"])
    return sorted(out)


def apply(ledger, rows):
    names = set(demote_set(rows))
    done, noted = [], []
    for key, entry in ledger["entries"].items():
        name = key.split("@")[0]
        if entry.get("archive") != "libmesh.a":
            continue
        if name in names and entry.get("evidence_strength") == "strong":
            entry["evidence_strength"] = "partial"
            entry["strength_hold"] = REASON
            entry.pop("infeasible_sites", None)
            entry["notes"] = (entry.get("notes", "") + " " + NOTE).strip()
            done.append(name)
        elif name in BEHAVIOUR and BEHAVIOUR_NOTE not in entry.get("notes", ""):
            entry["notes"] = (entry.get("notes", "") + " " + BEHAVIOUR_NOTE).strip()
            noted.append(name)
    return sorted(done), sorted(noted)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    rows = json.loads(ROWS.read_text())
    raw = LEDGER.read_text()
    ledger = json.loads(raw)
    done, noted = apply(ledger, rows)
    print(f"demote strong -> partial: {len(done)}; behaviour notes: {len(noted)}")
    for n in done:
        print("  ", n)
    if a.apply:
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")   # as tools/ledger_sync.py writes it


if __name__ == "__main__":
    main()
