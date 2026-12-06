# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run BLE mesh images on two ESP32-C3 boards: a DUT node and a provisioner.

The DUT runs ESP-IDF's onoff_server (the check-ble-workload.sh mesh variants); the provisioner runs
IDF's provisioner example, stock or with tools/ble-mesh-prov/cycles.patch (the mesh-prov
variants), which after the stock sequence runs N acknowledged Generic OnOff Set/Get cycles.

For each round and each --dut-image NAME=PATH (order reversed on odd rounds), one scenario:
  1. hold the provisioner in its ROM download mode (no mesh traffic);
  2. flash the DUT app at 0x10000 and capture its console;
  3. once the node reports NODE_PROV_ENABLE_COMP_EVT (or after --boot-wait s), reset the
     provisioner into its app and capture its console too: a fresh provisioner provisions a
     fresh node, as the bt-integration README asks;
  4. stop when the provisioner prints MESHCYC DONE (or, with --cycles 0, its first OnOff Set
     status), on a panic or reboot on either board, or after --timeout s.
The pass sequence (in order) is checked on both consoles, as written in
evidence/bt-integration/README.md; then the cycle summary, per-message round trips,
lost messages, value mismatches, and on the DUT the Set/Get requests and state changes it saw.

The provisioner image is flashed once at the start. At the end both boards get their timer
firmware back (--dut-restore, --prov-restore; timer_check=pass) unless --no-restore.
Holds the boards' locks (c3-<port name>.lock, shared with capture-passive-pair.py and boardq).
Run with a Python that has esptool and pyserial (the rig's ESP-IDF env). Writes run.json,
outcome.json and, per scenario, <round>-<name>/{dut,prov}-serial.log with each line prefixed
by host seconds since the DUT flash finished, plus result.json.
`ble-mesh-pair.py --summarize OUTPUT...` prints a Markdown A/B table over finished runs.

    python -B tools/ble-mesh-pair.py --dut-port /dev/serial/by-id/<your-board> \\
        --prov-port /dev/serial/by-id/<your-board> --prov-image local/ble-check/mesh-prov-retail/c3_diagnostic.bin \\
        --dut-image retail=local/ble-check/mesh-retail/c3_diagnostic.bin \\
        --dut-image removed=local/ble-check/mesh-removed/c3_diagnostic.bin --rounds 3 --cycles 50 \\
        --dut-restore R.bin --prov-restore R.bin --output local/ble-mesh-pair/run-1
"""
import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import signal
import statistics
import subprocess
import sys
import threading
import time

ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ANALYSIS))
_spec = importlib.util.spec_from_file_location("capture_passive_pair", ANALYSIS / "capture-passive-pair.py")
cpp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpp)

CRASH = re.compile(rb"Guru Meditation|abort\(\) was called|Stack smashing|assert failed|panic'ed|rst:0x")
APP_START = b"EXAMPLE: Initializing..."
ERR_CODE = re.compile(rb"err_code (-?\d+)")

# The DUT (onoff_server) pass sequence, in order. Each entry: (label, pattern).
DUT_SEQUENCE = [
    ("register", rb"ESP_BLE_MESH_PROV_REGISTER_COMP_EVT, err_code 0\b"),
    ("prov_enable", rb"ESP_BLE_MESH_NODE_PROV_ENABLE_COMP_EVT, err_code 0\b"),
    ("link_open", rb"ESP_BLE_MESH_NODE_PROV_LINK_OPEN_EVT, bearer (PB-ADV|PB-GATT)"),
    ("prov_complete", rb"ESP_BLE_MESH_NODE_PROV_COMPLETE_EVT"),
    ("addr", rb"net_idx: 0x[0-9a-f]{4}, addr: 0x[0-9a-f]{4}"),
    ("app_key_add", rb"ESP_BLE_MESH_MODEL_OP_APP_KEY_ADD"),
    ("app_bind", rb"ESP_BLE_MESH_MODEL_OP_MODEL_APP_BIND"),
    ("bind_onoff", rb"mod_id 0x1000"),
    # onoff_server registers its Generic OnOff Server with ESP_BLE_MESH_SERVER_AUTO_RSP, so the
    # stack answers Get and Set itself: no RECV_GET/RECV_SET events, only the Set's state change.
    ("set_event", rb"EXAMPLE: event 0x00, opcode 0x8202, src 0x0001"),
    ("state_change", rb"ESP_BLE_MESH_GENERIC_SERVER_STATE_CHANGE_EVT"),
    ("onoff_1", rb"EXAMPLE: onoff 0x01"),
]
# The provisioner's matching lines. prov_enable may be lost while USB re-enumerates after the reset.
PROV_SEQUENCE = [
    ("link_open", rb"EXAMPLE: (PB-ADV|PB-GATT) link open"),
    ("node_added", rb"node index: 0x[0-9a-f]+, unicast address: 0x[0-9a-f]+"),
    # The config client callback logs the opcode it sent: Composition Data Get, AppKey Add, Model App Bind.
    ("comp_data", rb"composition data [0-9a-f]+"),
    ("app_key_status", rb"event = 0x01, addr: 0x[0-9a-f]{4}, opcode: 0x0000$"),
    ("bind_status", rb"event = 0x01, addr: 0x[0-9a-f]{4}, opcode: 0x803d$"),
    ("onoff_get", rb"ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_GET onoff: 0x00"),
    ("onoff_set", rb"ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_SET onoff: 0x01"),
]
DUT_OPTIONAL_BOOT = set()  # the console reopens ~0.2 s after the flash's reset, before app_main
CYCLE = re.compile(rb"MESHCYC (\d+) (SET|GET) (ok|timeout|error)(?: rtt_us=(\d+) onoff=(\d+))? want=(\d+)( MISMATCH)?")
CYCLE_DONE = re.compile(rb"MESHCYC DONE n=(\d+) set_ok=(\d+) get_ok=(\d+) lost=(\d+) errors=(\d+) mismatch=(\d+)")
STAMP = re.compile(rb"^\[ *([0-9.]+)\] ")


class Capture(threading.Thread):
    """Read one board's console until stopped, surviving a USB re-enumeration (a reset)."""

    def __init__(self, port, path, origin, on_line=None):
        super().__init__(daemon=True)
        self.port, self.path, self.origin, self.on_line = port, path, origin, on_line
        self.lines = []  # (host seconds since origin, bytes)
        self.stop = threading.Event()
        self.losses = []

    def run(self):
        with self.path.open("wb") as stream:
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
                    while not self.stop.is_set():
                        pending += reader.read(reader.in_waiting or 1)
                        while b"\n" in pending:
                            line, pending = pending.split(b"\n", 1)
                            line = line.rstrip(b"\r")
                            stamp = time.monotonic() - self.origin
                            self.lines.append((stamp, line))
                            stream.write(b"[%9.3f] " % stamp + line + b"\n")
                            stream.flush()
                            if self.on_line:
                                self.on_line(line)
                except (OSError, cpp.serial.SerialException) as exc:
                    self.losses.append([round(time.monotonic() - self.origin, 3), str(exc)])
                    time.sleep(0.05)
                finally:
                    reader.close()

    def finish(self):
        self.stop.set()
        self.join(5)


def esptool(port, *args, log):
    with log.open("a") as stream:
        try:
            cpp.run(sys.executable, "-m", "esptool", "--chip", "esp32c3", "--port", str(port), *args, log=stream)
        except subprocess.CalledProcessError as exc:
            raise cpp.RigError(f"esptool {' '.join(args)} on {port.name} failed, see {log}") from exc


def hold(port, log):
    """Leave the board in ROM download mode: its app (and radio) stop until the next reset."""
    esptool(port, "--after", "no-reset", "chip-id", log=log)


def release(port, log):
    """Reset the board from download mode into its app."""
    esptool(port, "--after", "watchdog-reset", "chip-id", log=log)


def sequence(lines, steps, optional=()):
    """Match steps in order; return ({label: seconds}, first missing required label or None)."""
    seen, index, missing = {}, 0, None
    for label, pattern in steps:
        regex = re.compile(pattern)
        for position in range(index, len(lines)):
            if regex.search(lines[position][1]):
                seen[label] = round(lines[position][0], 3)
                index = position + 1
                break
        else:
            if label not in optional and missing is None:
                missing = label
    return seen, missing


def problems(lines):
    """Crashes, reboots, nonzero err_codes and error log lines on one console."""
    out = {"crash": None, "app_starts": 0, "nonzero_err_code": [], "errors": []}
    for stamp, line in lines:
        if CRASH.search(line) and out["crash"] is None:
            out["crash"] = [round(stamp, 3), line.decode(errors="replace")]
        if APP_START in line:
            out["app_starts"] += 1
        code = ERR_CODE.search(line)
        if code and code[1] != b"0":
            out["nonzero_err_code"].append(line.decode(errors="replace"))
        if line.startswith(b"E (") or b"\x1b[0;31mE (" in line:
            out["errors"].append(line.decode(errors="replace"))
    return out


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))] if ordered else None


