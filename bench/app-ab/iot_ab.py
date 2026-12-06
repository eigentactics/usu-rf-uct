#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""A/B the round-5 IoT apps (HTTPS client, MQTT, OTA, AP+STA NAT) on one rig board.

    iot_ab.py tls   --port P --interface IF --channel 6 --ssid S --bssid B \
        --image retail=R.bin --image ours=O.bin --rounds 3 --certs DIR --output RUNS
    iot_ab.py mqtt  ... --mosquitto ~/code/local/c3-mosq/root --pylib ~/code/local/c3-pylib \
        --mqtt-seconds 180 --restart-at 60 120
    iot_ab.py ota   ... --certs DIR --partition-table OUT/retail/partition_table/partition-table.bin
    iot_ab.py apsta ... --client-interface IF2 --softap-ssid S2 --softap-psk-file F
    iot_ab.py prov  ... --esp-prov DIR/tool/esp_prov --pylib DIR   (bleak, protobuf, cryptography)

The rig AP comes up as in run_ab.py (NetworkManager, the rig's cloned BSSID, DHCP on
10.42.0.0/24), once per session; the images alternate within each round. Each run erases NVS,
flashes the image, waits for the board's IP and runs the app's scenario against services on
the rig host:
  tls    tls_server.py on 10.42.0.1:8443; the board's own plan (apps/https-client) runs to
         "APP tls done"; the server's handshake and upload records are kept.
  mqtt   a private mosquitto on 10.42.0.1:1883 (persistence on), a paho client with a
         persistent session publishing and subscribing at QoS 0/1/2, broker restarts at
         --restart-at seconds.
  ota    the OTA partition table is flashed with the image; tls_server.py serves the same
         image as /fw.bin; the board does --cycles download/verify/reboot cycles. The board's
         original partition table (read at the start) is written back at the end.
  apsta  the second card (--client-interface) is moved into a network namespace and joins
         the board's SoftAP with wpa_supplicant (static 192.168.4.2); net_load.py runs through
         the board's NAPT to a plain HTTP server on 10.42.0.1:8080, to the board's AP-side
         address, to its station address, and forwarded + station-side at once.
  prov   (apps/ble-prov) esp_prov.py sends the rig AP's credentials over BLE (security 1,
         --ble-adapter); then the board's IP and a ping.
One directory per run with run.json and serial.log; summary.json for the session. Run with
the rig's python. The board is left on the last image: restore the timer firmware afterwards.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import statistics
import subprocess
import sys
import threading
import time
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_ab  # noqa: E402
import tls_server  # noqa: E402
from run_ab import RigError, SerialLog, esptool, lock, start_ap  # noqa: E402

HERE = Path(__file__).resolve().parent


def fields(line):
    return dict(f.split("=", 1) for f in line.split() if "=" in f)


