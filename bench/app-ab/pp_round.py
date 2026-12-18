#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""One libpp feature round on the rig (C3 snowball 07): flash each bench/app-ab/apps/pp-features
image, run the rig AP (run_ab.start_ap, WPA2 or SAE) and act on the board's "APP pp request" lines.

    pp_round.py --port /dev/serial/by-id/<board> --interface IFACE --channel 6 --ssid S --bssid 02:.. \
        --psk-file F --security wpa2|sae --image retail=R.bin --image cov=C.bin ... --output DIR

"APP pp request ap-down": the host takes its AP down (nmcli connection down) for --ap-down-s
seconds and brings it back up, so the sleeping station loses beacons. The AP is our own, on
--channel only; nothing else changes on the air.

An image passes when every phase printed its "done" line, the station got its IP, and after the
AP came back it reconnected. Writes DIR/<image>/{serial.log,phases.json} and DIR/round.json; the
serial log is written as the board prints it (this app prints nothing about other devices).
"""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_ab  # noqa: E402

PHASES = ("ps-max", "beacon-miss", "csi", "connectionless")
API_SWEEP = ("api-sweep",)  # images built with CONFIG_APP_PP_API_SWEEP
MESH_ROOT = ("mesh-ps", "mesh-stop")  # bench/app-ab/apps/pp-mesh-root


def one_image(args, profile, name, image, directory, log):
    directory.mkdir(parents=True)
    record = {"image": name, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
              "started_utc": datetime.now(timezone.utc).isoformat(), "phases": {}}
    run_ab.esptool(args.port, directory / "flash.log", "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    run_ab.esptool(args.port, directory / "flash.log", "--after", "watchdog-reset", "write-flash", "0x10000",
                   str(image))
    serial = run_ab.SerialLog(args.port, directory / "serial.log")
    serial.start()
    try:
        conn = serial.wait_for(r"^APP pp connected ip=(\d) channel=(\d+) authmode=(\d+)", 90)
        record["connected"] = conn[1].group(0)[len("APP pp "):] if conn else None
        index = conn[0] if conn else 0
        req = serial.wait_for(r"^APP pp request ap-down", 120, index) if "beacon-miss" in args.phases else None
        if req:
            run_ab.run("nmcli", "connection", "down", profile, log=log, check=False)
            time.sleep(args.ap_down_s)
            run_ab.run("nmcli", "--wait", "30", "connection", "up", profile, log=log, check=False)
            record["ap_down_s"] = args.ap_down_s
        for phase in args.phases:
            done = serial.wait_for(rf"^APP pp {phase} done (.*)", 180, index)
            record["phases"][phase] = done[1].group(1) if done else None
            if done:
                index = done[0]
        record["done"] = bool(serial.wait_for(r"^APP pp done", 30, index))
    finally:
        serial.stop.set()
        serial.join(5)
    ph = record["phases"]
    record["passed"] = ((record.get("connected") or "").startswith("connected ip=1") and record["done"]
                        and all(ph.get(p) for p in args.phases)
                        and ("beacon-miss" not in args.phases or "reconnected=1" in (ph.get("beacon-miss") or ""))
                        and ("api-sweep" not in args.phases or (ph.get("api-sweep") or "").endswith("connected=1"))
                        and ("mesh-ps" not in args.phases or " root=1 " in (ph.get("mesh-ps") or "")))
    (directory / "phases.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", required=True, type=Path)
    p.add_argument("--interface", required=True)
    p.add_argument("--channel", type=int, required=True)
    p.add_argument("--ssid", required=True)
    p.add_argument("--bssid", required=True)
    p.add_argument("--psk-file", required=True, type=Path)
    p.add_argument("--security", choices=("wpa2", "sae"), default="wpa2")
    p.add_argument("--host-ip", default="10.42.0.1")
    p.add_argument("--ap-tx-power", type=int, default=0)
    p.add_argument("--ap-down-s", type=float, default=10)
    p.add_argument("--image", action="append", required=True, metavar="NAME=PATH")
    p.add_argument("--lock-timeout", type=float, default=0)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--api-sweep", dest="phases", action="store_const", const=API_SWEEP, default=PHASES,
                   help="the images run the api-sweep phase only (CONFIG_APP_PP_API_SWEEP)")
    p.add_argument("--mesh-root", dest="phases", action="store_const", const=MESH_ROOT,
                   help="the images are apps/pp-mesh-root (mesh root, router = the rig AP)")
    args = p.parse_args()
    if args.channel == 11:
        raise SystemExit("channel 11 is reserved")
    args.psk = args.psk_file.read_text().strip()
    args.ap_tx_power_source = "--ap-tx-power"
    images = [(n, Path(v)) for n, _, v in (i.partition("=") for i in args.image)]
    args.output.mkdir(parents=True)
    rnd = {"started_utc": datetime.now(timezone.utc).isoformat(), "channel": args.channel, "phases": list(args.phases),
           "security": args.security, "ap_down_s": args.ap_down_s, "images": {}}
    with ExitStack() as stack:
        run_ab.lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
        run_ab.lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
        # Opened before the AP so run_ab's cleanup callbacks can still write to it.
        log = stack.enter_context((args.output / "rig.log").open("a"))
        profile, _ = run_ab.start_ap(stack, args, args.security, log)
        power, _ = run_ab.set_ap_tx_power(stack, args, log)
        rnd["ap_tx_power"] = power
        for name, image in images:
            rec = one_image(args, profile, name, image, args.output / name, log)
            rnd["images"][name] = rec
            print(f"{name}: passed={rec['passed']} " + " ".join(f"{k}:{'ok' if v else '-'}"
                                                                  for k, v in rec["phases"].items()), flush=True)
    rnd["passed"] = all(r["passed"] for r in rnd["images"].values())
    (args.output / "round.json").write_text(json.dumps(rnd, indent=1) + "\n")
    return 0 if rnd["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
