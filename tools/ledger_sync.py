#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Keep the ledger's verification claims in line with the latest regression run.

A ledger entry counts as reconstructed ("whole", "candidate", "guarded") only
while its RV32 oracle accepts it. Given a regress.py report:

- an entry whose oracle fails in normal mode (behaviour mismatch, a fixture the
  verifier rejects as too weak, a link failure) becomes coverage "unverified";
  its previous coverage is kept in "prior_coverage" and the reason in
  "unverified_reason";
- an "unverified" entry that passes again gets its prior coverage back;
- every graded entry whose verifier reports branch edges gets
  "branch_coverage": "both_ways/total" (retail conditional branches whose both
  outcomes a fixture case reached; the rest were excused by the verifier's
  exemption table, so a low ratio means weak evidence even when it passes);
- every accepted entry gets "evidence_strength": "strong" (every retail branch reached
  both ways, or every one-way site has a reviewed infeasibility proof in
  tools/infeasible_sites.json; those sites are then listed in "infeasible_sites"),
  "partial" (some branches only excused by the exemption table)
  "unmeasured" (its verifier reports no branch edges) or "none" (its cases
  cannot tell the body from an empty one: the negative control survives);
- with --strict REPORT, every graded entry gets "strict_logs": true/false
  (behaviour can be verified while log text still differs; that does not cost
  an entry its coverage).

Entries the report did not grade (board-only pilots) are left alone.

An oracle pass never makes an entry "whole": that needs a reach receipt (tools/reach_receipts.py).
A restored entry whose prior coverage was "whole" but which has no receipt comes back as a
"candidate" (reach-unclear), and the tool refuses to write a ledger that breaks the reach invariant.

    python3 -B tools/ledger_sync.py local/regress/normal.json [--strict local/regress/strict.json] [--apply]
        [--without-evidence]   (a tree without the unpublished evidence archive, as tier 1 checks it)
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
sys.path.insert(0, str(ROOT / "tools"))
try:
    import reach_receipts  # noqa: E402
finally:
    sys.path.pop(0)
INFEASIBLE = ROOT / "tools/infeasible_sites.json"


def reviewed_infeasible(path=INFEASIBLE):
    """{ledger key: {site: record}} for proofs reviewed by someone other than their author.

    Policy (owner-approved 2026-12-03): a one-way branch site whose other outcome is proven
    impossible counts toward "strong" only when the written proof was reviewed by a second
    party. The sites stay visible in the entry ("infeasible_sites"), and a codegen-changing
    edit that touches such a site's condition or its never-taken arm needs fresh evidence
    (HANDOFF.md, refactoring policy)."""
    if not Path(path).is_file():
        return {}
    data = json.loads(Path(path).read_text())
    out = {}
    for key, records in data.get("sites", {}).items():
        for rec in records:
            if rec.get("reviewer") and rec.get("author") and rec["reviewer"] != rec["author"] and rec.get("argument"):
                out.setdefault(key, {})[f"0x{int(rec['site'], 16):x}"] = rec
    return out


def outcomes(report):
    data = json.loads(Path(report).read_text())
    result = {}
    for row in data["results"]:
        branches = row.get("branches")
        if branches is not None and row.get("negative_control") is False:
            branches = dict(branches, no_negative_control=True)
        if row["outcome"] == "accepted":
            result[row["key"]] = ("passed", None, branches)
        else:
            detail = str(row.get("diagnostic") or row.get("diagnostic_detail") or "")[:200]
            result[row["key"]] = (row["outcome"], detail, branches)
    return result


