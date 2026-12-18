#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""One smartconfig round on the rig (C3 snowball 06): flash an apps/smartconfig-station image,
start the rig AP, and for each "APP sc phase" the board prints, run the matching sender
(sc_sender.py) until the board reports the phase done.

    sc_round.py --port /dev/serial/by-id/<board> --interface IFACE --channel 6 --ssid S \
        --bssid 02:.. --psk-file F --image retail=R.bin --senders v1,ak,ak-inj,v2,v1,v1,guide \
        --output DIR

--senders pairs with the image's CONFIG_APP_SC_PLAN, one entry per phase:
  v1 / v2 / ak            UDP broadcasts out the AP (FromDS)
  v1-inj / v2-inj / ak-inj  ToDS frames injected through a monitor interface on the AP's card,
                          from --phone (locally administered) to our BSSID; only while the phase runs
  v2c-* / v2n-* / v2p-*    ESP-Touch v2 encrypted with --aes-key-file / without the SSID, with
                          reserved data / with a header BSSID CRC no AP has (the band-mode phase)
  v2w-* / v2x-*            ESP-Touch v2 for 4 s only (timeout) / with seeded lossy passes
  *-relb                   FromDS relay frames transmitted as a second BSSID of ours (02:c3:5c:00:00:0b),
                          which also beacons (SSID c3sc-b, DS Parameter Set 5) from the phase's
                          "APP sc pre phase" line, before the board's scan
  v1-rel / v2-rel / ak-rel  the same, as synthetic FromDS relay frames transmitted as our own BSSID
                          (injected; no real AP relays them)
  guide / guide-inj       ESP-Touch v1 guide codes only, for --guide-s seconds (timeout/restart phase)
  none                    send nothing

Privacy: the serial log is redacted before it is written. Any MAC address other than the
board's, the BSSID and --phone becomes xx:xx:xx:xx:xx:xx, any line naming an SSID other than
ours loses the rest of the line, and a passphrase smartconfig's own log prints (development
images only: enable_log) becomes <redacted>.

While a phase runs, a 1-byte UDP broadcast goes to port 10001 every 100 ms out the AP: the phone's
half of the AirKiss ACK (smartconfig_ack.c waits for it before sending the ACK). The AP is on --channel only (run_ab.start_ap checks this),
at --ap-tx-power dBm.

Writes DIR/<image>/{serial.log,phases.json,sender-*.log} and DIR/round.json.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_ab  # noqa: E402

HERE = Path(__file__).resolve().parent
MAC = re.compile(r"(?i)\b[0-9a-f]{2}(?::[0-9a-f]{2}){5}\b")
SSID = re.compile(r"(?i)ssid")


HEXDUMP = re.compile(r"^(I \(\d+\) smartconfig:)?\s*([0-9A-Fa-f]{1,2}\s+)*[0-9A-Fa-f]{1,2}\s*$")
PSWD = re.compile(r"(?i)(pswd|passw(or)?d)([:=]\s*)\S.*")


class RedactedSerialLog(run_ab.SerialLog):
    def __init__(self, port, path, allowed_macs, ssid):
        super().__init__(port, path)
        self.allowed = {m.lower() for m in allowed_macs}
        self.ssid = ssid

    def _line(self, stream, line):
        text = line.decode(errors="replace")
        text = MAC.sub(lambda m: m.group(0) if m.group(0).lower() in self.allowed else "xx:xx:xx:xx:xx:xx", text)
        text = PSWD.sub(r"\1\3<redacted>", text)
        if HEXDUMP.match(text):  # smartconfig's debug dump of the v2 key and decrypted data
            text = "<hex dump redacted>"
        if SSID.search(text) and self.ssid not in text and not text.startswith("APP "):
            text = text[:SSID.search(text).end()] + " <redacted>"
        super()._line(stream, text.encode())


