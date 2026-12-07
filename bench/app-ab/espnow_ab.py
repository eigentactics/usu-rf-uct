#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP-NOW pair A/B: two rig boards, apps/espnow-pair, retail and ours in every pairing.

Board A sends sequenced, CRC-checked pings to board B, which counts them and echoes each one
back (unicast for unicast, broadcast for broadcast); A takes the RTT from the echo. A run flashes
both boards with the pairing's images, then runs every phase in PHASES: unicast to an open peer,
unicast to an encrypted (LMK) peer and broadcast, each paced and in burst (every ping waits for
the previous one's send callback). No AP is involved; the channel is the image's.

    $RIG_PYTHON -B bench/app-ab/espnow_ab.py --port-a PORT_A --port-b PORT_B \\
        --pair RR=OUT/retail/c3_diagnostic.bin:OUT/retail/c3_diagnostic.bin \\
        --pair OO=OUT/ours/c3_diagnostic.bin:OUT/ours/c3_diagnostic.bin \\
        --pair RO=OUT/retail/...:OUT/ours/... --pair OR=OUT/ours/...:OUT/retail/... \\
        --rounds 3 --output local/app-ab/runs/espnow1
    python3 -B bench/app-ab/espnow_ab.py --report local/app-ab/runs/espnow1

A pairing NAME=A_IMAGE:B_IMAGE gives the sender's image first. Pairings alternate within each
round, in a rotated order per round. Each run directory holds both serial logs and run.json.
Run with the rig's python (pyserial, esptool). Restore the timer firmware afterwards.
"""
import argparse
import contextlib
import gzip
import json
import re
import statistics
import sys
import threading
import time
from pathlib import Path

# (phase id, kind, encrypted peer, count, length, interval ms; 0 = burst)
PHASES = [
    (1, "uni", False, 1000, 250, 10),
    (2, "uni", True, 1000, 250, 10),
    (3, "bc", False, 1000, 250, 10),
    (4, "uni", False, 1000, 1400, 0),
    (5, "uni", True, 1000, 1400, 0),
    (6, "bc", False, 1000, 1400, 0),
]
LABEL = {1: "uni open 250B 10ms", 2: "uni enc 250B 10ms", 3: "bcast 250B 10ms",
         4: "uni open 1400B burst", 5: "uni enc 1400B burst", 6: "bcast 1400B burst"}
# --phase-set ps: paced unicast to a receiver (board B) that dozes between ESP-NOW wake windows
# (espnow-pair built with CONFIG_APP_ESPNOW_PS); every ping it hears it echoes, so B's send path runs too.
PS_PHASES = [
    (1, "uni", False, 500, 250, 20),
    (2, "uni", False, 200, 250, 100),
]
PS_LABEL = {1: "uni open 250B 20ms (dozing B)", 2: "uni open 250B 100ms (dozing B)"}
PHASE_SETS = {"default": (PHASES, LABEL), "ps": (PS_PHASES, PS_LABEL)}


def fields(line):
    return {k: v for k, v in re.findall(r"(\w+)=(\S+)", line)}


class Board(threading.Thread):
    """The board's console: every line logged with host time; commands written back."""

    def __init__(self, port, path):
        super().__init__(daemon=True)
        self.port, self.path = Path(port), path
        self.lines, self.cond, self.stop, self.serial, self.error = [], threading.Condition(), threading.Event(), None, None

    def run(self):
        import serial
        with self.path.open("wb") as stream:
            for attempt in range(6):
                deadline = time.monotonic() + 15
                while not self.port.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                try:
                    s = serial.Serial(baudrate=115200, timeout=0.2)
                    s.port, s.dtr, s.rts = str(self.port), False, False
                    pending = b""
                    with s:
                        self.serial = s
                        while not self.stop.is_set():
                            pending += s.read(s.in_waiting or 1)
                            while b"\n" in pending:
                                line, pending = pending.split(b"\n", 1)
                                self._line(stream, line.rstrip(b"\r"))
                    return
                except (serial.SerialException, OSError) as exc:
                    self.serial = None
                    if self.stop.is_set():
                        return
                    self._line(stream, f"[espnow_ab: serial lost ({type(exc).__name__}), reopening]".encode())
                    self.error = exc
                    time.sleep(0.5)

    def _line(self, stream, line):
        stream.write(f"{time.time():.3f} ".encode() + line + b"\n")
        stream.flush()
        with self.cond:
            self.lines.append(line.decode(errors="replace"))
            self.cond.notify_all()

    def send(self, command):
        for _ in range(50):
            if self.serial is not None:
                try:
                    self.serial.write(command.encode() + b"\n")
                    self.serial.flush()
                    return
                except OSError:
                    pass
            time.sleep(0.1)
        raise RuntimeError(f"{self.port}: cannot write {command!r}")

    def mark(self):
        with self.cond:
            return len(self.lines)

    def wait_for(self, pattern, timeout, start):
        regex = re.compile(pattern)
        deadline = time.monotonic() + timeout
        index = start
        with self.cond:
            while True:
                while index < len(self.lines):
                    if regex.search(self.lines[index]):
                        return index, self.lines[index]
                    index += 1
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                self.cond.wait(remaining)

    def command(self, command, pattern, timeout):
        start = self.mark()
        self.send(command)
        hit = self.wait_for(pattern, timeout, start)
        if not hit:
            raise RuntimeError(f"{self.port.name}: no {pattern!r} after {command!r}")
        return hit

    def lines_since(self, start):
        with self.cond:
            return list(self.lines[start:])


def flash(port, image, log):
    sys.path.insert(0, str(Path(__file__).parent))
    import run_ab
    run_ab.esptool(Path(port), log, "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    run_ab.esptool(Path(port), log, "--after", "watchdog-reset", "write-flash", "0x10000", str(image))


def ready(board):
    for _ in range(40):
        try:
            hit = board.command("hello", r"^ENOW ready", 1.0)
            info = fields(hit[1])
            if {"mac", "ch", "ver"} <= info.keys() and re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", info["mac"]):
                return info  # a reset mid-line (USB re-enumeration) garbles it: ask again
        except RuntimeError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{board.port.name}: no ENOW ready line")


def rtt_values(lines, phase):
    values = []
    for line in lines:
        m = re.match(rf"RTT p={phase} i=(\d+) (\S+)", line)
        if m:
            # a value is digits or x; a line merged into it by the serial console ("182376RTT ...") keeps its digits
            values += [int(d[0]) if (d := re.match(r"\d+", v)) else None for v in m[2].split(",")]
    return values


def start_sniffer(stack, interface, channel, destination):
    """Record the channel in monitor mode for the run (receive only; needs sudo), as
    capture-passive-pair.py does."""
    import subprocess
    subprocess.run(["nmcli", "device", "set", interface, "managed", "no"], check=False)
    for command in (["ip", "link", "set", interface, "down"], ["iw", "dev", interface, "set", "type", "monitor"],
                    ["ip", "link", "set", interface, "up"],
                    ["iw", "dev", interface, "set", "channel", str(channel), "HT20"]):
        subprocess.run(["sudo", "-n", *command], check=True)
    pcap = stack.enter_context(destination.open("wb"))
    log = stack.enter_context((destination.parent / "sniffer.log").open("w"))
    process = subprocess.Popen(["sudo", "-n", "tcpdump", "-i", interface, "-s", "512", "-U", "-w", "-"],
                               stdout=pcap, stderr=log)

    def stop():
        subprocess.run(["sudo", "-n", "kill", "-INT", str(process.pid)], check=False)
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            subprocess.run(["sudo", "-n", "kill", "-KILL", str(process.pid)], check=False)
    stack.callback(stop)


def one_run(args, name, image_a, image_b, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with contextlib.ExitStack() as stack:
        if args.sniffer:
            start_sniffer(stack, args.sniffer, args.channel, directory / "air.pcap")
            time.sleep(1)
        return _one_run(args, name, image_a, image_b, directory)


def _one_run(args, name, image_a, image_b, directory):
    threads = [threading.Thread(target=flash, args=(p, img, directory / f"flash-{tag}.log"))
               for tag, p, img in (("a", args.port_a, image_a), ("b", args.port_b, image_b))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    time.sleep(1.0)
    a, b = Board(args.port_a, directory / "serial-a.log"), Board(args.port_b, directory / "serial-b.log")
    a.start()
    b.start()
    record = {"pair": name, "image_a": str(image_a), "image_b": str(image_b), "started": time.time(), "phases": [],
              "phase_set": args.phase_set}
    try:
        info_a, info_b = ready(a), ready(b)
        record.update(mac_a=info_a["mac"], mac_b=info_b["mac"], channel=info_a["ch"],
                      version_a=info_a["ver"], version_b=info_b["ver"])
        if args.reinit_a:
            # esp_now_deinit + esp_now_init on A: unregistering and re-registering its TX callback must work
            hit = a.command("reinit", r"^REINIT ", 5)
            record["reinit_a"] = fields(hit[1])
            if any(v != "0x0" for v in record["reinit_a"].values()):
                raise RuntimeError(f"reinit failed: {hit[1]}")
        mode = None
        b_start = b.mark()
        for phase, kind, enc, count, length, interval in PHASE_SETS[args.phase_set][0]:
            want = "enc" if enc else "open"
            if want != mode:
                for board, peer in ((a, info_b["mac"]), (b, info_a["mac"])):
                    hit = board.command(f"peer {peer} {want}", r"^PEER ", 3)
                    if "rc=0x0 " not in hit[1]:
                        raise RuntimeError(f"peer setup failed: {hit[1]}")
                mode = want
            start = a.mark()
            timeout = 30 + count * (interval + 30) / 1000
            a.send(f"run {phase} {kind} {count} {length} {interval}")
            if not a.wait_for(rf"^RTT p={phase} i={(count - 1) // 50 * 50} ", timeout, start):
                raise RuntimeError(f"phase {phase}: sender did not finish")
            lines = a.lines_since(start)
            tx = next(fields(l) for l in lines if l.startswith(f"TXDONE p={phase} "))
            pong = next(fields(l) for l in lines if l.startswith(f"PONG p={phase} "))
            rtts = [v for v in rtt_values(lines, phase) if v is not None]
            record["phases"].append({"phase": phase, "kind": kind, "enc": enc, "count": count, "len": length,
                                     "interval_ms": interval, "tx": tx, "pong": pong, "rtt_us": rtts,
                                     "senderr": sum(l.startswith("SENDERR") for l in lines)})
            time.sleep(0.3)
        hit = b.command("stats", r"^STATS end", 5)
        rx_lines = b.lines_since(b_start)
        rx = {int(fields(l)["p"]): fields(l) for l in rx_lines if l.startswith("RX p=")}
        bad = next(fields(l) for l in reversed(rx_lines) if l.startswith("RXBAD "))
        for p in record["phases"]:
            p["rx"] = rx.get(p["phase"], {})
        record["rx_bad"] = bad
        record["panics"] = sum(1 for board in (a, b) for l in board.lines_since(0)
                               if re.search(r"Guru Meditation|abort\(\)|assert failed|Backtrace:", l))
        record["boots"] = {tag: sum("ESP-ROM:" in l for l in board.lines_since(0)) for tag, board in (("a", a), ("b", b))}
        record["ok"] = True
    except Exception as exc:  # recorded; the run is retried by nobody, it counts as a failed run
        record["ok"], record["error"] = False, f"{type(exc).__name__}: {exc}"
    finally:
        a.stop.set()
        b.stop.set()
        a.join(3)
        b.join(3)
    record["ended"] = time.time()
    (directory / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def summary(p):
    count = p["count"]
    rx = p.get("rx") or {}
    uniq = int(rx.get("uniq", 0))
    rtt = sorted(p["rtt_us"])
    q = (lambda f: rtt[min(len(rtt) - 1, int(f * len(rtt)))] / 1000 if rtt else float("nan"))
    ms = int(p["tx"]["ms"])
    return {"loss_pct": 100 * (count - uniq) / count, "dup": int(rx.get("dup", 0)),
            "reorder": int(rx.get("reorder", 0)), "echo_pct": 100 * int(p["pong"]["got"]) / count,
            "rtt_p50": q(0.5), "rtt_p90": q(0.9), "rtt_p99": q(0.99), "rtt_max": rtt[-1] / 1000 if rtt else float("nan"),
            "cb_fail": int(p["tx"]["cb_fail"]), "nomem": int(p["tx"]["nomem"]),
            "kbps": count * p["len"] * 8 / ms if ms else 0.0,
            "rssi": int(rx["rssi_sum"]) / int(rx["got"]) if rx.get("got") else float("nan")}


def report(path):
    runs = [json.loads(gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_text())
            for f in sorted([*Path(path).glob("*/run.json"), *Path(path).glob("*/run.json.gz")])]
    out = [f"# ESP-NOW pair A/B: {path}", ""]
    out.append("| pair | runs ok | versions (A/B) | channel | panics | rx bad | B echo ok / fail / nomem / qdrop |")
    out.append("|---|---|---|---|---|---|---|")
    canon = ["RR", "OO", "RO", "OR"]
    pairs = sorted(dict.fromkeys(r["pair"] for r in runs), key=lambda n: (canon.index(n) if n in canon else 9, n))
    for pair in pairs:
        rs = [r for r in runs if r["pair"] == pair]
        ok = [r for r in rs if r.get("ok")]
        out.append(f"| {pair} | {len(ok)}/{len(rs)} | {sorted({(r.get('version_a'), r.get('version_b')) for r in ok})} | "
                   f"{sorted({r.get('channel') for r in ok})} | {sum(r.get('panics', 0) for r in ok)} | "
                   f"{sum(int(r.get('rx_bad', {}).get('n', 0)) for r in ok)} | "
                   + " / ".join(str(sum(int(r["rx_bad"].get(k, 0)) for r in ok)) for k in ("ok", "fail", "nomem", "qdrop"))
                   + " |")
        for r in rs:
            if not r.get("ok"):
                out.append(f"|  | error: {r.get('error')} | | | | | |")
    out.append("")
    cols = ["loss_pct", "dup", "reorder", "echo_pct", "rtt_p50", "rtt_p90", "rtt_p99", "rtt_max", "cb_fail", "nomem",
            "kbps", "rssi"]
    fmt = {"loss_pct": "{:.1f}", "echo_pct": "{:.1f}", "rtt_p50": "{:.2f}", "rtt_p90": "{:.2f}", "rtt_p99": "{:.2f}",
           "rtt_max": "{:.1f}", "kbps": "{:.0f}", "rssi": "{:.1f}"}
    phase_set = next((r.get("phase_set", "default") for r in runs), "default")
    for phase, *_ in PHASE_SETS[phase_set][0]:
        out.append(f"## Phase {phase}: {PHASE_SETS[phase_set][1][phase]}")
        out.append("")
        out.append("Values per run, in round order (\" / \").")
        out.append("")
        out.append("| pair | " + " | ".join(cols) + " |")
        out.append("|---|" + "---|" * len(cols))
        for pair in pairs:
            ss = [summary(p) for r in runs if r["pair"] == pair and r.get("ok") for p in r["phases"]
                  if p["phase"] == phase]
            cells = [" / ".join(fmt.get(c, "{}").format(s[c]) for s in ss) for c in cols]
            out.append(f"| {pair} | " + " | ".join(cells) + " |")
        out.append("")
    text = "\n".join(out) + "\n"
    (Path(path) / "report.md").write_text(text)
    print(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", metavar="DIR")
    parser.add_argument("--port-a")
    parser.add_argument("--port-b")
    parser.add_argument("--pair", action="append", default=[], metavar="NAME=A_IMAGE:B_IMAGE")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sniffer", help="monitor-capable interface: record each run's channel into air.pcap")
    parser.add_argument("--channel", type=int, default=6, help="the images' ESP-NOW channel (for --sniffer)")
    parser.add_argument("--phase-set", choices=sorted(PHASE_SETS), default="default",
                        help="ps: paced unicast to a dozing board B (images built with CONFIG_APP_ESPNOW_PS)")
    parser.add_argument("--reinit-a", action="store_true", help="re-initialise ESP-NOW on board A before the phases")
    args = parser.parse_args()
    if args.report:
        report(args.report)
        return
    pairs = []
    for spec in args.pair:
        name, images = spec.split("=", 1)
        image_a, image_b = images.split(":", 1)
        pairs.append((name, Path(image_a), Path(image_b)))
    sys.path.insert(0, str(Path(__file__).parent))
    import run_ab
    with contextlib.ExitStack() as stack:
        run_ab.lock(stack, f"c3-{Path(args.port_a).name}.lock")
        run_ab.lock(stack, f"c3-{Path(args.port_b).name}.lock")
        for round_index in range(args.rounds):
            order = pairs[round_index % len(pairs):] + pairs[:round_index % len(pairs)]
            for name, image_a, image_b in order:
                directory = args.output / f"r{round_index + 1}-{name}"
                record = one_run(args, name, image_a, image_b, directory)
                ph = " ".join(f"p{p['phase']}:{summary(p)['loss_pct']:.1f}%/{summary(p)['rtt_p50']:.1f}ms"
                              for p in record["phases"] if p.get("rx") is not None)
                print(f"{directory.name}: ok={record['ok']} {record.get('error', '')} {ph}", flush=True)
    report(args.output)


if __name__ == "__main__":
    main()
