#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Re-grade every reconstructed libnet80211.a body against its retail bytes.

Each entry in replacements.json is replayed through the RV32 differential
verifier that can grade it, using the source file currently in the tree. This
is the host-side regression suite for refactoring: a passing run means every
graded function still matches the pinned retail body on its fixture cases,
including each fixture's negative control.

Entries that only have board or log evidence (the early scan pilots) are listed
as "board-only"; the cumulative board check covers them.

    source ~/esp/esp-idf/export.sh
    python3 -B tools/regress.py                 # everything, all cores
    python3 -B tools/regress.py sta_input 'chm_*'   # a subset (fnmatch)
    python3 -B tools/regress.py --changed       # only sources differing from HEAD
    python3 -B tools/regress.py --since main    # bodies REV..HEAD (and the worktree) can affect
    python3 -B tools/regress.py --since main --list   # print that selection and why; grade nothing

--since selects by source, transitive #include, ledger entry, case file, case family, catalog
entry and verifier code (rules: tools/affected.py). It prints why each group was selected.
Selecting nothing exits 1 like any empty filter; with --list it exits 0 and prints
"selected 0 bodies", which merge.py's affected gate reads as "nothing to regress".
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import importlib.util
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS = ROOT / "tools"
LEDGER = ANALYSIS / "replacements.json"
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")
# Compiler-suffixed retail bodies whose C source defines the plain name: the verifier grades the
# plain-name target against the suffixed retail body (it renames the retail symbol), as
# targets/esp32c3/rust/grade.py's ORACLE_NAMES does for the Rust ports. A C function cannot be
# named "x.constprop.0", so the suffixed target could only ever fail to link.
ORACLE_NAMES = {
    "chm_phy_change_channel.constprop.0": "chm_phy_change_channel",
}


def target_names(script, attribute="TARGETS"):
    """Read a verifier's target list in a subprocess so its imports stay isolated."""
    code = (f"import runpy,sys,json; sys.path.insert(0, {str(script.parent)!r}); "
            f"g=runpy.run_path({str(script)!r}, run_name='regress'); print(json.dumps(sorted(g[{attribute!r}])))")
    out = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                          "python", "-B", "-c", code], capture_output=True, text=True, cwd=ROOT)
    if out.returncode:
        raise RuntimeError(f"cannot list targets of {script}: {out.stderr[-300:]}")
    return set(json.loads(out.stdout.strip().splitlines()[-1]))


# (label, script, target attribute, argv builder). The first verifier that
# knows a target grades it; rv32-capacity covers the vast majority.
def _named(script):
    return lambda name, src, receipt: [script, name, src, "--receipt", receipt]


VERIFIERS = [
    ("rv32-capacity", ANALYSIS / "rv32-capacity/verify.py", "TARGETS", _named("oracle/rv32/verify.py")),
    ("leaf-campaign", ANALYSIS / "leaf-campaign/packet.py", "TARGETS", _named("tools/leaf-campaign/verify.py")),
    ("parallel-rate", ANALYSIS / "parallel-rate/rate_verify.py", "TARGETS", _named("tools/parallel-rate/rate_verify.py")),
    ("parallel-channel", ANALYSIS / "parallel-channel/verify.py", "TARGETS", _named("tools/parallel-channel/verify.py")),
    ("channel-policy", ANALYSIS / "channel-policy/verify_policy.py", "CALLEES", _named("bench/channel-policy/verify_policy.py")),
    ("parallel-queue", ANALYSIS / "parallel-queue/check.py", "TARGETS",
     lambda name, src, receipt: ["tools/parallel-queue/check.py", name, src, receipt]),
]
# Public tree: some verifier directories are not published; plan with the ones present.
VERIFIERS = [v for v in VERIFIERS if v[1].is_file()]
# Receipts that the committed harness has never reproduced: each was graded
# with uncommitted verify.py/targets.py/catalog.py (their recorded oracle
# hashes match no commit). They are reported, not counted as regressions,
# until their fixtures are repaired.
KNOWN_GAPS = {}
SINGLE = {  # verifiers that grade exactly one function
    "ieee80211_setup_rates": ("rate-negotiation", lambda n, s, r: ["tools/rate-negotiation/verify.py", s, "--receipt", r]),
    "esp_wifi_scan_get_ap_records": ("parallel-queue-api", lambda n, s, r: ["tools/parallel-queue/api_check.py", s, r]),
}