def cycles_summary(prov_lines, dut_lines, start_stamp):
    """Per-message outcomes from the provisioner, and what the DUT saw after the stock sequence."""
    messages = []
    done = None
    for _stamp, line in prov_lines:
        match = CYCLE.search(line)
        if match:
            messages.append({"cycle": int(match[1]), "op": match[2].decode(), "result": match[3].decode(),
                             "rtt_us": int(match[4]) if match[4] else None, "mismatch": bool(match[7])})
        match = CYCLE_DONE.search(line)
        if match:
            done = dict(zip(("n", "set_ok", "get_ok", "lost", "errors", "mismatch"), map(int, match.groups())))
    rtts = {op: [m["rtt_us"] / 1000 for m in messages if m["op"] == op and m["rtt_us"] is not None]
            for op in ("SET", "GET")}
    stats = {}
    for op, values in rtts.items():
        if values:
            stats[op] = {"n": len(values), "min_ms": round(min(values), 1), "median_ms": round(statistics.median(values), 1),
                         "p90_ms": round(percentile(values, 0.9), 1), "max_ms": round(max(values), 1),
                         "mean_ms": round(statistics.mean(values), 1)}
    after = [line for stamp, line in dut_lines if start_stamp is not None and stamp >= start_stamp]
    # Gets are answered inside the stack (auto response) and leave no DUT log line.
    dut = {"set_events": sum(b"opcode 0x8202, src" in line for line in after),
           "state_change": sum(b"STATE_CHANGE_EVT" in line for line in after),
           "onoff_on": sum(line.endswith(b"EXAMPLE: onoff 0x01") for line in after),
           "onoff_off": sum(line.endswith(b"EXAMPLE: onoff 0x00") for line in after)}
    lost = [f"{m['cycle']}:{m['op']}:{m['result']}" for m in messages if m["result"] != "ok"]
    # A Get that disagrees with the Set before it is only wrong when that Set was acknowledged; after a
    # Set timeout it tells whether the Set reached the node (state unchanged: the request was lost).
    by_cycle = {}
    for m in messages:
        by_cycle.setdefault(m["cycle"], {})[m["op"]] = m
    checks = {"wrong_after_ack": 0, "set_timeout_not_applied": 0, "set_timeout_applied": 0}
    for pair in by_cycle.values():
        set_, get = pair.get("SET"), pair.get("GET")
        if not set_ or not get or get["result"] != "ok":
            continue
        if set_["result"] == "ok":
            checks["wrong_after_ack"] += get["mismatch"]
        else:
            checks["set_timeout_not_applied" if get["mismatch"] else "set_timeout_applied"] += 1
    sent_sets = sum(m["op"] == "SET" and m["result"] != "error" for m in messages)
    # Sets the node logged against Sets sent: the difference were lost on the way to the node.
    dut["sets_not_received"] = sent_sets - dut["set_events"] if messages else None
    return {"done": done, "messages": len(messages), "rtt": stats, "not_ok": lost, "dut_after_start": dut, **checks}


