#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Board-to-board listener for the S3 libphy A/B (targets/esp32s3/phy_ab/README.md).

record: drive the receive-only listener app (targets/esp32s3/apps/s3-phy-listen) on a third board and
log every frame it hears from the test boards, with the host's wall time:

    phy_listen.py record --port /dev/serial/by-id/<your-board> --output DIR [--channels 1,6] [--dwell-ms 1000]
        [--macs 02:00:00:00:00:05,02:00:00:00:00:09] [--minutes M]

  DIR/listen.log (every serial line, prefixed by wall time), DIR/frames.jsonl (F lines),
  DIR/windows.jsonl (W and M lines), DIR/meta.json. Runs until --minutes or SIGINT/SIGTERM. Run with
  a python that has pyserial (the IDF python env).

join: match the frames to run_ab.py runs by wall time and transmitter MAC:

    phy_listen.py join --listen DIR --runs RUN_DIR [RUN_DIR ...] [--board NAME=MAC ...] [--json PATH]

  Each RUN_DIR is a run_ab.py --output directory; every run subdirectory's run.json needs
  "image", "board_mac" (lowercase colon form) and "phases": [{"name", "wall_start", "wall_end"}].
  The phase kind is the name up to the first "-" ("txpower-6" -> "txpower"). A frame belongs to a
  phase when the board's MAC matches and wall_start <= wall < wall_end. Prints a markdown table per
  (board, image, phase kind, channel) and a per-image summary (median and range of per-run RSSI
  medians, per board and phase kind).

The listener's clock is the host's (time.time() when the line arrived); keep the hosts NTP-synced.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import signal
import socket
import statistics
import sys
import time

F_RE = re.compile(r"^F (\d+) (\d+) ch=(\d+) rssi=(-?\d+) nf=(-?\d+) sig=(\d+) rate=(\d+) mcs=(\d+) cwb=(\d+) "
                  r"len=(\d+) fc=([0-9a-f]{2})$")
W_RE = re.compile(r"^W (\d+) ch=(\d+) ms=(\d+) all=(\d+) fail=(\d+) lost=(\d+)$")
M_RE = re.compile(r"^M (\d+) (\d+) n=(\d+) rssi_mean=(-?[\d.]+) rssi_min=(-?\d+) rssi_max=(-?\d+)$")
CFG_RE = re.compile(r"^(?:LISTEN ready|CONFIG) macs=(\S*) channels=(\S+) dwell_ms=(\d+)")


def parse_channels(text):
    channels = [int(c) for c in text.split(",") if c.strip()]
    bad = [c for c in channels if c < 1 or c > 13 or c == 11]
    if bad or not channels:
        raise SystemExit(f"--channels {text}: 1-13 only, never 11")
    return channels


def parse_line(line, macs):
    """(kind, row) for an F/W/M/config line, else None. macs: index -> MAC from the last config line."""
    m = F_RE.match(line)
    if m:
        idx = int(m[2])
        return "F", {"board_ms": int(m[1]), "idx": idx, "mac": macs.get(idx), "ch": int(m[3]),
                     "rssi": int(m[4]), "nf": int(m[5]), "sig": int(m[6]), "rate": int(m[7]), "mcs": int(m[8]),
                     "cwb": int(m[9]), "len": int(m[10]), "fc": m[11]}
    m = W_RE.match(line)
    if m:
        return "W", {"seq": int(m[1]), "ch": int(m[2]), "ms": int(m[3]), "all": int(m[4]), "fail": int(m[5]),
                     "lost": int(m[6])}
    m = M_RE.match(line)
    if m:
        idx = int(m[2])
        return "M", {"seq": int(m[1]), "idx": idx, "mac": macs.get(idx), "n": int(m[3]),
                     "rssi_mean": float(m[4]), "rssi_min": int(m[5]), "rssi_max": int(m[6])}
    m = CFG_RE.match(line)
    if m:
        mapping = {}
        for item in filter(None, m[1].split(",")):
            idx, _, mac = item.partition(":")
            mapping[int(idx)] = mac.lower()
        return "C", {"macs": mapping, "channels": [int(c) for c in m[2].split(",")], "dwell_ms": int(m[3])}
    return None


