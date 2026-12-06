#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mutation-sweep many functions through testq and rank the weakest fixtures.

  python3 -B tools/sweep_survey.py list [--archives A,B]      # print the names a run would sweep
      (libble_mesh.a lists both builds; log_compressed/libble_mesh.a only the compressed one)
  python3 -B tools/sweep_survey.py run [--lanes 3] [--chunk 20] [--normal] [--names FILE]
  python3 -B tools/sweep_survey.py rank [--normal] [--top 60]

`run` splits the names into chunks and keeps LANES testq jobs going at once;
each job sweeps its chunk one function at a time (mutation_sweep.py -j
TESTQ_JOBS) and testq fetches the reports back into local/mutation/. Strict
log mode is the default, since strict kills a superset of normal. Names whose
report has matching source and verifier-input fingerprints are skipped, so an
interrupted run resumes without reusing stale evidence. Progress
and per-chunk failures go to local/survey/log.

`rank --unknown-only` ranks by the survivors tools/survivor_classify.py left
`unknown` (it proves the rest equivalent, assert/log-only or dead): run that
first; a report it has not classified counts every survivor as unknown.

`rank` reads the reports, prints per-archive kill rates (killed over killed
plus survivors), lists unsweepable bodies with their reasons (mutation_sweep.py
exits 3 for those, and run logs them as survey-unsweepable), and lists functions by surviving mutants (all
survivors are candidates; many will be argued equivalent by whoever takes the
function). Leave LANES below the testq slot count when agents also need slots."""
import argparse
import hashlib
import json
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUT = ROOT / "local" / "mutation"
LOG = ROOT / "local" / "survey"
WIFI = ("libnet80211.a", "libpp.a", "libphy.a", "libcoexist.a", "libcore.a")
VARIANT_DIRS = ("log_compressed/",)
UNSWEEPABLE = 3  # mutation_sweep.py's exit status when it writes an "unsweepable" report


def entry_archive(entry):
    """The archive's file name, or for a build-variant copy (log_compressed/libble_mesh.a,
    a different pinned archive with the same members) its variant spelling, so a survey
    can select one build and rank keeps the builds' rates apart. Install paths such as
    components/esp_phy/lib/esp32c3/librftest.a reduce to the file name."""
    spelling = entry.get("archive") or "libnet80211.a"
    if spelling.startswith(VARIANT_DIRS):
        return spelling
    return spelling.split("/")[-1]


def ledger_names(archives, entries=None):
    """Whole and candidate bodies in ARCHIVES whose C source regress.py can find:
    the entry's "source" field, or the rate_helpers/<name>.c file it falls back
    to (every libcoexist.a entry has only the latter)."""
    sys.path.insert(0, str(ROOT / "tools"))
    from regress import resolve_source  # noqa: E402  (the same lookup regress.py grades with)
    if entries is None:
        entries = json.loads((ROOT / "tools" / "replacements.json").read_text())["entries"]
    names = []
    for name, entry in entries.items():
        archive = entry_archive(entry)
        if ((archive in archives or archive.split("/")[-1] in archives) and entry.get("coverage") in ("whole", "candidate")
                and resolve_source(name, entry) is not None):
            names.append(name)
    return sorted(names)


def report(name, strict):
    return MUT / f"sweep-{name}{'-strict' if strict else ''}.json"


def current_verifier_sha256(data):
    """Current fingerprint for a saved report, or None for a legacy/incomplete report."""
    script, target = data.get("verifier_script"), data.get("verifier_target")
    if not script or not target:
        return None
    import mutation_sweep
    return mutation_sweep.verifier_fingerprint(script, target)["verifier_sha256"]


def source_is_current(data):
    source, saved = data.get("mutation_source"), data.get("source_sha256")
    if not source or not saved:
        return False
    try:
        current = hashlib.sha256((ROOT / source).read_bytes()).hexdigest()
    except OSError:
        return False
    return current == saved


def reusable_report(path):
    """True only when PATH was graded with the current verifier inputs."""
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    saved = data.get("verifier_sha256")
    return source_is_current(data) and bool(saved) and saved == current_verifier_sha256(data)


def missing_names(chunk, strict, fails, unsweepable):
    """Names in CHUNK that left no report and were not reported as failed or unsweepable.

    A testq job that dies (ssh/rsync drop, remote traceback) prints nothing for the
    names it never reached, so they look like neither a failure nor a report; a
    survey that counts only "survey-fail" lines would call such a chunk clean."""
    flagged = {line.split()[1] for line in fails + unsweepable if len(line.split()) > 1}
    return [n for n in chunk if n not in flagged and not report(n, strict).exists()]


def run(args):
    names = Path(args.names).read_text().split() if args.names else ledger_names(WIFI)
    strict = not args.normal
    todo = [n for n in names if not reusable_report(report(n, strict))]
    chunks = [todo[i:i + args.chunk] for i in range(0, len(todo), args.chunk)]
    LOG.mkdir(parents=True, exist_ok=True)
    log = (LOG / "log").open("a")
    lock = threading.Lock()
    started = time.monotonic()
    print(f"survey: {len(todo)} of {len(names)} names to sweep in {len(chunks)} chunks, {args.lanes} lanes", flush=True)

    def note(text):
        with lock:
            line = f"{round(time.monotonic() - started)}s {text}"
            print(line, flush=True)
            log.write(line + "\n")
            log.flush()

    def lane():
        while True:
            with lock:
                if not chunks:
                    return
                chunk = chunks.pop(0)
            loop = " ".join(shlex.quote(n) for n in chunk)
            script = (f"for n in {loop}; do timeout {args.timeout} python3 -B tools/mutation_sweep.py "
                      f"-j $TESTQ_JOBS \"$n\" > /dev/null 2>&1; s=$?; "
                      f"if [ $s = {UNSWEEPABLE} ]; then echo \"survey-unsweepable $n\"; "
                      f"elif [ $s != 0 ]; then echo \"survey-fail $n $s\"; fi; done")
            cmd = [sys.executable, "-B", "tools/testq.py", "run", "--fetch", "local/mutation"]
            if strict:
                cmd += ["--env", "C3_STRICT_LOGS=1"]
            proc = subprocess.run(cmd + ["--", "bash", "-c", script], cwd=ROOT, capture_output=True, text=True)
            fails = [l for l in proc.stdout.splitlines() if l.startswith("survey-fail")]
            unsweepable = [l for l in proc.stdout.splitlines() if l.startswith("survey-unsweepable")]
            where = next((l for l in proc.stderr.splitlines() if "exit" in l), "?")
            missing = missing_names(chunk, strict, fails, unsweepable)
            broken = proc.returncode != 0 or missing
            note(f"chunk {chunk[0]}..{chunk[-1]} ({len(chunk)}): {where}; {len(fails)} failed"
                 + (f", {len(unsweepable)} unsweepable" if unsweepable else "")
                 + (f"; INCOMPLETE: testq exit {proc.returncode}, {len(missing)} names have no report"
                    if broken else ""))
            for line in fails + unsweepable:
                note("  " + line)
            if broken:
                with lock:
                    lost.extend(missing)
                for n in missing:
                    note(f"  survey-missing {n}")

    lost = []
    threads = [threading.Thread(target=lane) for _ in range(args.lanes)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if lost:
        (LOG / "missing").write_text("".join(n + "\n" for n in sorted(lost)))
        note(f"done, INCOMPLETE: {len(lost)} names have no report (listed in {LOG / 'missing'}); "
             f"rerun `run` to sweep them")
        raise SystemExit(1)
    note("done")


def load_reports(strict):
    reports = []
    for path in sorted(MUT.glob(f"sweep-*{'-strict' if strict else ''}.json")):
        if not strict and path.stem.endswith("-strict"):
            continue
        reports.append(json.loads(path.read_text()))
    return reports


def archive_rates(reports, entries):
    """Per-archive totals: reports, mutants, killed, survivors, uncompilable,
    other, no-mutant and unsweepable counts. Kill rate is killed over killed
    plus survivors (the mutants that compiled and were graded)."""
    rows = {}
    for r in reports:
        entry = entries.get(r.get("function"))
        archive = entry_archive(entry) if entry is not None else "(not in ledger)"
        row = rows.setdefault(archive, dict(reports=0, mutants=0, killed=0, survivors=0, uncompilable=0,
                                            other=0, no_mutants=0, unsweepable=0))
        row["reports"] += 1
        row["mutants"] += r.get("mutants", 0)
        row["killed"] += r.get("killed", 0)
        row["survivors"] += len(r.get("survivors", []))
        row["uncompilable"] += r.get("uncompilable", 0)
        row["other"] += len(r.get("other", []))
        if r.get("unsweepable"):
            row["unsweepable"] += 1
        elif not r.get("mutants"):
            row["no_mutants"] += 1
    for row in rows.values():
        graded = row["killed"] + row["survivors"]
        row["kill_rate"] = round(row["killed"] / graded, 4) if graded else None
    return rows


def unknown_counts(strict, out=None):
    """{function: (unknown survivors, classification summary or None)} from
    survivor_classify.py's cache. A report with survivors but no current
    classification counts every survivor as unknown (and is marked unclassified)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import survivor_classify  # noqa: E402
    counts = {}
    for path in sorted(MUT.glob(f"sweep-*{'-strict' if strict else ''}.json")):
        if not strict and path.stem.endswith("-strict"):
            continue
        r = json.loads(path.read_text())
        if not r.get("survivors"):
            continue
        c = survivor_classify.load_classification(path, out or survivor_classify.OUT)
        if c is None or c.get("error"):
            counts[r["function"]] = (len(r["survivors"]), None)
        else:
            counts[r["function"]] = (c["counts"]["unknown"], c)
    return counts