def read_log(path):
    """(seconds, line) pairs back from a stamped serial log."""
    out = []
    if path.exists():
        for line in path.read_bytes().split(b"\n"):
            match = STAMP.match(line)
            if match:
                out.append((float(match[1]), line[match.end():]))
    return out


def run_scenario(args, label, image, directory, update):
    directory.mkdir()
    record = {"image": str(image), "sha256": hashlib.sha256(image.read_bytes()).hexdigest()}
    log = directory / "esptool.log"
    try:
        update(f"{label}: holding the provisioner")
        hold(args.prov_port, log)
        update(f"{label}: flashing the DUT")
        cpp.flash(args.dut_port, image, directory / "dut-flash.log")
    except cpp.RigError as exc:
        record.update(outcome="inconclusive", detail=str(exc))
        return record
    origin = time.monotonic()
    enabled = threading.Event()
    finished = threading.Event()

    def on_dut(line):
        if b"NODE_PROV_ENABLE_COMP_EVT" in line:
            enabled.set()
        if CRASH.search(line):
            finished.set()

    def on_prov(line):
        if CYCLE_DONE.search(line) or CRASH.search(line):
            finished.set()
        if args.cycles == 0 and re.search(PROV_SEQUENCE[-1][1], line):
            finished.set()

    dut = Capture(args.dut_port, directory / "dut-serial.log", origin, on_dut)
    dut.start()
    prov = None
    try:
        update(f"{label}: waiting for the node to enable provisioning")
        enabled.wait(args.boot_wait)
        record["dut_enable_seen_before_release"] = enabled.is_set()
        update(f"{label}: starting the provisioner")
        record["prov_release_s"] = round(time.monotonic() - origin, 3)
        release(args.prov_port, log)
        prov = Capture(args.prov_port, directory / "prov-serial.log", origin, on_prov)
        prov.start()
        update(f"{label}: provisioning and OnOff cycles")
        finished.wait(args.timeout)
        record["finished"] = finished.is_set()
        time.sleep(1.5)  # the DUT's last lines and any reboot after a panic
    except cpp.RigError as exc:
        record.update(outcome="inconclusive", detail=str(exc))
        return record
    finally:
        dut.finish()
        if prov:
            prov.finish()
    if not dut.lines:
        record.update(outcome="inconclusive", detail="no DUT console output (serial port never opened)")
        return record
    record["serial_losses"] = {"dut": dut.losses, "prov": prov.losses}
    return judge(record, dut.lines, prov.lines, args.cycles, args.timeout)