def record(args):
    import serial  # only the recorder needs pyserial

    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    channels = parse_channels(args.channels)
    stop = {"flag": False}

    def handler(signum, frame):
        stop["flag"] = True
    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)
    meta = {"host": socket.gethostname(), "port": str(args.port), "start_wall": time.time(),
            "channels": channels, "dwell_ms": args.dwell_ms, "macs": args.macs.lower().split(","),
            "minutes": args.minutes, "reopens": 0, "configs": []}
    deadline = time.time() + args.minutes * 60 if args.minutes else None
    macs = {i: m for i, m in enumerate(meta["macs"])}
    counts = defaultdict(int)
    with (out / "listen.log").open("a") as log, (out / "frames.jsonl").open("a") as frames, \
            (out / "windows.jsonl").open("a") as windows:
        while not stop["flag"] and (deadline is None or time.time() < deadline):
            if not args.port.exists():
                time.sleep(0.5)
                continue
            try:
                port = serial.Serial(baudrate=115200, timeout=0.2)
                port.port, port.dtr, port.rts = str(args.port), False, False
                with port:
                    def configure():
                        for cmd in (f"macs {args.macs.lower()}", f"dwell {args.dwell_ms}",
                                    "ch " + ",".join(map(str, channels))):
                            port.write((cmd + "\n").encode())
                            time.sleep(0.1)
                    # Opening the USB-JTAG port may reset the board: configure now and again
                    # whenever it reports "LISTEN ready" (commands sent during boot are lost).
                    time.sleep(0.3)
                    configure()
                    pending = b""
                    while not stop["flag"] and (deadline is None or time.time() < deadline):
                        pending += port.read(port.in_waiting or 1)
                        while b"\n" in pending:
                            raw, pending = pending.split(b"\n", 1)
                            wall = time.time()
                            line = raw.rstrip(b"\r").decode(errors="replace")
                            log.write(f"{wall:.3f} {line}\n")
                            parsed = parse_line(line, macs)
                            if not parsed:
                                continue
                            kind, row = parsed
                            row["wall"] = round(wall, 3)
                            counts[kind] += 1
                            if kind == "C":
                                macs = row["macs"]
                                meta["configs"].append(row)
                                if line.startswith("LISTEN ready"):
                                    configure()
                            elif kind == "F":
                                frames.write(json.dumps(row) + "\n")
                            else:
                                windows.write(json.dumps({"kind": kind} | row) + "\n")
                        log.flush()
                        frames.flush()
                        windows.flush()
            except (serial.SerialException, OSError) as exc:
                if stop["flag"]:
                    break
                meta["reopens"] += 1
                log.write(f"{time.time():.3f} [phy_listen: serial lost ({type(exc).__name__}), reopening]\n")
                time.sleep(1)
    meta["end_wall"] = time.time()
    meta["counts"] = dict(counts)
    (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"recorded {dict(counts)} into {out}", flush=True)
    return 0


# --- join ---------------------------------------------------------------------------------------

def load_runs(run_dirs):
    """[(run dir name, run.json record)] for every run with phases."""
    runs = []
    for top in run_dirs:
        for path in sorted(Path(top).glob("*/run.json")):
            record = json.loads(path.read_text())
            if record.get("phases") and record.get("board_mac"):
                runs.append((f"{Path(top).name}/{path.parent.name}", record))
    return runs


def quantile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))]


def rate_label(frame):
    if frame["sig"] == 0:
        return f"r{frame['rate']}"
    return f"mcs{frame['mcs']}" + ("/40" if frame["cwb"] else "")


def stats(frames, seconds):
    rssi = [f["rssi"] for f in frames]
    mix = defaultdict(int)
    for f in frames:
        mix[rate_label(f)] += 1
    return {"frames": len(frames), "frames_per_s": round(len(frames) / seconds, 2) if seconds > 0 else None,
            "rssi_median": statistics.median(rssi), "rssi_p10": quantile(rssi, 0.1), "rssi_p90": quantile(rssi, 0.9),
            "rssi_mean": round(statistics.fmean(rssi), 2),
            "nf_median": statistics.median(f["nf"] for f in frames),
            "rate_mix": dict(sorted(mix.items(), key=lambda kv: -kv[1])[:6])}


