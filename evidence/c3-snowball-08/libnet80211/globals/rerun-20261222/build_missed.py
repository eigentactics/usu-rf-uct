#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Missed-rows table for the 2026-12-22 globflow re-run (pp-refresh).

    python3 -B build_missed.py RUNDIR OLDDIR HELD.json [HELD2.json ...] > missed-rows.tsv

RUNDIR holds order_sweep.py's union files (GROUP-SCOPE-union.json); OLDDIR the committed census
texts, each named as its CENSUSES key with "/" replaced by "_" (git show origin/main:... for the
libnet80211 ones, git show fd3205aa:... for census-gpm). For each committed census, missed_rows.py lists the union rows it
lacks. Rows are then sorted into:
  withheld  the committed file says it withheld rows of this kind (held, private); these are counted
            only, and the count is checked against the file's own withheld count
  held      a row naming a held body (HELD*.json, untracked): counted only
  missed    every other row: listed
Scope N is each census's own scope (libnet80211.a, or libpp.a for g_pm, with the ROM ld names);
scope A adds the other 16 archives and the rev0/rev3/rev101 ROM ELFs. Scope-A rows outside the
census's own archive are listed apart ("beyond scope"): the committed census stood for them by its
ESC_EXT rows or did not reach them."""
import collections
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# committed census -> (group, targets compared, kinds the file withheld and how many rows)
CENSUSES = {
    "globals/census-gic.txt": ("gic", None, {}),
    "globals/census-nvs.txt": ("nvs", None, {"INDEXED+BULK": 33}),
    "ptapply/census-gic16.txt": ("gic16pt", None, {}),
    "refresh/census-gic16.txt": ("gic16pt", ["g_ic:16-19"], {"ESC": 4}),
    "refresh/census-gic628.txt": ("gic628", None, {"INDEXED": 3, "ESC": 4}),
    "proofs2/census-p2.txt": ("p2", ["g_wifi_menuconfig:97-97", "g_ic:116-119", "g_wifi_nvs:0-3"], {}),
    # libpp/refresh/census-gpm.txt as committed at fd3205aa (before these fixes); OLDDIR name below
    "libpp/refresh/census-gpm.txt": ("gpm", None, {}),
}


def main():
    rundir, olddir, *heldf = sys.argv[1:]
    held = set()
    for h in heldf:
        held |= set(json.load(open(h)))
    hre = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(map(re.escape, sorted(held))) + r")(?![A-Za-z0-9_])") if held else None
    print("census\tscope\ttarget\tkind\tarchive\tfunction\tsite\ttext\toffsets\tstatus")
    summary = []
    for cfile, (group, targets, withheld) in CENSUSES.items():
        old = os.path.join(olddir, cfile.replace("/", "_"))
        for scope in (("A",) if group == "gpm" else ("N", "A")):   # census-gpm was itself an all-archive run
            new = os.path.join(rundir, f"{group}-{scope}-union.json")
            if not os.path.exists(new):
                summary.append((cfile, scope, {"not run": 1}, {}, withheld))
                continue
            out = subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(HERE), "missed_rows.py"), new, old]
                                 + (targets or []), capture_output=True, text=True, check=True).stdout
            rows = json.loads(out)
            own = "libpp.a" if group == "gpm" else "libnet80211.a"
            c = collections.Counter()
            wk = collections.Counter()
            for r in rows:
                t, kind, arch, fn, site, text, iv, why = r
                cls = "ESC" if kind.startswith("ESC") and kind not in ("ESC_MEM", "ESC_STK") else kind
                wkey = next((k for k in withheld if cls in k.split("+")), None)
                if arch == own and why == "site absent" and wkey:
                    # rows of a kind the file withheld; the total is checked against its count below
                    wk[wkey] += 1
                    c["withheld"] += 1
                    continue
                if hre and hre.search(" ".join(map(str, (fn, text)))):
                    c["held"] += 1
                    continue
                status = "missed" if arch == own else "beyond scope"
                c[status] += 1
                print(f"{cfile}\t{scope}\t{t}\t{kind}\t{arch}\t{fn}\t{site}\t{text}\t{json.dumps(iv)}\t{status} ({why})")
            summary.append((cfile, scope, dict(c), dict(wk), withheld))
    for cfile, scope, c, wk, withheld in summary:
        print(f"# {cfile}\t{scope}\t{json.dumps(c, sort_keys=True)}\twithheld-candidates {json.dumps(wk, sort_keys=True)} vs file {json.dumps(withheld, sort_keys=True)}")


if __name__ == "__main__":
    main()