def judge(record, dut_lines, prov_lines, cycles_expected, timeout):
    """Fill the record's sequences, problems, timing, cycles, outcome and detail from both consoles."""
    release_s = record["prov_release_s"]
    dut_seen, dut_missing = sequence(dut_lines, DUT_SEQUENCE, DUT_OPTIONAL_BOOT)
    prov_seen, prov_missing = sequence(prov_lines, PROV_SEQUENCE)
    record["dut_sequence"], record["prov_sequence"] = dut_seen, prov_seen
    record["dut_problems"], record["prov_problems"] = problems(dut_lines), problems(prov_lines)
    record["timing_s"] = {  # relative to the provisioner reset
        key: round(dut_seen[key] - release_s, 3) for key in ("link_open", "prov_complete", "app_bind", "onoff_1")
        if key in dut_seen}
    bearer = next((re.search(rb"bearer (PB-ADV|PB-GATT)", line) for _s, line in dut_lines
                   if b"NODE_PROV_LINK_OPEN_EVT" in line), None)
    record["bearer"] = bearer[1].decode() if bearer else None
    start = next((stamp for stamp, line in prov_lines if b"MESHCYC START" in line), None)
    record["cycles"] = cycles_summary(prov_lines, dut_lines, start) if cycles_expected else None
    detail = []
    for side, missing in (("DUT", dut_missing), ("provisioner", prov_missing)):
        if missing:
            detail.append(f"{side} sequence stops before {missing}")
    for side, found in (("DUT", record["dut_problems"]), ("provisioner", record["prov_problems"])):
        if found["crash"]:
            detail.append(f"{side} crash or reset at {found['crash'][0]}s: {found['crash'][1]}")
        if found["app_starts"] > 1:
            detail.append(f"{side} app started {found['app_starts']} times")
        if found["nonzero_err_code"]:
            detail.append(f"{side} nonzero err_code: {found['nonzero_err_code'][0]}")
    cycles = record["cycles"]
    if cycles_expected:
        if not cycles["done"]:
            detail.append(f"no MESHCYC DONE within {timeout}s ({cycles['messages']} cycle messages)")
        elif cycles["done"]["errors"] or cycles["wrong_after_ack"]:
            detail.append(f"cycle errors {cycles['done']['errors']}, "
                          f"Get disagreeing with an acknowledged Set {cycles['wrong_after_ack']}")
    record["outcome"] = "failed" if detail else "passed"
    record["lost"] = cycles["done"]["lost"] if cycles and cycles["done"] else None
    record["detail"] = "; ".join(detail) or None
    return record


