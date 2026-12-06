#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Summarize ps-station link-quality runs (run_ab.py output directories with power_trace PWR lines).

    python3 -B bench/power-trace/linkq.py RUN_DIR [RUN_DIR ...] [--json OUT]

RUN_DIR is one run_ab.py --output directory (one image, one round). Per run it reports:
- the board's RSSI (median of the APP status lines) and the AP's view of the board (iw station dump);
- idle windows (PWR windows after the first, before the load): mean RF-on ms per 10 s, TX attempts;
- busy windows (from the first PWR window after boot with >= 20 TX attempts to the end): attempts, new frames, bytes,
  airtime, RF-on, the ours-only results (txok/ackto/ctsto as % of attempts) and the rate mix;
- with a sniffer capture (RUN_DIR.air.json from aircount.py --ap): retry share of the board's
  frames, RTS->CTS and BAR->BlockAck answer rates both ways, and the AP's data retry share;
- the AP card's reported TX power (set by --ap-tx-power, sampled during the run if a .txpower file
  sits next to the directory).
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

RATE_NAMES = {0: "1M", 1: "2M", 2: "5.5M", 3: "11M", 5: "2Ms", 6: "5.5Ms", 7: "11Ms",
              8: "48M", 9: "24M", 10: "12M", 11: "6M", 12: "54M", 13: "36M", 14: "18M", 15: "9M"}
RATE_NAMES.update({16 + i: f"MCS{i}" for i in range(8)})
RATE_NAMES.update({24 + i: f"MCS{i}s" for i in range(8)})


def rate_group(rate):
    return "dsss" if rate < 8 else "ofdm" if rate < 16 else "ht" if rate < 32 else "lr"


def parse_pwr(line):
    return dict(re.findall(r"(\w+)=(\S+)", line))


def first_int(value):
    return int(value.split("/")[0])


def station_counters(text):
    blocks = text.split("---- after load ----")
    out = []
    for block in blocks:
        values = {}
        for key in ("rx bytes", "rx packets", "tx packets", "tx retries", "tx failed"):
            m = re.search(rf"{key}:\s+(\d+)", block)
            if m:
                values[key.replace(" ", "_")] = int(m.group(1))
        m = re.search(r"signal avg:\s+(-?\d+)", block)
        if m:
            values["signal_avg"] = int(m.group(1))
        out.append(values)
    return out


