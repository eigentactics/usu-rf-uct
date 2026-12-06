#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tabulate iot_ab.py sessions (round 5) as Markdown: one row per run, then per-image medians.

    iot_report.py SESSION [SESSION...] [--out report.md]
"""
import argparse
import gzip
import json
from pathlib import Path
import statistics


def load(path):
    for name in ("run.json", "run.json.gz"):
        if (path / name).exists():
            data = (path / name).read_bytes()
            return json.loads(gzip.decompress(data) if name.endswith(".gz") else data)
    return None


def med(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return round(statistics.median(values), 1) if values else "-"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
    return "\n".join(out)


def tls(runs):
    cols = ["run", "outcome", "small hs ms", "small total ms", "big KiB/s", "big hs ms", "upload KiB/s",
            "keepalive ms", "keepalive KiB/s", "server hs ms", "min heap"]
    rows, agg = [], {}
    for name, r in runs:
        s = r.get("tls_summary", {})
        if not s:
            rows.append([name, r.get("outcome")] + ["-"] * (len(cols) - 2))
            continue
        row = [name, r["outcome"], s["small"]["hs_ms_median"], s["small"]["ms_median"], s["big"]["kib_s_median"],
               s["big"]["hs_ms_median"], s["upload"]["kib_s_median"], s["keepalive"]["ms_median"],
               s["keepalive"]["kib_s_median"], r["server"]["handshake_ms_median"], r["tls_done"].get("min_heap")]
        rows.append(row)
        agg.setdefault(r["image"], []).append(row[2:])
    medians = [[image, len(v)] + [med([x[i] for x in v]) for i in range(len(cols) - 2)] for image, v in agg.items()]
    return table(cols, rows) + "\n\nPer image (median of run medians):\n\n" + table(["image", "runs"] + cols[2:], medians)


def mqtt(runs):
    cols = ["run", "outcome"]
    for q in range(3):
        cols += [f"q{q} up sent/miss/dup", f"q{q} down sent/miss/dup", f"q{q} rtt p50/p90 ms"]
    cols += ["board reconnect s", "board connects", "broker protocol errors"]
    rows, agg = [], {}
    for name, r in runs:
        m = r.get("mqtt")
        if not m:
            rows.append([name, r.get("outcome"), r.get("detail")] + ["-"] * (len(cols) - 3))
            continue
        row = [name, r["outcome"]]
        for q in "012":
            x = m["qos"][q]
            row += [f"{x['up_sent']}/{x['up_missing']}/{x['up_dup']}", f"{x['down_sent']}/{x['down_missing']}/{x['down_dup']}",
                    f"{x['rtt_ms_p50']}/{x['rtt_ms_p90']}"]
        row += [", ".join(str(x["board_reconnect_s"]) for x in m["restarts"]), m["board_connects"],
                (r.get("mqtt_broker") or {}).get("protocol_errors", "-")]
        rows.append(row)
        a = agg.setdefault(r["image"], {"rtt": {q: [] for q in "012"}, "reconnect": [], "q0_up_miss": [],
                                         "q0_down_miss": [], "q1_dup": []})
        for q in "012":
            a["rtt"][q].append(m["qos"][q]["rtt_ms_p50"])
        a["reconnect"] += [x["board_reconnect_s"] for x in m["restarts"]]
        a["q0_up_miss"].append(m["qos"]["0"]["up_missing"])
        a["q0_down_miss"].append(m["qos"]["0"]["down_missing"])
        a["q1_dup"].append(m["qos"]["1"]["up_dup"] + m["qos"]["1"]["down_dup"])
    medians = [[image, med(a["rtt"]["0"]), med(a["rtt"]["1"]), med(a["rtt"]["2"]), med(a["reconnect"]),
                max(a["reconnect"]) if a["reconnect"] else "-", sum(a["q0_up_miss"]), sum(a["q0_down_miss"]),
                sum(a["q1_dup"])] for image, a in agg.items()]
    return (table(cols, rows) + "\n\nPer image:\n\n" +
            table(["image", "q0 rtt p50", "q1 rtt p50", "q2 rtt p50", "reconnect s median", "reconnect s max",
                   "q0 up lost (sum)", "q0 down lost (sum)", "q1 dups (sum)"], medians))


def ota(runs):
    cols = ["run", "outcome", "cycles", "slots", "download ms (median)", "KiB/s (median)", "finish ms (median)",
            "boot to IP ms (median)", "written to IP s (median)"]
    rows, agg = [], {}
    for name, r in runs:
        o = r.get("ota")
        if not o:
            rows.append([name, r.get("outcome"), r.get("detail")] + ["-"] * (len(cols) - 3))
            continue
        c = o["cycles"]
        row = [name, r["outcome"], len(c), " ".join(x["partition"][-1] for x in c), med([x["download_ms"] for x in c]),
               med([x["kib_s"] for x in c]), med([x["finish_ms"] for x in c]), med([x["boot_to_ip_ms"] for x in c]),
               med([x["written_to_ip_s"] for x in c])]
        rows.append(row)
        agg.setdefault(r["image"], []).extend(c)
    medians = [[image, len(c), med([x["download_ms"] for x in c]), med([x["kib_s"] for x in c]),
                med([x["finish_ms"] for x in c]), med([x["boot_to_ip_ms"] for x in c]),
                med([x["written_to_ip_s"] for x in c])] for image, c in agg.items()]
    return table(cols, rows) + "\n\nPer image (all cycles):\n\n" + table(
        ["image", "cycles", "download ms", "KiB/s", "finish ms", "boot to IP ms", "written to IP s"], medians)


def apsta(runs):
    kinds = ["forwarded", "ap_local", "sta_local", "concurrent_forwarded", "concurrent_sta_local"]
    cols = ["run", "outcome", "join s"] + [f"{k} KiB/s" for k in kinds] + ["fwd hello p50 ms", "fwd echo p50 ms"]
    rows, agg = [], {}
    for name, r in runs:
        loads = r.get("loads")
        if not loads:
            rows.append([name, r.get("outcome"), r.get("detail")] + ["-"] * (len(cols) - 3))
            continue
        row = [name, r["outcome"], r.get("client_join_s")] + [loads[k].get("blob", {}).get("kib_s_median") for k in kinds]
        row += [loads["forwarded"]["hello"]["latency"].get("p50_ms"), loads["forwarded"]["echo"]["latency"].get("p50_ms")]
        rows.append(row)
        agg.setdefault(r["image"], []).append(row[2:])
    medians = [[image, len(v)] + [med([x[i] for x in v]) for i in range(len(cols) - 2)] for image, v in agg.items()]
    return table(cols, rows) + "\n\nPer image:\n\n" + table(["image", "runs"] + cols[2:], medians)


def prov(runs):
    keys = ["ble_connected", "cred", "wifi_connected", "ip", "cred_success", "end"]
    cols = ["run", "outcome", "esp_prov attempts", "esp_prov s"] + [f"{k} s" for k in keys] + [
        "connected to IP s", "heap after deinit", "ping avg ms"]
    rows, agg = [], {}
    for name, r in runs:
        p, ev = r.get("esp_prov"), r.get("prov_events")
        if not p or not ev:
            rows.append([name, r.get("outcome"), r.get("detail")] + ["-"] * (len(cols) - 3))
            continue
        at = {k: (ev.get(k) or [None])[0] for k in keys}
        gap = round(at["ip"] - at["wifi_connected"], 2) if at["ip"] is not None and at["wifi_connected"] is not None else None
        row = [name, r["outcome"], len(p.get("attempts", [1])), p["seconds"]] + [at[k] for k in keys] + [
            gap, r.get("heap_after_deinit"), (r.get("ping") or {}).get("avg_ms")]
        rows.append(row)
        agg.setdefault(r["image"], []).append(row[3:])
    medians = [[image, len(v)] + [med([x[i] for x in v]) for i in range(len(cols) - 3)] for image, v in agg.items()]
    return (table(cols, rows) + "\n\nTimes are from the start of the successful esp_prov attempt.\n\nPer image:\n\n"
            + table(["image", "runs"] + cols[3:], medians))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sessions", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    out = []
    for session in args.sessions:
        summary = json.loads((session / "summary.json").read_text())
        runs = [(r["directory"], load(session / r["directory"]) or r) for r in summary["runs"]]
        out.append(f"## {session.name} ({summary['app']})\n")
        out.append({"tls": tls, "mqtt": mqtt, "ota": ota, "apsta": apsta, "prov": prov}[summary["app"]](runs) + "\n")
    text = "\n".join(out)
    if args.out:
        args.out.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