def join(args):
    boards = {}
    for item in args.board or []:
        name, _, mac = item.partition("=")
        boards[mac.lower()] = name
    frames = []
    for directory in args.listen:
        with (Path(directory) / "frames.jsonl").open() as stream:
            frames.extend(json.loads(line) for line in stream if line.strip())
    frames.sort(key=lambda f: f["wall"])
    walls = [f["wall"] for f in frames]
    runs = load_runs(args.runs)
    import bisect
    groups = defaultdict(list)          # (board, image, kind, ch) -> per-run stats
    rows = []
    for run_name, record in runs:
        mac = record["board_mac"].lower()
        board = boards.get(mac, mac)
        for phase in record["phases"]:
            start, end = phase["wall_start"], phase["wall_end"]
            lo, hi = bisect.bisect_left(walls, start), bisect.bisect_left(walls, end)
            mine = [f for f in frames[lo:hi] if f.get("mac") == mac]
            kind = phase["name"].split("-", 1)[0]
            by_ch = defaultdict(list)
            for f in mine:
                by_ch[f["ch"]].append(f)
            for ch, items in sorted(by_ch.items()):
                row = {"run": run_name, "board": board, "image": record["image"], "phase": phase["name"],
                       "kind": kind, "ch": ch, "seconds": round(end - start, 2)} | stats(items, end - start)
                rows.append(row)
                groups[(board, record["image"], kind, ch)].append(row)
            if not mine:
                rows.append({"run": run_name, "board": board, "image": record["image"], "phase": phase["name"],
                             "kind": kind, "ch": None, "seconds": round(end - start, 2), "frames": 0})
    summary = []
    for (board, image, kind, ch), items in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0]))):
        medians = [r["rssi_median"] for r in items]
        summary.append({"board": board, "image": image, "kind": kind, "ch": ch, "runs": len(items),
                        "frames": sum(r["frames"] for r in items),
                        "rssi_median_of_runs": statistics.median(medians),
                        "rssi_run_min": min(medians), "rssi_run_max": max(medians),
                        "frames_per_s_median": statistics.median(r["frames_per_s"] for r in items),
                        "nf_median": statistics.median(r["nf_median"] for r in items)})
    print("| board | image | phase | ch | runs | frames | RSSI median of runs (range) | frames/s | NF |")
    print("|---|---|---|---|---|---|---|---|---|")
    for s in summary:
        print(f"| {s['board']} | {s['image']} | {s['kind']} | {s['ch']} | {s['runs']} | {s['frames']} | "
              f"{s['rssi_median_of_runs']} ({s['rssi_run_min']}..{s['rssi_run_max']}) | "
              f"{s['frames_per_s_median']} | {s['nf_median']} |")
    unmatched = sum(1 for r in rows if not r["frames"])
    print(f"\n{len(frames)} frames, {len(runs)} runs with phases, {unmatched} phase(s) with no frames heard")
    if args.json:
        Path(args.json).write_text(json.dumps({"rows": rows, "summary": summary}, indent=2) + "\n")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record", help="log the listener board's frames")
    rec.add_argument("--port", required=True, type=Path)
    rec.add_argument("--output", required=True, type=Path)
    rec.add_argument("--channels", default="1,6", help="hop list, 1-13, never 11")
    rec.add_argument("--dwell-ms", type=int, default=1000)
    rec.add_argument("--macs", default="02:00:00:00:00:05,02:00:00:00:00:09")
    rec.add_argument("--minutes", type=float, default=0, help="stop after this long (0: until SIGINT/SIGTERM)")
    jn = sub.add_parser("join", help="match recorded frames to run_ab.py runs and phases")
    jn.add_argument("--listen", required=True, nargs="+", help="record output director(ies)")
    jn.add_argument("--runs", required=True, nargs="+", help="run_ab.py --output directories")
    jn.add_argument("--board", action="append", metavar="NAME=MAC")
    jn.add_argument("--json")
    args = parser.parse_args(argv)
    return record(args) if args.command == "record" else join(args)


if __name__ == "__main__":
    raise SystemExit(main())
