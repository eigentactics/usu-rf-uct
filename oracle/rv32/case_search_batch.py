#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyelftools==0.33", "unicorn==2.1.4"]
# ///
"""Run case_search.py over every exempt body of one archive, in parallel.

The bodies are those with an entry in verify.py's assert_hangs table (only they have
branch outcomes left to reach). Each body is searched against retail with its ledger
C source as the candidate (divergences are reported, never used to choose cases), and
with --write its searched cases land in the archive's case directory. --resume continues
from the stored cases. One summary per body goes to OUT/<name>.json; OUT/summary.json
collects them.

  python3 -B oracle/rv32/case_search_batch.py libphy.a [-j N] [--seconds S] [--write]
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "tools"))
from catalog import TARGETS, MEMBER_ARCHIVE  # noqa: E402
import regress  # noqa: E402

LINE = re.compile(r'^        "([^"]+)": \{([^}]*)\},')


def exempt_names(archive):
    names = {n for n, t in TARGETS.items() if MEMBER_ARCHIVE.get(t[0]) == archive}
    out = []
    for line in (HERE / "verify.py").read_text().splitlines():
        m = LINE.match(line)
        if m and m.group(1) in names:
            out.append(m.group(1))
    return out


def sources(names):
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    jobs, _ = regress.plan({k: v for k, v in ledger.items() if k.split("@")[0] in names})
    return {j["target"]: j["source"] for j in jobs if j["target"] in names}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archive")
    p.add_argument("names", nargs="*", help="restrict to these bodies")
    p.add_argument("-j", "--jobs", type=int, default=int(os.environ.get("TESTQ_JOBS", os.cpu_count() or 4)))
    p.add_argument("--seconds", type=float, default=300)
    p.add_argument("--iters", type=int, default=200000)
    p.add_argument("--stale", type=int, default=20000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--write", action="store_true")
    p.add_argument("--strict-domain", action="store_true", help="pass --strict-domain (libbtdm_app round 2)")
    p.add_argument("--case-dir", type=Path, help="search from and write to this copy of the archive's case "
                   "directory (--out of case_search.py) instead of the tracked one")
    p.add_argument("--shard", help="K/N: only every N-th body starting at K (one testq job per shard)")
    p.add_argument("--out", type=Path, default=ROOT / "local/regress/case-search")
    p.add_argument("--copy-to", type=Path, help="also copy the archive's case files here at the end "
                   "(testq empties --fetch directories before a job, so a --resume run fetches this copy)")
    a = p.parse_args()
    names = [n for n in exempt_names(a.archive) if not a.names or n in a.names]
    if a.shard:
        k, n = map(int, a.shard.split("/"))
        names = names[k::n]
    src = sources(set(names))
    a.out.mkdir(parents=True, exist_ok=True)

    def argv_for(name):
        argv = ["uv", "run", "-q", "--script", str(HERE / "case_search.py"), name, "--seconds", str(a.seconds),
                "--iters", str(a.iters), "--stale", str(a.stale), "--seed", str(a.seed),
                "--summary", str(a.out / f"{name}.json"), "--divergences", str(a.out / f"{name}.div.json")]
        if name in src:
            argv += ["--source", str(ROOT / src[name])]
        if a.write:
            argv.append("--write")
        if a.strict_domain:
            argv.append("--strict-domain")
        if a.case_dir:
            argv += ["--out", str(a.case_dir)]
        if a.resume:
            argv.append("--resume")
        return argv

    def finish(name, proc):
        out, err = proc.communicate()
        path = a.out / f"{name}.json"
        row = json.loads(path.read_text()) if proc.returncode == 0 and path.is_file() else \
            dict(function=name, error=(err or out)[-1500:])
        row["source"] = src.get(name)
        print(json.dumps({k: row.get(k) for k in ("function", "both_before", "both_after", "total", "new_cases",
                                                  "divergences", "error")}), flush=True)
        return row

    # (The script directory holds a queue.py, so no thread pool: a plain process pool.)
    pending, running, rows = list(names), {}, {}
    while pending or running:
        while pending and len(running) < a.jobs:
            name = pending.pop(0)
            (a.out / f"{name}.json").unlink(missing_ok=True)
            running[name] = subprocess.Popen(argv_for(name), cwd=ROOT, stdout=subprocess.PIPE,
                                             stderr=subprocess.PIPE, text=True)
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                rows[name] = finish(name, proc)
                del running[name]
        time.sleep(0.2)
    rows = [rows[n] for n in names]
    (a.out / "summary.json").write_text(json.dumps(rows, indent=1) + "\n")
    if a.copy_to:
        import shutil
        from targets import PHY_SEARCH_DIRS, BTDM_SEARCH_FAMILIES
        dirs = {**PHY_SEARCH_DIRS, **dict.fromkeys(BTDM_SEARCH_FAMILIES, "btdm_cases")}
        a.copy_to.mkdir(parents=True, exist_ok=True)
        for name in names:
            path = (a.case_dir or HERE / dirs[TARGETS[name][3]]) / f"{name}.json"
            if path.is_file():
                shutil.copy(path, a.copy_to / path.name)
    before = sum(r.get("both_before", 0) for r in rows)
    after = sum(r.get("both_after", 0) for r in rows)
    print(json.dumps(dict(bodies=len(rows), both_before=before, both_after=after,
                          new_cases=sum(r.get("new_cases", 0) for r in rows),
                          divergent=[r["function"] for r in rows if r.get("divergences")],
                          errors=[r["function"] for r in rows if "error" in r])))


if __name__ == "__main__":
    main()