def num(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return float(value)
        except (TypeError, ValueError):
            return value


def med(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 2) if values else None


def pct(values, q):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return round(values[min(len(values) - 1, max(0, round(q * (len(values) - 1))))], 2)


def wait_ip(serial_log, timeout, start=0):
    found = serial_log.wait_for(r"^APP ip=(\d+\.\d+\.\d+\.\d+)", timeout, start)
    return found


# --- tls -------------------------------------------------------------------------------------

def scenario_tls(args, record, serial_log, directory, image, t_ip):
    server = tls_server.serve(args.host_ip, args.tls_port, args.certs, directory / "server.jsonl")
    try:
        done = serial_log.wait_for(r"^APP tls done (.*)$", args.timeout)
    finally:
        server.shutdown()
        server.server_close()
    lines = [fields(l) for _, l in serial_log.lines if l.startswith("APP tls kind=")]
    record["tls_requests"] = lines
    if not done:
        record["outcome"], record["detail"] = "failed", "no APP tls done"
        return
    record["tls_done"] = {k: num(v) for k, v in fields(done[1][1]).items()}
    server_rows = [json.loads(l) for l in (directory / "server.jsonl").read_text().splitlines()]
    hs = [r for r in server_rows if r["event"] == "handshake"]
    uploads = [r for r in server_rows if r["event"] == "upload"]
    record["server"] = {
        "handshakes": len(hs), "handshake_failures": sum(r["event"] == "handshake_failed" for r in server_rows),
        "handshake_ms_median": med([r["ms"] for r in hs]),
        "versions": sorted({r["version"] for r in hs}), "ciphers": sorted({r["cipher"] for r in hs}),
        "uploads": len(uploads), "upload_bad": sum(r["bad"] for r in uploads),
        "gets": sum(r["event"] == "get" for r in server_rows)}
    summary = {}
    for kind in ("small", "big", "upload", "keepalive"):
        items = [l for l in lines if l.get("kind") == kind]
        summary[kind] = {"n": len(items), "ok": sum(l.get("ok") == "1" for l in items),
                         "hs_ms_median": med([num(l["hs_ms"]) for l in items if num(l.get("hs_ms")) not in (-1, None)]),
                         "hs_ms_p90": pct([num(l["hs_ms"]) for l in items if num(l.get("hs_ms")) not in (-1, None)], 0.9),
                         "ms_median": med([num(l["ms"]) for l in items]),
                         "ms_p90": pct([num(l["ms"]) for l in items], 0.9),
                         "kib_s_median": med([num(l["kib_s"]) for l in items])}
    record["tls_summary"] = summary
    expected = args.tls_plan
    good = (record["tls_done"].get("fail") == 0 and record["tls_done"].get("ok") == sum(expected.values())
            and all(summary[k]["n"] == expected[k] == summary[k]["ok"] for k in expected)
            and record["server"]["upload_bad"] == 0 and record["server"]["uploads"] == expected["upload"]
            and record["tls_done"].get("keepalive_handshakes") == 1)
    record["outcome"] = "passed" if good else "failed"


# --- mqtt ------------------------------------------------------------------------------------

class Broker:
    def __init__(self, args, directory):
        self.args, self.directory = args, directory
        root = args.mosquitto
        self.binary = root / "usr/sbin/mosquitto"
        self.env = dict(os.environ, LD_LIBRARY_PATH=str(root / "usr/lib/x86_64-linux-gnu"))
        (directory / "mosq").mkdir()
        self.conf = directory / "mosquitto.conf"
        self.conf.write_text(
            f"listener {args.mqtt_port} {args.host_ip}\nallow_anonymous true\npersistence true\n"
            f"persistence_location {directory / 'mosq'}/\nautosave_interval 1\nmax_queued_messages 100000\n"
            f"max_inflight_messages 20\nlog_dest file {directory / 'mosquitto.log'}\nlog_type all\n"
            "connection_messages true\nlog_timestamp_format %H:%M:%S\n")
        self.process = None
        self.events = []

    def start(self):
        self.process = subprocess.Popen([str(self.binary), "-c", str(self.conf)], env=self.env,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 10
        import socket
        while time.monotonic() < deadline:
            try:
                socket.create_connection((self.args.host_ip, self.args.mqtt_port), 0.5).close()
                self.events.append(("up", time.monotonic()))
                return
            except OSError:
                time.sleep(0.05)
        raise RigError("mosquitto did not start")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.events.append(("down", time.monotonic()))


def mqtt_message(seq, qos, length=160):
    head = f"seq={seq} q={qos} t={int(time.time() * 1000)}|".encode()
    pad = bytes(ord("a") + (seq + n) % 26 for n in range(len(head), max(len(head), length - 13)))
    body = head + pad
    return body + f"|crc={zlib.crc32(body):08x}".encode()


def mqtt_check(payload):
    if len(payload) < 14 or payload[-13:-8] != b"|crc=":
        return None
    if int(payload[-8:], 16) != zlib.crc32(payload[:-13]):
        return None
    match = re.match(rb"seq=(\d+) ", payload)
    return int(match[1]) if match else None


def scenario_mqtt(args, record, serial_log, directory, image, t_ip, broker):
    sys.path.insert(0, str(args.pylib))
    import paho.mqtt.client as mqtt
    lock_ = threading.Lock()
    up = {q: {} for q in range(3)}       # seq -> count
    echo = {q: {} for q in range(3)}
    bad = {"up": 0, "echo": 0}
    sent = {q: {} for q in range(3)}     # seq -> (monotonic, rc)
    rtts = {q: [] for q in range(3)}
    host_events = []

    def on_message(client, userdata, message):
        now = time.monotonic()
        parts = message.topic.split("/")
        seq = mqtt_check(message.payload)
        with lock_:
            if seq is None:
                bad["up" if parts[1] == "up" else "echo"] += 1
                return
            q = int(parts[2])
            table = up if parts[1] == "up" else echo
            table[q][seq] = table[q].get(seq, 0) + 1
            if parts[1] == "echo" and table[q][seq] == 1 and seq in sent[q]:
                rtts[q].append((sent[q][seq][0], now - sent[q][seq][0]))

    def on_connect(client, userdata, flags, reason, properties):
        host_events.append((time.monotonic(), f"host connected {reason} session={flags.session_present}"))
        client.subscribe([("c3ab/up/+", 2), ("c3ab/echo/+", 2)])

    def on_disconnect(client, userdata, flags, reason, properties):
        host_events.append((time.monotonic(), f"host disconnected {reason}"))

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="c3ab-host", clean_session=False,
                         protocol=mqtt.MQTTv311)
    client.on_message, client.on_connect, client.on_disconnect = on_message, on_connect, on_disconnect
    client.reconnect_delay_set(1, 2)
    client.max_queued_messages_set(0)
    client.max_inflight_messages_set(20)
    client.connect(args.host_ip, args.mqtt_port, keepalive=15)
    client.loop_start()
    try:
        if not serial_log.wait_for(r"^APP mqtt subscribed", 60):
            record["outcome"], record["detail"] = "failed", "board never subscribed"
            return
        t0 = time.monotonic()
        record["mqtt_t0_mono"] = t0
        stop = threading.Event()

        def publisher():
            seq = 0
            wake = time.monotonic()
            while not stop.is_set():
                seq += 1
                for q in range(3):
                    info = client.publish(f"c3ab/down/{q}", mqtt_message(seq, q, args.mqtt_payload), qos=q)
                    with lock_:
                        sent[q][seq] = (time.monotonic(), info.rc)
                wake += args.mqtt_period_ms / 1000
                stop.wait(max(0, wake - time.monotonic()))
        thread = threading.Thread(target=publisher, daemon=True)
        thread.start()
        restarts = []
        for at in args.restart_at:
            delay = t0 + at - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            down = time.monotonic()
            broker.stop()
            time.sleep(args.restart_down_s)
            broker.start()
            restarts.append({"down": down, "up": time.monotonic()})
        remaining = t0 + args.mqtt_seconds - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        stop.set()
        thread.join(5)
        # Drain: QoS 1/2 retries and the outbox.
        time.sleep(args.mqtt_drain_s)
        mark = len(serial_log.lines)
        stats = serial_log.wait_for(r"^APP mqtt stats (.*)$", 5, mark)
    finally:
        client.loop_stop()
        client.disconnect()
    if not stats:
        record["outcome"], record["detail"] = "failed", "no final stats line"
        return
    board = fields(stats[1][1])
    record["board_final"] = board

    def triple(key):
        return [int(x) for x in board[key].split("/")]
    board_up = triple("up")
    board_rx, board_dup, board_bad = triple("rx"), triple("dup"), triple("bad")
    # Reconnects: broker up -> the board's next "APP mqtt connected".
    lines = list(serial_log.lines)
    for item in restarts:
        hit = next((t for t, l in lines if t >= item["down"] and l.startswith("APP mqtt connected")), None)
        host = next((t for t, e in host_events if t >= item["down"] and e.startswith("host connected")), None)
        item["board_reconnect_s"] = round(hit - item["up"], 2) if hit else None
        item["host_reconnect_s"] = round(host - item["up"], 2) if host else None
        item["at_s"] = round(item["down"] - t0, 1)
        del item["down"], item["up"]
    per_q = {}
    for q in range(3):
        n_up = board_up[q]
        got = up[q]
        missing_up = sum(1 for s in range(1, n_up + 1) if s not in got)
        dup_up = sum(c - 1 for c in got.values() if c > 1)
        n_down = sum(1 for s, (_, rc) in sent[q].items() if q > 0 or rc == 0)
        echoes = echo[q]
        # Steady-state RTT: echoes of messages sent at least 10 s away from any restart.
        quiet = [r for s, r in rtts[q] if all(abs(s - (t0 + x["at_s"])) > 10 for x in restarts)]
        per_q[q] = {
            "up_sent": n_up, "up_received": len(got), "up_missing": missing_up, "up_dup": dup_up,
            "down_sent": n_down, "down_rx": board_rx[q], "down_dup": board_dup[q], "down_bad": board_bad[q],
            "down_missing": n_down - (board_rx[q] - board_dup[q]),
            "echo_received": len(echoes), "echo_dup": sum(c - 1 for c in echoes.values() if c > 1),
            "rtt_ms_p50": pct([r * 1e3 for r in quiet], 0.5), "rtt_ms_p90": pct([r * 1e3 for r in quiet], 0.9),
            "rtt_ms_p99": pct([r * 1e3 for r in quiet], 0.99), "rtt_n": len(quiet),
            "rtt_ms_max_all": pct([r * 1e3 for _, r in rtts[q]], 1.0)}
    broker_log = (directory / "mosquitto.log").read_text(errors="replace")
    reused = re.findall(r"Reused message ID (\d+) from c3ab-board", broker_log)
    errors = re.findall(r"^(\d\d:\d\d:\d\d): Client c3ab-board disconnected due to protocol error", broker_log, re.M)
    downs = re.findall(r"^(\d\d:\d\d:\d\d): mosquitto version \S+ terminating", broker_log, re.M)
    record["mqtt_broker"] = {"protocol_errors": len(errors), "reused_ids": reused, "protocol_error_times": errors,
                             "broker_stop_times": downs}
    record["mqtt"] = {"qos": per_q, "restarts": restarts, "bad": bad,
                      "host_events": [(round(t - t0, 2), e) for t, e in host_events],
                      "board_connects": int(board["connects"]), "board_disconnects": int(board["disconnects"])}
    good = (all(per_q[q]["up_missing"] == 0 and per_q[q]["down_missing"] == 0 for q in (1, 2))
            and per_q[2]["up_dup"] == 0 and per_q[2]["down_dup"] == 0 and not sum(bad.values())
            and not sum(board_bad) and all(r["board_reconnect_s"] is not None for r in restarts))
    record["outcome"] = "passed" if good else "failed"


# --- ota -------------------------------------------------------------------------------------

def scenario_ota(args, record, serial_log, directory, image, t_ip):
    data = image.read_bytes()
    digest = data[-32:].hex()
    record["image_digest"] = digest
    record["image_digest_matches_content"] = hashlib.sha256(data[:-32]).hexdigest() == digest
    server = tls_server.serve(args.host_ip, args.tls_port, args.certs, directory / "server.jsonl", image)
    try:
        done = serial_log.wait_for(r"^APP ota done (.*)$", args.timeout)
    finally:
        server.shutdown()
        server.server_close()
    lines = list(serial_log.lines)
    boots = [(t, fields(l)) for t, l in lines if l.startswith("APP ota boot ")]
    written = [(t, fields(l)) for t, l in lines if l.startswith("APP ota written ")]
    failed = [fields(l) for _, l in lines if l.startswith("APP ota failed ")]
    ips = [(t, fields(l)) for t, l in lines if l.startswith("APP ip=")]
    cycles = []
    for i, (t, w) in enumerate(written):
        nxt = next(((tb, b) for tb, b in boots if tb > t), None)
        ip = next(((ti, f) for ti, f in ips if nxt and ti > nxt[0]), None)
        cycles.append({
            "cycle": int(w["cycle"]), "partition": w["partition"], "boot": w["boot"], "bytes": int(w["bytes"]),
            "sha_ok": w["sha"] == digest, "download_ms": int(w["download_ms"]), "finish_ms": int(w["finish_ms"]),
            "begin_ms": int(w["begin_ms"]), "kib_s": int(w["kib_s"]),
            "rebooted_into": nxt[1]["running"] if nxt else None,
            "running_sha_ok": nxt[1]["sha"] == digest if nxt else None,
            "elf": nxt[1]["elf"] if nxt else None,
            # Reboot to the new image's IP, from the board's own uptime.
            "boot_to_ip_ms": int(ip[1]["uptime_ms"]) if ip else None,
            "written_to_ip_s": round(ip[0] - t, 2) if ip else None})
    record["ota"] = {"cycles": cycles, "failed": failed, "boots": [b for _, b in boots],
                     "server": [json.loads(l) for l in (directory / "server.jsonl").read_text().splitlines()]}
    elfs = {b.get("elf") for _, b in boots}
    slots = [c["partition"] for c in cycles]
    good = (done is not None and len(cycles) == args.cycles and not failed
            and all(c["sha_ok"] and c["running_sha_ok"] and c["bytes"] == len(data)
                    and c["rebooted_into"] == c["partition"] == c["boot"] for c in cycles)
            and len(elfs) == 1 and all(a != b for a, b in zip(slots, slots[1:])))
    record["outcome"] = "passed" if good else "failed"
    if not good and done is None:
        record["detail"] = "no APP ota done"


# --- apsta -----------------------------------------------------------------------------------

class Namespace:
    """The second card in its own network namespace, as a client of the board's SoftAP."""

    def __init__(self, stack, args, directory, log):
        self.args, self.log, self.name, self.iface = args, log, "c3apsta", args.client_interface
        info = run_ab.output("iw", "dev", self.iface, "info")
        self.phy = "phy" + re.search(r"wiphy (\d+)", info)[1]
        run_ab.run("nmcli", "device", "set", self.iface, "managed", "no", log=log, check=False)
        stack.callback(self.restore)
        self.sudo("ip", "netns", "del", self.name, check=False)
        self.sudo("ip", "netns", "add", self.name)
        self.sudo("iw", "phy", self.phy, "set", "netns", "name", self.name)
        self.ns("ip", "link", "set", "lo", "up")
        self.conf = directory / "wpa.conf"
        self.pidfile = directory / "wpa.pid"

    def sudo(self, *command, check=True):
        return subprocess.run(["sudo", "-n", *command], check=check, stdout=self.log, stderr=self.log)

    def ns(self, *command, check=True):
        return self.sudo("ip", "netns", "exec", self.name, *command, check=check)

    def join(self, bssid, directory, timeout=60):
        """wpa_supplicant to the board's SoftAP; static 192.168.4.2, default route via the board."""
        self.leave()
        conf = directory / "wpa.conf"
        old = os.umask(0o077)
        conf.write_text(f'network={{\n ssid="{self.args.softap_ssid}"\n bssid={bssid}\n'
                        f' psk="{self.args.softap_psk}"\n key_mgmt=WPA-PSK\n proto=RSN\n pairwise=CCMP\n'
                        f' scan_ssid=1\n}}\n')
        os.umask(old)
        self.ns("ip", "link", "set", self.iface, "up")
        start = time.monotonic()
        self.sudo("ip", "netns", "exec", self.name, "wpa_supplicant", "-B", "-i", self.iface, "-c", str(conf),
                  "-P", str(directory / "wpa.pid"), "-f", str(directory / "wpa.log"))
        self.pidfile = directory / "wpa.pid"
        time.sleep(1)
        conf.unlink()  # the SoftAP passphrase stays out of the run directory
        while time.monotonic() - start < timeout:
            link = subprocess.run(["sudo", "-n", "ip", "netns", "exec", self.name, "iw", "dev", self.iface, "link"],
                                  capture_output=True, text=True).stdout
            if "Connected to" in link:
                break
            time.sleep(0.2)
        else:
            return None
        joined = round(time.monotonic() - start, 2)
        self.ns("ip", "addr", "flush", "dev", self.iface)
        self.ns("ip", "addr", "add", "192.168.4.2/24", "dev", self.iface)
        self.ns("ip", "route", "replace", "default", "via", "192.168.4.1")
        return joined

    def leave(self):
        if self.pidfile and self.pidfile.exists():
            pid = self.pidfile.read_text().strip()
            self.sudo("kill", pid, check=False)
            time.sleep(0.5)
            self.pidfile.unlink(missing_ok=True)

    def sniff_start(self, directory, macs):
        """Receive only: a monitor vif on the client card records the board's station joining the
        rig AP (before the card itself joins the board's SoftAP)."""
        self.ns("ip", "link", "set", self.iface, "down", check=False)
        self.ns("iw", "phy", self.phy, "interface", "add", "c3apsmon", "type", "monitor")
        self.ns("ip", "link", "set", "c3apsmon", "up")
        self.ns("iw", "dev", "c3apsmon", "set", "channel", str(self.args.channel))
        expression = " or ".join(f"wlan addr1 {m} or wlan addr2 {m}" for m in macs)
        self.capture = subprocess.Popen(["sudo", "-n", "ip", "netns", "exec", self.name, "tcpdump", "-i", "c3apsmon",
                                         "-U", "-s", "256", "-w", str(directory / "air.pcap"), expression],
                                        stdout=subprocess.DEVNULL, stderr=(directory / "air-tcpdump.log").open("w"))

    def sniff_stop(self):
        capture, self.capture = getattr(self, "capture", None), None
        if not capture:
            return
        time.sleep(1)
        subprocess.run(["sudo", "-n", "kill", "-INT", str(capture.pid)], check=False)
        try:
            capture.wait(10)
        except subprocess.TimeoutExpired:
            capture.kill()
        self.ns("iw", "dev", "c3apsmon", "del", check=False)

    def load(self, base, label, extra):
        command = ["sudo", "-n", "ip", "netns", "exec", self.name, "runuser", "-u", os.environ.get("USER", "user"),
                   "--", sys.executable, "-I", str(HERE / "net_load.py"), base, "--label", label, *extra]
        return subprocess.Popen(command, stdout=subprocess.PIPE, stderr=self.log, text=True)

    def restore(self):
        self.sniff_stop()
        self.leave()
        self.sudo("ip", "netns", "exec", self.name, "iw", "phy", self.phy, "set", "netns", "1", check=False)
        self.sudo("ip", "netns", "del", self.name, check=False)
        time.sleep(1)
        run_ab.run("nmcli", "device", "set", self.iface, "managed", "yes", log=self.log, check=False)


def root_load(base, label, extra, log):
    return subprocess.Popen([sys.executable, "-I", str(HERE / "net_load.py"), base, "--label", label, *extra],
                            stdout=subprocess.PIPE, stderr=log, text=True)


def collect(process):
    out, _ = process.communicate(timeout=600)
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"error": "no result", "returncode": process.returncode}


