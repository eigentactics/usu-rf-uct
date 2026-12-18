#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 grade reproducibility: turn a regress.py run of historical grades into receipts and labels.

For each graded C3 entry outside libnet80211 (the Rust lane's fence) in REPORT(s):

  reproduced (accepted)  its ledger/receipts/esp32c3 receipt becomes a raw-derived one (historical: false):
                         today's case count and branch coverage, and the strength the ledger keeps (the weaker
                         of its label and today's, by tools/ledger_sync.py's rules with reviewed infeasibility
                         proofs, so receipt and ledger agree), oracle_files_sha256 over every oracle file
                         the grade read, recorded_in_commit COMMIT, and fixture.digest over the generated
                         files among them (searched case pools: not in git, so a reader who regenerates them
                         can compare). The ledger changes only downward: evidence_strength and
                         branch_coverage are lowered to today's values when those are lower, with a note.
  not reproduced         evidence_strength becomes `unreproduced`, classed behaviour (the verifier saw the C
                         differ from retail), pool (a searched pool exists and was regenerated, but the
                         fixture lacks cases or outcomes) or harness (anything else: a missing table, a
                         crash, no pool where the fixture expects one), with a dated note naming the class.

Coverage never changes. Writes a summary (counts by archive and class, the whole behaviour failures for
triage). Use --write to change the tree.

    python3 -B tools/grade_reproduce.py REPORT... --raw-receipts DIR --commit SHA --out SUMMARY.json [--write]
"""
import argparse
import collections
import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
RECEIPTS = ROOT / "ledger/receipts/esp32c3"
sys.path.insert(0, str(ROOT / "tools"))
import ledger_sync  # noqa: E402

DATE = "2026-12-07"
ORDER = ("strong", "partial", "unmeasured", "none", "unreproduced", "revoked")


def archive(entry):
    return entry.get("archive", "libnet80211.a").split("/")[-1]


def weaker(a, b):
    """The weaker of two strength labels (None counts as strongest: no claim to keep)."""
    if a is None:
        return b
    if b is None:
        return a
    return a if ORDER.index(a) >= ORDER.index(b) else b


PATH = re.compile(r"(?:/[^\s/'\"]+)+/([^\s/'\"]+)")


def clean(detail):
    """A diagnostic fit for the public ledger: one line, absolute paths reduced to their file names."""
    lines = [l.strip() for l in str(detail or "").splitlines() if l.strip()]
    text = lines[-1] if lines else ""
    return PATH.sub(r"\1", text)[:100]


def failure_class(row, has_pool=True):
    """behaviour; pool (the manifest lists a searched pool, it regenerated, and the fixture still lacks cases
    or outcomes); harness (anything else, including a fixture that needs searched cases the manifest has no
    pool for, which a public tree cannot regenerate)."""
    detail = str(row.get("diagnostic") or "")
    if row["outcome"] == "behavior_failure":
        return "behaviour"
    if "fixture lacks cases" in detail:
        return "pool" if has_pool else "harness"
    return "harness"


def manifest_functions():
    return {r["function"] for r in json.loads((ROOT / "oracle/case-manifest.json").read_text())["rv32"]}


_TRACKED = []


def tracked(paths=None):
    """Files git tracks under oracle/ and tools/ (cached): the rest of a grade's oracle files are generated."""
    if not _TRACKED:
        out = subprocess.run(["git", "ls-files", "--", "oracle", "tools"], cwd=ROOT, capture_output=True, text=True).stdout
        _TRACKED.append(set(out.split()))
    return _TRACKED[0]


def files_digest(files):
    return hashlib.sha256("".join(f"{p} {h}\n" for p, h in sorted(files.items())).encode()).hexdigest()


def receipt_paths():
    """{ledger_key: receipt path} of the C3 receipts."""
    return {json.loads(p.read_text())["ledger_key"]: p for p in RECEIPTS.glob("*.json")}


def measured(entry_key, entry, row):
    """Today's (strength, branch_coverage) by ledger_sync's rules on a copy of the entry."""
    scratch = {"entries": {entry_key: copy.deepcopy(entry)}}
    branches = row.get("branches")
    if branches is not None and row.get("negative_control") is False:
        branches = dict(branches, no_negative_control=True)
    ledger_sync.sync(scratch, {entry_key: ("passed", None, branches)}, None, ledger_sync.reviewed_infeasible())
    e = scratch["entries"][entry_key]
    return e.get("evidence_strength"), e.get("branch_coverage")


def lower_branches(old, new):
    """Today's x/n replaces the ledger's only when it covers fewer sites both ways (or measures none)."""
    if not old or not new:
        return old
    ob, on = map(int, old.split("/"))
    nb, nn = map(int, new.split("/"))
    return new if (nb, -nn) < (ob, -on) else old


