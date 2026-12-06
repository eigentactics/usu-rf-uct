#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tabulate an app-ab run directory (run_ab.py --output) as Markdown, and JSON with --json.

    python3 -B bench/app-ab/report.py local/app-ab/runs/ab1 [more dirs...] [--json OUT]
"""
import argparse
import collections
import json
from pathlib import Path
import re
import statistics


def delta(record, key):
    """Host-side station counter change across the load (the AP's view of the board)."""
    before, after = record.get("station_before", {}), record.get("station_after", {})
    try:
        return int(after[key]) - int(before.get(key, 0))
    except (KeyError, ValueError):
        return None


def row(record):
    load = record.get("load", {})
    hello, blob, echo = (load.get(k, {}) for k in ("hello", "blob", "echo"))
    status = record.get("final_status", {})
    serial = record.get("serial", {})
    return {
        "security": record["security"], "round": record["round"], "image": record["image"],
        "outcome": record.get("outcome"),
        "to_ip_s": record.get("seconds", {}).get("to_ip"),
        "hello_ok": f"{hello.get('ok')}/{hello.get('requests')}",
        "hello_p50": hello.get("latency", {}).get("p50_ms"), "hello_p90": hello.get("latency", {}).get("p90_ms"),
        "hello_p99": hello.get("latency", {}).get("p99_ms"),
        "blob_ok": f"{blob.get('ok')}/{blob.get('requests')}",
        "blob_kib_s": blob.get("throughput_kib_s", {}).get("median"),
        "blob_min_kib_s": blob.get("throughput_kib_s", {}).get("min"),
        "echo_ok": f"{echo.get('ok')}/{echo.get('requests')}",
        "echo_p50": echo.get("latency", {}).get("p50_ms"), "echo_p90": echo.get("latency", {}).get("p90_ms"),
        "load_s": record.get("seconds", {}).get("load"),
        "delay_ok": f"{load['delay']['ok']}/{load['delay']['requests']}" if load.get("delay", {}).get("requests") else "-",
        "delay_over_p50": load.get("delay", {}).get("overhead", {}).get("p50_ms"),
        "delay_over_p90": load.get("delay", {}).get("overhead", {}).get("p90_ms"),
        "disconnects": status.get("disconnects", len(serial.get("disconnect_lines", []))),
        "rssi": status.get("rssi"), "min_heap": status.get("min_heap"),
        "ap_tx_retries": delta(record, "tx_retries"), "ap_tx_packets": delta(record, "tx_packets"),
        "ap_rx_packets": delta(record, "rx_packets"), "ap_rx_drop_misc": delta(record, "rx_drop_misc"),
        "ap_rx_bitrate": record.get("station_after", {}).get("rx_bitrate"),
        "ap_tx_bitrate": record.get("station_after", {}).get("tx_bitrate"),
        "resets": serial.get("resets"),
    }


COLUMNS = ["security", "round", "image", "outcome", "to_ip_s", "hello_ok", "hello_p50", "hello_p90", "hello_p99",
           "blob_ok", "blob_kib_s", "blob_min_kib_s", "echo_ok", "echo_p50", "echo_p90", "delay_ok",
           "delay_over_p50", "delay_over_p90", "load_s", "disconnects",
           "rssi", "min_heap", "ap_rx_packets", "ap_rx_drop_misc", "ap_tx_packets", "ap_tx_retries", "ap_rx_bitrate"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = []
    for directory in args.runs:
        for path in sorted(directory.glob("*/run.json"), key=lambda p: p.stat().st_mtime):
            r = row(json.loads(path.read_text()))
            r["run"] = f"{directory.name}/{path.parent.name}"
            rows.append(r)
    print("| " + " | ".join(COLUMNS) + " |")
    print("|" + "---|" * len(COLUMNS))
    for r in rows:
        print("| " + " | ".join(str(r[c]) for c in COLUMNS) + " |")
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["security"], r["image"])].append(r)
    print()
    print("| security | image | runs | passed | hello p50 ms | hello p90 ms | blob KiB/s (median per run) | echo p50 ms | AP rx drop misc |")
    print("|---|---|---|---|---|---|---|---|---|")
    for (security, image), items in sorted(groups.items()):
        def spread(key):
            values = [i[key] for i in items if isinstance(i[key], (int, float))]
            return " / ".join(f"{v:g}" for v in values) if values else "-"
        print(f"| {security} | {image} | {len(items)} | {sum(i['outcome'] == 'passed' for i in items)} | "
              f"{spread('hello_p50')} | {spread('hello_p90')} | {spread('blob_kib_s')} | {spread('echo_p50')} | "
              f"{spread('ap_rx_drop_misc')} |")
    scans = [(f"{d.name}/{p.parent.name}", json.loads(p.read_text())) for d in args.runs for p in sorted(d.glob("*/run.json"))]
    scans = [(name, r) for name, r in scans if r.get("serial", {}).get("scans")]
    if scans:
        print()
        print("| run | image | scan type | scans | errors | ms median | ms max | APs median | own AP missing | own AP RSSI |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for name, r in scans:
            for kind, x in r["serial"]["scans"].items():
                print(f"| {name} | {r['image']} | {kind} | {x['n']} | {x['errors']} | {x['ms_median']} | {x['ms_max']} | "
                      f"{x['aps_median']} | {x['self_missing']} | {x['self_rssi_median']} |")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
