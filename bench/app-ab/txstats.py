#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-run TX metrics of a run_ab.py session: LMAC attempts per frame, RTS, throughput, AP drops.

Reads the last esp_wifi_statis_dump in each run's serial.log (run_ab.py --stats after) and the
run's run.json, and prints one markdown row per run plus a per-image median.

    python3 -B bench/app-ab/txstats.py local/app-ab/runs/NAME [--json OUT]

attempts/frame = LMAC TX BE tx_all / HMAC sta_tx, or ap_tx for a SoftAP run (both counted from boot). RTS is the hardware
txrts counter (hex in the dump). AP figures come from `iw station dump` on the AP after the load.
"""
import argparse
import json
from pathlib import Path
import re
import statistics


def dump(serial):
    """Fields of the last statistics dump in a serial log."""
    lines = serial.read_text(errors="replace").splitlines()
    begins = [i for i, l in enumerate(lines) if l.startswith("APP stats begin")]
    if not begins:
        return {}
    body = [re.sub(r"^I \(\d+\) wifi: ?", "", l) for l in lines[begins[-1]:]]
    out = {}
    for i, line in enumerate(body):
        if line.startswith("tx_all") and i >= 1 and body[i - 1].startswith("LMAC TX"):
            rows = [body[i + 1 + q].split() for q in range(5)]
            out["lmac_tx_by_queue"] = [int(r[0]) for r in rows if r]
        elif line.startswith("blockerr"):
            names, values = line.split(), body[i + 1].split()
            out.update({n: int(v, 16) for n, v in zip(names, values)})
        elif line.startswith("sta_tx"):
            values = body[i + 1].split()
            out["sta_tx"] = int(values[0])
            out["ap_tx"] = int(values[1]) if len(values) > 1 else 0
        if line.startswith("APP stats end"):
            break
    return out


def runs(session):
    for run in sorted(p for p in session.iterdir() if (p / "run.json").exists()):
        data = json.loads((run / "run.json").read_text())
        stats = dump(run / "serial.log")
        queues = stats.get("lmac_tx_by_queue", [])
        attempts = queues[2] if len(queues) > 2 else None
        frames = stats.get("sta_tx") or stats.get("ap_tx")
        after = data.get("station_after", {})
        blob = data.get("load", {}).get("blob", {})
        yield {"run": run.name, "image": data["image"], "security": data["security"], "round": data["round"],
               "outcome": data.get("outcome"), "blob_ok": f"{blob.get('ok')}/{blob.get('requests')}",
               "blob_kib_s": (blob.get("throughput_kib_s") or {}).get("median"),
               "lmac_be": attempts, "sta_tx": frames,
               "attempts_per_frame": round(attempts / frames, 2) if attempts and frames else None,
               "txrts": stats.get("txrts"), "ap_rx_packets": after.get("rx_packets"),
               "ap_rx_drop_misc": after.get("rx_drop_misc"), "ap_rx_bitrate": after.get("rx_bitrate"),
               "ap_tx_bitrate": after.get("tx_bitrate")}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", type=Path, nargs="+")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = [r for s in args.session for r in runs(s)]
    cols = ["run", "outcome", "blob_ok", "blob_kib_s", "lmac_be", "sta_tx", "attempts_per_frame", "txrts",
            "ap_rx_drop_misc", "ap_rx_bitrate"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for row in rows:
        print("| " + " | ".join(str(row[c]) for c in cols) + " |")
    print()
    print("| image | runs | attempts/frame (median) | blob KiB/s (median) | RTS (median) | AP drops (median) |")
    print("|---|---|---|---|---|---|")
    images = list(dict.fromkeys(r["image"] for r in rows))
    summary = {}
    for image in images:
        mine = [r for r in rows if r["image"] == image]

        def med(key):
            values = [float(r[key]) for r in mine if r[key] is not None]
            return round(statistics.median(values), 2) if values else None
        summary[image] = {k: med(k) for k in ("attempts_per_frame", "blob_kib_s", "txrts", "ap_rx_drop_misc")}
        summary[image]["runs"] = len(mine)
        s = summary[image]
        print(f"| {image} | {len(mine)} | {s['attempts_per_frame']} | {s['blob_kib_s']} | {s['txrts']} | "
              f"{s['ap_rx_drop_misc']} |")
    if args.json:
        args.json.write_text(json.dumps({"runs": rows, "summary": summary}, indent=1) + "\n")


if __name__ == "__main__":
    main()
