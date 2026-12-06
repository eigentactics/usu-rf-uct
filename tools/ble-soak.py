#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Long-run BLE soak A/B on two boards (evidence/ble-soak-01).

The peer board always runs the retail ble-soak image; the DUT alternates images. Both run
bench/app-ab/apps/ble-soak and are driven over their consoles. For each round and each DUT
image (order rotated by one every round) the script flashes the DUT, reboots the peer, and runs
the workload plan, one segment after another:

  tput    GATT throughput and latency: DUT as server (peer central runs `tput`), then reversed
  cycles  connect/disconnect cycles, DUT peripheral then DUT central, then `multi`: the DUT
          central to two of the peer's advertising sets while the peer is central to the DUT
          (three links on the DUT)
  pa      periodic advertising: DUT advertises, peer syncs; then reversed
  scan    the peer runs 2 beacons + 2 connectable sets; DUT scans actively, then passively

Every console line is kept with host seconds since the segment's start (dut.log, peer.log per
segment). `--summarize DIR...` re-reads them and prints the A/B tables.

    $IDF_PY -B tools/ble-soak.py --dut-port /dev/serial/by-id/<your-board> \\
        --peer-port /dev/serial/by-id/<your-board> --peer-image soak/retail/c3_diagnostic.bin \\
        --image retail=soak/retail/c3_diagnostic.bin --image removed=soak/ours/c3_diagnostic.bin \\
        --image romov=soak-romov/ours/c3_diagnostic.bin --rounds 2 --minutes 6 \\
        --dut-restore R.bin --peer-restore R.bin --output local/blesoak/runs/k1
