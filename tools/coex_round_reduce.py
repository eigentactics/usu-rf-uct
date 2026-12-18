#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a coex-station run_ab.py round (C3 snowball 03, evidence/c3-snowball-03) to the files
tools/reach_receipts.py collects: outcome.json, run.json and, from the instrumented image's serial log,
coverage.json (made separately by tools/wrap_trace_report.py or tools/coverage_report.py).

    coex_round_reduce.py RUN_DIR --order retail ours traced --source traced --flags F [F ...] --output DIR

RUN_DIR is run_ab.py's --output (summary.json, one directory per image). Each image passes when run_ab.py
says so; the pass list is the image's own coex-station step lines in order, with board-specific values
(uptime, address, name) removed:
  APP ble start/ready, APP coex version/preference/status/api done, APP extcoex enable,
  APP teardown ... / done / settled.
pass_markers_match is true only when every image printed the same list. The source scenario is the
instrumented image; it passes only when its run passed and its list matches. Nothing identifying the rig
(SSID, BSSID, IPs, MACs, ports, host names) is copied.
"""
import argparse
import json
import re
from pathlib import Path

STEP = re.compile(r"^APP (ble (start|ready)|coex |extcoex |teardown )")
VOLATILE = re.compile(r"\s(uptime_ms|addr|name)=\S+")


def steps(serial_log):
    out = []
    for line in serial_log.read_text(errors="replace").splitlines():
        text = re.sub(r"^[0-9.]+\s+", "", line).strip()  # run_ab.py prefixes host times
        if STEP.match(text):
            out.append(VOLATILE.sub("", text))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--order", nargs="+", required=True, help="run_ab.py image names, in flashing order")
    ap.add_argument("--source", required=True, help="the instrumented image (scenario 'source')")
    ap.add_argument("--flags", nargs="+", required=True, help="workload flags for run.json")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    summary = json.loads((args.run_dir / "summary.json").read_text())
    runs = {r["image"]: r for r in summary["runs"]}
    scenarios, images, lists = {}, {}, {}
    for name in args.order:
        record = json.loads((args.run_dir / runs[name]["directory"] / "run.json").read_text())
        lists[name] = steps(args.run_dir / runs[name]["directory"] / "serial.log")
        label = "source" if name == args.source else name
        images[label] = record["sha256"]
        scenarios[label] = {"outcome": record["outcome"], "pass": lists[name]}
    match = len({json.dumps(v) for v in lists.values()}) == 1 and bool(next(iter(lists.values())))
    if not match:
        scenarios["source"]["outcome"] = "failed"
    order = ["source" if n == args.source else n for n in args.order]
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "outcome.json").write_text(json.dumps(
        {"order": order, "pass_markers_match": match, "rig_error": None, "scenarios": scenarios,
         "seconds": summary.get("seconds")}, indent=1, sort_keys=True) + "\n")
    (args.output / "run.json").write_text(json.dumps(
        {"schema": "c3-reach-run/1", "ble_peer": None, "channel": 6, "images": images, "security": "wpa2",
         "softap_client": False, "workload_flags": sorted(args.flags)}, indent=1, sort_keys=True) + "\n")
    print(f"{args.output}: " + ", ".join(f"{k} {v['outcome']}" for k, v in scenarios.items()) +
          f"; step lists match: {match} ({len(next(iter(lists.values())))} steps)")
    return 0 if match and all(v["outcome"] == "passed" for v in scenarios.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
