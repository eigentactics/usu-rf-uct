#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Reduce one S3 reach phase (a run_ab.py output directory, its coverage report and its image audits) to the public
evidence files under evidence/s3-reach-NN/PHASE/:

  run.json       schema s3-reach-run/1: the images run (name and .bin SHA-256), per round the image, its outcome,
                 the workload phases in order, the channels the board reported (connect lines), the TX-power steps
                 with their read-back, and the radio limits (AP 0 dBm, board cap)
  outcome.json   per round, the outcome of each image (the pairing: retail and ours in the same round)
  coverage.json  schema s3-reach-coverage/1: the coverage image's ELF SHA-256, the workload, and each reached ledger
                 body with its verified callers (caller name, call site, call8/callx8), plus the counts of rejected lines
  audits.json    per image: build_radio.py's verdict and counts (libphy, libcoexist), whether it holds non-strong code,
                 and whether it is a coverage (instrumented) build

Nothing else is kept: no IP or MAC addresses, SSIDs, serial ports or lines, host names, station dumps or raw logs.

    s3_reach_reduce.py RUN_DIR COVERAGE.json --audit AUDIT.json ... --images images.sha256 --phase reach2-none \\
        --workload s3-reach-01/none-ch6-3-6 --board-cap 10 --ap-dbm 0 --out evidence/s3-reach-01/reach2-none
"""
import argparse
import json
import re
from pathlib import Path

CHANNEL = re.compile(r"\bchannel=(\d+)\b")


def run_rows(run_dir):
    rows = []
    for path in sorted(Path(run_dir).glob("*-r*-*/run.json")):
        raw = json.loads(path.read_text())
        phy = raw.get("phy") or {}
        channels = sorted({int(c) for line in (raw.get("serial") or {}).get("connect_lines", []) for c in CHANNEL.findall(line)})
        steps = [dict(dbm=s.get("dbm"), readback_qdbm=s.get("readback_qdbm"))
                 for s in (phy.get("txpower") or {}).get("steps", [])]
        rows.append(dict(round=raw.get("round"), image=raw.get("image"), sha256=raw.get("sha256"), outcome=raw.get("outcome"),
                         phases=[p.get("name") if isinstance(p, dict) else p for p in raw.get("phases", [])],
                         channels=channels, txpower_steps=steps,
                         calibration_boots=sum(1 for p in raw.get("phases", []) if str(p.get("name") if isinstance(p, dict) else p).startswith("boot-"))))
    return sorted(rows, key=lambda r: (r["round"], r["image"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("coverage", type=Path)
    parser.add_argument("--audit", type=Path, action="append", required=True)
    parser.add_argument("--images", type=Path, required=True, help="images.sha256 of the image set")
    parser.add_argument("--phase", required=True)
    parser.add_argument("--workload", required=True)
    parser.add_argument("--board-cap", type=int, required=True)
    parser.add_argument("--ap-dbm", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = run_rows(args.run_dir)
    images = {}
    for line in args.images.read_text().splitlines():
        sha, name = line.split()
        images[Path(name).stem] = sha
    used = {row["image"] for row in rows}
    run = {"schema": "s3-reach-run/1", "phase": args.phase, "workload": args.workload, "security": "wpa2",
           "ap_tx_power_dbm": args.ap_dbm, "board_max_tx_power_dbm": args.board_cap,
           "images": {name: sha for name, sha in sorted(images.items()) if name in used}, "rounds": rows}
    for row in rows:
        if images.get(row["image"]) != row["sha256"]:
            raise SystemExit(f"round {row['round']} {row['image']}: run.json sha256 is not the image set's")
    outcome = {"phase": args.phase, "rounds": {}}
    for row in rows:
        outcome["rounds"].setdefault(str(row["round"]), {})[row["image"]] = row["outcome"]
    report = json.loads(args.coverage.read_text())
    coverage = {"schema": "s3-reach-coverage/1", "phase": args.phase, "workload": report["workload"],
                "image_elf_sha256": report["image_elf_sha256"], "cover_done": report.get("cover_done"),
                "reached": {key: [dict(caller=o["caller"], site=o["site"], insn=o["insn"], in_rom=o["in_rom"])
                                  for o in row["observations"]] for key, row in sorted(report["reached"].items())},
                "rejected_lines": len(report.get("rejected", []))}
    audits = {}
    for path in args.audit:
        raw = json.loads(path.read_text())
        name = raw["image"].split("_", 2)[-1] if raw["image"].startswith("coex_station_") else raw["image"]
        audits[name] = {"audit": raw["audit"], "coverage_build": bool(raw.get("coverage")),
                        "includes_non_strong_code": bool(raw.get("INCLUDES_NON_STRONG_CODE")),
                        "libphy": (raw.get("libphy") or {}).get("counts"), "libcoexist": (raw.get("libcoexist") or {}).get("counts"),
                        "sha256": images.get(name)}
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in (("run.json", run), ("outcome.json", outcome), ("coverage.json", coverage), ("audits.json", audits)):
        (args.out / name).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"{args.phase}: {len(rows)} runs, {len(coverage['reached'])} bodies reached -> {args.out}")


if __name__ == "__main__":
    main()