SINGLE = {k: v for k, v in SINGLE.items() if (ROOT / v[1]("", "", "")[0]).is_file()}


def resolve_source(key, entry):
    base = key.split("@")[0]
    options = [entry.get("source"), HELPERS / f"{base}.c", HELPERS / f"{base.replace('.', '_')}.c",
               HELPERS / f"{SUFFIX.sub('', base)}.c"]
    for option in options:
        if option and (ROOT / option).is_file():
            return Path(option).resolve().relative_to(ROOT) if Path(option).is_absolute() else Path(option)
    return None


def graded_sha(entry):
    # A board-promoted entry keeps its oracle receipt in "oracle_evidence" (candidates-01).
    path = ROOT / (entry.get("oracle_evidence") or entry["evidence"])
    if path.suffix != ".json" or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except ValueError:
        return None
    verification = data.get("verification") or data
    return verification.get("source_sha256") if isinstance(verification, dict) else None


def _archive_map():
    sha_to_name = {}
    for line in (ANALYSIS / "c3-radio-archives.sha256").read_text().splitlines():
        parts = line.split()
        if len(parts) >= 2:
            rel = parts[1]
            sha_to_name[parts[0]] = (
                "log_compressed/libble_mesh.a"
                if "log_compressed/libble_mesh.a" in rel
                else Path(rel).name
            )
    return sha_to_name


def _section_symbol(key, entry):
    sec = entry.get("section", "")
    for prefix in (".text.", ".iram1."):
        if sec.startswith(prefix):
            return sec[len(prefix):]
    return key.split("::", 1)[-1].split("@")[0]


def plan(entries, default_sha=None):
    known = [(label, target_names(script, attr), argv) for label, script, attr, argv in VERIFIERS]
    sha_to_name = _archive_map()
    jobs, board_only = [], []
    for key, entry in entries.items():
        base = key.split("@")[0]
        candidates = [ORACLE_NAMES.get(base, base), SUFFIX.sub("", base)]
        source = resolve_source(key, entry)
        if "@" in key and source is not None:
            # A member-qualified key is a file-local body whose C name differs from
            # a same-named global elsewhere (offchan_in_progress@lmac.o is
            # lmac_offchan_in_progress); its verifier target uses the C name.
            candidates.insert(0, source.stem)
        arch = entry.get("archive") or sha_to_name.get(entry.get("archive_sha256", default_sha), "")
        chosen = None
        if arch == "libbtdm_app_flash.a":
            # .iram1.<n> sections are numbered, not named after the body.
            fn = key.split("::", 1)[-1].split("@")[0] if entry.get("section", "").startswith(".iram1") else _section_symbol(key, entry)
            member = entry["member"]
            chosen = (
                "btdm-flash",
                fn,
                lambda n, s, r, m=member, sec=entry.get("section", ""): [
                    "oracle/rv32/verify_btdm_flash.py",
                    "--fn", n, "--member", m, "--section", sec, "--cand", s, "--receipt", r,
                ],
            )
        elif arch in ("libble_mesh.a", "log_compressed/libble_mesh.a"):
            fn = _section_symbol(key, entry)
            member = entry["member"]
            compressed = arch == "log_compressed/libble_mesh.a"
            chosen = (
                "ble-mesh-lc" if compressed else "ble-mesh",
                fn,
                lambda n, s, r, m=member, c=compressed: [
                    "oracle/rv32/verify_ble_mesh.py",
                    *(["--compressed"] if c else []),
                    "--fn", n, "--member", m, "--cand", s, "--receipt", r,
                ],
            )
        elif base in SINGLE:
            label, argv = SINGLE[base]
            chosen = (label, base, argv)
        else:
            for label, names, argv in known:
                hit = next((name for name in candidates if name in names), None)
                if hit:
                    chosen = (label, hit, argv)
                    break
        if chosen is None or source is None:
            board_only.append(dict(key=key, coverage=entry["coverage"], source=str(source), evidence=entry["evidence"]))
            continue
        jobs.append(dict(key=key, verifier=chosen[0], target=chosen[1], argv=chosen[2], source=str(source),
                         coverage=entry["coverage"], graded_sha=graded_sha(entry)))
    return jobs, board_only