def rank(args):
    strict = not args.normal
    reports = load_reports(strict)
    unknown = unknown_counts(strict, args.classified) if args.unknown_only else {}
    rows = []
    for r in reports:
        if r.get("unsweepable"):
            continue
        survivors = len(r.get("survivors", []))
        if args.unknown_only:
            survivors = unknown.get(r.get("function"), (0, None))[0]
        rows.append((survivors, r.get("mutants", 0), r.get("function"), len(r.get("other", []))))
    rows.sort(key=lambda row: (-row[0], -row[1]))
    total_m = sum(r[1] for r in rows)
    total_s = sum(r[0] for r in rows)
    empty = sum(1 for r in rows if r[1] == 0)  # "no_mutable_body": measured nothing, not clean
    unsweepable = [r for r in reports if r.get("unsweepable")]
    print(f"{len(reports)} reports, {total_m} mutants, {total_s} survivors; "
          f"{sum(1 for r in rows if r[0] == 0 and r[1])} with none; {empty} with no mutants; "
          f"{len(unsweepable)} unsweepable")
    entries = json.loads((ROOT / "tools" / "replacements.json").read_text())["entries"]
    print(f"{'archive':28s} {'reports':>7s} {'mutants':>7s} {'killed':>7s} {'surv':>6s} {'uncomp':>6s} "
          f"{'other':>5s} {'empty':>5s} {'unsw':>4s} kill-rate")
    for archive, row in sorted(archive_rates(reports, entries).items()):
        rate = f"{100 * row['kill_rate']:.1f}%" if row["kill_rate"] is not None else "-"
        print(f"{archive:28s} {row['reports']:7d} {row['mutants']:7d} {row['killed']:7d} {row['survivors']:6d} "
              f"{row['uncompilable']:6d} {row['other']:5d} {row['no_mutants']:5d} {row['unsweepable']:4d} {rate}")
    for r in unsweepable:
        print(f"unsweepable {r['function']}: {r['unsweepable']}")
    if args.unknown_only:
        classified = [c for _, c in unknown.values() if c is not None]
        totals = {k: sum(c["counts"][k] for c in classified) for k in ("equivalent", "assert_log", "dead", "unknown")}
        unclassified = sum(n for n, c in unknown.values() if c is None)
        stale = sum(1 for c in classified if c.get("stale"))
        print(f"survivor classes (survivor_classify.py): {totals}; {unclassified} survivors in "
              f"{sum(1 for _, c in unknown.values() if c is None)} unclassified reports counted as unknown; "
              f"{stale} classified reports are stale")
        print("functions by unknown survivors (proven equivalent, assert/log-only and dead mutants removed):")
    for survivors, mutants, name, other in rows[:args.top]:
        if args.unknown_only and not survivors:
            break
        mark = ""
        if args.unknown_only:
            c = unknown.get(name, (0, None))[1]
            mark = "  unclassified" if c is None else "  STALE" if c.get("stale") else ""
        print(f"{survivors:5d}/{mutants:<5d} {name}" + (f"  other={other}" if other else "") + mark)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    l = sub.add_parser("list")
    l.add_argument("--archives", default=",".join(WIFI))
    r = sub.add_parser("run")
    r.add_argument("--lanes", type=int, default=3)
    r.add_argument("--chunk", type=int, default=20)
    r.add_argument("--timeout", type=int, default=900, help="seconds per function sweep")
    r.add_argument("--normal", action="store_true", help="normal log mode instead of strict")
    r.add_argument("--names", help="file of names (default: every Wi-Fi ledger body with a source)")
    k = sub.add_parser("rank")
    k.add_argument("--normal", action="store_true")
    k.add_argument("--top", type=int, default=60)
    k.add_argument("--unknown-only", action="store_true",
                   help="rank by survivors survivor_classify.py could not prove harmless (run it first)")
    k.add_argument("--classified", type=Path, help="survivor_classify.py output directory "
                   "(default local/survivor-classify)")
    args = parser.parse_args()
    if args.action == "list":
        print("\n".join(ledger_names(tuple(args.archives.split(",")))))
    elif args.action == "run":
        run(args)
    else:
        rank(args)


if __name__ == "__main__":
    main()