def sender_command(kind, args, monitor, broadcast, seconds):
    proto, _, inj = kind.partition("-")
    if proto == "guide":
        proto, seconds = "v1-guide", args.guide_s
    # v2 variants: v2c encrypted (--aes-key-file), v2n no SSID + reserved data
    protocol = {"v1": "v1", "v2": "v2", "v2c": "v2", "v2n": "v2", "v2p": "v2", "v2w": "v2", "v2x": "v2",
                "ak": "airkiss", "v1-guide": "v1"}[proto]
    cmd = ["sudo", "-n", sys.executable, "-I", str(HERE / "sc_sender.py"), "--protocol", protocol,
           "--ssid", args.ssid, "--password", "@" + str(args.psk_file), "--bssid", args.bssid,
           "--ip", args.host_ip, "--seconds", str(seconds)]
    if proto == "v1-guide":
        cmd.append("--guide-only")
    if proto == "v2c":
        cmd += ["--aes-key", "@" + str(args.aes_key_file)]
    if proto == "v2n":
        cmd += ["--no-ssid", "--reserved", "c3-snowball-06"]
    if proto == "v2w":  # sync packets only, for 4 s: the locked v2 receiver times out and scans again
        cmd[cmd.index("--seconds") + 1] = "4"
        cmd.append("--sync-only")
    if proto == "v2x":
        cmd.append("--lossy")
    if proto == "v2p":  # a BSSID CRC no AP has (locally administered, never used on air)
        cmd += ["--header-bssid", "02:c3:5c:00:00:7f"]
    if inj:
        cmd += ["inject", "--interface", monitor, "--phone", args.phone,
                "--direction", "fromds" if inj in ("rel", "relb") else "todds"]
        if inj == "relb":  # a second BSSID of ours, beaconing on this channel with DS Parameter Set = 5
            cmd += ["--relay-bssid", "02:c3:5c:00:00:0b", "--beacon-ssid", "c3sc-b", "--beacon-ds", "5"]
        if inj == "inj2":  # diagnostic: ToDS to a second, unused locally administered address
            cmd += ["--todds-addr1", "02:c3:5c:00:00:08"]
    else:
        cmd += ["udp", "--interface", args.interface, "--broadcast", broadcast]
    return cmd


class AirkissHello(threading.Thread):
    """The phone's half of the AirKiss ACK: ESP-IDF's smartconfig_ack.c waits 1.5 s after the board
    has its IP for one UDP datagram on port 10001 before it sends the ACK (SC_ACK_AIRKISS_DEVICE_PORT).
    Send a 1-byte datagram there every 100 ms out the AP while a phase runs: broadcast, and unicast
    to the board's IP once the neighbour table has our board's MAC."""

    def __init__(self, interface, broadcast, board_mac):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.sent = 0
        self.interface, self.board_mac = interface, board_mac.lower()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, interface.encode())
        self.target = (broadcast, 10001)

    def board_ip(self):
        """The board's IPv4 from the kernel's neighbour table (our own board's MAC only)."""
        try:
            for line in Path("/proc/net/arp").read_text().splitlines()[1:]:
                f = line.split()
                if len(f) >= 6 and f[3].lower() == self.board_mac and f[5] == self.interface and f[2] != "0x0":
                    return f[0]
        except OSError:
            pass
        return None

    def run(self):
        while not self.stop.wait(0.1):
            targets = [self.target]
            ip = self.board_ip()
            if ip:
                targets.append((ip, self.target[1]))
            for target in targets:
                try:
                    self.sock.sendto(b"\x00", target)
                    self.sent += 1
                except OSError:
                    pass