def apply(reports, raw_dir, commit, out, write):
    ledger = json.loads(LEDGER.read_text())
    entries = ledger["entries"]
    paths = receipt_paths()
    pooled = manifest_functions()
    summary = {"reproduced": collections.Counter(), "unreproduced": collections.defaultdict(collections.Counter),
               "strength_lowered": collections.Counter(), "whole_behaviour": [], "skipped_fenced": 0, "rows": []}
    for report in reports:
        for row in json.loads(Path(report).read_text())["results"]:
            key = row["key"]
            entry = entries.get(key)
            if entry is None:
                continue
            if archive(entry) == "libnet80211.a":
                summary["skipped_fenced"] += 1
                continue
            a = archive(entry)
            before = entry.get("evidence_strength")
            if row["outcome"] == "accepted":
                # regress.py names receipts by key, with "::" as "__" and "@" as "_"
                raw_path = next((p for p in (Path(raw_dir) / f"{n}.json" for n in
                                             (key, key.replace("::", "__"), key.replace("@", "_"),
                                              key.replace("::", "__").replace("@", "_")))
                                 if p.is_file()), Path(raw_dir) / f"{key}.json")
                raw = json.loads(raw_path.read_text())
                strength, branches = measured(key, entry, row)
                files = raw["oracle_files"]
                generated = {p: h for p, h in files.items() if p not in tracked()}
                src = entry["source"].split(":", 1)[-1]
                published = hashlib.sha256((ROOT / src).read_bytes()).hexdigest()
                old = json.loads(paths[key].read_text()) if key in paths else None
                receipt = {"body": old["body"] if old else None, "branch_coverage": branches,
                           "coverage": entry["coverage"], "date": DATE,
                           "engines": {"identities": {"unicorn": raw.get("emulator", "unicorn 2.1.4").split()[-1]},
                                       "used": ["unicorn"]},
                           "evidence_strength": strength,
                           "fixture": {"cases": raw.get("cases"), "digest": files_digest(generated) if generated else None},
                           "historical": False, "ledger_key": key, "mutation_sweep": None,
                           "oracle": {"oracle_files_sha256": files_digest(files), "recorded_in_commit": commit},
                           "outcome": "accepted", "schema": "usu-grade-receipt/1",
                           "source": {"path": src, "published_sha256": published, "sha256": raw["source_sha256"]},
                           "target": old["target"] if old else "ESP32-C3 ESP-IDF v6.1.1"}
                after = weaker(before, strength)
                new_bc = lower_branches(entry.get("branch_coverage"), branches)
                # The receipt states the ledger's label after this run: never more than was measured, and
                # equal to the ledger (grade_receipts.py check). A stronger measurement is in branch_coverage.
                receipt["evidence_strength"] = after
                summary["reproduced"][a] += 1
                if after != before:
                    summary["strength_lowered"][f"{before}->{after}"] += 1
                summary["rows"].append({"key": key, "archive": a, "coverage": entry["coverage"], "result": "reproduced",
                                        "before": before, "after": after, "measured": strength,
                                        "branch_coverage": [entry.get("branch_coverage"), branches]})
                if write:
                    if old is None or not old.get("body"):
                        raise SystemExit(f"{key}: no existing receipt to take the body identity from")
                    paths[key].write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
                    note = []
                    if after != before:
                        entry["evidence_strength"] = after
                        note.append(f"evidence_strength {before} -> {after}")
                    if new_bc != entry.get("branch_coverage"):
                        note.append(f"branch_coverage {entry.get('branch_coverage')} -> {new_bc}")
                        entry["branch_coverage"] = new_bc
                    if note:
                        entry["notes"] = ((entry.get("notes") or "") +
                                          f" {DATE} reproduction: {'; '.join(note)} (today's oracle, raw receipt).").strip()
            else:
                cls = failure_class(row, key.split("::")[-1] in pooled)
                summary["unreproduced"][cls][a] += 1
                detail = clean(row.get("diagnostic"))
                if cls == "harness" and "fixture lacks cases" in str(row.get("diagnostic")):
                    detail = "no searched pool in oracle/case-manifest.json; " + detail
                summary["rows"].append({"key": key, "archive": a, "coverage": entry["coverage"], "result": cls,
                                        "before": before, "after": weaker(before, "unreproduced"), "detail": detail})
                if cls == "behaviour" and entry["coverage"] == "whole":
                    summary["whole_behaviour"].append(key)
                if write and weaker(before, "unreproduced") != before:
                    entry["evidence_strength"] = "unreproduced"
                    entry["notes"] = ((entry.get("notes") or "") +
                                      f" {DATE} reproduction: evidence_strength {before} -> unreproduced ({cls}: "
                                      f"{row['outcome']}: {detail}).").strip()
    if write:
        LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
    summary["unreproduced"] = {k: dict(v) for k, v in summary["unreproduced"].items()}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(summary, indent=1, default=dict) + "\n")
    print(json.dumps({"reproduced": sum(summary["reproduced"].values()),
                      "unreproduced": {k: sum(v.values()) for k, v in summary["unreproduced"].items()},
                      "strength_lowered": dict(summary["strength_lowered"]),
                      "whole_behaviour": len(summary["whole_behaviour"]), "fenced": summary["skipped_fenced"]}),
          "written" if write else "(dry run)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--raw-receipts", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--date", default=DATE,
                    help=f"grading date the receipts and notes record (default {DATE}, the reproduction sweep's)")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
        raise SystemExit("--date must be YYYY-MM-DD")
    globals()["DATE"] = a.date  # read by apply() and the receipt/notes writers
    if len(a.commit) != 40:
        raise SystemExit("--commit must be a full 40-hex commit")
    return apply(a.reports, a.raw_receipts, a.commit, a.out, a.write)


if __name__ == "__main__":
    sys.exit(main())
