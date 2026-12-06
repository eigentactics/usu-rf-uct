#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Count a transmitter's beacons and FCS failures on the rig counter (rf-debug/rig-counter).

    rigcount.py PORT --channel 6 --bssid 02:00:00:00:00:0f [--seconds 20] [--json OUT]

Retunes the counter, discards --settle seconds, then sums the counter's per-second reports.
For each --bssid it prints beacons per second, its address-matched FCS-failed frames as a
fraction of all its frames, and the fraction of strong frames (RSSI >= -55 dBm, a board a few
cm away) that failed. Exits 0 when every bssid decodes at least --min-beacons beacons/s and both
failure fractions are below --max-fail-pct, 1 otherwise. Rates use the counter's own window
lengths (ms=), so a host that stalls the console does not skew them.
"""
import argparse
import json
import re
import sys
import time

CNT = re.compile(r"^CNT \d+ ch=(\d+) ms=(\d+) all=(\d+) fail=(\d+) strong_ok=(\d+) strong_fail=(\d+)$")
TX = re.compile(r"^TX ([0-9a-f:]{17}) b=(\d+) p=(\d+) ok=(\d+) fail=(\d+) rssi=(-?\d+)$")


def summarize(lines, channel, bssids):
    """Fold counter lines (after the settle period) into per-bssid totals."""
    ms = seconds = strong_ok = strong_fail = 0
    per = {b: {"beacons": 0, "ok": 0, "fail": 0, "rssi": []} for b in bssids}
    current = False
    for line in lines:
        if (m := CNT.match(line)):
            current = int(m[1]) == channel
            if current:
                seconds += 1
                ms += int(m[2])
                strong_ok += int(m[5])
                strong_fail += int(m[6])
        elif current and (m := TX.match(line)) and m[1] in per:
            row = per[m[1]]
            row["beacons"] += int(m[2])
            row["ok"] += int(m[4])
            row["fail"] += int(m[5])
            if int(m[4]):
                row["rssi"].append(int(m[6]))
    report = {"channel": channel, "seconds": seconds, "strong_ok": strong_ok, "strong_fail": strong_fail,
              "strong_fail_pct": round(100 * strong_fail / max(1, strong_ok + strong_fail), 1), "bssids": {}}
    for bssid, row in per.items():
        report["bssids"][bssid] = {
            "beacons_per_s": round(1000 * row["beacons"] / ms, 2) if ms else 0.0,
            "frames_ok": row["ok"], "frames_fail": row["fail"],
            "fail_pct": round(100 * row["fail"] / max(1, row["ok"] + row["fail"]), 1),
            "rssi": round(sum(row["rssi"]) / len(row["rssi"])) if row["rssi"] else None}
    return report


def judge(report, min_beacons, max_fail_pct):
    problems = []
    if report["seconds"] == 0:
        problems.append("no counter reports on the channel")
    if report["strong_fail_pct"] >= max_fail_pct:
        problems.append(f"strong frames {report['strong_fail_pct']}% FCS-failed")
    for bssid, row in report["bssids"].items():
        if row["beacons_per_s"] < min_beacons:
            problems.append(f"{bssid}: {row['beacons_per_s']} beacons/s")
        if row["fail_pct"] >= max_fail_pct:
            problems.append(f"{bssid}: {row['fail_pct']}% of its frames FCS-failed")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("port")
    parser.add_argument("--channel", type=int, required=True)
    parser.add_argument("--bssid", action="append", required=True, type=str.lower)
    parser.add_argument("--seconds", type=float, default=20)
    parser.add_argument("--settle", type=float, default=3)
    parser.add_argument("--min-beacons", type=float, default=8)
    parser.add_argument("--max-fail-pct", type=float, default=5)
    parser.add_argument("--json")
    args = parser.parse_args()
    import serial  # pyserial; imported here so the summary code loads without it
    with serial.Serial(args.port, 115200, timeout=0.3) as port:
        port.reset_input_buffer()
        port.write(f"ch {args.channel}\n".encode())
        deadline = time.monotonic() + args.settle
        while time.monotonic() < deadline:
            port.read(4096)
        data = b""
        deadline = time.monotonic() + args.seconds
        while time.monotonic() < deadline:
            data += port.read(4096)
    lines = data.decode("latin1").splitlines()
    # Each CNT line opens its window's TX rows. The first may cover time before the settle
    # period ended; drop it.
    first = next((i for i, line in enumerate(lines) if CNT.match(line)), len(lines))
    second = next((i for i, line in enumerate(lines) if i > first and CNT.match(line)), len(lines))
    # The last report's TX rows may be cut off at the deadline; drop that window too.
    last = max((i for i, line in enumerate(lines) if CNT.match(line)), default=0)
    report = summarize(lines[second:last], args.channel, args.bssid)
    report["problems"] = judge(report, args.min_beacons, args.max_fail_pct)
    report["verdict"] = "fail" if report["problems"] else "pass"
    text = json.dumps(report, indent=2)
    if args.json:
        with open(args.json, "w") as out:
            out.write(text + "\n")
    print(text)
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
