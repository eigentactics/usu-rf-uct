#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Order-independence check for globflow.py (pp-refresh, 2026-12-22).

    python3 -B order_sweep.py globflow.py OUT_PREFIX GLOBFLOW_ARGS...   (without --json)

Runs globflow.py with its default (sorted) worklist under PYTHONHASHSEED 0..3, and with
--order-seed 0..7 (seeded random worklist order). Writes every run's JSON beside OUT_PREFIX, plus
OUT_PREFIX-union.json: the default run with "coverage" replaced by the union over all 12 runs (the
census to cite). Prints one JSON line:
  raw_rows_equal_across_hash_seeds  the default run is reproducible (rows, byte for byte);
  writer_rows_equal_across_orders   STORE/INDEXED/BULK coverage (sites and offsets) is the same in
                                    every order;
  escape_sites_equal_across_orders  the set of escape sites (kind, archive, function, offset, text) is
                                    the same in every order;
  escape_offsets_equal_across_orders  also their offset ranges (widening points move with the order,
                                    so this can be false; the union file covers every order's offsets).
The first three are what a census needs: no order finds a writer, or an escape site, that the
default run lacks."""
import json
import os
import subprocess
import sys
from collections import defaultdict

BIG = 1 << 62


def run(tool, out, args, tag, hashseed, order=None):
    path = f"{out}-{tag}.json"
    if os.environ.get("SWEEP_REUSE") and os.path.exists(path):   # re-evaluate saved runs
        return json.load(open(path))
    env = dict(os.environ, PYTHONHASHSEED=str(hashseed))
    cmd = [sys.executable, "-B", tool, *args, "--json", path] + ([] if order is None else ["--order-seed", str(order)])
    subprocess.run(cmd, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return json.load(open(path))


def union(covs):
    by = defaultdict(list)
    for cov in covs:
        for t, rows in cov.items():
            for row in rows:
                by[(t, *row[:5])] += [(-BIG if a is None else a, BIG if b is None else b) for a, b in row[5]]
    out = {}
    for k, iv in by.items():
        m = []
        for a, b in sorted(iv):
            if m and a <= m[-1][1] + 1:
                m[-1][1] = max(m[-1][1], b)
            else:
                m.append([a, b])
        out[k] = m
    return out


def split(cov):
    w, e, eo = set(), set(), set()
    for t, rows in cov.items():
        for row in rows:
            key = (t, *row[:5])
            if row[0] in ("STORE", "INDEXED", "BULK"):
                w.add((key, json.dumps(row[5])))
            else:
                e.add(key)
                eo.add((key, json.dumps(row[5])))
    return w, e, eo


def main():
    tool, out, *args = sys.argv[1:]
    base = run(tool, out, args, "h0", 0)
    raw = json.dumps(base["targets"], sort_keys=True)
    bw, be, beo = split(base["coverage"])
    res = {"raw_rows_equal_across_hash_seeds": True, "writer_rows_equal_across_orders": True,
           "escape_sites_equal_across_orders": True, "escape_offsets_equal_across_orders": True}
    covs = [base["coverage"]]
    runs = [("h%d" % hs, hs, None) for hs in (1, 2, 3)] + [("o%d" % o, o + 11, o) for o in range(8)]
    for tag, hs, order in runs:
        d = run(tool, out, args, tag, hs, order)
        covs.append(d["coverage"])
        if order is None:
            res["raw_rows_equal_across_hash_seeds"] &= json.dumps(d["targets"], sort_keys=True) == raw
        w, e, eo = split(d["coverage"])
        res["writer_rows_equal_across_orders"] &= w == bw
        res["escape_sites_equal_across_orders"] &= e == be
        res["escape_offsets_equal_across_orders"] &= eo == beo
    u = union(covs)
    cov = {}
    for (t, *row), iv in sorted(u.items(), key=str):
        cov.setdefault(t, []).append(list(row) + [[[None if a == -BIG else a, None if b == BIG else b] for a, b in iv]])
    base["coverage"] = cov
    base["coverage_note"] = "union over PYTHONHASHSEED 0-3 and --order-seed 0-7 (order_sweep.py)"
    json.dump(base, open(f"{out}-union.json", "w"), indent=1, default=str)
    res["writer_sites"] = len(bw)
    res["escape_sites"] = len(be)
    res["raw_rows"] = sum(len(v) for v in base["targets"].values())
    res["limits"] = len(base.get("limits", []))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