Run with a Python that has esptool and pyserial (the rig's ESP-IDF env). Holds both boards' locks.
"""
import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import statistics
import sys
import threading
import time

ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ANALYSIS))
_spec = importlib.util.spec_from_file_location("capture_passive_pair", ANALYSIS / "capture-passive-pair.py")
cpp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpp)

CRASH = re.compile(rb"Guru Meditation|abort\(\) was called|Stack smashing|assert failed|ASSERT|panic'ed|rst:0x|"
                   rb"Backtrace:|BT_ASSERT|r_assert")
READY = re.compile(rb"SOAK ready name=(\S+)")
STAMP = re.compile(rb"^\[ *([0-9.]+)\] (.*)$")
KV = re.compile(r"(\w+)=(\S+)")
DONE = re.compile(rb"SOAK done cmd=")
CENTRAL = ("tput ", "cycles ", "multi ")


class Board(threading.Thread):
    """One board's console: capture every line, survive re-enumeration, send commands."""

    def __init__(self, port, label):
        super().__init__(daemon=True)
        self.port, self.label = port, label
        self.reader = None
        self.stream = None
        self.origin = time.monotonic()
        self.lines = []
        self.cond = threading.Condition()
        self.stop = threading.Event()
        self.losses = 0

    def segment(self, path, origin):
        with self.cond:
            if self.stream:
                self.stream.close()
            self.stream = path.open("wb")
            self.origin = origin
            self.lines = []

    def run(self):
        pending = b""
        while not self.stop.is_set():
            if not self.port.exists():
                time.sleep(0.05)
                continue
            reader = cpp.serial.Serial(baudrate=115200, timeout=0.2)
            reader.port = str(self.port)
            reader.dtr = False
            reader.rts = False
            try:
                reader.open()
                self.reader = reader
                while not self.stop.is_set():
                    pending += reader.read(reader.in_waiting or 1)
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        line = line.rstrip(b"\r")
                        with self.cond:
                            stamp = time.monotonic() - self.origin
                            self.lines.append((stamp, line))
                            if self.stream:
                                self.stream.write(b"[%9.3f] " % stamp + line + b"\n")
                                self.stream.flush()
                            self.cond.notify_all()
            except (OSError, cpp.serial.SerialException):
                self.losses += 1
                time.sleep(0.05)
            finally:
                self.reader = None
                reader.close()

    def send(self, command):
        for _ in range(50):
            reader = self.reader
            if reader:
                try:
                    reader.write(command.encode() + b"\n")
                    reader.flush()
                    with self.cond:
                        if self.stream:
                            self.stream.write(b"[%9.3f] >>> " % (time.monotonic() - self.origin) + command.encode() + b"\n")
                    return True
                except (OSError, cpp.serial.SerialException):
                    pass
            time.sleep(0.1)
        return False

    def wait_for(self, pattern, timeout, since=0):
        """Wait for a line matching pattern among lines[since:]; return the match or None."""
        deadline = time.monotonic() + timeout
        with self.cond:
            index = since
            while True:
                while index < len(self.lines):
                    m = pattern.search(self.lines[index][1])
                    index += 1
                    if m:
                        return m
                left = deadline - time.monotonic()
                if left <= 0:
                    return None
                self.cond.wait(left)

    def finish(self):
        self.stop.set()
        self.join(5)
        if self.stream:
            self.stream.close()


def ready(board, timeout=20):
    m = board.wait_for(READY, timeout)
    return m.group(1).decode() if m else None


def reboot(board, timeout=20):
    mark = len(board.lines)
    board.send("reboot")
    m = board.wait_for(READY, timeout, since=mark)
    return m.group(1).decode() if m else None


def run_plan(args, dut, peer, dut_name, peer_name, minutes, directory, update):
    """Run the workload segments; return the per-segment phase list."""
    half = minutes * 30.0
    third = minutes * 20.0
    phases = []

    def phase(segment, label, dut_cmds, peer_cmds, seconds, end_dut=(), end_peer=()):
        update(f"{directory.name} {segment}/{label}")
        origin = time.monotonic()
        path = directory / f"{segment}-{label}"
        path.mkdir(exist_ok=True)
        dut.segment(path / "dut.log", origin)
        peer.segment(path / "peer.log", origin)
        for c in peer_cmds:
            peer.send(c)
            time.sleep(0.3)
        for c in dut_cmds:
            dut.send(c)
            time.sleep(0.3)
        deadline = origin + seconds
        crashed = None
        while time.monotonic() < deadline:
            time.sleep(1)
            for side, board in (("dut", dut), ("peer", peer)):
                for _, line in board.lines[-50:]:
                    if CRASH.search(line) and crashed is None:
                        crashed = side
        # End the central commands first and wait for their summaries, then switch the rest off.
        marks = {}
        for board, cmds in ((dut, dut_cmds), (peer, peer_cmds)):
            if any(c.startswith(CENTRAL) for c in cmds):
                marks[board] = 0
                board.send("stop")
        for board in marks:
            board.wait_for(DONE, 60)
        for c in ("stat",) + tuple(end_dut):
            dut.send(c)
        for c in ("stat",) + tuple(end_peer):
            peer.send(c)
        time.sleep(3)
        phases.append({"segment": segment, "phase": label, "seconds": round(time.monotonic() - origin, 1),
                       "crash_seen": crashed})

    stop_all = ("stop", "adv off", "beacon off", "pa off", "sync off", "scan off")
    for segment in args.plan:
        if segment == "tput":
            phase("tput", "dut-server", ["adv on 1"], [f"tput {dut_name}-0 {int(half)}"], half + 5,
                  end_dut=stop_all, end_peer=stop_all)
            time.sleep(8)
            phase("tput", "dut-client", [f"tput {peer_name}-0 {int(half)}"], ["adv on 1"], half + 5,
                  end_dut=stop_all, end_peer=stop_all)
        elif segment == "tputs":
            # The repro used for bisection: DUT as GATT server only, minutes*60 s.
            phase("tput", "dut-server", ["adv on 1"], [f"tput {dut_name}-0 {int(2 * half)}"], 2 * half + 5,
                  end_dut=stop_all, end_peer=stop_all)
        elif segment == "cycles":
            phase("cycles", "dut-periph", ["adv on 1"], [f"cycles {dut_name}-0 100000"], third,
                  end_dut=stop_all, end_peer=stop_all)
            time.sleep(8)
            phase("cycles", "dut-central", [f"cycles {peer_name}-0 100000"], ["adv on 1"], third,
                  end_dut=stop_all, end_peer=stop_all)
            time.sleep(8)
            phase("cycles", "multi", ["adv on 1", f"multi 60 {peer_name}-0 {peer_name}-1"],
                  ["adv on 2", f"multi 60 {dut_name}-0"], third, end_dut=stop_all, end_peer=stop_all)
        elif segment == "pa":
            phase("pa", "dut-adv", ["pa on 100"], ["sync on"], half, end_dut=stop_all, end_peer=stop_all)
            time.sleep(3)
            phase("pa", "dut-sync", ["sync on"], ["pa on 100"], half, end_dut=stop_all, end_peer=stop_all)
        elif segment == "scan":
            phase("scan", "active", ["scan active"], ["beacon on 2", "adv on 2"], half,
                  end_dut=stop_all, end_peer=stop_all)
            time.sleep(3)
            phase("scan", "passive", ["scan passive"], ["beacon on 2", "adv on 2"], half,
                  end_dut=stop_all, end_peer=stop_all)
        time.sleep(8)  # let the ends of `stop` (disconnects) settle
    return phases


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--summarize", nargs="+", type=Path)
    parser.add_argument("--dut-port", type=Path)
    parser.add_argument("--peer-port", type=Path)
    parser.add_argument("--peer-image", type=Path)
    parser.add_argument("--image", action="append", default=[], help="NAME=PATH (DUT images)")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--first", type=int, default=0, help="rotation offset of the first round")
    parser.add_argument("--minutes", type=float, default=6, help="minutes per segment (split into phases)")
    parser.add_argument("--plan", nargs="+", default=["tput", "cycles", "pa", "scan"])
    parser.add_argument("--dut-restore", type=Path)
    parser.add_argument("--peer-restore", type=Path)
    parser.add_argument("--no-restore", action="store_true")
    parser.add_argument("--lock-timeout", type=int, default=900)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--json", type=Path, help="with --summarize: write the per-phase rows")
    args = parser.parse_args()
    if args.summarize:
        summarize(args.summarize, args.json)
        return
    images = {}
    for item in args.image:
        name, _, path = item.partition("=")
        images[name] = Path(path)
    args.output.mkdir(parents=True, exist_ok=False)
    for side in ("dut", "peer"):
        (args.output / f"{side}-partition").mkdir()
        (args.output / f"{side}-restore").mkdir()
    hashes = {f"dut:{n}": hashlib.sha256(p.read_bytes()).hexdigest() for n, p in images.items()}
    hashes["peer"] = hashlib.sha256(args.peer_image.read_bytes()).hexdigest()
    outcome = {"images": hashes, "rounds": args.rounds, "minutes": args.minutes, "plan": args.plan,
               "segments": [], "rig_error": None}
    started = time.monotonic()
    try:
        with ExitStack() as stack:
            cpp.lock(stack, f"c3-{args.dut_port.name}.lock", args.lock_timeout)
            cpp.lock(stack, f"c3-{args.peer_port.name}.lock", args.lock_timeout)
            update = stack.enter_context(cpp.activity("board", args.dut_port.name, "BLE soak", "Preparing"))
            cpp.check_app_partition(args.dut_port, list(images.values()) + [p for p in [args.dut_restore] if p],
                                    args.output / "dut-partition")
            cpp.check_app_partition(args.peer_port, [args.peer_image] + [p for p in [args.peer_restore] if p],
                                    args.output / "peer-partition")
            if not args.no_restore:
                stack.callback(cpp.restore_platform, args.peer_port, args.peer_restore, args.output / "peer-restore", update)
                stack.callback(cpp.restore_platform, args.dut_port, args.dut_restore, args.output / "dut-restore", update)
            update("Flashing the peer")
            cpp.flash(args.peer_port, args.peer_image, args.output / "peer-flash.log")
            peer = Board(args.peer_port, "peer")
            peer.start()
            stack.callback(peer.finish)
            names = list(images)
            for round_index in range(args.rounds):
                k = (round_index + args.first) % len(names)
                order = names[k:] + names[:k]
                for name in order:
                    directory = args.output / f"r{round_index + 1}-{name}"
                    directory.mkdir()
                    record = {"round": round_index + 1, "image": name, "start": time.strftime("%H:%M:%S")}
                    update(f"{directory.name}: flashing the DUT")
                    cpp.flash(args.dut_port, images[name], directory / "dut-flash.log")
                    dut = Board(args.dut_port, "dut")
                    dut.segment(directory / "boot-dut.log", time.monotonic())
                    peer.segment(directory / "boot-peer.log", time.monotonic())
                    dut.start()
                    try:
                        dut_name = ready(dut, 30)
                        peer_name = reboot(peer, 30)
                        record.update(dut_name=dut_name, peer_name=peer_name)
                        if not dut_name or not peer_name:
                            record["outcome"] = "inconclusive"
                            record["detail"] = f"no SOAK ready (dut={dut_name}, peer={peer_name})"
                        else:
                            record["phases"] = run_plan(args, dut, peer, dut_name, peer_name, args.minutes,
                                                        directory, update)
                            record["outcome"] = "ran"
                    finally:
                        dut.finish()
                    record["serial_losses"] = {"dut": dut.losses}
                    (directory / "result.json").write_text(json.dumps(record, indent=2) + "\n")
                    outcome["segments"].append(record)
                    print(f"{directory.name}: {record['outcome']} {record.get('detail', '')}", flush=True)
    except cpp.RigError as exc:
        outcome["rig_error"] = str(exc)
    finally:
        outcome["seconds"] = round(time.monotonic() - started, 1)
        for side in ("dut", "peer"):
            restore_log = args.output / f"{side}-restore" / "restore-serial.log"
            if restore_log.exists():
                outcome[f"{side}_restore_timer_check"] = b"timer_check=pass" in restore_log.read_bytes()
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    print(json.dumps({"dut_restore": outcome.get("dut_restore_timer_check"),
                      "peer_restore": outcome.get("peer_restore_timer_check"), "rig_error": outcome["rig_error"]}))


# ---- summaries ------------------------------------------------------------------------------

def read_lines(path):
    out = []
    if not path.exists():
        return out
    for raw in path.read_bytes().splitlines():
        m = STAMP.match(raw)
        if m:
            out.append((float(m.group(1)), m.group(2).decode(errors="replace")))
    return out


def soak(lines, kind):
    """The k=v dicts of every 'SOAK kind ...' line."""
    rows = []
    for t, line in lines:
        if line.startswith(f"SOAK {kind} ") or line == f"SOAK {kind}":
            d = {k: v for k, v in KV.findall(line)}
            d["_t"] = t
            rows.append(d)
    return rows


def num(v):
    try:
        return int(v, 0)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None


def problems(lines):
    out = []
    for t, line in lines:
        if CRASH.search(line.encode()) or line.startswith("SOAK boot") or line.startswith("SOAK host_reset"):
            out.append(line[:160])
    return out


def phase_metrics(segment, phase, dut, peer):
    """One dict of metrics for a phase directory, from the DUT's and peer's lines."""
    m = {}
    disc_reasons = {}
    for side, lines in (("dut", dut), ("peer", peer)):
        for d in soak(lines, "disc"):
            key = f"{side}:{d.get('reason')}"
            disc_reasons[key] = disc_reasons.get(key, 0) + 1
        errs = soak(lines, "gatt_err") + soak(lines, "err")
        m[f"{side}_errors"] = len(errs)
        m[f"{side}_problems"] = problems(lines)
        stats = soak(lines, "stat")
        if stats:
            m[f"{side}_minheap"] = num(stats[-1].get("minheap"))
            m[f"{side}_heap_first"] = num(stats[0].get("heap"))
            m[f"{side}_heap_last"] = num(stats[-1].get("heap"))
            m[f"{side}_isr_err"] = num(stats[-1].get("isr_err"))
    m["disc_reasons"] = disc_reasons
    if segment == "tput":
        client, server = (peer, dut) if phase == "dut-server" else (dut, peer)
        c2s = [num(d["kbps"]) for d in soak(client, "tput") if d.get("dir") == "c2s"]
        s2c = [num(d["kbps"]) for d in soak(client, "tput") if d.get("dir") == "s2c"]
        m["rounds"] = len(s2c)
        m["c2s_kbps"] = statistics.median(c2s) if c2s else None
        m["s2c_kbps"] = statistics.median(s2c) if s2c else None
        srv_rx = soak(server, "srv_wrx")
        m["c2s_gaps"] = sum(num(d["gaps"]) for d in srv_rx)
        m["c2s_bad"] = sum(num(d["bad"]) for d in srv_rx)
        # Rounds whose end-of-stream write failed have no server report: leave them out.
        sent_rows = [num(d["pkts"]) for d in soak(client, "tput") if d.get("dir") == "c2s" and d.get("end_rc") == "0"]
        got_rows = [num(d["pkts"]) for d in srv_rx]
        n = min(len(sent_rows), len(got_rows))  # a phase can end between the two lines of a round
        m["c2s_lost"] = sum(sent_rows[:n]) - sum(got_rows[:n]) if n else None
        ntx = soak(server, "srv_ntx")
        nrx = [d for d in soak(client, "tput") if d.get("dir") == "s2c"]
        # Console lines can be lost (a USB-Serial-JTAG write that times out), so stream loss is
        # judged by the in-stream sequence gaps, not by matching per-round totals.
        m["s2c_server_pkts"] = sum(num(d["pkts"]) for d in ntx)
        m["s2c_client_pkts"] = sum(num(d["pkts"]) for d in nrx)
        n = min(len(ntx), len(nrx))
        m["s2c_lost"] = sum(num(d["pkts"]) for d in ntx[:n]) - sum(num(d["pkts"]) for d in nrx[:n]) if n else None
        m["s2c_gaps"] = sum(num(d["gaps"]) for d in nrx)
        m["s2c_bad"] = sum(num(d["bad"]) for d in nrx)
        ind = [d for d in soak(server, "lat") if d.get("op") == "indicate"]
        rd = [d for d in soak(client, "lat") if d.get("op") == "read"]
        wr = [d for d in soak(client, "lat") if d.get("op") == "write"]
        for label, rows in (("ind", ind), ("read", rd), ("write", wr)):
            p50 = [num(d["p50_us"]) for d in rows if num(d["n"])]
            p90 = [num(d["p90_us"]) for d in rows if num(d["n"])]
            m[f"{label}_p50_ms"] = round(statistics.median(p50) / 1000, 1) if p50 else None
            m[f"{label}_p90_ms"] = round(statistics.median(p90) / 1000, 1) if p90 else None
            m[f"{label}_fail"] = sum(num(d["fail"]) for d in rows)
        m["ind_lost"] = sum(num(d["of"]) - num(d["n"]) for d in soak(client, "ind_rx"))
        m["drops"] = len(soak(client, "tput_drop"))
        m["conn_fail"] = len(soak(client, "tput_conn_fail"))
    elif segment == "cycles":
        central = peer if phase == "dut-periph" else dut
        if phase == "multi":
            for side, lines in (("dut", dut), ("peer", peer)):
                rows = soak(lines, "multi")
                m[f"{side}_sessions"] = len(rows)
                m[f"{side}_links_short"] = sum(num(d["of"]) - num(d["links"]) for d in rows)
                m[f"{side}_drops"] = sum(num(d["drops"]) for d in rows)
                m[f"{side}_read_fail"] = sum(num(d["read_fail"]) for d in rows)
                lat = [num(d["p50_us"]) for d in soak(lines, "lat") if d.get("op") == "mread" and num(d["n"])]
                m[f"{side}_read_p50_ms"] = round(statistics.median(lat) / 1000, 1) if lat else None
        else:
            cyc = soak(central, "cyc")
            ok = [d for d in cyc if d.get("rc") == "0"]
            m["cycles"] = len(cyc)
            m["ok"] = len(ok)
            stages = {}
            for d in cyc:
                if d.get("rc") != "0":
                    stages[f"{d.get('stage')}:{d.get('rc')}"] = stages.get(f"{d.get('stage')}:{d.get('rc')}", 0) + 1
            m["fail_stages"] = stages
            for key in ("find_ms", "conn_ms", "setup_ms"):
                v = [num(d[key]) for d in ok]
                m[f"{key}_p50"] = statistics.median(v) if v else None
                m[f"{key}_p90"] = sorted(v)[int(len(v) * 0.9)] if v else None
    elif segment == "pa":
        rx = peer if phase == "dut-adv" else dut
        rows = soak(rx, "sync")
        if rows:
            d = rows[-1]
            for key in ("est", "est_fail", "lost", "reports", "complete", "trunc", "rxfail", "bad", "missed",
                        "seqjump", "max_gap_us", "resync_ms_max", "itvl_us"):
                m[key] = num(d.get(key))
            exp = None
            if m.get("itvl_us"):
                first = next((t for t, line in rx if line.startswith("SOAK sync_est ")), None)
                last = rows[-1]["_t"]
                if first is not None:
                    exp = (last - first) * 1e6 / m["itvl_us"]
            m["expected_events"] = round(exp) if exp else None
            m["rx_ratio"] = round(m["complete"] / exp, 4) if exp and m.get("complete") is not None else None
        tx = dut if phase == "dut-adv" else peer
        m["pa_start_rc"] = [num(d.get("rc")) for d in soak(tx, "pa_start")]
    elif segment == "scan":
        rows = soak(dut, "scan")
        if rows:
            d = rows[-1]
            ms = num(d["ms"]) or 1
            for key in ("reports", "legacy", "ext", "rsp", "trunc", "uniq", "b0", "b1", "r0", "r1"):
                m[key] = num(d.get(key))
            m["reports_per_s"] = round(m["reports"] * 1000 / ms, 1)
            m["beacon_per_s"] = round((m["b0"] + m["b1"]) * 1000 / ms / 2, 2)
            m["beacon_rsp_per_s"] = round((m["r0"] + m["r1"]) * 1000 / ms / 2, 2)
            m["seconds"] = round(ms / 1000)
    return m


def summarize(directories, json_out=None):
    rows = []
    for top in directories:
        for result in sorted(top.glob("r*-*/result.json")):
            record = json.loads(result.read_text())
            for ph in record.get("phases", []):
                path = result.parent / f"{ph['segment']}-{ph['phase']}"
                m = phase_metrics(ph["segment"], ph["phase"], read_lines(path / "dut.log"), read_lines(path / "peer.log"))
                rows.append({"run": top.name, "round": record["round"], "image": record["image"],
                             "segment": ph["segment"], "phase": ph["phase"], "seconds": ph["seconds"], **m})
    if json_out:
        json_out.write_text(json.dumps(rows, indent=1) + "\n")
    tables(rows)


def agg(rows, key, how="sum"):
    v = [r[key] for r in rows if r.get(key) is not None]
    if not v:
        return None
    if how == "sum":
        return sum(v)
    if how == "median":
        return round(statistics.median(v), 1)
    if how == "min":
        return min(v)
    if how == "max":
        return max(v)
    if how == "list":
        return v


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, dict):
        return ", ".join(f"{k} {n}" for k, n in sorted(v.items())) or "0"
    return str(v)


