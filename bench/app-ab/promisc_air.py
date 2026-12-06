#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Third-receiver control for promisc_ab.py --sniffer runs.

For each run directory (air.pcap + run.json), over the run's counting span [t0, t1]:
  1. every captured frame whose transmitter or receiver address is one of the two boards'
     MACs (taken from the serial port names): the boards must never transmit;
  2. per-transmitter counts of beacons and of RTS frames by PHY rate, as the rig's monitor
     card saw them, to tell an image's reception from a change in what was on the air.

    python3 -B bench/app-ab/promisc_air.py RUNS_DIR [--boards MAC_A MAC_B] [--transmitter MAC ...]
"""
import argparse
import collections
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from espnow_air import mac, packets, radiotap  # noqa: E402


def board_mac(port):
    m = re.search(r"((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2})", port)
    return m[1].lower() if m else None


def analyse(run_dir, focus, macs):
    f = run_dir / "run.json"
    if not f.exists() and not (run_dir / "run.json.gz").exists():
        return None  # still running
    run = json.loads(f.read_text() if f.exists() else gzip.decompress((run_dir / "run.json.gz").read_bytes()))
    if not run.get("ok") or not (run_dir / "air.pcap").exists():
        return None
    if "port_a" in run:
        macs = [board_mac(run["port_a"]), board_mac(run["port_b"])]
    boards = dict(zip(macs, "AB"))
    own = collections.Counter()
    beacons, rts = collections.Counter(), collections.Counter()
    frames = 0
    for t, pkt, orig in packets(run_dir / "air.pcap"):
        if not run["t0"] <= t <= run["t1"] or len(pkt) < 8:
            continue
        rlen, rflags, rate, mcs = radiotap(pkt)
        if rflags & 0x40:
            continue
        frame = pkt[rlen:]
        if len(frame) < 10:
            continue
        frames += 1
        fc0 = frame[0]
        ftype, sub = (fc0 >> 2) & 3, fc0 >> 4
        a1 = mac(frame[4:10])
        a2 = mac(frame[10:16]) if len(frame) >= 16 and not (ftype == 1 and sub in (12, 13)) else None
        for addr in (a1, a2):
            if addr in boards:
                own[(boards[addr], "ta" if addr == a2 else "ra", f"{ftype}/{sub}")] += 1
        if ftype == 0 and sub == 8 and a2:
            beacons[a2] += 1
        if ftype == 1 and sub == 11 and a2:
            rts[(a2, f"{rate / 2:g}M" if rate is not None else f"mcs{mcs}")] += 1
    span = run["t1"] - run["t0"]
    return {"run": run_dir.name, "pair": run["pair"], "span_s": span, "frames": frames, "own": dict(own),
            "beacons_per_s": {k: v / span for k, v in beacons.most_common(6)},
            "rts_per_s": {f"{k[0]} {k[1]}": v / span for k, v in rts.items() if not focus or k[0] in focus}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--transmitter", nargs="*", default=[])
    parser.add_argument("--boards", nargs=2, metavar="MAC", default=[], type=str.lower,
                        help="board A and B MACs, for runs whose run.json predates port_a/port_b")
    args = parser.parse_args()
    results = [r for d in sorted(args.runs.iterdir()) if d.is_dir() and (r := analyse(d, set(args.transmitter), args.boards))]
    out = [f"# Monitor-card control: {args.runs}", ""]
    out.append("| run | pair | span s | frames | frames to/from a board |")
    out.append("|---|---|---|---|---|")
    for r in results:
        out.append(f"| {r['run']} | {r['pair']} | {r['span_s']:.0f} | {r['frames']} | {r['own'] or 0} |")
    out.append("")
    keys = sorted({k for r in results for k in r["rts_per_s"]})
    if keys:
        out.append("RTS frames/s seen by the monitor card, per transmitter and rate:")
        out.append("")
        out.append("| transmitter rate | " + " | ".join(f"{r['run']}" for r in results) + " |")
        out.append("|---|" + "---|" * len(results))
        for k in keys:
            out.append(f"| {k} | " + " | ".join(f"{r['rts_per_s'].get(k, 0):.3f}" for r in results) + " |")
        out.append("")
    text = "\n".join(out) + "\n"
    print(text)
    (args.runs / "air.md").write_text(text)
    (args.runs / "air.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
