#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Replay per-body mutation survivors through the sequence harness.

A survivor of tools/mutation_sweep.py is a mutant of a ledger body that the
per-body verifier accepts. For every body of MEMBER with a sweep report, this
regenerates the mutants from the current ledger source (mutation_sweep.select),
keeps those whose label the report lists as surviving, re-grades each with the
per-body verifier (strict logs) so that only mutants it accepts *today* count,
and runs a seqdiff campaign on the whole member with that one body replaced.

A mutant seqdiff kills while the per-body verifier accepts it is a behavioural
difference from retail that only a sequence shows: the ledger source passes the
same sequence (the member's own campaign), so the divergence is the mutant's.

  uv run -q --script tools/seqdiff/survivors.py MEMBER [--sweeps DIR] [--limit N]
      [--sequences N] [--grammar F] [-j J] [--report FILE]
"""
import argparse
import json
import multiprocessing
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import seqdiff as S  # noqa: E402
import mutation_sweep as MS  # noqa: E402

HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SWEEPS = ROOT / "local/mutation"


LABELS = None  # --labels: {"bodies": {body: {"report": name, "survivors": [label, ...]}}}


def sweep_survivors(key, sweeps):
    if LABELS is not None:
        got = LABELS.get(key)
        return (set(got["survivors"]), got["report"]) if got else (set(), None)
    for name in (f"sweep-{key}-strict.json", f"sweep-{key}.json"):
        path = Path(sweeps) / name
        if path.is_file():
            try:
                return set(json.loads(path.read_text()).get("survivors") or ()), path.name
            except ValueError:
                return set(), None
    return set(), None


def mutants_for(cfg, sweeps):
    """[(body, label, mutated text)] for the member's surviving mutants."""
    out = []
    for key, path in sorted(S.member_sources(cfg).items()):
        labels, report = sweep_survivors(key, sweeps)
        if not labels:
            continue
        text = path.read_text()
        try:
            selected, _ = MS.select(text, key, False, aliases=(path.stem,))
        except Exception:  # Unsweepable or a stale semantic mutation
            continue
        for label, mutated in selected:
            if label in labels and mutated != text:
                out.append((key, label, mutated))
    return out


def mutant_dir(root, index):
    d = Path(root) / f"m{index:04d}"
    d.mkdir(parents=True, exist_ok=True)
    for sub in HELPERS.iterdir():
        if sub.is_dir() and not (d / sub.name).exists():
            (d / sub.name).symlink_to(sub)
    return d


def per_body(key, source, directory):
    receipt = Path(directory) / "per-body.json"
    env = {**os.environ, "C3_STRICT_LOGS": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run([sys.executable, str(ROOT / "oracle/rv32/verify.py"), key, str(source),
                    "--receipt", str(receipt)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    try:
        return json.loads(receipt.read_text())["outcome"]
    except (OSError, ValueError, KeyError):
        return "infrastructure_failure"


def _one(job):
    member, index, key, label, text, root, cache, sequences, grammar, seed, max_length = job
    cfg = S.MEMBERS.get(member)
    d = mutant_dir(root, index)
    src = d / (S.member_sources(cfg)[key].name)
    src.write_text(text)
    started = time.monotonic()
    result = {"body": key, "label": label}
    result["per_body"] = per_body(key, src, d)
    if result["per_body"] != "accepted":
        result["seconds"] = round(time.monotonic() - started, 1)
        return result
    build = d / "build"
    try:
        h = S.Harness(cfg, build, {key: src}) if not cache else None
        if cache:
            S.build_pair(cfg, build, {key: src}, cache=cache)
            h = S.Harness(cfg, build, build=False)
    except RuntimeError as exc:
        result["seqdiff"] = "build_failure: " + str(exc)[:300]
        return result
    stats = S.campaign(h, f"{seed}:{index}", sequences, hi=max_length, grammar=grammar, shrink_limit=2)
    found = stats["divergences"] + stats["return_only_cases"]
    result.update({"sequences": stats["sequences"], "divergent": stats["divergent"],
                   "return_only": stats["return_only"], "killed": bool(stats["divergent"] or stats["return_only"])})
    if found:
        best = min(found, key=lambda f: len(f["minimal"]["steps"]))
        result["minimal"] = best["minimal"]
        d0 = best["divergence"]
        result["divergence"] = {"entry": d0["entry"], "kind": d0["kind"],
                                "at": [a["at"] for a in d0.get("arena", [])][:4],
                                "trace": d0.get("trace"), "return": d0.get("return")}
        # The kill counts only if the ledger source passes the same reproducer.
        try:
            base = S.Harness(cfg, Path(root) / "base", build=False)
            seq = {"initial": tuple(best["minimal"]["initial"]),
                   "steps": [tuple(x) for x in best["minimal"]["steps"]]}
            got = base.run(seq)
            result["ledger_passes"] = got["divergence"] is None and got["return_only"] is None
        except Exception as exc:  # noqa: BLE001
            result["ledger_passes"] = "error: " + str(exc)[:200]
    result["seconds"] = round(time.monotonic() - started, 1)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("member", choices=S.MEMBERS.names())
    ap.add_argument("--sweeps", default=str(SWEEPS))
    ap.add_argument("--limit", type=int, default=0, help="at most N mutants (a seeded random sample)")
    ap.add_argument("--sequences", type=int, default=300)
    ap.add_argument("--grammar", type=float, default=0.5)
    ap.add_argument("--seed", default="surv")
    ap.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", "4")))
    ap.add_argument("--labels", help="survivor labels JSON (results/round3/survivor-labels.json) instead of --sweeps")
    ap.add_argument("--max-length", type=int, default=50)
    ap.add_argument("--report")
    a = ap.parse_args()
    global LABELS
    if a.labels:
        LABELS = json.loads(Path(a.labels).read_text())["bodies"]
    cfg = S.MEMBERS.get(a.member)
    todo = mutants_for(cfg, a.sweeps)
    listed = sum(len(sweep_survivors(k, a.sweeps)[0]) for k in S.member_sources(cfg))
    total = len(todo)
    if a.limit and len(todo) > a.limit:
        todo = random.Random(a.seed).sample(todo, a.limit)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="seqdiff-surv-") as root:
        cache = Path(root) / "objcache"
        # Warm the object cache with the ledger sources once.
        S.build_pair(cfg, Path(root) / "base", cache=cache)
        jobs = [(a.member, i, k, l, t, root, cache, a.sequences, a.grammar, a.seed, a.max_length)
                for i, (k, l, t) in enumerate(todo)]
        with multiprocessing.get_context("fork").Pool(max(1, a.jobs)) as pool:
            results = pool.map(_one, jobs, chunksize=1)
    accepted = [r for r in results if r["per_body"] == "accepted"]
    killed = [r for r in accepted if r.get("killed") and r.get("ledger_passes") is True]
    report = {"member": cfg.label(), "labels_listed": listed, "survivors_listed": total, "replayed": len(results),
              "per_body_accepts_today": len(accepted), "seqdiff_killed": len(killed),
              "killed_ledger_also_diverges": sum(1 for r in accepted if r.get("killed") and r.get("ledger_passes") is not True),
              "sequences_each": a.sequences, "grammar": a.grammar, "max_length": a.max_length,
              "labels": a.labels, "seconds": round(time.monotonic() - started, 1),
              "results": results}
    text = json.dumps(report, indent=1, default=str)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(text + "\n")
    print(json.dumps({k: report[k] for k in ("member", "labels_listed", "survivors_listed", "replayed", "per_body_accepts_today",
                                             "seqdiff_killed", "seconds")}))
    for r in killed:
        print(json.dumps({k: r.get(k) for k in ("body", "label", "minimal", "divergence")}, default=str)[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
