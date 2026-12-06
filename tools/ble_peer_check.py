#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BLE board workload check through a C3 central peer (targets/esp32c3/ble-peer) instead of a host adapter.

Same job and result shape as tools/ble_host_check.py (connect, read the token, write a random echo,
read it back, verify, disconnect), done by the peer board over BLE and driven over its USB serial
port. The peer connects directly to --addr, never scans, and refuses any address that is not on the
allowlist it was built with (the bench's own boards).

    python3 -B tools/ble_peer_check.py --port /dev/serial/by-id/<peer-board> --name C3P-BLE-0001 \\
        --addr 02:00:00:00:00:01 --addr-type 0 --token c3p:0123abcd --json out.json

Prints one JSON object (also written to --json); exit 0 on pass, 1 on fail.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ADDR = re.compile(r"^[0-9a-fA-F]{2}(:[0-9a-fA-F]{2}){5}$")
TOKEN = re.compile(r"^c3p:[0-9a-f]{8}$")
RESULT = re.compile(r"^PEER RESULT (pass|fail)\b(.*)$")
STEP = re.compile(r"^PEER STEP (\w+)$")


def parse_result(lines):
    """(passed, steps, fields) from the peer's output lines for one CHECK."""
    steps, fields, passed = [], {}, None
    for line in lines:
        if match := STEP.match(line):
            steps.append(match[1])
        elif match := RESULT.match(line):
            passed = match[1] == "pass"
            fields = dict(item.split("=", 1) for item in match[2].split() if "=" in item)
            break
    return passed, steps, fields


def run(args, result):
    import serial  # the rig's ESP-IDF Python has pyserial
    with serial.Serial(str(args.port), 115200, timeout=0.5) as port:
        port.reset_input_buffer()
        if args.rich:
            command = f"RICH {args.addr.lower()} {args.addr_type} {args.token} {args.rich} {int(args.smp)}"
        else:
            command = f"CHECK {args.addr.lower()} {args.addr_type} {args.token}"
        port.write((command + "\n").encode())
        port.flush()
        lines, deadline = [], time.monotonic() + args.timeout
        buffer = b""
        while time.monotonic() < deadline:
            buffer += port.read(256)
            *complete, buffer = buffer.split(b"\n")
            for raw in complete:
                line = raw.decode(errors="replace").strip()
                if line.startswith("PEER "):
                    lines.append(line)
                    if line.startswith("PEER RICH "):
                        result.setdefault("rich", []).append(line[len("PEER RICH "):])
            if any(RESULT.match(line) for line in lines):
                break
    passed, steps, fields = parse_result(lines)
    result["steps"] = ["found"] + steps if passed is not None else steps
    result.update({k: v for k, v in fields.items() if k in ("token", "written", "echoed", "step", "rc")})
    if passed is None:
        raise RuntimeError(f"no PEER RESULT within {args.timeout}s")
    if not passed:
        raise RuntimeError(f"peer check failed at {fields.get('step')} rc={fields.get('rc')}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", required=True, type=Path, help="the peer board's /dev/serial/by-id link")
    parser.add_argument("--name", required=True, help="advertised name, for the record")
    parser.add_argument("--addr", required=True, help="the board's BLE address from its BLE READY line")
    parser.add_argument("--addr-type", type=int, choices=(0, 1), default=0)
    parser.add_argument("--token", required=True, help="token the board printed for this boot")
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--rich", type=int, default=0,
                        help="RICH check: MTU, DLE, PHY, interval updates and this many 64-byte echo rounds")
    parser.add_argument("--smp", action="store_true", help="with --rich: pair and encrypt (board built with C3_BLE_SMP=ON)")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    if not ADDR.match(args.addr):
        parser.error("--addr must be aa:bb:cc:dd:ee:ff")
    if not TOKEN.match(args.token):
        parser.error("--token must be c3p: and 8 hex digits")
    if not 0 <= args.rich <= 500 or (args.smp and not args.rich):
        parser.error("--rich must be 0..500, and --smp needs --rich")
    result = {"name": args.name, "adapter": "c3-peer", "steps": [], "passed": False}
    started = time.monotonic()
    try:
        run(args, result)
        result["passed"] = True
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    result["seconds"] = round(time.monotonic() - started, 2)
    text = json.dumps(result, indent=2)
    if args.json:
        args.json.write_text(text + "\n")
    print(text)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
