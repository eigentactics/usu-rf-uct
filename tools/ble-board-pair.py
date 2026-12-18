# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run BLE workload images on one ESP32-C3 against the host's Bluetooth adapter.

For each --image NAME=PATH, in order: flash the app at 0x10000, capture serial, and
when the firmware prints "BLE READY name=... token=..." run tools/ble_host_check.py
(scan, connect, read, write, verify, disconnect). A scenario passes when the firmware
prints its completion line and the host check passes. Writes run.json, outcome.json and
per-image <name>-serial.log / <name>-host.json / <name>-flash.log, then restores the
timer firmware (timer_check=pass) unless --no-restore.

With --adv-only (images built with C3_BLE_ADV_ONLY=ON, for a bench with no usable BLE peer), no
host check runs and no adapter is used: a scenario passes when the firmware prints its completion
line and "BLE PASS adv_only" (or --pass-marker NAME, e.g. espnow_local for C3_ESPNOW_LOCAL images),
with no BLE FAIL; and every scenario must print the same BLE PASS step list and the same BLE VALUE
lines (pass_markers_match in outcome.json).

Holds the same board lock as capture-passive-pair.py and the board queue
($XDG_RUNTIME_DIR/c3-<port name>.lock) for the whole session, plus a lock on the
host adapter (c3-bt-<adapter>.lock). Run it with a Python that has esptool and
pyserial (the rig's ESP-IDF env); the host check runs under --checker-python (bleak).

    python -B tools/ble-board-pair.py --port /dev/serial/by-id/<your-board> \\
        --image retail=local/ble-check/retail/c3_diagnostic.bin \\
        --image removed=local/ble-check/removed/c3_diagnostic.bin \\
        --restore ~/.local/share/c3-boardq/rigs/p11/restore.bin --output local/ble-board/run-1
"""
import argparse
from contextlib import ExitStack, closing
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time

ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ANALYSIS))
_spec = importlib.util.spec_from_file_location("capture_passive_pair", ANALYSIS / "capture-passive-pair.py")
cpp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpp)

DONE = b"=== BLE diagnostic finished without test errors ==="
FAILED = b"=== BLE diagnostic failed ==="
READY = re.compile(rb"^BLE READY name=(\S+) addr=(\S+) type=\d+ token=(\S+)")
START = b"=== BLE diagnostic start"
# A panic, or a second start line (reboot loop), fails the image without the final line.
CRASH = re.compile(rb"Guru Meditation|abort\(\) was called|Stack smashing|assert failed")


class HostCheck:
    """Start the host checker once the firmware is advertising."""

    def __init__(self, args, name, directory):
        self.args, self.name, self.directory = args, name, directory
        self.thread = None
        self.result = None
        self.ready = None

    def __call__(self, line):
        match = READY.match(line)
        if match and self.thread is None and self.ready is None:
            self.ready = {"name": match[1].decode(), "addr": match[2].decode(), "token": match[3].decode()}
            addr_type = re.search(rb" type=(\d+) ", line)
            self.ready["addr_type"] = addr_type[1].decode() if addr_type else "0"
            if self.args.adv_only:
                return
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

    def _run(self):
        out = self.directory / f"{self.name}-host.json"
        if self.args.peer_port:
            # A C3 central peer (targets/esp32c3/ble-peer) instead of the host adapter.
            command = [sys.executable, "-B", str(ANALYSIS / "ble_peer_check.py"), "--port", str(self.args.peer_port),
                       "--name", self.ready["name"], "--addr", self.ready["addr"],
                       "--addr-type", self.ready["addr_type"], "--token", self.ready["token"], "--json", str(out)]
            if self.args.peer_rich:
                command += ["--rich", str(self.args.peer_rich), "--timeout", "80"]
                if self.args.peer_smp:
                    command.append("--smp")
        else:
            command = [self.args.checker_python, "-B", str(ANALYSIS / "ble_host_check.py"),
                       "--name", self.ready["name"], "--token", self.ready["token"],
                       "--adapter", self.args.adapter, "--json", str(out)]
        with (self.directory / f"{self.name}-host.log").open("w") as log:
            code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=120).returncode
        try:
            self.result = json.loads(out.read_text())
        except (OSError, ValueError):
            self.result = {"passed": False, "error": f"checker exited {code} without a result"}

    def finish(self, timeout=90):
        if self.thread:
            self.thread.join(timeout)
        return self.result


def capture_scenario(args, name, image, update):
    """Return a scenario record: outcome passed/failed/timeout/inconclusive plus detail."""
    record = {"image": str(image), "sha256": hashlib.sha256(image.read_bytes()).hexdigest()}
    try:
        update(f"Flashing {name} BLE firmware")
        cpp.flash(args.port, image, args.output / f"{name}-flash.log")
    except cpp.RigError as exc:
        record.update(outcome="inconclusive", detail=str(exc))
        return record
    update(f"Capturing {name} BLE firmware")
    host = HostCheck(args, name, args.output)
    firmware = None
    detail = None
    starts = 0
    log = args.output / f"{name}-serial.log"
    try:
        with closing(cpp.serial_lines(args.port, time.monotonic() + args.serial_timeout)) as lines, \
                log.open("wb") as stream:
            for line in lines:
                stream.write(line + b"\n")
                stream.flush()
                host(line)
                if line.startswith(START):
                    starts += 1
                    if starts > 1:
                        firmware, detail = "failed", "the firmware restarted (second start line)"
                        break
                if line == DONE:
                    firmware = "passed"
                    if args.linger:
                        # C3_COVERAGE images (rom-override/app_coverage.c) dump new first-caller
                        # records every 2 s; keep reading until a dump after the completion line.
                        until = time.monotonic() + args.linger
                        for extra in lines:
                            stream.write(extra + b"\n")
                            stream.flush()
                            if extra.startswith(b"COVER done") or time.monotonic() > until:
                                break
                    break
                if line == FAILED:
                    firmware = "failed"
                    break
                if CRASH.search(line):
                    firmware, detail = "failed", f"crash or reset: {line.decode(errors='replace')}"
                    # keep a few more lines of the panic dump
                    for _ in range(40):
                        try:
                            stream.write(next(lines) + b"\n")
                        except StopIteration:
                            break
                    break
    except Exception as exc:  # the USB serial port vanishes when the chip resets
        if log.exists() and log.stat().st_size:
            firmware, detail = "failed", f"serial port lost mid-capture (the board reset): {exc}"
        else:
            record.update(outcome="inconclusive", detail=f"serial port unavailable: {exc}")
            return record
    record["ready"] = host.ready
    record["host"] = host.finish()
    record["firmware"] = firmware or "timeout"
    if firmware is None:
        detail = f"no completion line within {args.serial_timeout}s"
    text = log.read_bytes()
    record["markers"] = {
        "pass": [m.decode() for m in re.findall(rb"^BLE PASS (\S+)", text, re.M)],
        "fail": [m.decode() for m in re.findall(rb"^BLE FAIL (.+)$", text, re.M)],
        "probe": [m.decode() for m in re.findall(rb"^BLE probe (.+)$", text, re.M)],
        # C3_BLE_HCI_REACH images: every HCI sweep line, compared across scenarios (hci_lines_match)
        "hci": [m.decode() for m in re.findall(rb"^BLE HCI (.+?)\r?$", text, re.M)],
        # C3_ESPNOW_LOCAL images: observed values, compared across scenarios with --adv-only
        "value": [m.decode() for m in re.findall(rb"^BLE VALUE (.+?)\r?$", text, re.M)],
    }
    if args.adv_only:
        # No host step: the firmware's own markers decide (C3_BLE_ADV_ONLY images).
        record["host"] = {"skipped": "--adv-only: no host peer", "passed": None}
        host_passed = args.pass_marker in record["markers"]["pass"] and not record["markers"]["fail"]
    else:
        host_passed = bool(record["host"] and record["host"].get("passed"))
    if record["firmware"] == "passed" and host_passed:
        record["outcome"] = "passed"
    elif record["firmware"] == "timeout" and (record["host"] is None or args.adv_only):
        record["outcome"] = "timeout"
    else:
        record["outcome"] = "failed"
        if detail is None:
            if args.adv_only:
                detail = f"firmware {record['firmware']}; markers {record['markers']['pass']} fail {record['markers']['fail']}"
            else:
                detail = (record["host"] or {}).get("error") or f"firmware {record['firmware']}"
    record["detail"] = detail
    return record


def pass_marker_comparison(scenarios):
    """--adv-only: every scenario must print the same BLE PASS step list and BLE VALUE lines as the first."""
    lists = {name: ((s.get("markers") or {}).get("pass") or []) + ["VALUE " + v for v in (s.get("markers") or {}).get("value") or []]
             for name, s in scenarios.items()}
    reference_name = next(iter(lists), None)
    differences = [{"scenario": name, "against": reference_name, "expected": lists[reference_name], "got": got}
                   for name, got in lists.items() if got != lists[reference_name]]
    return {"pass_markers_match": not differences, "pass_marker_differences": differences}


def hci_comparison(scenarios):
    """None when no scenario ran the HCI sweep; else whether every scenario printed the same BLE HCI lines.
    A scenario without the sweep's lines, beside one with them, is a difference."""
    lines = {name: (s.get("markers") or {}).get("hci") or [] for name, s in scenarios.items()}
    if not any(lines.values()):
        return None
    reference_name = next(iter(lines))
    reference = lines[reference_name]
    differences = []
    for name, got in lines.items():
        if got != reference:
            first = next((i for i, (a, b) in enumerate(zip(reference, got)) if a != b), min(len(reference), len(got)))
            differences.append({"scenario": name, "against": reference_name, "index": first,
                                "expected": reference[first] if first < len(reference) else None,
                                "got": got[first] if first < len(got) else None})
    return {"hci_lines": len(reference), "hci_lines_match": not differences, "hci_differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", required=True, type=Path, help="attached /dev/serial/by-id link")
    parser.add_argument("--image", action="append", required=True, metavar="NAME=PATH",
                        help="image to run, in order (repeat)")
    parser.add_argument("--restore", type=Path, help="timer platform application image")
    parser.add_argument("--no-restore", action="store_true")
    parser.add_argument("--output", required=True, type=Path, help="new output directory under ignored local/")
    parser.add_argument("--adapter", default="hci0")
    parser.add_argument("--peer-port", type=Path,
                        help="a C3 running targets/esp32c3/ble-peer as the BLE central, instead of --adapter")
    parser.add_argument("--checker-python", default=str(Path.home() / ".local/share/c3-ble/venv/bin/python"),
                        help="Python with bleak for ble_host_check.py")
    parser.add_argument("--serial-timeout", type=int, default=120)
    parser.add_argument("--peer-rich", type=int, default=0,
                        help="with --peer-port: the peer's RICH check with this many echo rounds")
    parser.add_argument("--peer-smp", action="store_true", help="with --peer-rich: pair and encrypt")
    parser.add_argument("--linger", type=float, default=0,
                        help="after the completion line, read up to this many seconds more, until a "
                             "COVER done line (coverage images)")
    parser.add_argument("--adv-only", action="store_true",
                        help="C3_BLE_ADV_ONLY images: no host check and no adapter; firmware markers decide")
    parser.add_argument("--pass-marker", default="adv_only",
                        help="with --adv-only: the BLE PASS step that marks success (espnow_local for C3_ESPNOW_LOCAL)")
    parser.add_argument("--lock-timeout", type=int, default=900)
    parser.add_argument("--task", default="BLE GATT workload")
    args = parser.parse_args()
    if args.port.parent != Path("/dev/serial/by-id") or not args.port.is_char_device():
        parser.error("--port must name an attached character device under /dev/serial/by-id")
    images = {}
    for item in args.image:
        name, _, path = item.partition("=")
        if not name or not Path(path).is_file():
            parser.error(f"--image {item}: expected NAME=PATH to an existing file")
        if name in images:
            parser.error(f"--image {item}: duplicate scenario name {name!r}")
        images[name] = Path(path)
    if not args.no_restore and not (args.restore and args.restore.is_file()):
        parser.error("--restore must name an existing image unless --no-restore is given")
    signal.signal(signal.SIGTERM, cpp.interrupt)
    args.output.mkdir(parents=True, mode=0o700)
    outcome = {"order": list(images), "scenarios": {}, "rig_error": None}
    started = time.monotonic()
    try:
        with ExitStack() as stack:
            cpp.lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
            update = stack.enter_context(cpp.activity("board", args.port.name, args.task, "Preparing"))
            if args.adv_only:
                if args.peer_port:
                    raise cpp.RigError("--adv-only takes no --peer-port")
                (args.output / "adapter.txt").write_text("none (--adv-only)\n")
            elif args.peer_port:
                cpp.lock(stack, f"c3-{args.peer_port.name}.lock", args.lock_timeout)
                (args.output / "adapter.txt").write_text("c3-peer\n")
            else:
                cpp.lock(stack, f"c3-bt-{args.adapter}.lock", args.lock_timeout)
                adapter = subprocess.run(["bluetoothctl", "show"], capture_output=True, text=True).stdout
                (args.output / "adapter.txt").write_text(adapter)
                if "Powered: yes" not in adapter:
                    raise cpp.RigError(f"host adapter {args.adapter} is not powered")
            all_images = dict(images)
            if args.restore:
                all_images["restore"] = args.restore
            (args.output / "run.json").write_text(json.dumps({
                "port": str(args.port),
                "adapter": "none (--adv-only)" if args.adv_only else "c3-peer" if args.peer_port else args.adapter,
                "images": {n: hashlib.sha256(p.read_bytes()).hexdigest() for n, p in all_images.items()},
            }, indent=2) + "\n")
            update("Checking the board's partition table")
            cpp.check_app_partition(args.port, list(all_images.values()), args.output)
            if not args.no_restore:
                stack.callback(cpp.restore_platform, args.port, args.restore, args.output, update)
            for name, image in images.items():
                outcome["scenarios"][name] = capture_scenario(args, name, image, update)
                print(f"{name}: {outcome['scenarios'][name]['outcome']} "
                      f"{outcome['scenarios'][name].get('detail') or ''}", flush=True)
    except cpp.RigError as exc:
        outcome["rig_error"] = str(exc)
    except Exception as exc:
        outcome["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        outcome["seconds"] = round(time.monotonic() - started, 1)
        restore_log = args.output / "restore-serial.log"
        if restore_log.exists():
            outcome["restore_timer_check"] = b"timer_check=pass" in restore_log.read_bytes()
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    results = {name: s["outcome"] for name, s in outcome["scenarios"].items()}
    if args.adv_only and outcome["scenarios"]:
        markers = pass_marker_comparison(outcome["scenarios"])
        outcome.update(markers)
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
        if not markers["pass_markers_match"]:
            for name in results:
                results[name] = "failed" if results[name] == "passed" else results[name]
            print(f"BLE PASS step lists differ: {markers['pass_marker_differences'][:3]}", flush=True)
    hci = hci_comparison(outcome["scenarios"])
    if hci is not None:
        outcome.update(hci)
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
        if not hci["hci_lines_match"]:
            for name in results:
                results[name] = "failed" if results[name] == "passed" else results[name]
            print(f"HCI sweep lines differ: {hci['hci_differences'][:5]}", flush=True)
    print(json.dumps({"results": results, "restore_timer_check": outcome.get("restore_timer_check")}))
    if outcome["rig_error"] or "inconclusive" in results.values():
        raise SystemExit(f"inconclusive: {outcome['rig_error'] or results}")
    if set(results.values()) != {"passed"}:
        raise SystemExit(f"not all passed: {results}")


if __name__ == "__main__":
    main()
