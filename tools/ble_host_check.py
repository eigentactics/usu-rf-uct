#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Host side of the BLE board workload (targets/esp32c3/baseline/main/ble_diagnostic.c).

Scan for the board's advertised name, connect, read the token characteristic,
write a random value to the echo characteristic, read it back, verify, disconnect.
Prints one JSON object (also written to --json) and exits 0 on pass, 1 on fail.
Needs bleak and a BlueZ adapter:

    uv run --with bleak python3 -B tools/ble_host_check.py --name C3P-BLE-128C [--token c3p:...]
"""
import argparse
import asyncio
import json
import secrets
import sys
import time
from pathlib import Path

from bleak import BleakClient, BleakScanner

SERVICE = "c33c0001-7c2a-414b-9a8e-004333500001"
TOKEN = "c33c0001-7c2a-414b-9a8e-004333500002"
ECHO = "c33c0001-7c2a-414b-9a8e-004333500003"


async def check(args, result):
    started = time.monotonic()
    device = None
    while device is None and time.monotonic() - started < args.scan_timeout:
        device = await BleakScanner.find_device_by_name(args.name, timeout=min(10.0, args.scan_timeout),
                                                        adapter=args.adapter)
    if device is None:
        raise RuntimeError(f"no advertiser named {args.name} within {args.scan_timeout}s")
    result["address"] = device.address
    result["scan_seconds"] = round(time.monotonic() - started, 2)
    result["steps"].append("found")
    last = None
    for attempt in range(1, args.attempts + 1):
        result["attempts"] = attempt
        try:
            async with BleakClient(device, timeout=20.0, adapter=args.adapter) as client:
                result["steps"].append("connected")
                services = client.services
                if services.get_service(SERVICE) is None:
                    raise RuntimeError(f"service {SERVICE} not found")
                token = (await client.read_gatt_char(TOKEN)).decode("ascii", "replace")
                result["token"] = token
                if not token.startswith("c3p:") or len(token) != 12:
                    raise RuntimeError(f"malformed token {token!r}")
                if args.token and token != args.token:
                    raise RuntimeError(f"token {token!r} differs from this boot's {args.token!r}")
                result["steps"].append("read")
                value = secrets.token_bytes(16)
                result["written"] = value.hex()
                await client.write_gatt_char(ECHO, value, response=True)
                result["steps"].append("write")
                echoed = bytes(await client.read_gatt_char(ECHO))
                result["echoed"] = echoed.hex()
                if echoed != value:
                    raise RuntimeError(f"echo {echoed.hex()} differs from written {value.hex()}")
                result["steps"].append("verify")
            result["steps"].append("disconnected")
            return
        except Exception as exc:  # retry the connection; scanning already succeeded
            last = exc
            result.setdefault("errors", []).append(f"attempt {attempt}: {type(exc).__name__}: {exc}")
            await asyncio.sleep(2)
    raise RuntimeError(f"all {args.attempts} connection attempts failed: {last}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="advertised name, e.g. C3P-BLE-128C")
    parser.add_argument("--token", help="token the board printed for this boot (BLE READY ... token=)")
    parser.add_argument("--adapter", default="hci0")
    parser.add_argument("--scan-timeout", type=float, default=30.0)
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    result = {"name": args.name, "adapter": args.adapter, "steps": [], "passed": False}
    started = time.monotonic()
    try:
        asyncio.run(check(args, result))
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