def add_monitor(stack, args, log):
    name = args.monitor
    run_ab.run("sudo", "-n", "iw", "dev", args.interface, "interface", "add", name, "type", "monitor", log=log)
    stack.callback(run_ab.run, "sudo", "-n", "iw", "dev", name, "del", log=log, check=False)
    run_ab.run("sudo", "-n", "ip", "link", "set", name, "up", log=log)
    # A monitor vif sharing the AP's radio reports no channel of its own; the card has one
    # channel at a time (#channels <= 1), so check the AP interface's channel and that the
    # monitor sits on the same wiphy.
    info = run_ab.output("iw", "dev", name, "info")
    ap_info = run_ab.output("iw", "dev", args.interface, "info")
    wiphy = re.search(r"(?m)^\s*wiphy (\d+)", info)
    if (not re.search(r"(?m)^\s*type monitor$", info) or not wiphy
            or not re.search(rf"(?m)^\s*wiphy {wiphy.group(1)}$", ap_info)
            or not re.search(rf"(?m)^\s*channel {args.channel} \(", ap_info)):
        raise run_ab.RigError(f"monitor {name} is not a monitor on the AP's radio on channel {args.channel}:\n"
                              f"{info}\n{ap_info}")
    return info


def one_image(args, name, image, directory, monitor, broadcast):
    directory.mkdir(parents=True)
    record = {"image": name, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
              "started_utc": datetime.now(timezone.utc).isoformat(), "phases": []}
    run_ab.esptool(args.port, directory / "flash.log", "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    run_ab.esptool(args.port, directory / "flash.log", "--after", "watchdog-reset", "write-flash", "0x10000",
                   str(image))
    serial_log = RedactedSerialLog(args.port, directory / "serial.log", [args.board_mac, args.bssid, args.phone],
                                   args.ssid)
    serial_log.start()
    try:
        boot = serial_log.wait_for(r"^APP sc boot (.*)", 60)
        if not boot:
            record["error"] = "no APP sc boot line"
            return record
        record["boot"] = boot[1].group(1)
        index = boot[0]
        for i, kind in enumerate(args.senders):
            early = None
            if kind.endswith("-relb"):  # B must beacon before the board's scan: start on the pre line
                pre = serial_log.wait_for(rf"^APP sc pre phase {i} ", args.phase_s + 120, index)
                if pre:
                    early = subprocess.Popen(sender_command(kind, args, monitor, broadcast, args.phase_s + 5),
                                             stdout=(directory / f"sender-{i}.log").open("w"),
                                             stderr=subprocess.STDOUT)
            start = serial_log.wait_for(rf"^APP sc phase {i} kind=(\S) (.*)", args.phase_s + 120, index)
            if not start:
                record["error"] = f"phase {i} did not start"
                break
            phase = {"index": i, "kind": start[1].group(1), "sender": kind, "start": start[1].group(2)}
            proc = early
            hello = AirkissHello(args.interface, broadcast, args.board_mac)
            hello.start()
            if kind != "none" and proc is None:
                cmd = sender_command(kind, args, monitor, broadcast, args.phase_s)
                proc = subprocess.Popen(cmd, stdout=(directory / f"sender-{i}.log").open("w"),
                                        stderr=subprocess.STDOUT)
            done = serial_log.wait_for(rf"^APP sc phase {i} done (.*)", args.phase_s + 120, start[0])
            if proc:
                proc.terminate()
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    subprocess.run(["sudo", "-n", "kill", str(proc.pid)])
                    proc.wait(10)
                phase["sender_exit"] = proc.returncode
            hello.stop.set()
            hello.join(2)
            phase["airkiss_hello_sent"] = hello.sent
            guard = serial_log.wait_for(rf"^APP sc guard phase {i} (.*)", 5, start[0])
            phase["guard"] = guard[1].group(1) if guard else None
            if not done:
                phase["done"] = None
                record["phases"].append(phase)
                record["error"] = f"phase {i} did not finish"
                break
            phase["done"] = done[1].group(1)
            fields = dict(f.split("=", 1) for f in phase["done"].split())
            gfields = dict(f.split("=", 1) for f in (phase["guard"] or "").split() if "=" in f)
            phase["refused"] = int(gfields.get("refused", -1))
            # v2n: the device rejects an empty SSID ("len error"), so that phase expects none
            expect_creds = kind.partition("-")[0] not in ("guide", "none", "v2n", "v2w")
            band = serial_log.wait_for(r"^APP sc band auto (.*)", 1, index) if kind.startswith("v2p") else None
            if band:
                phase["band_auto"] = band[1].group(1)
            if kind.endswith("-relb"):  # observational: the phase must finish; its results are recorded
                phase["passed"] = True
            else:
                phase["passed"] = (fields.get("creds_ok") == "1" and fields.get("got_ip") == "1"
                                   and fields.get("ack") == "1") if expect_creds else fields.get("creds") == "0"
            record["phases"].append(phase)
            index = done[0]
        end = serial_log.wait_for(r"^APP sc plan done", 30, index)
        record["plan_done"] = bool(end)
    finally:
        serial_log.stop.set()
        serial_log.join(5)
    record["passed"] = (record.get("plan_done", False) and "error" not in record
                        and len(record["phases"]) == len(args.senders)
                        and all(p["passed"] for p in record["phases"]))
    record["guard_refusals"] = sum(max(p.get("refused", 0), 0) for p in record["phases"])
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
    p.add_argument("--host-ip", default="10.42.0.1")
    p.add_argument("--ap-tx-power", type=int, default=0)
    p.add_argument("--board-mac", required=True)
    p.add_argument("--phone", default="02:c3:5c:00:00:01")
    p.add_argument("--aes-key-file", type=Path, help="throwaway ESP-Touch v2 key (16 bytes) for v2c senders")
    p.add_argument("--monitor", default="c3scmon0")
    p.add_argument("--image", action="append", required=True, metavar="NAME=PATH")
    p.add_argument("--senders", required=True)
    p.add_argument("--phase-s", type=int, default=90)
    p.add_argument("--guide-s", type=float, default=6)
    p.add_argument("--lock-timeout", type=float, default=0)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    if args.channel == 11:
        raise SystemExit("channel 11 is reserved")
    args.senders = args.senders.split(",")
    args.psk = args.psk_file.read_text().strip()
    args.ap_tx_power_source = "--ap-tx-power"
    images = [(n, Path(v)) for n, _, v in (i.partition("=") for i in args.image)]
    args.output.mkdir(parents=True)
    log = args.output / "rig.log"
    broadcast = args.host_ip.rsplit(".", 1)[0] + ".255"
    round_record = {"started_utc": datetime.now(timezone.utc).isoformat(), "channel": args.channel,
                    "security": "wpa2", "senders": args.senders, "phase_s": args.phase_s,
                    "guard": "country 01 ch1-6 manual; esp_wifi_set_channel refuses >6; "
                             "promiscuous scan passive 120 ms on bitmap 0x7E", "images": {}}
    with ExitStack() as stack:
        run_ab.lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
        run_ab.lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
        # Entered before the AP's callbacks, so it is still open when they restore the card.
        stream = stack.enter_context(log.open("a"))
        _, info = run_ab.start_ap(stack, args, "wpa2", stream)
        power, _ = run_ab.set_ap_tx_power(stack, args, stream)
        round_record["ap_tx_power"] = power
        monitor = None
        if any(s.endswith(("-inj", "-inj2", "-rel", "-relb")) for s in args.senders):
            add_monitor(stack, args, stream)
            monitor = args.monitor
        for name, image in images:
            rec = one_image(args, name, image, args.output / name, monitor, broadcast)
            round_record["images"][name] = rec
            print(f"{name}: passed={rec['passed']} refusals={rec['guard_refusals']} "
                  + " ".join(f"{p['index']}{p['kind']}:{int(p['passed'])}" for p in rec["phases"]),
                  flush=True)
    round_record["passed"] = all(r["passed"] for r in round_record["images"].values())
    (args.output / "round.json").write_text(json.dumps(round_record, indent=1) + "\n")
    return 0 if round_record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