def scenario_apsta(args, record, serial_log, directory, image, t_ip, namespace, log):
    namespace.sniff_stop()
    found = serial_log.wait_for(r"^APP softap ready bssid=(\S+)", 30)
    napt = serial_log.wait_for(r"^APP napt enable err=(-?\d+)", 30)
    if not found or not napt or napt[1][1] != "0":
        record["outcome"], record["detail"] = "failed", "no SoftAP or NAPT"
        return
    bssid = found[1][1]
    record["softap_bssid"] = bssid
    joined = namespace.join(bssid, directory)
    if joined is None:
        raise RigError("the client card never joined the board's SoftAP")
    record["client_join_s"] = joined
    record["board_lease_line"] = bool(serial_log.wait_for(r"^APP sta joined", 5))
    board_ip = record["board_ip"]
    server = tls_server.serve(args.host_ip, args.http_port, None, directory / "server.jsonl")
    fwd_base = f"http://{args.host_ip}:{args.http_port}"
    plan = ["--hello", str(args.hello), "--blob", str(args.blob), "--blob-kb", "256", "--echo", str(args.echo)]
    loads = {}
    try:
        loads["forwarded"] = collect(namespace.load(fwd_base, "forwarded", plan))
        loads["ap_local"] = collect(namespace.load("http://192.168.4.1", "ap_local", plan))
        loads["sta_local"] = collect(root_load(f"http://{board_ip}", "sta_local", plan, log))
        both = ["--blob", str(args.blob), "--blob-kb", "256"]
        a = namespace.load(fwd_base, "concurrent_forwarded", both)
        b = root_load(f"http://{board_ip}", "concurrent_sta_local", both, log)
        loads["concurrent_forwarded"], loads["concurrent_sta_local"] = collect(a), collect(b)
    finally:
        server.shutdown()
        server.server_close()
        namespace.leave()
    record["loads"] = loads
    rows = [json.loads(l) for l in (directory / "server.jsonl").read_text().splitlines()]
    record["server_peers"] = sorted({r["peer"] for r in rows})
    failures = 0
    for load in loads.values():
        if "error" in load:
            failures += 1
        for kind in ("hello", "blob", "echo"):
            if kind in load:
                failures += load[kind]["failure_count"]
    # Forwarded traffic reaches the host from the board's station address (NAPT), not 192.168.4.2.
    record["outcome"] = "passed" if failures == 0 and record["server_peers"] == [board_ip] else "failed"


