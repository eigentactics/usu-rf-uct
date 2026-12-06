#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tabulate coex-station sessions (run_ab.py --idle-before ... on apps/coex-station).

For each run: the Wi-Fi load figures of report.py, and the board's own BLE counters (the
"APP ble" lines run_ab.py keeps in run.json serial.ble_lines, with host times) over two windows:
  idle  from --idle-before's start to the load start (connected, no traffic);
  load  from the load start to its end.
Each window is measured between the first counter line inside it and the last one inside it,
on the board's uptime_ms, so the rates do not depend on host timing.

    python3 -B bench/app-ab/coex_report.py SESSION [SESSION...] [--json OUT]
"""
import argparse
import importlib.util
import json
from pathlib import Path
import statistics

spec = importlib.util.spec_from_file_location("app_ab_report", Path(__file__).with_name("report.py"))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

COUNTERS = ("adv_txed", "disc", "isr_err", "adv_starts", "adv_done", "conns", "disc_done", "host_resets", "errors")


def parse(line):
    return {k: v for k, _, v in (f.partition("=") for f in line.split()[2:]) if _}


def window(lines, start, end):
    inside = [(t, parse(l)) for t, l in lines if start <= t <= end and "uptime_ms=" in l and "adv_txed=" in l]
    if len(inside) < 2:
        return None
    (_, a), (_, b) = inside[0], inside[-1]
    seconds = (int(b["uptime_ms"]) - int(a["uptime_ms"])) / 1000
    out = {"seconds": round(seconds, 1)}
    for key in COUNTERS:
        if key in a and key in b:
            out[key] = int(b[key]) - int(a[key])
    out["adv_per_s"] = round(out.get("adv_txed", 0) / seconds, 2) if seconds else None
    out["disc_per_s"] = round(out.get("disc", 0) / seconds, 1) if seconds else None
    out["uniq_end"] = int(b.get("uniq", 0))
    return out


def ble_summary(record):
    lines = record.get("serial", {}).get("ble_lines", [])
    timings = record.get("seconds", {})
    result = {"mode": parse(lines[-1][1]).get("mode") if lines else None}
    if "idle_start" in timings and "load_start" in timings:
        result["idle"] = window(lines, timings["idle_start"], timings["load_start"])
    if "load_start" in timings and "load_end" in timings:
        result["load"] = window(lines, timings["load_start"], timings["load_end"])
    if lines:
        last = parse(lines[-1][1])
        result["totals"] = {k: int(last[k]) for k in COUNTERS + ("uniq",) if k in last}
    return result


def runs(session):
    for path in sorted(Path(session).glob("*/run.json")):
        record = json.loads(path.read_text())
        row = report.row(record)
        row["session"] = Path(session).name
        row["ble"] = ble_summary(record)
        row["failures"] = [f"{k}:{f['error']}" for k in ("hello", "blob", "echo")
                           for f in record.get("load", {}).get(k, {}).get("failures", [])]
        # Failures at the very start of the load, right after the idle window: the board was not
        # reachable yet (ARP unanswered). outage_s runs from the load start to the start of the
        # last of those failed requests, so it is a lower bound on the time to the first success.
        hello = record.get("load", {}).get("hello", {})
        leading = 0
        for f in hello.get("failures", []):
            if f["i"] != leading:
                break
            leading += 1
        row["post_idle_failures"] = leading
        start = record.get("seconds", {}).get("load_start")
        times = [t for t, e in record.get("events", []) if e.startswith("hello ")][:leading]
        row["outage_s"] = round(times[-1] - start, 1) if leading and start is not None and times else 0.0
        row["other_failures"] = len(row["failures"]) - leading
        row["idle_probes"] = [p["seconds"] if p["ok"] else None for p in record.get("idle_probes", [])]
        yield row


def fmt(value):
    return "-" if value is None else str(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sessions", nargs="+")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = [r for s in args.sessions for r in runs(s)]
    print("| session | round | image | outcome | hello ok | hello p50/p90/p99 ms | blob KiB/s | echo p50/p90 ms | "
          "load s | AP rx drop | idle adv/s | load adv/s | idle disc/s | load disc/s | uniq | isr_err | "
          "post-idle failures | outage s | other failures |")
    print("|" + "---|" * 19)
    for r in rows:
        ble = r["ble"]
        idle, load = ble.get("idle") or {}, ble.get("load") or {}
        print(f"| {r['session']} | {r['round']} | {r['image']} | {r['outcome']} | {r['hello_ok']} | "
              f"{fmt(r['hello_p50'])} / {fmt(r['hello_p90'])} / {fmt(r['hello_p99'])} | {fmt(r['blob_kib_s'])} | "
              f"{fmt(r['echo_p50'])} / {fmt(r['echo_p90'])} | {fmt(r['load_s'])} | {fmt(r['ap_rx_drop_misc'])} | "
              f"{fmt(idle.get('adv_per_s'))} | {fmt(load.get('adv_per_s'))} | {fmt(idle.get('disc_per_s'))} | "
              f"{fmt(load.get('disc_per_s'))} | {fmt(load.get('uniq_end'))} | "
              f"{fmt((ble.get('totals') or {}).get('isr_err'))} | {r['post_idle_failures']} | {r['outage_s']} | "
              f"{r['other_failures']} |")
    print()
    print("| session | image | runs | passed | hello p50 | blob KiB/s | echo p50 | idle adv/s | load adv/s | "
          "idle disc/s | load disc/s | post-idle failures | outage s |")
    print("|" + "---|" * 13)
    groups = {}
    for r in rows:
        groups.setdefault((r["session"], r["image"]), []).append(r)

    def med(items, get):
        values = [v for v in (get(i) for i in items) if v is not None]
        return round(statistics.median(values), 2) if values else None

    for (session, image), items in sorted(groups.items()):
        print(f"| {session} | {image} | {len(items)} | {sum(i['outcome'] == 'passed' for i in items)} | "
              f"{fmt(med(items, lambda i: i['hello_p50']))} | {fmt(med(items, lambda i: i['blob_kib_s']))} | "
              f"{fmt(med(items, lambda i: i['echo_p50']))} | "
              f"{fmt(med(items, lambda i: (i['ble'].get('idle') or {}).get('adv_per_s')))} | "
              f"{fmt(med(items, lambda i: (i['ble'].get('load') or {}).get('adv_per_s')))} | "
              f"{fmt(med(items, lambda i: (i['ble'].get('idle') or {}).get('disc_per_s')))} | "
              f"{fmt(med(items, lambda i: (i['ble'].get('load') or {}).get('disc_per_s')))} | "
              f"{' / '.join(str(i['post_idle_failures']) for i in items)} | "
              f"{' / '.join(str(i['outage_s']) for i in items)} |")
    probed = [(k, v) for k, v in sorted(groups.items()) if any(i["idle_probes"] for i in v)]
    if probed:
        print()
        print("| session | image | probes | median s | max s | over 10 s | lost | all (s) |")
        print("|" + "---|" * 8)
        for (session, image), items in probed:
            values = [v for i in items for v in i["idle_probes"]]
            done = [v for v in values if v is not None]
            print(f"| {session} | {image} | {len(values)} | {fmt(round(statistics.median(done), 2) if done else None)} | "
                  f"{fmt(max(done) if done else None)} | {sum(v > 10 for v in done)} | {values.count(None)} | "
                  f"{', '.join('lost' if v is None else str(v) for v in values)} |")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