def merge_counts(rows, key):
    out = {}
    for r in rows:
        for k, n in (r.get(key) or {}).items():
            out[k] = out.get(k, 0) + n
    return out


def table(title, header, lines):
    print(f"\n### {title}\n")
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for line in lines:
        print("| " + " | ".join(fmt(x) for x in line) + " |")


def tables(rows):
    images = []
    for r in rows:
        if r["image"] not in images:
            images.append(r["image"])

    def sel(segment, phase, image):
        return [r for r in rows if r["segment"] == segment and r["phase"] == phase and r["image"] == image]

    lines = []
    for phase in ("dut-server", "dut-client"):
        for im in images:
            rs = sel("tput", phase, im)
            if not rs:
                continue
            lines.append([phase, im, len(rs), round(sum(r["seconds"] for r in rs) / 60, 1), agg(rs, "rounds"),
                          agg(rs, "c2s_kbps", "median"), agg(rs, "s2c_kbps", "median"),
                          f"{agg(rs, 'c2s_gaps')}/{agg(rs, 'c2s_bad')}", f"{agg(rs, 's2c_gaps')}/{agg(rs, 's2c_bad')}",
                          agg(rs, "s2c_server_pkts"), agg(rs, "s2c_client_pkts"),
                          f"{agg(rs, 'ind_p50_ms', 'median')}/{agg(rs, 'ind_p90_ms', 'median')}",
                          f"{agg(rs, 'read_p50_ms', 'median')}/{agg(rs, 'read_p90_ms', 'median')}",
                          f"{agg(rs, 'write_p50_ms', 'median')}/{agg(rs, 'write_p90_ms', 'median')}",
                          f"{agg(rs, 'ind_lost')}/{agg(rs, 'ind_fail')}/{agg(rs, 'read_fail')}/{agg(rs, 'write_fail')}",
                          agg(rs, "drops"), agg(rs, "conn_fail"), merge_counts(rs, "disc_reasons")])
    table("GATT throughput", ["phase", "image", "runs", "min", "rounds", "c2s kbps", "s2c kbps",
                              "c2s seq gap/bad", "s2c seq gap/bad", "notifications sent", "notifications received", "ind p50/p90 ms", "read p50/p90 ms",
                              "write p50/p90 ms", "ind lost / ind, read, write fail", "drops", "conn fail",
                              "disconnects (side:reason)"], lines)
    lines = []
    for phase in ("dut-periph", "dut-central"):
        for im in images:
            rs = sel("cycles", phase, im)
            if rs:
                lines.append([phase, im, len(rs), agg(rs, "cycles"), agg(rs, "ok"), merge_counts(rs, "fail_stages"),
                              agg(rs, "find_ms_p50", "median"), agg(rs, "conn_ms_p50", "median"),
                              agg(rs, "conn_ms_p90", "median"), agg(rs, "setup_ms_p50", "median"),
                              merge_counts(rs, "disc_reasons")])
    table("Connect/disconnect cycles", ["DUT role", "image", "runs", "cycles", "ok", "failures (stage:rc)",
                                        "find p50 ms", "connect p50 ms", "connect p90 ms", "setup p50 ms",
                                        "disconnects (side:reason)"], lines)
    lines = []
    for im in images:
        rs = sel("cycles", "multi", im)
        if rs:
            lines.append([im, len(rs), agg(rs, "dut_sessions"), agg(rs, "dut_links_short"), agg(rs, "dut_drops"),
                          agg(rs, "dut_read_fail"), agg(rs, "dut_read_p50_ms", "median"), agg(rs, "peer_sessions"),
                          agg(rs, "peer_links_short"), agg(rs, "peer_drops"), agg(rs, "peer_read_fail"),
                          agg(rs, "peer_read_p50_ms", "median"), merge_counts(rs, "disc_reasons")])
    table("Three links on the DUT (2 as central, 1 as peripheral)",
          ["image", "runs", "DUT sessions", "DUT links not made", "DUT drops", "DUT read fail", "DUT read p50 ms",
           "peer sessions", "peer links not made", "peer drops", "peer read fail", "peer read p50 ms",
           "disconnects (side:reason)"], lines)
    lines = []
    for phase in ("dut-adv", "dut-sync"):
        for im in images:
            rs = sel("pa", phase, im)
            if rs:
                exp = agg(rs, "expected_events")
                comp = agg(rs, "complete")
                lines.append([phase, im, len(rs), agg(rs, "est"), agg(rs, "est_fail"), agg(rs, "lost"), comp, exp,
                              round(comp / exp, 4) if comp and exp else None, agg(rs, "trunc"), agg(rs, "rxfail"),
                              agg(rs, "bad"), agg(rs, "missed"), agg(rs, "max_gap_us", "max"),
                              agg(rs, "resync_ms_max", "max")])
    table("Periodic advertising (100 ms, 300-byte chained payload)",
          ["phase", "image", "runs", "syncs", "sync fail", "sync lost", "complete events", "expected", "ratio",
           "truncated", "rx failed", "bad payload", "missed events", "max gap us", "resync max ms"], lines)
    lines = []
    for phase in ("active", "passive"):
        for im in images:
            rs = sel("scan", phase, im)
            if rs:
                lines.append([phase, im, len(rs), agg(rs, "seconds"), agg(rs, "reports_per_s", "median"),
                              agg(rs, "beacon_per_s", "median"), agg(rs, "beacon_rsp_per_s", "median"),
                              agg(rs, "uniq", "median"), agg(rs, "trunc")])
    table("Scanning (100% duty; peer: 2 scannable beacons at 30 ms + 2 connectable sets at 40 ms)",
          ["mode", "image", "runs", "s", "reports/s", "per-beacon ADV/s", "per-beacon SCAN_RSP/s",
           "unique addresses", "truncated"], lines)
    lines = []
    for im in images:
        rs = [r for r in rows if r["image"] == im]
        probs = [p for r in rs for p in r.get("dut_problems", [])]
        pprobs = [p for r in rs for p in r.get("peer_problems", [])]
        lines.append([im, len(rs), len(probs), len(pprobs), agg(rs, "dut_minheap", "min"),
                      agg(rs, "dut_heap_last", "min"), agg(rs, "dut_isr_err", "max"), agg(rs, "dut_errors"),
                      agg(rs, "peer_errors"), "; ".join(sorted(set(probs)))[:200] or "-"])
    table("Health (all phases)", ["image", "phases", "DUT crash/reboot lines", "peer crash/reboot lines",
                                  "DUT min free heap", "DUT lowest phase-end heap", "DUT isr_err", "DUT SOAK err lines",
                                  "peer SOAK err lines", "DUT problems"], lines)


if __name__ == "__main__":
    main()