def in_body_edges(receipt):
    """The receipt's conditional_branch_edges whose site lies in the body itself: offset >= 0 (what
    verify.py grades) and, when the receipt records body_size, below it. Sites outside belong to
    other functions sharing the body's executable section (fixtures/ledger-truth-03)."""
    size = receipt.get("body_size")
    out = {}
    for site, outcomes in (receipt.get("conditional_branch_edges") or {}).items():
        offset = int(site, 16)
        if offset >= 0 and (size is None or offset < size):
            out[site] = outcomes
    return out


def run(job, work, case_edges=None):
    receipt = Path(work) / (re.sub(r"[^A-Za-z0-9_.-]", "_", job["key"]) + ".json")
    argv = ["uv", "run", "-q", "--script", *job.pop("argv")(job["target"], job["source"], str(receipt))]
    if case_edges is not None and job["verifier"] == "rv32-capacity":
        # Opt-in diagnostic (verify.py --case-edges): per-case branch outcomes, kept apart from receipts.
        argv += ["--case-edges", str(Path(case_edges) / receipt.name)]
    start = time.monotonic()
    proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    job["seconds"] = round(time.monotonic() - start, 2)
    job["exit"] = proc.returncode
    try:
        data = json.loads(receipt.read_text())
        job["outcome"] = data.get("outcome") or data.get("verdict") or "unknown"
        job["cases"] = data.get("cases")
        edges = data.get("conditional_branch_edges")
        if isinstance(edges, dict):
            # How strong the evidence is: retail branches whose both outcomes a case reached.
            # The rest were excused by the verifier's exemption table.
            edges = in_body_edges(data)
            job["branches"] = {"total": len(edges), "both_ways": sum(len(v) == 2 for v in edges.values()),
                               # which sites are one-way, so ledger_sync can match reviewed infeasibility
                               # proofs (tools/infeasible_sites.json) site by site
                               "one_way_sites": sorted(f"0x{int(k, 16):x}" for k, v in edges.items() if len(v) < 2)}
            if data.get("beyond_domain_sites"):
                # One-way sites whose other outcome only beyond-domain cases reached
                # (domain_label.py); they count as one-way above.
                job["branches"]["beyond_domain"] = len(data["beyond_domain_sites"])
        if data.get("beyond_domain_cases"):
            job["beyond_domain_cases"] = len(data["beyond_domain_cases"])
        if "negative_control_case" in data:
            # True when a case tells the body from an empty one (the empty-body mutant is caught).
            job["negative_control"] = data["negative_control_case"] is not None
        if isinstance(data.get("negative_control"), dict):
            job["negative_control_detail"] = data["negative_control"]
        if isinstance(data.get("diagnostic"), dict):
            job["diagnostic_detail"] = data["diagnostic"]  # kept whole (strict-log traces)
            job["diagnostic"] = str(data["diagnostic"])[:400]
        elif data.get("diagnostic"):
            job["diagnostic"] = str(data["diagnostic"])[:400]
    except (OSError, ValueError):
        job["outcome"] = "no-receipt"
        job["diagnostic"] = (proc.stderr or proc.stdout)[-400:]
    if proc.returncode and job["outcome"] == "accepted":
        job["outcome"] = f"exit-{proc.returncode}"
    sha = hashlib.sha256((ROOT / job["source"]).read_bytes()).hexdigest()
    job["drift"] = bool(job["graded_sha"]) and job["graded_sha"] != sha
    return job


