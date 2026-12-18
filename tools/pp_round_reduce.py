#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce a pp-features round (bench/app-ab/pp_round.py; C3 snowball 07, evidence/c3-snowball-07) to
the files tools/reach_receipts.py collects: outcome.json and run.json, next to the coverage.json that
tools/coverage_report.py makes from the instrumented image's serial log.

    pp_round_reduce.py ROUND_DIR --order retail ours cov romov --source cov --output DIR

Each image passes when pp_round.py says so (every phase finished, the station reconnected after
the beacon miss). The pass list is each image's phase results with run-dependent counts removed
(disconnects); pass_markers_match is true only when every image printed the same list. Nothing
identifying the rig (SSID, BSSID, MACs, IPs, host names) is copied.
"""
import argparse
import json
import re
from pathlib import Path

VOLATILE = re.compile(r"\s*\b(disconnects)=\S+")
PHASES = ("ps-max", "beacon-miss", "csi", "connectionless")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("round_dir", type=Path)
    ap.add_argument("--order", nargs="+", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    rnd = json.loads((args.round_dir / "round.json").read_text())
    scenarios, images, lists = {}, {}, {}
    for name in args.order:
        rec = rnd["images"][name]
        lists[name] = [f"{p} {VOLATILE.sub('', rec['phases'].get(p) or 'missing')}" for p in PHASES]
        label = "source" if name == args.source else name
        images[label] = rec["sha256"]
        scenarios[label] = {"outcome": "passed" if rec["passed"] else "failed", "pass": lists[name]}
    match = len({json.dumps(v) for v in lists.values()}) == 1
    if not match:
        scenarios["source"]["outcome"] = "failed"
    order = ["source" if n == args.source else n for n in args.order]
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "outcome.json").write_text(json.dumps(
        {"order": order, "pass_markers_match": match, "rig_error": None, "scenarios": scenarios}, indent=1,
        sort_keys=True) + "\n")
    (args.output / "run.json").write_text(json.dumps(
        {"schema": "c3-reach-run/1", "ble_peer": None, "channel": rnd["channel"], "images": images,
         "security": rnd["security"], "softap_client": False,
         "ap_tx_power_dbm": (rnd.get("ap_tx_power") or {}).get("set_dbm"),
         "workload": {"app": "bench/app-ab/apps/pp-features", "phases": list(PHASES),
                      "beacon_miss": f"the rig's own AP taken down for {rnd.get('ap_down_s')} s and brought back",
                      "csi": "frames counted only when their source is the AP's BSSID; nothing else read",
                      "connectionless": "ESP-NOW broadcast on channel 6 from this board alone",
                      "radio": "country 01 channels 1-6 manual; board TX capped at 10 dBm"},
         "workload_flags": ["pp-features", "ps-max-listen3", "beacon-miss-ap-down", "csi-count", "connectionless-espnow"]},
        indent=1, sort_keys=True) + "\n")
    print(f"{args.output}: " + ", ".join(f"{k} {v['outcome']}" for k, v in scenarios.items()) +
          f"; phase lists match: {match}")
    return 0 if match and all(v["outcome"] == "passed" for v in scenarios.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