# --- prov ------------------------------------------------------------------------------------

def scenario_prov(args, record, serial_log, directory):
    """Before the IP: esp_prov.py over BLE (security 1) sends the rig AP's credentials."""
    adv = serial_log.wait_for(r"^APP prov advertising", 30)
    if not adv:
        record["outcome"], record["detail"] = "failed", "board never advertised"
        return False
    t_adv = serial_log.lines[adv[0]][0]
    env = dict(os.environ, IDF_PATH=str(args.idf_path), PYTHONPATH=str(args.pylib))
    command = [sys.executable, str(args.esp_prov / "esp_prov.py"), "--transport", "ble", "--service_name",
               args.prov_service, "--sec_ver", "1", "--pop", args.prov_pop, "--ssid", args.ssid,
               "--passphrase", args.psk, "--ble_adapter", args.ble_adapter]
    # esp_prov sometimes fails on the host side before sending anything (BlueZ returns the
    # board's cached device without its advertised service UUID); retry, and count attempts.
    attempts = []
    with (directory / "esp_prov.log").open("w") as stream:
        for attempt in range(args.prov_attempts):
            if args.ble_forget:
                # BlueZ keeps the GATT services of the last connection as the device's UUIDs, and
                # esp_prov then finds two "advertised" UUIDs instead of one and gives up.
                subprocess.run(["bluetoothctl", "remove", args.ble_forget], stdout=stream, stderr=subprocess.STDOUT,
                               timeout=15, check=False)
            start = time.monotonic()
            stream.write(f"==== run_ab attempt {attempt + 1}\n")
            stream.flush()
            try:
                result = subprocess.run(command, cwd=args.esp_prov, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                        timeout=args.prov_timeout)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = "timeout"
            attempts.append({"returncode": code, "seconds": round(time.monotonic() - start, 2)})
            if code == 0 or serial_log.wait_for(r"^APP prov cred ", 0.1, adv[0]):
                break  # success, or the board got the credentials: never send them twice
            time.sleep(3)
    seconds = attempts[-1]["seconds"]
    text = (directory / "esp_prov.log").read_text(errors="replace").replace(args.psk, "<psk>")
    (directory / "esp_prov.log").write_text(text)
    record["esp_prov"] = {"returncode": attempts[-1]["returncode"], "seconds": seconds, "attempts": attempts,
                          "success": "Provisioning was successful" in text,
                          "adv_to_start_s": round(start - t_adv, 2)}
    events = {}
    for key, pattern in (("ble_connected", r"^APP prov ble connected"), ("cred", r"^APP prov cred "),
                         ("wifi_connected", r"^APP connected "), ("ip", r"^APP ip="),
                         ("cred_success", r"^APP prov cred_success"), ("ble_disconnected", r"^APP prov ble disconnected"),
                         ("end", r"^APP prov end"), ("deinit", r"^APP prov deinit")):
        hit = serial_log.wait_for(pattern, 20 if key in ("end", "deinit") else 1, adv[0])
        events[key] = (round(serial_log.lines[hit[0]][0] - start, 2), int(fields(hit[1].string).get("uptime_ms", -1))) if hit else None
    record["prov_events"] = events
    deinit = serial_log.wait_for(r"^APP prov deinit .*heap=(\d+)", 1, adv[0])
    record["heap_after_deinit"] = int(deinit[1][1]) if deinit else None
    record["prov_cred_fail"] = [l for _, l in serial_log.lines if l.startswith("APP prov cred_fail")]
    return True


