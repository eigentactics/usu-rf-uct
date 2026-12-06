#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tabulate run_ab.py --soak-min sessions as Markdown: one summary row per run, the injected
restarts with their recovery times, and the per-window statistics.

    python3 -B bench/app-ab/soak_report.py local/app-ab/runs/NAME [more...] [--windows] [--json OUT]
"""
import argparse
import json
from pathlib import Path


def fmt(value):
    return "-" if value is None else f"{value:g}" if isinstance(value, (int, float)) else str(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--windows", action="store_true", help="also print every statistics window")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    records = []
    for directory in args.runs:
        for path in sorted(directory.glob("*/run.json"), key=lambda p: p.stat().st_mtime):
            record = json.loads(path.read_text())
            if "soak" in record:
                record["run"] = f"{directory.name}/{path.parent.name}"
                records.append(record)
    print("| run | image | outcome | min | requests | unexpected errors | outage errors | hello p50 / p90 / p99 ms "
          "| echo p50 / p99 ms | blob KiB/s | board disconnects | resets | min heap |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in records:
        soak, serial = r["soak"], r.get("serial", {})
        hello, echo = soak.get("hello", {}), soak.get("echo", {})
        heaps = [int(w["min_heap"]) for w in soak["windows"] if w.get("min_heap")]
        print(f"| {r['run']} | {r['image']} | {r.get('outcome')} | {fmt(soak['minutes'])} | {soak['requests']} | "
              f"{soak['unexpected_errors']} | {soak['outage_errors']} | {fmt(hello.get('p50_ms'))} / "
              f"{fmt(hello.get('p90_ms'))} / {fmt(hello.get('p99_ms'))} | {fmt(echo.get('p50_ms'))} / "
              f"{fmt(echo.get('p99_ms'))} | {fmt(soak.get('blob_kib_s_median'))} | "
              f"{len(serial.get('disconnect_lines', []))} | {serial.get('resets')} | {min(heaps) if heaps else '-'} |")
    print()
    print("| run | image | restart at s | host down done | host up done | board disconnect | board connect "
          "| board ip | first success | recovery after up s | failed requests |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in records:
        for o in r["soak"]["outages"]:
            print(f"| {r['run']} | {r['image']} | {fmt(o['down_s'])} | {fmt(o.get('down_done_s'))} | "
                  f"{fmt(o.get('up_done_s'))} | {fmt(o.get('board_disconnect_s'))} | {fmt(o.get('board_connect_s'))} | "
                  f"{fmt(o.get('board_ip_s'))} | {fmt(o.get('recovered_s'))} | {fmt(o.get('recovery_after_up_s'))} | "
                  f"{o.get('failed_requests')} |")
    if args.windows:
        for r in records:
            print(f"\n### {r['run']} ({r['image']})\n")
            print("| window s | hello ok/err | hello p50 / p99 ms | echo ok/err | echo p50 ms | blob ok/err "
                  "| blob KiB/s | goodput KiB/s | unexpected | heap / min | outage | board events |")
            print("|---|---|---|---|---|---|---|---|---|---|---|---|")
            for w in r["soak"]["windows"]:
                h, e, b = w["hello"], w["echo"], w["blob"]
                print(f"| {w['start_s']}-{fmt(w['end_s'])} | {h['ok']}/{h['errors']} | "
                      f"{fmt(h['latency'].get('p50_ms'))} / {fmt(h['latency'].get('p99_ms'))} | {e['ok']}/{e['errors']} | "
                      f"{fmt(e['latency'].get('p50_ms'))} | {b['ok']}/{b['errors']} | {fmt(b.get('kib_s_median'))} | "
                      f"{fmt(w['goodput_kib_s'])} | {w['unexpected_errors']} | {fmt(w.get('heap'))} / "
                      f"{fmt(w.get('min_heap'))} | {'yes' if w['outage'] else ''} | "
                      f"{'; '.join(w['board_events'])} |")
    if args.json:
        args.json.write_text(json.dumps([{k: r[k] for k in ("run", "image", "outcome", "soak")} for r in records],
                                        indent=2) + "\n")


if __name__ == "__main__":
    main()