def summarize(directories):
    """One Markdown row per (provisioner, DUT image) over every scenario in the output directories."""
    rows = {}
    for directory in directories:
        outcome = json.loads((Path(directory) / "outcome.json").read_text())
        for s in outcome["scenarios"]:
            scenario = Path(directory) / f"{s['round']}-{s['name']}"
            # Judge again from the logs with this version's rules, when the logs are there.
            if s["outcome"] != "inconclusive" and (scenario / "dut-serial.log").exists():
                judge(s, read_log(scenario / "dut-serial.log"), read_log(scenario / "prov-serial.log"),
                      outcome["cycles"], json.loads((Path(directory) / "run.json").read_text())["timeout"])
            row = rows.setdefault((outcome["provisioner"], s["name"]), {"runs": 0, "passed": 0, "complete": [],
                                                                     "bind": [], "sent": 0, "lost": 0, "errors": 0,
                                                                     "mismatch": 0, "not_applied": 0, "not_received": 0,
                                                                     "SET": [], "GET": [], "notes": []})
            row["runs"] += 1
            row.setdefault("bearers", []).append(s.get("bearer") or "?")
            row["passed"] += s["outcome"] == "passed"
            timing = s.get("timing_s", {})
            if "prov_complete" in timing:
                row["complete"].append(timing["prov_complete"])
            if "app_bind" in timing:
                row["bind"].append(timing["app_bind"])
            cycles = s.get("cycles") or {}
            done = cycles.get("done")
            if done:
                row["sent"] += 2 * done["n"]
                row["lost"] += done["lost"]
                row["errors"] += done["errors"]
                row["mismatch"] += cycles["wrong_after_ack"]
                row["not_applied"] += cycles["set_timeout_not_applied"]
                row["not_received"] += cycles["dut_after_start"]["sets_not_received"] or 0
            for op in ("SET", "GET"):
                if op in cycles.get("rtt", {}):
                    row[op].append(cycles["rtt"][op]["median_ms"])
            if s.get("detail"):
                row["notes"].append(f"r{s['round']}: {s['detail']}")
    print("| provisioner | DUT | passed | bearer (GATT/ADV) | provisioned (s, median) | bound (s, median) | messages | timed out | "
          "Sets never at node | wrong Get | errors | Set RTT median (ms) | Get RTT median (ms) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    med = lambda values: f"{statistics.median(values):.2f}" if values else "-"
    for (prov, name), row in rows.items():
        loss = f"{row['lost']} ({100 * row['lost'] / row['sent']:.1f}%)" if row["sent"] else "-"
        bearers = f"{row['bearers'].count('PB-GATT')}/{row['bearers'].count('PB-ADV')}"
        print(f"| {prov} | {name} | {row['passed']}/{row['runs']} | {bearers} | {med(row['complete'])} | {med(row['bind'])} | "
              f"{row['sent']} | {loss} | {row['not_received']} | {row['mismatch']} | {row['errors']} | "
              f"{med(row['SET'])} | {med(row['GET'])} |")
    for (prov, name), row in rows.items():
        for note in row["notes"]:
            print(f"- {prov} / {name} {note}")


def image_arg(parser, item):
    name, _, path = item.partition("=")
    if not name or not Path(path).is_file():
        parser.error(f"{item}: expected NAME=PATH to an existing file")
    return name, Path(path)


def main():
    if sys.argv[1:2] == ["--summarize"]:
        summarize(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dut-port", required=True, type=Path)
    parser.add_argument("--prov-port", required=True, type=Path)
    parser.add_argument("--dut-image", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--prov-image", required=True, metavar="NAME=PATH", help="provisioner app image")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--cycles", type=int, default=50,
                        help="Set/Get cycles the provisioner image runs (MESH_CYCLES); 0 for the stock example")
    parser.add_argument("--boot-wait", type=float, default=8.0, help="seconds to wait for the node before the provisioner starts")
    parser.add_argument("--timeout", type=float, default=150.0, help="seconds from the provisioner reset to the end")
    parser.add_argument("--dut-restore", type=Path)
    parser.add_argument("--prov-restore", type=Path)
    parser.add_argument("--no-restore", action="store_true")
    parser.add_argument("--output", required=True, type=Path, help="new output directory under ignored local/")
    parser.add_argument("--lock-timeout", type=int, default=900)
    args = parser.parse_args()
    for port in (args.dut_port, args.prov_port):
        if port.parent != Path("/dev/serial/by-id") or not port.is_char_device():
            parser.error(f"{port} must name an attached character device under /dev/serial/by-id")
    if args.dut_port.resolve() == args.prov_port.resolve():
        parser.error("--dut-port and --prov-port name the same board")
    images = {}
    for item in args.dut_image:
        name, path = image_arg(parser, item)
        if name in images:
            parser.error(f"duplicate DUT image name {name!r}")
        images[name] = path
    prov_name, prov_image = image_arg(parser, args.prov_image)
    if not args.no_restore and not all(p and p.is_file() for p in (args.dut_restore, args.prov_restore)):
        parser.error("--dut-restore and --prov-restore must name existing images unless --no-restore is given")
    signal.signal(signal.SIGTERM, cpp.interrupt)
    args.output.mkdir(parents=True, mode=0o700)
    for side in ("dut", "prov"):
        (args.output / f"{side}-partition").mkdir()
        (args.output / f"{side}-restore").mkdir()
    outcome = {"provisioner": prov_name, "rounds": args.rounds, "cycles": args.cycles, "scenarios": [], "rig_error": None}
    started = time.monotonic()
    try:
        with ExitStack() as stack:
            cpp.lock(stack, f"c3-{args.dut_port.name}.lock", args.lock_timeout)
            cpp.lock(stack, f"c3-{args.prov_port.name}.lock", args.lock_timeout)
            update = stack.enter_context(cpp.activity("board", args.dut_port.name, "BLE mesh pair", "Preparing"))
            hashes = {f"dut:{n}": hashlib.sha256(p.read_bytes()).hexdigest() for n, p in images.items()}
            hashes[f"prov:{prov_name}"] = hashlib.sha256(prov_image.read_bytes()).hexdigest()
            for side, path in (("dut", args.dut_restore), ("prov", args.prov_restore)):
                if path:
                    hashes[f"{side}:restore"] = hashlib.sha256(path.read_bytes()).hexdigest()
            (args.output / "run.json").write_text(json.dumps({
                "dut_port": str(args.dut_port), "prov_port": str(args.prov_port), "images": hashes,
                "rounds": args.rounds, "cycles": args.cycles, "boot_wait": args.boot_wait, "timeout": args.timeout,
            }, indent=2) + "\n")
            update("Checking both partition tables")
            cpp.check_app_partition(args.dut_port, list(images.values()) + [p for p in [args.dut_restore] if p],
                                    args.output / "dut-partition")
            cpp.check_app_partition(args.prov_port, [prov_image] + [p for p in [args.prov_restore] if p],
                                    args.output / "prov-partition")
            if not args.no_restore:
                stack.callback(cpp.restore_platform, args.prov_port, args.prov_restore, args.output / "prov-restore", update)
                stack.callback(cpp.restore_platform, args.dut_port, args.dut_restore, args.output / "dut-restore", update)
            update("Flashing the provisioner")
            esptool(args.prov_port, "--after", "no-reset", "write-flash", "0x10000", str(prov_image),
                    log=args.output / "prov-flash.log")
            for round_index in range(args.rounds):
                order = list(images) if round_index % 2 == 0 else list(reversed(images))
                for name in order:
                    label = f"{round_index + 1}-{name}"
                    record = run_scenario(args, label, images[name], args.output / label, update)
                    record.update(round=round_index + 1, name=name)
                    (args.output / label / "result.json").write_text(json.dumps(record, indent=2) + "\n")
                    outcome["scenarios"].append(record)
                    timing = record.get("timing_s", {})
                    cyc = (record.get("cycles") or {}).get("rtt", {})
                    print(f"{label}: {record['outcome']} prov_complete={timing.get('prov_complete')}s "
                          f"lost={record.get('lost')} set={cyc.get('SET', {}).get('median_ms')}ms "
                          f"get={cyc.get('GET', {}).get('median_ms')}ms {record.get('detail') or ''}", flush=True)
            hold(args.prov_port, args.output / "prov-flash.log")  # stop mesh traffic before the restores
    except cpp.RigError as exc:
        outcome["rig_error"] = str(exc)
    except Exception as exc:
        outcome["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        outcome["seconds"] = round(time.monotonic() - started, 1)
        for side in ("dut", "prov"):
            restore_log = args.output / f"{side}-restore" / "restore-serial.log"
            if restore_log.exists():
                outcome[f"{side}_restore_timer_check"] = b"timer_check=pass" in restore_log.read_bytes()
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    results = [f"{s['round']}-{s['name']}:{s['outcome']}" for s in outcome["scenarios"]]
    print(json.dumps({"results": results, "dut_restore": outcome.get("dut_restore_timer_check"),
                      "prov_restore": outcome.get("prov_restore_timer_check")}))
    if outcome["rig_error"] or any(s["outcome"] == "inconclusive" for s in outcome["scenarios"]):
        raise SystemExit(f"inconclusive: {outcome['rig_error'] or results}")
    if any(s["outcome"] != "passed" for s in outcome["scenarios"]):
        raise SystemExit(f"not all passed: {results}")


if __name__ == "__main__":
    main()