def ping(host, count=10):
    result = subprocess.run(["ping", "-c", str(count), "-i", "0.3", "-W", "2", host], capture_output=True, text=True)
    loss = re.search(r"(\d+)% packet loss", result.stdout)
    rtt = re.search(r"= [\d.]+/([\d.]+)/", result.stdout)
    return {"loss_pct": int(loss[1]) if loss else None, "avg_ms": float(rtt[1]) if rtt else None}


# --- runs ------------------------------------------------------------------------------------

def one_run(args, name, round_index, image, directory, context, log):
    directory.mkdir(parents=True)
    record = {"app": args.app, "round": round_index, "image": name, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
              "started_utc": datetime.now(timezone.utc).isoformat()}
    timings = record["seconds"] = {}
    t0 = time.monotonic()
    flash_log = directory / "flash.log"
    if args.app == "apsta" and args.air:
        context["namespace"].sniff_start(directory, [args.bssid] + args.air)
    if args.app == "ota":
        esptool(args.port, flash_log, "--after", "no-reset", "write-flash", "0x8000", str(args.partition_table))
        esptool(args.port, flash_log, "--after", "no-reset", "erase-region", "0x9000", "0x7000")
        # Every run starts with the second slot holding an image (not blank),
        # so the first cycle's flash erase costs what the others do.
        esptool(args.port, flash_log, "--after", "no-reset", "write-flash", "0x190000", str(image))
    else:
        esptool(args.port, flash_log, "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    esptool(args.port, flash_log, "--after", "watchdog-reset", "write-flash", "0x10000", str(image))
    timings["flash"] = round(time.monotonic() - t0, 1)
    serial_log = SerialLog(args.port, directory / "serial.log")
    serial_log.max_reopens = 20
    serial_log.start()
    broker = None
    try:
        if args.app == "mqtt":
            broker = context["broker_factory"](directory)
            broker.start()
        t1 = time.monotonic()
        if args.app == "prov" and not scenario_prov(args, record, serial_log, directory):
            return record
        found = wait_ip(serial_log, args.ip_timeout)
        if not found:
            record["outcome"] = "no_ip"
            return record
        record["board_ip"] = found[1][1]
        timings["to_ip"] = round(serial_log.lines[found[0]][0] - t1, 2)
        record["ip_uptime_ms"] = int(fields(serial_log.lines[found[0]][1]).get("uptime_ms", -1))
        connected = serial_log.wait_for(r"^APP connected .*authmode=(\d+)", 1, 0)
        record["authmode"] = int(connected[1][1]) if connected else None
        t2 = time.monotonic()
        if args.app == "tls":
            scenario_tls(args, record, serial_log, directory, image, t2)
        elif args.app == "mqtt":
            scenario_mqtt(args, record, serial_log, directory, image, t2, broker)
        elif args.app == "ota":
            scenario_ota(args, record, serial_log, directory, image, t2)
        elif args.app == "apsta":
            scenario_apsta(args, record, serial_log, directory, image, t2, context["namespace"], log)
        else:
            record["ping"] = ping(record["board_ip"])
            p = record["esp_prov"]
            record["outcome"] = "passed" if (p["returncode"] == 0 and p["success"] and record["prov_events"].get("deinit")
                                             and record["ping"]["loss_pct"] is not None
                                             and record["ping"]["loss_pct"] <= 20) else "failed"
        timings["scenario"] = round(time.monotonic() - t2, 1)
        status = serial_log.wait_for(r"^APP status (.*)$", 8, len(serial_log.lines))
        if status:
            record["final_status"] = fields(status[1][1])
        if serial_log.error:
            record["outcome"], record["detail"] = "failed", f"serial lost: {serial_log.error}"
    finally:
        if broker:
            broker.stop()
        if args.app == "apsta":
            context["namespace"].sniff_stop()
        serial_log.stop.set()
        serial_log.join(5)
        lines = [l for _, l in serial_log.lines]
        record["serial"] = {
            "disconnect_lines": [l for l in lines if l.startswith(("APP disconnected", "APP sta left"))],
            "connects": sum(l.startswith("APP connected") for l in lines),
            "resets": sum(1 for l in lines if l.startswith("ESP-ROM:")),
            "serial_reopens": getattr(serial_log, "reopens", 0),
            "panics": [l for l in lines if "Guru Meditation" in l or "abort()" in l or "assert" in l.lower()],
        }
        if record["serial"]["panics"] and record.get("outcome") == "passed":
            record["outcome"] = "failed"
        timings["total"] = round(time.monotonic() - t0, 1)
        (directory / "run.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("app", choices=("tls", "mqtt", "ota", "apsta", "prov"))
    parser.add_argument("--port", required=True, type=Path)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--channel", type=int, required=True)
    parser.add_argument("--ssid", required=True)
    parser.add_argument("--bssid", required=True)
    parser.add_argument("--psk", default=os.environ.get("C3_AP_PSK"))
    parser.add_argument("--host-ip", default="10.42.0.1")
    parser.add_argument("--image", action="append", required=True, help="NAME=PATH, alternated in order")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600, help="scenario timeout (tls, ota)")
    parser.add_argument("--ip-timeout", type=int, default=60)
    parser.add_argument("--certs", type=Path)
    parser.add_argument("--tls-port", type=int, default=8443)
    parser.add_argument("--tls-plan", default="small=20,big=5,upload=5,keepalive=20",
                        help="the image's CONFIG_APP_TLS_* counts, for the pass check")
    parser.add_argument("--mosquitto", type=Path, help="extracted mosquitto package root (usr/sbin/mosquitto)")
    parser.add_argument("--pylib", type=Path, help="directory holding paho-mqtt")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--mqtt-seconds", type=float, default=180)
    parser.add_argument("--mqtt-period-ms", type=float, default=100)
    parser.add_argument("--mqtt-payload", type=int, default=160)
    parser.add_argument("--mqtt-drain-s", type=float, default=15)
    parser.add_argument("--restart-at", type=float, nargs="*", default=[60, 120])
    parser.add_argument("--restart-down-s", type=float, default=5)
    parser.add_argument("--partition-table", type=Path, help="OTA partition table (ota)")
    parser.add_argument("--cycles", type=int, default=5, help="the image's CONFIG_APP_OTA_CYCLES (ota)")
    parser.add_argument("--client-interface", help="second card for the SoftAP client (apsta)")
    parser.add_argument("--softap-ssid")
    parser.add_argument("--softap-psk-file", type=Path)
    parser.add_argument("--http-port", type=int, default=8080)
    parser.add_argument("--air", nargs="*", default=[], metavar="MAC",
                        help="apsta: record the board's station joining (these MACs and the rig BSSID) on the client "
                             "card in monitor mode until the board has its IP")
    parser.add_argument("--hello", type=int, default=20)
    parser.add_argument("--blob", type=int, default=10)
    parser.add_argument("--echo", type=int, default=30)
    parser.add_argument("--esp-prov", type=Path, help="network_provisioning's tool/esp_prov directory (prov)")
    parser.add_argument("--idf-path", type=Path, default=Path.home() / "esp/esp-idf")
    parser.add_argument("--prov-service", default="PROV_C3AB")
    parser.add_argument("--prov-pop", default="c3ab-pop-5")
    parser.add_argument("--prov-timeout", type=int, default=120)
    parser.add_argument("--ble-adapter", default="hci0")
    parser.add_argument("--prov-attempts", type=int, default=3)
    parser.add_argument("--ble-forget", metavar="MAC", help="board's BLE address to drop from BlueZ before esp_prov")
    parser.add_argument("--swap", action="store_true", help="reverse the image order every other round")
    parser.add_argument("--lock-timeout", type=int, default=0)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.psk:
        parser.error("set C3_AP_PSK")
    args.bssid = args.bssid.lower()
    args.tls_plan = {k: int(v) for k, v in (x.split("=") for x in args.tls_plan.split(","))}
    if args.app in ("tls", "ota") and not args.certs:
        parser.error("--certs is required")
    if args.app == "prov" and not (args.esp_prov and args.pylib):
        parser.error("--esp-prov and --pylib are required")
    if args.app == "mqtt" and not (args.mosquitto and args.pylib):
        parser.error("--mosquitto and --pylib are required")
    if args.app == "ota" and not args.partition_table:
        parser.error("--partition-table is required")
    if args.app == "apsta":
        if not (args.client_interface and args.softap_ssid and args.softap_psk_file):
            parser.error("--client-interface, --softap-ssid and --softap-psk-file are required")
        args.softap_psk = args.softap_psk_file.read_text().strip()
    images = []
    for item in args.image:
        name, _, path = item.partition("=")
        if not Path(path).is_file():
            parser.error(f"no image {path}")
        images.append((name, Path(path)))
    args.output.mkdir(parents=True)
    # SIGTERM unwinds like an exception, so the AP, namespace and partition table are restored.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    summary = {"app": args.app, "started_utc": datetime.now(timezone.utc).isoformat(), "argv": sys.argv[1:],
               "runs": [], "images": {n: str(p) for n, p in images}}
    started = time.monotonic()
    with (args.output / "rig.log").open("a") as log, ExitStack() as stack:
        lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
        lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
        context = {}
        try:
            if args.app == "ota":
                # The board's own partition table goes back when the session ends.
                backup = args.output / "board-partition-table.bin"
                esptool(args.port, args.output / "flash.log", "--after", "no-reset", "read-flash", "0x8000",
                        "0x1000", str(backup))

                def put_back():
                    esptool(args.port, args.output / "flash.log", "--after", "no-reset", "write-flash", "0x8000",
                            str(backup))
                    esptool(args.port, args.output / "flash.log", "--after", "no-reset", "erase-region", "0x9000",
                            "0x7000")
                    summary["partition_table_restored"] = True
                stack.callback(put_back)
            if args.app == "apsta":
                lock(stack, f"c3-ap-{args.client_interface}.lock", args.lock_timeout)
                context["namespace"] = Namespace(stack, args, args.output, log)
            if args.app == "mqtt":
                context["broker_factory"] = lambda directory: Broker(args, directory)
            ap_stack = stack.enter_context(ExitStack())
            profile, info = start_ap(ap_stack, args, "wpa2", log)
            (args.output / "ap-wpa2.txt").write_text(info + "\n")
            for round_index in range(args.rounds):
                order = images if round_index % 2 == 0 or not args.swap else images[::-1]
                for name, image in order:
                    directory = args.output / f"r{round_index + 1}-{name}"
                    print(f"{args.app} round {round_index + 1}: {name}", flush=True)
                    try:
                        record = one_run(args, name, round_index + 1, image, directory, context, log)
                    except RigError as exc:
                        record = {"round": round_index + 1, "image": name, "outcome": "inconclusive",
                                  "detail": str(exc)}
                    summary["runs"].append({k: record.get(k) for k in ("round", "image", "outcome", "detail",
                                                                       "seconds", "board_ip")}
                                           | {"directory": directory.name})
                    print(f"  -> {record.get('outcome')} {record.get('detail') or ''} {record.get('seconds')}", flush=True)
        finally:
            summary["seconds"] = round(time.monotonic() - started, 1)
            (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    # Rewritten once the stack has unwound (the OTA partition table restore runs there).
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    outcomes = {r["outcome"] for r in summary["runs"]}
    return 0 if outcomes == {"passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