def sync(ledger, normal, strict=None, infeasible=None):
    changes = collections.Counter()
    infeasible = {} if infeasible is None else infeasible
    for key, entry in ledger["entries"].items():
        if key in normal:
            outcome, detail, branches = normal[key][0], normal[key][1], (normal[key][2:] or [None])[0]
            if branches and branches.get("total"):
                value = f"{branches['both_ways']}/{branches['total']}"
                if entry.get("branch_coverage") != value:
                    changes["branch_coverage"] += 1
                entry["branch_coverage"] = value
            elif branches is not None and "branch_coverage" in entry:
                # The verifier measured the body and found no conditional branch in it. An
                # older "x/n" counted sites of other functions sharing its section (before
                # regress.py's in_body_edges); branchless entries carry no branch_coverage.
                del entry["branch_coverage"]
                changes["branch_coverage"] += 1
            if outcome == "passed":
                if branches and branches.get("no_negative_control"):
                    evidence = "none"  # even an empty body passes these cases
                elif branches and branches.get("total"):
                    one_way = branches.get("one_way_sites")
                    proven = infeasible.get(key, {})
                    if entry.get("strength_hold"):
                        # A claims-audit hold (tools/claims_audit_demote.py): partial until the reason
                        # is resolved and the hold removed by hand.
                        evidence = "partial"
                    elif branches["both_ways"] == branches["total"]:
                        evidence = "strong"
                    elif one_way is not None and len(one_way) == branches["total"] - branches["both_ways"] \
                            and all(site in proven for site in one_way):
                        evidence = "strong"
                    else:
                        evidence = "partial"
                    sites = sorted(one_way) if evidence == "strong" and one_way else []
                    if sites:
                        if entry.get("infeasible_sites") != sites:
                            changes["infeasible_sites"] += 1
                        entry["infeasible_sites"] = sites
                    elif "infeasible_sites" in entry:
                        del entry["infeasible_sites"]
                        changes["infeasible_sites"] += 1
                elif branches:
                    evidence = "strong"  # no conditional branches to reach
                else:
                    evidence = "unmeasured"
                if entry.get("evidence_strength") != evidence:
                    changes[f"evidence={evidence}"] += 1
                entry["evidence_strength"] = evidence
            else:
                entry.pop("evidence_strength", None)
            if outcome == "passed" and entry["coverage"] == "unverified":
                entry["coverage"] = entry.pop("prior_coverage")
                entry.pop("unverified_reason", None)
                changes["restored"] += 1
                if entry["coverage"] == "whole" and not entry.get("reach_receipt"):
                    # whole needs board reach (tools/reach_receipts.py); an oracle pass alone
                    # restores only a candidate
                    reach_receipts.demote(entry, "reach-unclear", "restored from unverified without a reach receipt",
                                          by="ledger_sync")
                    changes["restored as candidate (no reach receipt)"] += 1
            elif outcome != "passed" and entry["coverage"] != "unverified":
                entry["prior_coverage"] = entry["coverage"]
                entry["coverage"] = "unverified"
                entry["unverified_reason"] = f"{outcome}: {detail}"
                changes["unverified"] += 1
            elif outcome != "passed":
                entry["unverified_reason"] = f"{outcome}: {detail}"
        if strict is not None and key in strict:
            value = strict[key][0] == "passed"
            if entry.get("strict_logs") != value:
                changes[f"strict_logs={value}"] += 1
            entry["strict_logs"] = value
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("normal", help="regress.py --report from a normal run")
    parser.add_argument("--strict", help="regress.py --report from a C3_STRICT_LOGS=1 run")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--without-evidence", action="store_true",
                        help="check the reach invariant as tier 1 does in a tree without the unpublished evidence "
                             "archive (reach_receipts.py check --without-evidence): evidence paths by form only")
    args = parser.parse_args()
    ledger = json.loads(LEDGER.read_text())
    changes = sync(ledger, outcomes(args.normal), outcomes(args.strict) if args.strict else None,
                   reviewed_infeasible())
    counts = collections.Counter(entry["coverage"] for entry in ledger["entries"].values())
    print(("applied: " if args.apply else "would apply: ") + (", ".join(f"{k} {v}" for k, v in sorted(changes.items())) or "nothing"))
    print("coverage now: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    violations = reach_receipts.check(ledger, evidence_files=not args.without_evidence)
    if violations:
        for key, problem in violations[:20]:
            print(f"  reach invariant: {key}: {problem}")
        raise SystemExit(f"{len(violations)} reach-invariant violation(s): not writing the ledger")
    if args.apply:
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")


if __name__ == "__main__":
    main()