def summarize(directory):
    run_dirs = [d for d in directory.iterdir() if d.is_dir()]
    if not run_dirs:
        return {"run": directory.name, "outcome": "no run directory"}
    run = run_dirs[0]
    summary = json.loads((directory / "summary.json").read_text()) if (directory / "summary.json").exists() else {}
    record = json.loads((run / "run.json").read_text()) if (run / "run.json").exists() else {}
    serial = (run / "serial.log").read_text(errors="replace") if (run / "serial.log").exists() else ""
    pwr = [parse_pwr(line) for line in serial.splitlines() if line.startswith("PWR ")]
    rssi = [int(m.group(1)) for m in re.finditer(r"^APP status .*? rssi=(-?\d+)", serial, re.M)]
    result = {"run": directory.name, "outcome": record.get("outcome"), "windows": len(pwr),
              "rssi_median": statistics.median(rssi) if rssi else None}
    power = summary.get("ap_tx_power", {}).get("wpa2")
    if power:
        result["ap_tx_power_reported"] = power.get("reported_dbm")
    samples = directory.with_name(directory.name + ".txpower")
    if samples.exists():
        values = sorted({float(m.group(1)) for m in re.finditer(r"txpower ([\d.]+)", samples.read_text())})
        result["ap_tx_power_sampled"] = values
    if (run / "station-dump.txt").exists():
        before, *after = station_counters((run / "station-dump.txt").read_text())
        if after:
            after = after[0]
            result["ap_signal_avg"] = after.get("signal_avg")
            result["ap_rx_packets"] = after.get("rx_packets", 0) - before.get("rx_packets", 0)
            result["ap_rx_bytes"] = after.get("rx_bytes", 0) - before.get("rx_bytes", 0)
            result["ap_tx_packets"] = after.get("tx_packets", 0) - before.get("tx_packets", 0)
    air = directory.with_name(directory.name + ".air.json")
    if air.exists():
        # Sniffer view (aircount.py): only clean request/response pairs (RTS->CTS, BAR->BlockAck;
        # data is muddied by A-MPDU, where only the last MPDU is followed by the BlockAck).
        a = json.loads(air.read_text())

        def share(side, kind):
            d = a.get(side, {})
            n = d.get(f"{kind}_answered", 0) + d.get(f"{kind}_unanswered", 0)
            return round(100 * d.get(f"{kind}_answered", 0) / n, 1) if n else None
        result.update({"air_retry_from_pct": a.get("retry_from_pct"),
                       "air_sta_rts_cts_pct": share("station_to_ap", "rts"),
                       "air_sta_bar_ba_pct": share("station_to_ap", "bar"),
                       "air_ap_rts_cts_pct": share("ap_to_station", "rts") if a.get("ack_to_ap") else None,
                       "air_ap_data_retry_pct": round(100 * a.get("data_to_retry", 0) / a["data_to"], 1)
                       if a.get("data_to") else None,
                       "air_signal_from_median": a.get("signal_from_median")})
    blob = record.get("load", {}).get("blob", {}).get("throughput_kib_s", {})
    result["blob_kib_s"] = blob.get("mean")
    if len(pwr) < 2:
        return result
    rest = pwr[1:]
    # The load runs at the end of the run: busy = from the first window (after boot) with >= 20 TX
    # attempts to the end, so a load split across two windows is counted whole.
    start = next((i for i, w in enumerate(rest) if "tx" in w and first_int(w["tx"]) >= 20), len(rest))
    busy, idle = rest[start:], rest[:start]
    if idle:
        result["idle_windows"] = len(idle)
        result["idle_rf_on_ms"] = round(statistics.mean(first_int(w["rf_on_ms"]) for w in idle), 1)
        result["idle_tx_att"] = sum(first_int(w.get("tx", "0")) for w in idle)
        result["idle_tbtt"] = round(statistics.mean(int(w.get("tbtt", 0)) for w in idle), 1)
    if busy:
        att = sum(first_int(w["tx"]) for w in busy)
        frames = sum(int(w["tx"].split("/")[1]) for w in busy)
        counts = {k: sum(int(w.get(k, 0)) for w in busy) for k in ("txok", "ackto", "txerr", "rtserr", "ctsto")}
        rates = {}
        for w in busy:
            if w.get("txr", "-") == "-":
                continue
            for item in w["txr"].split(","):
                r, n = item.split(":")
                rates[int(r)] = rates.get(int(r), 0) + int(n)
        groups = {}
        for r, n in rates.items():
            groups[rate_group(r)] = groups.get(rate_group(r), 0) + n
        result.update({
            "busy_windows": len(busy), "tx_att": att, "tx_frames": frames,
            "tx_bytes": sum(int(w["txb"]) for w in busy),
            "tx_air_ms": round(sum(int(w["txair_us"]) for w in busy) / 1000, 1),
            "busy_rf_on_ms": sum(first_int(w["rf_on_ms"]) for w in busy),
            **{f"{k}_pct": round(100 * v / att, 1) for k, v in counts.items()},
            "results_sum_ok": sum(counts.values()) == att,
            "rate_1m_pct": round(100 * rates.get(0, 0) / att, 1),
            "rate_groups_pct": {g: round(100 * n / att, 1) for g, n in sorted(groups.items())},
            "rates": {RATE_NAMES.get(r, str(r)): n for r, n in sorted(rates.items())},
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = [summarize(d) for d in args.runs if d.is_dir()]
    for row in rows:
        print(json.dumps(row))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
