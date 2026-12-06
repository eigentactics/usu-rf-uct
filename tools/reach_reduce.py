#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce one coverage capture round to the public form reach_receipts.py collect reads.

A capture round (capture-passive-pair.py output, with coverage.json from coverage_report.py) holds
serial logs, ports, interface names and the test network's identity. None of that is published.
This writes, under evidence/FIXTURE/ROUND/:

  run.json       the flashed retail and source image SHA-256s, channel, security mode, the AP
                 card's set and read-back TX power, and the workload flags of the build;
  outcome.json   the paired scenarios' outcomes and the run time;
  coverage.json  the source ELF's SHA-256, the probe totals, and per reached ledger body its key,
                 member, ledger coverage at the time, and first caller (a function name, or a bare
                 address only inside the mask ROM).

ROUND must carry the run's UTC timestamp (YYYYMMDDTHHMMSS) so receipts get the run date.

BLE rounds (tools/ble-board-pair.py) name the reconstructed image "removed" and have no channel or
test AP; --ble records them under the same keys ("source", security "ble", channel null) with the
peer kind, so reach_receipts.py collect reads both alike.

    python3 -B tools/reach_reduce.py CAPTURE_DIR ELF evidence/c3-reach-01/open-20261206T104500 \\
        --flag extra --flag cand --flag cand2 --flag coverage=libpp.a,libphy.a,libcoexist.a,libcore.a
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = re.compile(r"20\d{6}T\d{6}")
SAFE_FLAG = re.compile(r"^[A-Za-z0-9_.,=+-]+$")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mesh_to_ble(run, outcome):
    """tools/ble-mesh-pair.py output (one round): scenarios as a list, images keyed dut:NAME."""
    images = {k.split(":", 1)[1]: v for k, v in run["images"].items() if k.startswith("dut:") and k != "dut:restore"}
    scenarios = {s["name"]: {"outcome": s["outcome"], "lost": s.get("lost")} for s in outcome["scenarios"]}
    run = {"images": images, "adapter": "c3-mesh-provisioner"}
    outcome = {"order": [s["name"] for s in outcome["scenarios"]], "scenarios": scenarios,
               "rig_error": outcome.get("rig_error"), "seconds": outcome.get("seconds")}
    return run, outcome


def reduce(capture, elf, out, flags, ble=False, mesh=False):
    capture, out = Path(capture), Path(out)
    if not STAMP.search(out.name):
        raise SystemExit(f"{out.name}: the round name must carry a YYYYMMDDTHHMMSS timestamp")
    if not str(out.resolve()).startswith(str((ROOT / "evidence").resolve()) + "/"):
        raise SystemExit("output must be under evidence/")
    for flag in flags:
        if not SAFE_FLAG.match(flag):
            raise SystemExit(f"flag {flag!r}: letters, digits and _.,=+- only")
    run = json.loads((capture / "run.json").read_text())
    outcome = json.loads((capture / "outcome.json").read_text())
    coverage = json.loads((capture / "coverage.json").read_text())
    if mesh:
        run, outcome = mesh_to_ble(run, outcome)
        ble = True
    if ble:
        rename = {"removed": "source"}
        run = {"images": {rename.get(k, k): v for k, v in run["images"].items()}, "channel": None,
               "security": "ble", "softap_client": False, "ble_peer": run.get("adapter")}
        outcome = dict(outcome, order=[rename.get(k, k) for k in outcome["order"]],
                       scenarios={rename.get(k, k): v for k, v in outcome["scenarios"].items()})
    power = run.get("ap_tx_power") or {}
    reduced_run = {
        "schema": "c3-reach-run/1",
        "images": {"retail": run["images"]["retail"], "source": run["images"]["source"]},
        "channel": run["channel"],
        "security": run["security"],
        "softap_client": bool(run.get("softap_client")),
        "ap_tx_power_dbm": {"set": power.get("set_dbm"), "read_back": power.get("reported_dbm")},
        "workload_flags": sorted(flags),
    }
    if ble:
        reduced_run["ble_peer"] = {"c3-peer": "c3-central", "c3-mesh-provisioner": "c3-mesh-provisioner"}.get(
            run.get("ble_peer"), "host-adapter")
        del reduced_run["ap_tx_power_dbm"]
    reduced_outcome = {
        "order": outcome["order"],
        "scenarios": {k: {kk: vv for kk, vv in v.items() if kk in ("outcome", "lost")}
                      for k, v in outcome["scenarios"].items()},
        "rig_error": None if outcome.get("rig_error") is None else "recorded (not published)",
        "seconds": outcome.get("seconds"),
    }
    rows = [{"key": r["key"], "member": r["member"], "coverage": r["coverage"], "caller": r["caller"]}
            for r in coverage["reached_bodies"]]
    reduced_coverage = {
        "schema": "c3-reach-coverage/1",
        "elf_sha256": sha256(elf),
        "probe": coverage.get("probe"),
        "reached": coverage.get("reached"),
        "reached_by_status": coverage.get("reached_by_status"),
        "reached_bodies": sorted(rows, key=lambda r: r["key"]),
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("run.json", reduced_run), ("outcome.json", reduced_outcome),
                       ("coverage.json", reduced_coverage)):
        (out / name).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    return reduced_run, reduced_outcome, reduced_coverage


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("capture", type=Path)
    ap.add_argument("elf", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--flag", action="append", default=[])
    ap.add_argument("--ble", action="store_true", help="a tools/ble-board-pair.py round")
    ap.add_argument("--mesh", action="store_true", help="a tools/ble-mesh-pair.py round (one round)")
    args = ap.parse_args(argv)
    run, outcome, coverage = reduce(args.capture, args.elf, args.out, args.flag, ble=args.ble, mesh=args.mesh)
    print(f"{args.out}: {outcome['scenarios']}, {len(coverage['reached_bodies'])} reached bodies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