def load_affected():
    # By path: tools/ itself is safe on sys.path, but nothing here should depend on that.
    spec = importlib.util.spec_from_file_location("c3_affected", ANALYSIS / "affected.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def changed_sources():
    out = subprocess.run(["git", "diff", "--name-only", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT,
                               capture_output=True, text=True).stdout
    return set((out + untracked).split())


def resolve_archive(name, known):
    """The ledger archive spelling NAME refers to: an exact spelling, else the one spelling whose
    basename is NAME. Ambiguous or unknown names exit, since grading nothing would read as a pass."""
    if name in known:
        return name
    matches = sorted(a for a in known if a and Path(a).name == name)
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise SystemExit(f"regress: --archive {name} is ambiguous; use one of: {', '.join(matches)}")
    raise SystemExit(f"regress: --archive {name} matches no ledger archive")


def select_archive(entries, arch_of, wanted, default_sha):
    """Every entry of the archive spelled WANTED, under any spelling: the ledger names one
    pinned archive in more than one way (libbtdm_app.a: 1,175 entries by basename, 340 by full
    path, same SHA-256), and selecting one spelling silently skipped the other's bodies
    (2026-11-30, found by coord-1). Identity is the archive hash; spellings without an explicit
    archive_sha256 are matched by spelling only."""
    sha_of = {k: v.get("archive_sha256") for k, v in entries.items()}
    shas = {sha_of[k] for k in entries if arch_of[k] == wanted and sha_of[k]}
    return {k: v for k, v in entries.items() if arch_of[k] == wanted or (sha_of[k] and sha_of[k] in shas)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("patterns", nargs="*", help="fnmatch patterns over ledger keys (default: all)")
    parser.add_argument("--archive", help="filter ledger entries to one archive name (e.g. libnet80211.a)")
    parser.add_argument("--changed", action="store_true", help="only entries whose source differs from HEAD")
    parser.add_argument("--since", metavar="REV",
                        help="only entries REV..HEAD (merge base) or the worktree can affect; see tools/affected.py")
    parser.add_argument("--list", action="store_true", help="with --since: print the selection and exit")
    parser.add_argument("--skip-archive", action="append", default=[], metavar="NAME",
                        help="leave out this archive's entries (any spelling; repeatable), e.g. ones another gate regresses")
    parser.add_argument("--keys", type=Path, metavar="FILE",
                        help="grade exactly these ledger keys (one per line), e.g. a --since --list selection made "
                             "where git history is available; an unknown key exits 1")
    parser.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    parser.add_argument("--report", type=Path, default=ROOT / "local/regress/report.json")
    parser.add_argument("--receipts", type=Path, help="keep each body's verifier receipt here (KEY.json)")
    parser.add_argument("--case-edges", type=Path, metavar="DIR",
                        help="diagnostic: rv32-capacity bodies also write each case's own retail branch outcomes "
                             "and arguments to DIR/KEY.json (never into receipts, the report or the ledger)")
    args = parser.parse_args()
    ledger = json.loads(LEDGER.read_text())
    entries = ledger["entries"]
    default_sha = ledger["archive"]["sha256"]
    if args.archive:
        sha_to_name = _archive_map()
        arch_of = {k: v.get("archive") or sha_to_name.get(v.get("archive_sha256", default_sha), "")
                   for k, v in entries.items()}
        wanted = resolve_archive(args.archive, set(arch_of.values()))
        entries = select_archive(entries, arch_of, wanted, default_sha)
    if args.keys:
        wanted = [line.strip() for line in args.keys.read_text().splitlines() if line.strip()]
        unknown = [k for k in wanted if k not in entries]
        if unknown or not wanted:
            raise SystemExit(f"regress: --keys {args.keys}: {len(wanted)} keys, unknown: {unknown[:5]}")
        entries = {k: entries[k] for k in wanted}
    for name in args.skip_archive:
        sha_to_name = _archive_map()
        arch_of = {k: v.get("archive") or sha_to_name.get(v.get("archive_sha256", default_sha), "")
                   for k, v in entries.items()}
        try:
            skip = select_archive(entries, arch_of, resolve_archive(name, set(arch_of.values())), default_sha)
        except SystemExit:
            continue  # nothing of that archive is left to skip
        entries = {k: v for k, v in entries.items() if k not in skip}
    if args.patterns:
        entries = {k: v for k, v in entries.items() if any(fnmatch.fnmatchcase(k, p) for p in args.patterns)}
    jobs, board_only = plan(entries, default_sha=default_sha)
    if args.changed:
        changed = changed_sources()
        jobs = [job for job in jobs if job["source"] in changed]
        board_only = [row for row in board_only if row["source"] in changed]
    since = None
    if args.since:
        affected = load_affected()
        base, changed = affected.changed_files(ROOT, args.since)
        since = affected.select(ROOT, base, changed, jobs, board_only)
        print(affected.summary(since), flush=True)
        jobs = [job for job in jobs if job["key"] in since["selected"]]
        board_only = [row for row in board_only if row["key"] in since["selected"]]
        if args.list:
            for job in jobs:
                print(f"{job['key']}\t{job['verifier']}\t{'; '.join(since['selected'][job['key']])}")
            for row in board_only:
                print(f"{row['key']}\tboard-only\t{'; '.join(since['selected'][row['key']])}")
            print(f"selected {len(jobs)} bodies ({len(board_only)} board-only)")
            raise SystemExit(0)
    if not jobs and (args.since or (not board_only and not args.changed)):
        # A filter that selects nothing must not look like a pass.
        raise SystemExit(f"regress: no ledger entries selected (archive={args.archive!r}, patterns={args.patterns}, "
                         f"since={args.since!r})")
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(args.jobs) as pool:
        work = args.receipts or tmp
        Path(work).mkdir(parents=True, exist_ok=True)
        if args.case_edges:
            args.case_edges.mkdir(parents=True, exist_ok=True)
        results = list(pool.map(lambda job: run(job, work, args.case_edges), jobs))
    for r in results:
        if r["key"] in KNOWN_GAPS:
            r["known_gap"] = KNOWN_GAPS[r["key"]]
    failed = [r for r in results if r["outcome"] != "accepted" and "known_gap" not in r]
    gaps = [r for r in results if "known_gap" in r]
    by_verifier = {}
    for r in results:
        if "known_gap" not in r:
            by_verifier.setdefault(r["verifier"], [0, 0])[r["outcome"] == "accepted"] += 1
    passed = sum(r["outcome"] == "accepted" for r in results)
    report = dict(elapsed_s=round(time.monotonic() - start, 1), graded=len(results), passed=passed,
                  failed=failed, known_gaps=[dict(key=r["key"], outcome=r["outcome"], reason=r["known_gap"]) for r in gaps], drift=[r["key"] for r in results if r["drift"]],
                  by_verifier={k: dict(passed=v[1], failed=v[0]) for k, v in sorted(by_verifier.items())},
                  board_only=board_only, results=results)
    if since is not None:
        report["since"] = dict(base=since["base"], changed=since["changed"], groups={k: len(v) for k, v in since["groups"].items()},
                               ignored=since["ignored"], notes=since["notes"])
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=1) + "\n")
    print(f"graded {len(results)} bodies in {report['elapsed_s']}s: {passed} passed, {len(failed)} failed, "
          f"{len(gaps)} known gaps")
    for label, counts in report["by_verifier"].items():
        print(f"  {label}: {counts['passed']} passed, {counts['failed']} failed")
    if report["drift"]:
        print(f"  {len(report['drift'])} source(s) differ from the bytes originally graded (still re-graded above)")
    if board_only:
        print(f"  {len(board_only)} board-only bodies (no host verifier; covered by check-wifi-workloads.sh): "
              + ", ".join(row["key"] for row in board_only))
    for r in gaps:
        note = "NOW PASSES - remove from KNOWN_GAPS" if r["outcome"] == "accepted" else r["known_gap"]
        print(f"  known gap {r['key']}: {note}")
    for r in failed[:40]:
        print(f"FAIL {r['key']} [{r['verifier']}] {r['outcome']}: {r.get('diagnostic', '')[:200]}")
    print(f"report: {args.report}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
