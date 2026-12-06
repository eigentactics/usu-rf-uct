#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Sequence regressions: mutants and old sources that seqdiff must keep killing.

results/round3/regressions.json lists entries of the form

  {"member": "hal_ampdu", "body": "hal_ba_session_store",
   "mutant": {"label": "' + '->' - '@288"}            # a mutation_sweep label, or
   "mutant": {"replace": [OLD, NEW]},                  # a text edit of the ledger source
   "sequence": {"initial": [entry, case], "steps": [[entry, case], ...]},
   "expect": "divergence" | "return_only", "why": "..."}

For each entry the ledger source must pass the sequence (no divergence and no
return-only step) and the mutant must fail it the expected way. Per-body survivors
that only a sequence catches (survivors.py) and C fixes found by seqdiff get an
entry here, so a later change to the body, the fixture or the harness that lets one
through fails the unit suite (tools/test_seqdiff.py).

  uv run -q --script tools/seqdiff/regressions.py [--member M] [-j J]
"""
import argparse
import json
import multiprocessing
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import seqdiff as S  # noqa: E402
import mutation_sweep as MS  # noqa: E402

LIST = HERE / "results/round3/regressions.json"
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"


def mutant_text(cfg, entry):
    path = S.member_sources(cfg)[entry["body"]]
    text = path.read_text()
    m = entry["mutant"]
    if "replace" in m:
        old, new = m["replace"]
        if text.count(old) != 1:
            raise ValueError(f"{entry['body']}: replace text found {text.count(old)} times")
        return path.name, text.replace(old, new)
    selected, _ = MS.select(text, entry["body"], False, aliases=(path.stem,))
    for label, mutated in selected:
        if label == m["label"]:
            return path.name, mutated
    raise ValueError(f"{entry['body']}: mutation {m['label']!r} no longer generated")


def outcome(result):
    if result["divergence"] is not None:
        return "divergence"
    if result["return_only"] is not None:
        return "return_only"
    return "pass"


def check(job):
    index, entry, root = job
    cfg = S.MEMBERS.get(entry["member"])
    seq = {"initial": tuple(entry["sequence"]["initial"]), "steps": [tuple(s) for s in entry["sequence"]["steps"]]}
    work = Path(root) / f"r{index:03d}"
    src_dir = work / "src"
    src_dir.mkdir(parents=True)
    for sub in HELPERS.iterdir():
        if sub.is_dir():
            (src_dir / sub.name).symlink_to(sub)
    out = {"member": entry["member"], "body": entry["body"], "mutant": entry["mutant"], "expect": entry["expect"]}
    try:
        name, text = mutant_text(cfg, entry)
        (src_dir / name).write_text(text)
        cache = Path(root) / f"cache-{entry['member']}"
        S.build_pair(cfg, work / "ledger", cache=cache)
        out["ledger"] = outcome(S.Harness(cfg, work / "ledger", build=False).run(seq))
        S.build_pair(cfg, work / "mutant", {entry["body"]: src_dir / name}, cache=cache)
        out["mutant_result"] = outcome(S.Harness(cfg, work / "mutant", build=False).run(seq))
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)[:500]
        out["ok"] = False
        return out
    out["ok"] = out["ledger"] == "pass" and out["mutant_result"] == entry["expect"]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--member", action="append")
    ap.add_argument("--list", default=str(LIST))
    ap.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", "4")))
    a = ap.parse_args()
    entries = json.loads(Path(a.list).read_text())["regressions"]
    if a.member:
        entries = [e for e in entries if e["member"] in a.member]
    with tempfile.TemporaryDirectory(prefix="seqdiff-regress-") as root:
        jobs = [(i, e, root) for i, e in enumerate(entries)]
        with multiprocessing.get_context("fork").Pool(max(1, a.jobs)) as pool:
            results = pool.map(check, jobs, chunksize=1)
    bad = [r for r in results if not r["ok"]]
    print(json.dumps({"regressions": len(results), "failed": len(bad), "results": results}, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
