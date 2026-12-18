#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""A/B an HTTP station app (bench/app-ab/apps/http-station) on one rig board.

Brings up the rig's test AP with NetworkManager the way capture-passive-pair.py does (same
cloned BSSID, channel and locks), but with a DHCP server (ipv4.method shared), so the board
gets a lease from the host. Then, for each security mode and round, alternating the images
(retail, ours, retail, ours, ...): erase NVS, flash the app, wait for the IP on serial, run the
HTTP load, verify every byte, and record success counts, latency and throughput.

    run_ab.py --port /dev/serial/by-id/<your-board> --interface wlp12s0 --channel 6 --ssid S --bssid B \
        --image retail=R.bin --image ours=O.bin --rounds 2 --security wpa2 sae --output DIR

The PSK comes from C3_AP_PSK and must match the image's CONFIG_APP_WIFI_PASSWORD. The board
is left on the last test image; restore it with capture-passive-pair.py --restore-only.
Run with the rig's python (pyserial and esptool).
"""
import argparse
from contextlib import ExitStack, closing
from datetime import datetime, timezone
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import re
import secrets
import statistics
import subprocess
import sys
import threading
import time

import serial


class RigError(RuntimeError):
    """The rig, not the firmware, failed."""


def run(*args, log=None, check=True):
    return subprocess.run(args, check=check, stdout=log, stderr=log)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def lock(stack, name, timeout=0):
    """The same advisory locks capture-passive-pair.py and the boardq runner take."""
    directory = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
    handle = stack.enter_context((directory / name).open("a"))
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise RigError(f"{name} is held by another run") from None
            time.sleep(1)


def blob_bytes(length):
    """The app's blob_byte(i) = (i * 31) ^ (i >> 8) ^ (i >> 16), truncated to 8 bits."""
    return bytes(((i * 31) ^ (i >> 8) ^ (i >> 16)) & 0xFF for i in range(length))


# --- access point --------------------------------------------------------------------------

def prepare_interface(stack, args, log):
    """Take the rig card out of whatever c3-prime role it had and keep NetworkManager off it."""
    for line in output("nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active").splitlines():
        name, _, device = line.rpartition(":")
        if device == args.interface and name.startswith("c3-prime-"):
            run("nmcli", "connection", "delete", name, log=log, check=False)
    # The previous mode's AP may still be deactivating.
    deadline = time.monotonic() + 30
    while True:
        state = output("nmcli", "-g", "GENERAL.STATE", "device", "show", args.interface)
        if state.split()[0] in {"20", "30"} or time.monotonic() > deadline:
            break
        time.sleep(0.5)
    if state.split()[0] not in {"20", "30"}:
        raise RigError(f"{args.interface} must be idle, found {state}")
    autoconnect = output("nmcli", "-g", "GENERAL.AUTOCONNECT", "device", "show", args.interface)
    stack.callback(run, "nmcli", "device", "set", args.interface, "autoconnect", autoconnect, log=log)
    run("nmcli", "device", "set", args.interface, "autoconnect", "no", log=log)
    run("nmcli", "radio", "wifi", "on", log=log)


def security_options(args, security):
    options = ["802-11-wireless-security.proto", "rsn",
               "802-11-wireless-security.pairwise", "ccmp", "802-11-wireless-security.group", "ccmp",
               "802-11-wireless-security.psk", args.psk]
    if security == "wpa2":
        return options + ["802-11-wireless-security.key-mgmt", "wpa-psk", "802-11-wireless-security.pmf", "disable"]
    if security == "sae":
        return options + ["802-11-wireless-security.key-mgmt", "sae", "802-11-wireless-security.pmf", "required"]
    raise ValueError(security)


def start_ap(stack, args, security, log, ipv6_method="disabled"):
    prepare_interface(stack, args, log)
    profile = "c3-prime-app-" + secrets.token_hex(4)
    options = security_options(args, security)
    run("nmcli", "connection", "add", "save", "no", "type", "wifi", "ifname", args.interface,
        "con-name", profile, "ssid", args.ssid, "connection.autoconnect", "no",
        "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg",
        "802-11-wireless.channel", str(args.channel), "802-11-wireless.cloned-mac-address", args.bssid,
        *options, "ipv4.method", "shared", "ipv4.addresses", args.host_ip + "/24",
        "ipv6.method", ipv6_method, log=log)
    stack.callback(run, "nmcli", "connection", "delete", profile, log=log, check=False)
    try:
        run("nmcli", "--wait", "30", "connection", "up", profile, log=log)
    except subprocess.CalledProcessError as exc:
        raise RigError(f"{security} AP did not start: {exc}") from exc
    info = output("iw", "dev", args.interface, "info")
    if (not re.search(rf"(?m)^\s*addr {args.bssid}$", info)
            or not re.search(rf"(?m)^\s*channel {args.channel} \(", info)):
        raise RigError(f"AP is not on {args.bssid} channel {args.channel}:\n{info}")
    return profile, info


BOARDQ_HOME = Path(os.environ.get("BOARDQ_HOME", Path.home() / ".local/share/c3-boardq"))


def resolve_ap_tx_power(value, interface, rigs_path=None):
    """The AP power to fix for this run, as (dBm or None, source).

    `value` is --ap-tx-power: an integer, "none" (leave the card alone), or "rig" (the default):
    the `ap_tx_power_dbm` of the boardq rig whose AP interface this is. A rig without the field
    leaves the card alone (the field is only set on cards that obey iw; boardq.md "AP power").
    An interface that is no rig's fails closed: pass a number or "none" explicitly."""
    if value == "none":
        return None, "--ap-tx-power none"
    if value != "rig":
        try:
            return int(value), "--ap-tx-power"
        except ValueError:
            raise SystemExit(f"--ap-tx-power {value!r}: expected an integer dBm, 'rig' or 'none'")
    path = Path(rigs_path) if rigs_path else BOARDQ_HOME / "rigs.json"
    try:
        rigs = json.loads(path.read_text())["rigs"]
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"--ap-tx-power rig: cannot read {path} ({exc}); pass --ap-tx-power N or none")
    matches = [r for r in rigs if r.get("interface") == interface]
    if not matches:
        raise SystemExit(f"--ap-tx-power rig: {interface} is no rig's AP interface in {path}; "
                         "pass --ap-tx-power N or none")
    rig = matches[0]
    if rig.get("ap_tx_power_dbm") is None:
        return None, f"rig {rig.get('name')} sets no ap_tx_power_dbm"
    return int(rig["ap_tx_power_dbm"]), f"rig {rig.get('name')}"


def set_ap_tx_power(stack, args, log):
    """Fix the AP card's radio power (iw phy: ath9k_htc ignores the iw dev form), restore auto on
    exit, and return what the driver reports. Fails closed (RigError) if iw fails or the reported
    power differs from the request by more than 0.5 dB. capture-passive-pair.py --ap-tx-power
    does the same; boardq.md "AP power"."""
    phy = os.path.basename(os.path.realpath(f"/sys/class/net/{args.interface}/phy80211"))
    stack.callback(run, "sudo", "iw", "phy", phy, "set", "txpower", "auto", log=log, check=False)
    try:
        run("sudo", "-n", "iw", "phy", phy, "set", "txpower", "fixed", str(args.ap_tx_power * 100), log=log)
    except subprocess.CalledProcessError as exc:
        raise RigError(f"could not fix {args.interface} ({phy}) at {args.ap_tx_power} dBm: {exc}") from exc
    info = output("iw", "dev", args.interface, "info")
    reported = next((float(line.split()[1]) for line in info.splitlines()
                     if line.strip().startswith("txpower")), None)
    if reported is None or abs(reported - args.ap_tx_power) > 0.5:
        raise RigError(f"{args.interface} reports txpower {reported} dBm after fixing {args.ap_tx_power} dBm")
    return {"set_dbm": args.ap_tx_power, "reported_dbm": reported, "phy": phy, "source": args.ap_tx_power_source}, info


class SoftapStation:
    """The rig card as a station of the board's SoftAP (run_ab.py --softap).

    One NetworkManager profile per security mode, locked to the board's BSSID; it is brought up
    for each run after the board reports its AP and down again afterwards. The host never takes
    a default route or DNS from the board.
    """

    def __init__(self, stack, args, security, log):
        self.args, self.security, self.log = args, security, log
        prepare_interface(stack, args, log)
        self.profile = "c3-prime-sta-" + secrets.token_hex(4)
        self.bssid = None
        stack.callback(run, "nmcli", "connection", "delete", self.profile, log=log, check=False)

    def up(self, bssid, timeout=90):
        """Join the board's AP. Returns (seconds, host ip, gateway, attempts), or None if it never joins."""
        args = self.args
        if bssid != self.bssid:
            run("nmcli", "connection", "delete", self.profile, log=self.log, check=False)
            run("nmcli", "connection", "add", "save", "no", "type", "wifi", "ifname", args.interface,
                "con-name", self.profile, "ssid", args.ssid, "connection.autoconnect", "no",
                "802-11-wireless.mode", "infrastructure", "802-11-wireless.bssid", bssid,
                "802-11-wireless.powersave", {"default": "0", "disable": "2", "enable": "3"}[args.sta_powersave],
                *security_options(args, self.security), "ipv4.method", "auto", "ipv4.never-default", "yes",
                "ipv4.ignore-auto-dns", "yes", "ipv6.method", "disabled", log=self.log)
            self.bssid = bssid
        start = time.monotonic()
        deadline = start + timeout
        attempts = 0
        while True:
            attempts += 1
            run("nmcli", "device", "wifi", "rescan", "ifname", args.interface, "ssid", args.ssid,
                log=self.log, check=False)
            result = run("nmcli", "--wait", "45", "connection", "up", self.profile, log=self.log, check=False)
            if result.returncode == 0:
                break
            if time.monotonic() > deadline:
                return None
            time.sleep(2)
        address = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/", output("ip", "-4", "addr", "show", args.interface))
        gateway = output("nmcli", "-g", "IP4.GATEWAY", "device", "show", args.interface) or None
        if not address:
            raise RigError(f"station joined but has no IPv4 address on {args.interface}")
        return round(time.monotonic() - start, 2), address[1], gateway, attempts

    def down(self):
        run("nmcli", "connection", "down", self.profile, log=self.log, check=False)


def station_dump(interface):
    try:
        return output("iw", "dev", interface, "station", "dump")
    except subprocess.CalledProcessError:
        return ""


def driver_stats(interface, mac):
    """ethtool counters and mac80211 debugfs for the board's station (debugfs needs sudo -n)."""
    text = []
    try:
        text.append(output("ethtool", "-S", interface))
    except (subprocess.CalledProcessError, OSError):
        pass
    station = f"/sys/kernel/debug/ieee80211/*/netdev:{interface}/stations/{mac}"
    result = subprocess.run(["sudo", "-n", "sh", "-c", f"for f in {station}/agg_status {station}/rx_duplicates "
                             f"{station}/rx_fragments {station}/flags; do echo \"== $f\"; cat $f; done"],
                            capture_output=True, text=True)
    text.append(result.stdout)
    return "\n".join(text)


def station_counters(dump):
    fields = {}
    for key in ("tx packets", "tx retries", "tx failed", "rx packets", "rx drop misc", "signal", "tx bitrate",
                "rx bitrate", "beacon loss"):
        match = re.search(rf"^\s*{key}:\s*(.+)$", dump, re.M)
        if match:
            fields[key.replace(" ", "_")] = match[1].strip()
    return fields


# --- board -----------------------------------------------------------------------------------

# The board's chip (run_ab.py --chip; the other app-ab drivers keep the C3 default).
CHIP = "esp32c3"


def image_mismatch(path, chip):
    """Why an app image cannot run on this chip (tools/esp_image.py), or None."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("esp_image", Path(__file__).resolve().parents[2] / "tools" / "esp_image.py")
    esp_image = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(esp_image)
    return esp_image.mismatch(path, chip)


def esptool(port, log, *command):
    with log.open("a") as stream:
        try:
            run(sys.executable, "-m", "esptool", "--chip", CHIP, "--port", str(port), *command, log=stream)
        except subprocess.CalledProcessError as exc:
            raise RigError(f"esptool {command[1] if len(command) > 1 else command} failed, see {log}") from exc


class SerialLog(threading.Thread):
    """Read the board's serial port into a file, keeping (host time, line) for the APP lines."""

    max_reopens = 5  # iot_ab.py's OTA runs reboot the board on purpose

    def __init__(self, port, path):
        super().__init__(daemon=True)
        self.port, self.path = port, path
        self.lines, self.stop, self.error = [], threading.Event(), None
        self.cond = threading.Condition()
        self.reset_request, self.reset_done = threading.Event(), threading.Event()
        self.reset_at = None

    def run(self):
        """Log until stopped. If the port drops (USB re-enumeration: a chip reset, or the reset
        that opening the USB-JTAG port can cause at boot), note it in the log and reopen."""
        self.reopens = 0
        with self.path.open("wb") as stream:
            while not self.stop.is_set():
                deadline = time.monotonic() + 10
                while not self.port.exists() and time.monotonic() < deadline and not self.stop.is_set():
                    time.sleep(0.05)
                try:
                    reader = serial.Serial(baudrate=115200, timeout=0.2)
                    reader.port, reader.dtr, reader.rts = str(self.port), False, False
                    pending = b""
                    with reader:
                        while not self.stop.is_set():
                            if self.reset_request.is_set():
                                # USB-Serial-JTAG: RTS with DTR low resets the chip into the app
                                # (esptool's hard reset), through this handle.
                                reader.dtr = False
                                reader.rts = True
                                time.sleep(0.1)
                                self.reset_at = time.monotonic()
                                reader.rts = False
                                self.reset_request.clear()
                                self.reset_done.set()
                            pending += reader.read(reader.in_waiting or 1)
                            while b"\n" in pending:
                                line, pending = pending.split(b"\n", 1)
                                self._line(stream, line.rstrip(b"\r"))
                except (serial.SerialException, OSError) as exc:
                    if self.stop.is_set():
                        break
                    if self.reopens >= self.max_reopens or not self._wait_port(10):
                        self.error = exc
                        with self.cond:
                            self.cond.notify_all()
                        return
                    self.reopens += 1
                    self._line(stream, f"[run_ab: serial lost ({type(exc).__name__}), reopening]".encode())

    def hard_reset(self, timeout=10):
        """Reset the chip (USB-Serial-JTAG RTS) and return the host time of the reset, or None."""
        self.reset_done.clear()
        self.reset_request.set()
        if not self.reset_done.wait(timeout):
            self.reset_request.clear()
            return None
        return self.reset_at

    def _wait_port(self, seconds):
        time.sleep(0.5)  # the old device node goes away before the new one appears
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self.port.exists():
                return True
            time.sleep(0.05)
        return False

    def _line(self, stream, line):
        stream.write(line + b"\n")
        stream.flush()
        with self.cond:
            self.lines.append((time.monotonic(), line.decode(errors="replace")))
            self.cond.notify_all()

    def wait_for(self, pattern, timeout, start=0):
        """Index and match of the first line from `start` matching pattern, or None."""
        regex = re.compile(pattern)
        deadline = time.monotonic() + timeout
        index = start
        with self.cond:
            while True:
                while index < len(self.lines):
                    match = regex.search(self.lines[index][1])
                    if match:
                        return index, match
                    index += 1
                remaining = deadline - time.monotonic()
                if remaining <= 0 or self.error:
                    return None
                self.cond.wait(remaining)


# --- load ------------------------------------------------------------------------------------

def request(host, method, path, body=None, timeout=20):
    """One request on a new connection. Returns (status, body bytes, seconds, time to first byte)."""
    start = time.perf_counter()
    connection = http.client.HTTPConnection(host, 80, timeout=timeout)
    try:
        connection.request(method, path, body=body,
                           headers={"Content-Type": "application/octet-stream"} if body is not None else {})
        response = connection.getresponse()
        first = time.perf_counter() - start
        data = response.read()
        return response.status, data, time.perf_counter() - start, first
    finally:
        connection.close()


def idle_probes(host, args, events):
    """After the load: --idle-cycles times, stay idle for --idle-cycle-s, then GET /hello on new
    connections (5 s timeout each) until one succeeds or --idle-probe-max-s passes. The time to
    the first success is how long the board took to become reachable again after idling in
    power save (host ARP, AP power-save buffering, the board's TIM/beacon wake)."""
    probes = []
    for cycle in range(args.idle_cycles):
        time.sleep(args.idle_cycle_s)
        if getattr(args, "idle_arp_flush", False):
            # forget the board's address, so this probe needs an ARP request: a broadcast, which the AP holds for the
            # DTIM beacon while the board is in power save (the board must wake for DTIM and receive it)
            subprocess.run(["sudo", "-n", "ip", "neigh", "del", host, "dev", args.interface], capture_output=True)
        wall, start, attempts, ok, errors = time.time(), time.monotonic(), 0, False, []
        while time.monotonic() - start < args.idle_probe_max_s:
            attempts += 1
            try:
                status, data, _, _ = request(host, "GET", "/hello", timeout=5)
                if status == 200 and data.startswith(b"hello"):
                    ok = True
                    break
                errors.append(f"status {status}")
            except Exception as exc:  # noqa: BLE001 - every failure mode counts as unreachable
                errors.append(type(exc).__name__)
                time.sleep(0.2)
        seconds = round(time.monotonic() - start, 2)
        probes.append({"cycle": cycle + 1, "ok": ok, "seconds": seconds, "attempts": attempts, "errors": errors,
                       "wall_start": round(wall, 3)})
        events.append((time.monotonic(), f"idle probe {cycle + 1} {'ok' if ok else 'lost'} {seconds}s"))
    return probes


def percentiles(values):
    if not values:
        return {}
    ordered = sorted(values)

    def at(q):
        return ordered[min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))]
    return {"n": len(ordered), "min_ms": round(ordered[0] * 1e3, 2), "p50_ms": round(at(0.5) * 1e3, 2),
            "p90_ms": round(at(0.9) * 1e3, 2), "p99_ms": round(at(0.99) * 1e3, 2),
            "max_ms": round(ordered[-1] * 1e3, 2), "mean_ms": round(statistics.fmean(ordered) * 1e3, 2)}


def stats_request(host, record, when):
    errors = record.setdefault("stats_requests", {}).setdefault(when, {"errors": []})["errors"]
    for _ in range(3):
        try:
            status, _, seconds, _ = request(host, "GET", "/stats", timeout=8)
            record["stats_requests"][when].update(status=status, seconds=round(seconds, 3))
            return
        except (OSError, http.client.HTTPException) as exc:
            errors.append(f"{type(exc).__name__}: {exc}")


def run_load(host, args, events):
    results = {}
    # /hello: the counter must count up from 1 with no gaps (each request reaches the handler once).
    ok, failures, latencies, last, gaps = 0, [], [], 0, 0
    for i in range(args.hello):
        try:
            status, data, seconds, _ = request(host, "GET", "/hello")
            match = re.fullmatch(rb"hello from esp32(?:c3|s3) n=(\d+)\n", data)
            if status == 200 and match and int(match[1]) > last:
                ok += 1
                latencies.append(seconds)
                gaps += int(match[1]) != last + 1
                last = int(match[1])
            else:
                failures.append({"i": i, "status": status, "body": data[:80].decode(errors="replace")})
        except (OSError, http.client.HTTPException) as exc:
            failures.append({"i": i, "error": f"{type(exc).__name__}: {exc}"})
            events.append((time.monotonic(), f"hello {i} {type(exc).__name__}"))
    results["hello"] = {"requests": args.hello, "ok": ok, "counter_gaps": gaps, "failures": failures[:20],
                        "failure_count": len(failures), "latency": percentiles(latencies)}

    kb = args.blob_kb
    expected = blob_bytes(kb * 1024)
    ok, failures, rates, seconds_all, firsts = 0, [], [], [], []
    for i in range(args.blob):
        try:
            status, data, seconds, first = request(host, "GET", f"/blob?kb={kb}", timeout=60)
            if status == 200 and data == expected:
                ok += 1
                rates.append(len(data) / seconds)
                seconds_all.append(seconds)
                firsts.append(first)
            else:
                bad = next((j for j, (a, b) in enumerate(zip(data, expected)) if a != b), None)
                failures.append({"i": i, "status": status, "length": len(data), "first_mismatch": bad})
        except (OSError, http.client.HTTPException) as exc:
            failures.append({"i": i, "error": f"{type(exc).__name__}: {exc}"})
            events.append((time.monotonic(), f"blob {i} {type(exc).__name__}"))
    results["blob"] = {"requests": args.blob, "kb": kb, "ok": ok, "failures": failures[:20],
                       "failure_count": len(failures), "latency": percentiles(seconds_all),
                       "ttfb": percentiles(firsts),
                       "throughput_kib_s": {"mean": round(statistics.fmean(rates) / 1024, 1) if rates else None,
                                            "min": round(min(rates) / 1024, 1) if rates else None,
                                            "max": round(max(rates) / 1024, 1) if rates else None,
                                            "median": round(statistics.median(rates) / 1024, 1) if rates else None}}

    rng = random.Random(args.seed)
    ok, failures, latencies = 0, [], []
    for i in range(args.echo):
        body = rng.randbytes(args.echo_bytes)
        try:
            status, data, seconds, _ = request(host, "POST", "/echo", body=body)
            if status == 200 and data == body:
                ok += 1
                latencies.append(seconds)
            else:
                failures.append({"i": i, "status": status, "length": len(data)})
        except (OSError, http.client.HTTPException) as exc:
            failures.append({"i": i, "error": f"{type(exc).__name__}: {exc}"})
            events.append((time.monotonic(), f"echo {i} {type(exc).__name__}"))
    results["echo"] = {"requests": args.echo, "bytes": args.echo_bytes, "ok": ok, "failures": failures[:20],
                       "failure_count": len(failures), "latency": percentiles(latencies)}

    # /delay (http-softap): the reply comes after the host station has dozed off again, so it
    # goes through the board's power-save buffering. The overhead is the latency beyond the delay.
    ok, failures, overheads = 0, [], []
    for i in range(args.delay):
        ms = args.delay_ms[i % len(args.delay_ms)]
        try:
            status, data, seconds, _ = request(host, "GET", f"/delay?ms={ms}")
            if status == 200 and data == f"delayed {ms}\n".encode():
                ok += 1
                overheads.append(seconds - ms / 1000)
            else:
                failures.append({"i": i, "status": status, "body": data[:80].decode(errors="replace")})
        except (OSError, http.client.HTTPException) as exc:
            failures.append({"i": i, "error": f"{type(exc).__name__}: {exc}"})
            events.append((time.monotonic(), f"delay {i} {type(exc).__name__}"))
        if args.delay_gap_ms:
            time.sleep(args.delay_gap_ms / 1000)
    results["delay"] = {"requests": args.delay, "ms": args.delay_ms, "ok": ok, "failures": failures[:20],
                        "failure_count": len(failures), "overhead": percentiles(overheads)}
    return results


# --- soak ------------------------------------------------------------------------------------

def soak_windows(requests, lines, outages, t0, args):
    """Per-window statistics of a soak: requests, latency, throughput, board events, heap."""
    windows = []
    span = args.soak_min * 60
    width = args.window_s
    for start in range(0, int(span + 0.999), width):
        end = start + width
        inside = [r for r in requests if start <= r["t"] < end]
        window = {"start_s": start, "end_s": min(end, span)}
        for kind in ("hello", "blob", "echo"):
            items = [r for r in inside if r["kind"] == kind]
            good = [r for r in items if r["ok"]]
            entry = {"ok": len(good), "errors": len(items) - len(good), "latency": percentiles([r["s"] for r in good])}
            if kind == "blob" and good:
                rates = [r["bytes"] / r["s"] / 1024 for r in good]
                entry["kib_s_median"] = round(statistics.median(rates), 1)
                entry["kib_s_min"] = round(min(rates), 1)
            window[kind] = entry
        window["goodput_kib_s"] = round(sum(r.get("bytes", 0) for r in inside if r["ok"]) / 1024
                                        / max(1e-3, min(end, span) - start), 1)
        window["unexpected_errors"] = sum(1 for r in inside if not r["ok"] and not r.get("outage"))
        events = [(t - t0, l) for t, l in lines if start <= t - t0 < end]
        window["board_events"] = [f"{t:.1f} {l}" for t, l in events
                                  if re.match(r"APP (disconnected|connected|ip=|sta (joined|left)|lease)", l)]
        status = [l for _, l in events if l.startswith("APP status ")]
        if status:
            fields = dict(f.split("=", 1) for f in status[-1].split() if "=" in f)
            window["heap"], window["min_heap"] = fields.get("heap"), fields.get("min_heap")
        window["outage"] = any(o["down_s"] < end and (o.get("recovered_s") or span) >= start for o in outages)
        windows.append(window)
    return windows


def run_soak(host_fn, args, serial_log, restart):
    """A time-based load (--soak-min) with injected restarts (--restart-at, --restart-down-s).

    Cycles 5 x /hello, 1 x /blob?kb=--soak-blob-kb and 5 x /echo, every byte verified, until the
    time is up. At each --restart-at minute the host side is taken away for --restart-down-s
    seconds by restart("down") / restart("up") in a thread (the rig AP in station mode, the
    host station in SoftAP mode) while the load keeps running. Requests that fail between a
    restart's start and the first success after it count against that outage; any other
    failure is unexpected.
    """
    t0 = time.monotonic()
    span = args.soak_min * 60
    expected_blob = blob_bytes(args.soak_blob_kb * 1024)
    rng = random.Random(args.seed)
    requests, outages, threads = [], [], []
    pending = sorted(args.restart_at)
    last_hello, counter_regressions = 0, 0

    def inject(outage):
        restart("down")
        outage["down_done_s"] = round(time.monotonic() - t0, 2)
        time.sleep(args.restart_down_s)
        outage["up_begin_s"] = round(time.monotonic() - t0, 2)
        restart("up")
        outage["up_done_s"] = round(time.monotonic() - t0, 2)

    cycle = ["hello"] * 5 + ["blob"] + ["echo"] * 5
    position = 0
    while time.monotonic() - t0 < span:
        now = time.monotonic() - t0
        if pending and now >= pending[0] * 60:
            pending.pop(0)
            outage = {"down_s": round(now, 3)}
            outages.append(outage)
            thread = threading.Thread(target=inject, args=(outage,), daemon=True)
            thread.start()
            threads.append(thread)
        kind = cycle[position % len(cycle)]
        position += 1
        host = host_fn()
        start = time.monotonic()
        entry = {"t": round(start - t0, 3), "kind": kind, "ok": False}
        try:
            if kind == "hello":
                status, data, seconds, _ = request(host, "GET", "/hello", timeout=10)
                match = re.fullmatch(rb"hello from esp32(?:c3|s3) n=(\d+)\n", data)
                entry["ok"] = status == 200 and bool(match)
                if match:
                    counter_regressions += int(match[1]) <= last_hello
                    last_hello = int(match[1])
            elif kind == "blob":
                status, data, seconds, _ = request(host, "GET", f"/blob?kb={args.soak_blob_kb}", timeout=30)
                entry["ok"] = status == 200 and data == expected_blob
                entry["bytes"] = len(data)
            else:
                body = rng.randbytes(args.echo_bytes)
                status, data, seconds, _ = request(host, "POST", "/echo", body=body, timeout=10)
                entry["ok"] = status == 200 and data == body
                entry["bytes"] = len(data) + len(body)
            entry["s"] = round(seconds, 4)
            if not entry["ok"]:
                entry["error"] = f"status {status} length {len(data)}"
        except (OSError, http.client.HTTPException) as exc:
            entry["s"] = round(time.monotonic() - start, 4)
            entry["error"] = f"{type(exc).__name__}: {exc}"[:160]
        requests.append(entry)
        if not entry["ok"]:
            time.sleep(0.5)
    for thread in threads:
        thread.join(120)
    # Attribute failures to outages: from the restart until the first success after it.
    for outage in outages:
        # A request still in flight when the restart began counts against it too.
        after = [r for r in requests if r["t"] + r["s"] >= outage["down_s"]]
        first_ok = next((r for r in after if r["ok"] and r["t"] >= outage.get("up_done_s", 1e9)), None)
        outage["recovered_s"] = round(first_ok["t"] + first_ok["s"], 2) if first_ok else None
        limit = outage["recovered_s"] if first_ok else 1e9
        failed = [r for r in after if not r["ok"] and r["t"] < limit]
        for r in failed:
            r["outage"] = True
        outage["failed_requests"] = len(failed)
        if outage.get("up_done_s") is not None and first_ok:
            outage["recovery_after_up_s"] = round(outage["recovered_s"] - outage["up_done_s"], 2)
        board = [(t - t0, l) for t, l in serial_log.lines if t - t0 >= outage["down_s"] - 0.001]
        for key, pattern in (("board_disconnect_s", r"APP (disconnected|sta left)"),
                             ("board_connect_s", r"APP (connected|sta joined)"),
                             ("board_ip_s", r"APP (ip=|lease )")):
            hit = next((t for t, l in board if re.match(pattern, l)), None)
            outage[key] = round(hit, 2) if hit is not None else None
    good = [r for r in requests if r["ok"]]
    summary = {
        "minutes": args.soak_min, "window_s": args.window_s, "blob_kb": args.soak_blob_kb,
        "requests": len(requests), "ok": len(good),
        "unexpected_errors": sum(1 for r in requests if not r["ok"] and not r.get("outage")),
        "outage_errors": sum(1 for r in requests if r.get("outage")),
        "hello_counter_regressions": counter_regressions,
        "hello": percentiles([r["s"] for r in good if r["kind"] == "hello"]),
        "echo": percentiles([r["s"] for r in good if r["kind"] == "echo"]),
        "blob_kib_s_median": round(statistics.median(r["bytes"] / r["s"] / 1024 for r in good if r["kind"] == "blob"), 1)
        if any(r["kind"] == "blob" for r in good) else None,
        "outages": outages,
        "error_samples": [r for r in requests if not r["ok"] and not r.get("outage")][:30],
    }
    summary["windows"] = soak_windows(requests, list(serial_log.lines), outages, t0, args)
    return summary, requests


# --- PHY phases (--phy-*; apps/coex-station built with CONFIG_APP_PHY_HOOKS) ---------------------

# Channels a PHY sweep may use. 11 is reserved; 12-13 are never used either.
PHY_CHANNELS = tuple(range(1, 11))
# The rig boards' TX power cap; the app refuses anything above it too.
PHY_TX_POWER_RANGE = (2, 10)


def get_json(host, path, timeout=8, tries=3):
    """GET a JSON endpoint of the board, or None."""
    for _ in range(tries):
        try:
            status, data, _, _ = request(host, "GET", path, timeout=timeout)
            if status == 200:
                return json.loads(data)
        except (OSError, http.client.HTTPException, ValueError):
            time.sleep(0.5)
    return None


def signal_fields(dump):
    """The AP's view of the board's frames: signal (recent average), signal avg, last ack signal (dBm)."""
    fields = {}
    for key in ("signal", "signal avg", "last ack signal"):
        match = re.search(rf"^\s*{key}:\s*(-?\d+)", dump, re.M)
        if match:
            fields[key.replace(" ", "_")] = int(match[1])
    return fields


def phase(record, name, **extra):
    """Append a phase with wall-clock bounds (for the $BUILD_HOST listener join); returns the dict to finish."""
    item = {"name": name, "wall_start": round(time.time(), 3)} | extra
    record.setdefault("phases", []).append(item)
    return item


def end_phase(item):
    item["wall_end"] = round(time.time(), 3)


def sampled_traffic(host, args, hellos, blobs, kb):
    """hellos x /hello then blobs x /blob, sampling the AP's station dump every 0.5 s meanwhile.
    Returns (AP-side signal samples, hello oks, blob KiB/s list, failures)."""
    samples, stop = [], threading.Event()

    def sampler():
        while not stop.wait(0.5):
            fields = signal_fields(station_dump(args.interface))
            if fields:
                samples.append(fields)
    thread = threading.Thread(target=sampler, daemon=True)
    thread.start()
    ok, rates, failures = 0, [], 0
    expected = blob_bytes(kb * 1024)
    try:
        for _ in range(hellos):
            try:
                status, data, _, _ = request(host, "GET", "/hello", timeout=10)
                good = status == 200 and data.startswith(b"hello")
            except (OSError, http.client.HTTPException):
                good = False
            ok += good
            failures += not good
        for _ in range(blobs):
            try:
                status, data, seconds, _ = request(host, "GET", f"/blob?kb={kb}", timeout=60)
                if status == 200 and data == expected:
                    rates.append(len(data) / seconds / 1024)
                else:
                    failures += 1
            except (OSError, http.client.HTTPException):
                failures += 1
    finally:
        stop.set()
        thread.join(2)
    return samples, ok, rates, failures


def summarize_signal(samples):
    out = {}
    for key in ("signal", "signal_avg", "last_ack_signal"):
        values = [s[key] for s in samples if key in s]
        if values:
            out[key] = {"n": len(values), "median": statistics.median(values), "min": min(values), "max": max(values)}
    return out


def phy_txpower(host, args, record):
    """--phy-txpower: per step, cap the board's TX power (/txpower?dbm=N), then short traffic while
    sampling the AP-side signal of the board's frames; the board's RSSI of the AP rides along."""
    steps = []
    for dbm in args.phy_txpower:
        item = phase(record, f"txpower-{dbm}", dbm=dbm)
        reply = get_json(host, f"/txpower?dbm={dbm}")
        time.sleep(1)
        samples, ok, rates, failures = sampled_traffic(host, args, args.phy_txpower_hello, args.phy_txpower_blob,
                                                       args.phy_blob_kb)
        after = get_json(host, "/phy")
        end_phase(item)
        steps.append({"dbm": dbm, "readback_qdbm": reply.get("tx_power_qdbm") if reply else None,
                      "board_rssi": (after or {}).get("rssi"), "hello_ok": ok, "failures": failures,
                      "blob_kib_s": [round(r, 1) for r in rates],
                      "blob_kib_s_median": round(statistics.median(rates), 1) if rates else None,
                      "ap_signal": summarize_signal(samples), "ap_samples": len(samples)})
    # Back to the image's cap for whatever follows.
    reply = get_json(host, f"/txpower?dbm={PHY_TX_POWER_RANGE[1]}")
    return {"steps": steps, "restored_qdbm": reply.get("tx_power_qdbm") if reply else None}


def ap_to_channel(args, profile, channel, log):
    """Move the rig AP (same profile, BSSID and security) to CHANNEL; returns the host time it was up."""
    if channel not in PHY_CHANNELS:
        raise RigError(f"channel {channel} is not allowed (never 11)")
    run("nmcli", "connection", "modify", profile, "802-11-wireless.channel", str(channel), log=log)
    try:
        run("nmcli", "--wait", "30", "connection", "up", profile, log=log)
    except subprocess.CalledProcessError as exc:
        raise RigError(f"AP did not come up on channel {channel}: {exc}") from exc
    up = time.monotonic()
    if args.ap_tx_power is not None:
        phy = os.path.basename(os.path.realpath(f"/sys/class/net/{args.interface}/phy80211"))
        run("sudo", "-n", "iw", "phy", phy, "set", "txpower", "fixed", str(args.ap_tx_power * 100), log=log, check=False)
    info = output("iw", "dev", args.interface, "info")
    if not re.search(rf"(?m)^\s*channel {channel} \(", info):
        raise RigError(f"AP is not on channel {channel}:\n{info}")
    reported = next((float(l.split()[1]) for l in info.splitlines() if l.strip().startswith("txpower")), None)
    if args.ap_tx_power is not None and (reported is None or abs(reported - args.ap_tx_power) > 0.5):
        raise RigError(f"AP reports txpower {reported} dBm on channel {channel}")
    return up


def wait_reachable(host_fn, timeout):
    """Seconds until GET /hello succeeds (new connection each try), or None."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            status, data, _, _ = request(host_fn(), "GET", "/hello", timeout=3)
            if status == 200:
                return round(time.monotonic() - start, 2)
        except (OSError, http.client.HTTPException):
            time.sleep(0.3)
    return None


def latest_ip(serial_log, default):
    for _, line in reversed(serial_log.lines):
        match = re.match(r"APP (?:ip|status \S+ ip)=(\d+\.\d+\.\d+\.\d+)", line)
        if match and match[1] != "0.0.0.0":
            return match[1]
    return default


def phy_channels(host, args, record, serial_log, profile, log):
    """--phy-channels: move the AP to each channel in turn (then back to --channel); the board's
    station must find it again. Time AP up -> board connected / IP (board's serial line, host clock)
    -> reachable, then throughput and both RSSI views on that channel."""
    steps = []
    plan = list(args.phy_channels)
    if plan[-1] != args.channel:
        plan.append(args.channel)
    for channel in plan:
        item = phase(record, f"channel-{channel}", channel=channel)
        mark = len(serial_log.lines)
        t_down = time.monotonic()
        up = ap_to_channel(args, profile, channel, log)
        step = {"channel": channel, "ap_restart_s": round(up - t_down, 2)}
        connected = serial_log.wait_for(rf"^APP connected .*channel={channel} ", args.phy_rejoin_timeout, mark)
        if connected:
            step["board_connected_s"] = round(serial_log.lines[connected[0]][0] - up, 2)
            got = serial_log.wait_for(r"^APP ip=", max(1, args.phy_rejoin_timeout - (time.monotonic() - up)), connected[0])
            step["board_ip_s"] = round(serial_log.lines[got[0]][0] - up, 2) if got else None
        else:
            step["board_connected_s"] = None
        reach = wait_reachable(lambda: latest_ip(serial_log, host), args.phy_rejoin_timeout)
        step["reachable_s"] = round(time.monotonic() - up, 2) if reach is not None else None
        if reach is not None:
            samples, ok, rates, failures = sampled_traffic(latest_ip(serial_log, host), args, 10, args.phy_channel_blob,
                                                           args.phy_blob_kb)
            board = get_json(latest_ip(serial_log, host), "/phy")
            step |= {"hello_ok": ok, "failures": failures, "blob_kib_s": [round(r, 1) for r in rates],
                     "blob_kib_s_median": round(statistics.median(rates), 1) if rates else None,
                     "ap_signal": summarize_signal(samples), "board_rssi": (board or {}).get("rssi"),
                     "board_channel": (board or {}).get("channel"), "board_bandwidth": (board or {}).get("bandwidth")}
        step["disconnect_lines"] = [l for _, l in serial_log.lines[mark:] if l.startswith("APP disconnected")][:5]
        end_phase(item)
        steps.append(step)
    return {"plan": plan, "steps": steps}


def phy_boot_line(line):
    match = re.match(r"^APP phyboot (\{.*\})\s*$", line)
    if match:
        try:
            return json.loads(match[1])
        except ValueError:
            return None
    return None


def phy_boots(host, args, record, serial_log, directory):
    """--phy-boots: chip resets (USB-JTAG RTS, or /reboot with --phy-boot-reset soft), each to Wi-Fi
    ready. Per boot: the calibration mode asked for (full: the app erases the stored calibration
    first; partial: it keeps it), host reset -> APP ip line, the board's own boot marks (APP
    phyboot), the stored calibration (GET /phycal into cal-<k>.bin), and the phy_init log."""
    boots = []
    serial_log.max_reopens = 5 + 3 * args.phy_boots
    current = host
    for k in range(1, args.phy_boots + 1):
        mode = {"full": "full", "partial": "partial"}.get(args.phy_boot_cal) or ("full" if k % 2 else "partial")
        boot = {"boot": k, "cal_requested": mode}
        item = phase(record, f"boot-{k}", cal=mode)
        if get_json(current, f"/phy?next={mode}") is None:
            boot["error"] = "could not set the calibration mode"
        mark = len(serial_log.lines)
        if args.phy_boot_reset == "hard":
            t_reset = serial_log.hard_reset()
        else:
            t_reset = time.monotonic()
            try:
                request(current, "GET", "/reboot", timeout=5)
            except (OSError, http.client.HTTPException):
                pass
        if t_reset is None:
            boot["error"] = "reset not delivered (serial handle)"
            end_phase(item)
            boots.append(boot)
            continue
        found = serial_log.wait_for(r"^APP ip=(\d+\.\d+\.\d+\.\d+)", args.ip_timeout, mark)
        if not found:
            boot["error"] = f"no IP within {args.ip_timeout} s"
            end_phase(item)
            boots.append(boot)
            continue
        current = found[1][1]
        boot["host_reset_to_ip_s"] = round(serial_log.lines[found[0]][0] - t_reset, 2)
        # The app prints the IP line before it starts the HTTP server: fetching /phycal right away
        # was refused now and then (ab1).
        serial_log.wait_for(r"^APP http ready", 5, found[0])
        lines = [l for _, l in serial_log.lines[mark:found[0] + 1]]
        boot["app_boots_seen"] = sum(l.startswith("APP boot ") for l in lines)
        boot["rom_banners_seen"] = sum(l.startswith("ESP-ROM:") for l in lines)
        boot["phy_log"] = [l for l in lines if "phy" in l.lower() and not l.startswith("APP ")][:10]
        info = next((phy_boot_line(l) for l in reversed(lines) if l.startswith("APP phyboot ")), None)
        if info is None:
            info = get_json(current, "/phy")
        boot["board"] = info
        cal = next((l for l in reversed(lines) if l.startswith("APP phycal ")), None)
        boot["cal"] = dict(f.split("=", 1) for f in cal.split()[2:] if "=" in f) if cal else {}
        try:
            status, blob, _, _ = request(current, "GET", "/phycal", timeout=8)
        except (OSError, http.client.HTTPException) as exc:
            status, blob = None, b""
            boot["cal"]["fetch_error"] = type(exc).__name__
        if status == 200:
            (directory / f"cal-{k}.bin").write_bytes(blob)
            boot["cal"]["bytes"] = len(blob)
            boot["cal"]["sha256"] = hashlib.sha256(blob).hexdigest()[:16]
        reach = wait_reachable(lambda: current, 30)
        boot["reachable_after_ip_s"] = reach
        if reach is not None and args.phy_boot_traffic:
            # The AP-side signal of this boot's frames (one calibration per boot).
            samples, ok, rates, failures = sampled_traffic(current, args, args.phy_boot_traffic, 1, 64)
            boot["ap_signal"] = summarize_signal(samples)
            boot["traffic_failures"] = failures
        end_phase(item)
        boots.append(boot)
    # Leave the board on full calibration (the default) for whatever runs next.
    get_json(current, "/phy?next=full")
    return {"boots": boots, "reset": args.phy_boot_reset, "final_ip": current}


def phy_errors(phy):
    """Failures the PHY phases count against the run's outcome."""
    errors = 0
    for step in phy.get("txpower", {}).get("steps", []):
        errors += step["failures"] + (step["readback_qdbm"] != step["dbm"] * 4)
    for step in phy.get("channels", {}).get("steps", []):
        errors += step.get("reachable_s") is None or step.get("failures", 0) > 0
    for boot in phy.get("boots", {}).get("boots", []):
        errors += "error" in boot or boot.get("reachable_after_ip_s") is None
    return errors


def one_run(args, security, round_index, name, image, directory, station=None, ap_profile=None):
    """Flash one image and run the load. Returns the run record (never raises a firmware failure)."""
    directory.mkdir(parents=True)
    record = {"security": security, "round": round_index, "image": name,
              "sha256": hashlib.sha256(image.read_bytes()).hexdigest(), "started_utc": datetime.now(timezone.utc).isoformat()}
    timings = record["seconds"] = {}
    t0 = time.monotonic()
    # Start each image from empty NVS so neither image reads Wi-Fi state the other wrote.
    esptool(args.port, directory / "flash.log", "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    esptool(args.port, directory / "flash.log", "--after", "watchdog-reset", "write-flash", "0x10000", str(image))
    timings["flash"] = round(time.monotonic() - t0, 1)
    serial_log = SerialLog(args.port, directory / "serial.log")
    serial_log.start()
    capture = None
    if args.pcap:
        # The host's own side of the link (ARP, DHCP, TCP handshakes): which side stops answering.
        capture = subprocess.Popen(["sudo", "-n", "tcpdump", "-i", args.interface, "-U", "-s", "128", "-w",
                                    str(directory / "host.pcap"), args.pcap],
                                   stdout=subprocess.DEVNULL, stderr=(directory / "tcpdump.log").open("w"))
    air = None
    if args.sniffer:
        # Every frame to or from the rig AP's BSSID on a monitor interface (beacons with their TIM,
        # the board's PS-Poll and null frames, buffered data): which side of power save fails.
        air = subprocess.Popen(["sudo", "-n", "tcpdump", "-i", args.sniffer, "-U", "-s", "512", "-w",
                                str(directory / "air.pcap"), f"wlan host {args.bssid}"],
                               stdout=subprocess.DEVNULL, stderr=(directory / "air-tcpdump.log").open("w"))
    sampler_stop = threading.Event()

    def sample_ap_ps():
        """The AP's power-save view of the board every --ap-sample-s: mac80211's PS_STA flag and
        its count of frames buffered for the board (debugfs, sudo -n), plus station counters."""
        with (directory / "ap-ps.jsonl").open("w") as stream:
            while not sampler_stop.wait(args.ap_sample_s):
                dump = station_dump(args.interface)
                mac = re.search(r"^Station (\S+)", dump, re.M)
                row = {"wall": round(time.time(), 3), "t": round(time.monotonic() - t0, 2)}
                if mac:
                    row |= station_counters(dump)
                    inactive = re.search(r"inactive time:\s*(\d+)", dump)
                    row["inactive_ms"] = int(inactive[1]) if inactive else None
                    base = f"/sys/kernel/debug/ieee80211/*/netdev:{args.interface}/stations/{mac[1]}"
                    result = subprocess.run(["sudo", "-n", "sh", "-c", f"cat {base}/flags; echo ==; "
                                             f"cat {base}/num_ps_buf_frames"], capture_output=True, text=True)
                    flags, _, buffered = result.stdout.partition("==")
                    row["flags"] = flags.split()
                    row["ps_sta"] = "PS_STA" in row["flags"]
                    # One line per AC ("AC0: n"), or a single number on older kernels.
                    counts = [int(n) for n in re.findall(r"(?:^|:)\s*(\d+)\s*$", buffered, re.M)]
                    row["ps_buf"] = sum(counts) if counts else None
                stream.write(json.dumps(row) + "\n")
                stream.flush()
    ap_sampler = threading.Thread(target=sample_ap_ps, daemon=True)
    if args.ap_sample_s:
        ap_sampler.start()

    def sample_station():
        """The host's view of the link every 5 s: inactive time, retries and failures show a deaf peer."""
        with (directory / "stations.jsonl").open("w") as stream:
            while not sampler_stop.wait(5):
                fields = station_counters(station_dump(args.interface))
                inactive = re.search(r"inactive time:\s*(\d+)", station_dump(args.interface))
                fields["inactive_ms"] = int(inactive[1]) if inactive else None
                stream.write(json.dumps({"t": round(time.monotonic() - t0, 1)} | fields) + "\n")
                stream.flush()
    sampler = threading.Thread(target=sample_station, daemon=True)
    if args.soak_min:
        sampler.start()
    events = []
    try:
        t1 = time.monotonic()
        if station:
            found = serial_log.wait_for(r"^APP softap ready bssid=(\S+) .*authmode=(\d+)", args.ip_timeout)
            if not found:
                record["outcome"] = "no_softap"
                record["detail"] = f"no SoftAP within {args.ip_timeout} s" + (f" ({serial_log.error})" if serial_log.error else "")
                return record
            bssid = found[1][1]
            record["board_bssid"], record["authmode"] = bssid, int(found[1][2])
            timings["to_ap"] = round(serial_log.lines[found[0]][0] - t1, 2)
            joined = station.up(bssid)
            if not joined:
                record["outcome"] = "no_join"
                record["detail"] = "the host station never joined the board's SoftAP"
                return record
            timings["to_join"], record["host_ip"], gateway, record["join_attempts"] = joined
            host = gateway or "192.168.4.1"
            record["board_ip"] = host
            timings["to_ip"] = round(time.monotonic() - t1, 2)
            record["power_save"] = output("iw", "dev", args.interface, "get", "power_save")
        else:
            pattern, found, index = r"^APP (?:ip|status \S+ ip)=(\d+\.\d+\.\d+\.\d+)", None, 0
            deadline = time.monotonic() + args.ip_timeout
            while time.monotonic() < deadline:
                found = serial_log.wait_for(pattern, deadline - time.monotonic(), index)
                if not found or found[1][1] != "0.0.0.0":
                    break
                index, found = found[0] + 1, None
            if not found:
                record["outcome"] = "no_ip"
                record["detail"] = f"no IP within {args.ip_timeout} s" + (f" ({serial_log.error})" if serial_log.error else "")
                return record
            index, match = found
            host = match[1]
            record["board_ip"] = host
            timings["to_ip"] = round(serial_log.lines[index][0] - t1, 2)
            boot = re.search(r"uptime_ms=(\d+)", serial_log.lines[index][1])
            record["ip_uptime_ms"] = int(boot[1]) if boot else None
        if not serial_log.wait_for(r"^APP http ready", 10, 0):
            record["outcome"] = "no_http"
            return record
        if not station:
            connected = serial_log.wait_for(r"^APP connected .*authmode=(\d+)", 1, 0)
            record["authmode"] = int(connected[1][1]) if connected else None
        before = station_dump(args.interface)
        mac = re.search(r"^Station (\S+)", before, re.M)
        if mac:
            (directory / "driver-before.txt").write_text(driver_stats(args.interface, mac[1]))
        if args.stats == "both":
            stats_request(host, record, "before")
        if args.idle_before:
            # A connected but idle window before the load: the board's own counters (APP ble
            # lines of apps/coex-station) then give an unloaded baseline in the same run.
            timings["idle_start"] = round(time.monotonic() - t0, 2)
            idle_phase = phase(record, "idle")
            time.sleep(args.idle_before)
            end_phase(idle_phase)
        t2 = time.monotonic()
        timings["load_start"] = round(t2 - t0, 2)
        load_phase = phase(record, "load")
        if args.soak_min:
            def host_fn():
                """The board's latest address: a reconnect may bring a new lease."""
                if station:
                    return host
                for _, line in reversed(serial_log.lines):
                    match = re.match(r"APP ip=(\d+\.\d+\.\d+\.\d+)", line)
                    if match:
                        return match[1]
                return host

            def restart(phase):
                if station:
                    if phase == "down":
                        station.down()
                    elif not station.up(record["board_bssid"]):
                        events.append((time.monotonic(), "station did not rejoin after restart"))
                else:
                    with (directory / "restart.log").open("a") as restart_log:
                        if phase == "down":
                            run("nmcli", "connection", "down", ap_profile, log=restart_log, check=False)
                        elif run("nmcli", "--wait", "30", "connection", "up", ap_profile, log=restart_log,
                                 check=False).returncode:
                            events.append((time.monotonic(), "AP did not come back after restart"))

            record["soak"], requests = run_soak(host_fn, args, serial_log, restart)
            with (directory / "requests.jsonl").open("w") as stream:
                for item in requests:
                    stream.write(json.dumps(item) + "\n")
        else:
            record["load"] = run_load(host, args, events)
        end_phase(load_phase)
        timings["load"] = round(time.monotonic() - t2, 1)
        timings["load_end"] = round(time.monotonic() - t0, 2)
        load_mark = len(serial_log.lines)
        if args.idle_cycles:
            record["idle_probes"] = idle_probes(host, args, events)
        if args.stats:
            stats_request(host, record, "after")
        after = station_dump(args.interface)
        if mac:
            (directory / "driver-after.txt").write_text(driver_stats(args.interface, mac[1]))
        record["station_before"] = station_counters(before)
        record["station_after"] = station_counters(after)
        (directory / "station-dump.txt").write_text(before + "\n---- after load ----\n" + after + "\n")
        # The next status line carries the board's own view (RSSI, reconnects, heap, counters).
        mark = len(serial_log.lines)
        status = serial_log.wait_for(r"^APP status (.*)$", 8, mark)
        if status:
            record["final_status"] = dict(f.split("=", 1) for f in status[1][1].split() if "=" in f)
        if args.phy_txpower or args.phy_channels or args.phy_boots:
            if mac:
                record["board_mac"] = mac[1].lower()
            phy = record["phy"] = {"before": get_json(host, "/phy")}
            if phy["before"] is None:
                raise RigError("the image has no /phy endpoint (build it with CONFIG_APP_PHY_HOOKS)")
            with (directory / "phy.log").open("a") as phy_log:
                if args.phy_txpower:
                    phy["txpower"] = phy_txpower(host, args, record)
                if args.phy_channels:
                    if station:
                        raise RigError("--phy-channels needs station mode (the rig card is the AP)")
                    phy["channels"] = phy_channels(host, args, record, serial_log, ap_profile, phy_log)
                    host = latest_ip(serial_log, host)
                if args.phy_boots:
                    phy["boots"] = phy_boots(host, args, record, serial_log, directory)
                    host = phy["boots"]["final_ip"]
            phy["errors"] = phy_errors(phy)
        if args.after_load_get:
            # e.g. "/teardown" (coex-station CONFIG_APP_COEX_TEARDOWN): one GET once the load is over.
            try:
                status, body, _, _ = request(host, "GET", args.after_load_get, timeout=10)
                record["after_load_get"] = {"path": args.after_load_get, "status": status, "ok": status == 200,
                                            "body": body.decode(errors="replace")[:200]}
                if status != 200:
                    events.append((time.monotonic(), f"GET {args.after_load_get} -> {status}"))
            except OSError as error:
                record["after_load_get"] = {"path": args.after_load_get, "ok": False, "error": str(error)}
                events.append((time.monotonic(), f"GET {args.after_load_get} failed: {error}"))
        if args.after_load_line:
            # e.g. "^PWR ": keep recording until the board's next periodic report covers the load.
            if not serial_log.wait_for(args.after_load_line, args.after_load_s, load_mark):
                events.append((time.monotonic(), f"no {args.after_load_line!r} line within {args.after_load_s} s"))
        if args.soak_min:
            soak = record["soak"]
            failures = soak["unexpected_errors"] + soak["hello_counter_regressions"] + sum(
                o.get("recovered_s") is None for o in soak["outages"])
        else:
            load = record["load"]
            failures = sum(load[k]["failure_count"] for k in ("hello", "blob", "echo", "delay"))
        failures += record.get("phy", {}).get("errors", 0)
        failures += not record.get("after_load_get", {}).get("ok", True)
        record["outcome"] = "passed" if failures == 0 else "failed"
        if serial_log.error:
            record["outcome"], record["detail"] = "failed", f"serial lost (board reset?): {serial_log.error}"
    finally:
        sampler_stop.set()
        if air:
            subprocess.run(["sudo", "-n", "kill", "-INT", str(air.pid)], check=False)
            try:
                air.wait(10)
            except subprocess.TimeoutExpired:
                air.kill()
        if capture:
            subprocess.run(["sudo", "-n", "kill", "-INT", str(capture.pid)], check=False)
            try:
                capture.wait(10)
            except subprocess.TimeoutExpired:
                capture.kill()
        mark = len(serial_log.lines)
        if station:
            # The host leaves with a deauthentication: the board must report it.
            t_leave = time.monotonic()
            station.down()
            left = serial_log.wait_for(r"^APP sta left .*reason=(\d+)", args.leave_timeout, mark)
            record["leave_reason"] = int(left[1][1]) if left else None
            record["leave_s"] = round(serial_log.lines[left[0]][0] - t_leave, 2) if left else None
        serial_log.stop.set()
        serial_log.join(5)
        lines = [line for _, line in serial_log.lines[:mark]]
        record["serial"] = {
            "disconnect_lines": [l for l in lines if l.startswith(("APP disconnected", "APP sta left"))],
            "connect_lines": [l for l in lines if l.startswith(("APP connected", "APP sta joined"))],
            "resets": sum(1 for l in lines if l.startswith("ESP-ROM:")),
            "serial_reopens": getattr(serial_log, "reopens", 0),
            "panics": [l for l in lines if "Guru Meditation" in l or "abort()" in l or "assert" in l.lower()],
        }
        board_counters = [(round(t - t0, 2), l) for t, l in serial_log.lines[:mark] if l.startswith("APP ble ")]
        if board_counters:
            record["serial"]["ble_lines"] = board_counters
        scans = [dict(f.split("=", 1) for f in l.split()[2:] if "=" in f) for l in lines if l.startswith("APP scan n=")]
        if scans:
            summary = record["serial"]["scans"] = {}
            for kind in ("active", "passive"):
                items = [x for x in scans if x.get("type") == kind]
                if items:
                    summary[kind] = {
                        "n": len(items), "errors": sum(x.get("err") != "0" for x in items),
                        "ms_median": statistics.median(int(x["ms"]) for x in items),
                        "ms_max": max(int(x["ms"]) for x in items),
                        "aps_median": statistics.median(int(x["aps"]) for x in items),
                        "self_missing": sum(x.get("self") == "0" for x in items),
                        "self_rssi_median": statistics.median(int(x["self_rssi"]) for x in items if x.get("self") != "0")
                        if any(x.get("self") != "0" for x in items) else None,
                    }
        record["events"] = [(round(t - t0, 2), e) for t, e in events]
        timings["total"] = round(time.monotonic() - t0, 1)
        (directory / "run.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", required=True, type=Path)
    parser.add_argument("--chip", default="esp32c3", choices=("esp32c3", "esp32s3"),
                        help="the board's chip; every image must be built for it")
    parser.add_argument("--interface", required=True)
    parser.add_argument("--channel", type=int, required=True)
    parser.add_argument("--ssid", required=True)
    parser.add_argument("--bssid", help="the rig AP's cloned BSSID (station mode)")
    parser.add_argument("--psk", default=os.environ.get("C3_AP_PSK"))
    parser.add_argument("--host-ip", default="10.42.0.1")
    parser.add_argument("--image", action="append", required=True,
                        help="NAME=PATH, in alternation order; {security} in PATH is replaced by the mode")
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--security", nargs="+", default=["wpa2"], choices=("wpa2", "sae"))
    parser.add_argument("--hello", type=int, default=200)
    parser.add_argument("--blob", type=int, default=20)
    parser.add_argument("--blob-kb", type=int, default=256)
    parser.add_argument("--echo", type=int, default=50)
    parser.add_argument("--echo-bytes", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=6)
    parser.add_argument("--delay", type=int, default=0, help="GET /delay requests (http-softap PS buffering)")
    parser.add_argument("--delay-ms", type=int, nargs="+", default=[150, 400, 750])
    parser.add_argument("--delay-gap-ms", type=int, default=300, help="idle time after each /delay request")
    parser.add_argument("--stats", choices=("both", "after"),
                        help="GET /stats (esp_wifi_statis_dump on serial) before and after, or only after, the load")
    parser.add_argument("--softap", action="store_true",
                        help="the board is the AP (apps/http-softap): the rig card joins it as a station; "
                             "--ssid is the board's SSID and --bssid is unused")
    parser.add_argument("--leave-timeout", type=float, default=5,
                        help="--softap: how long to wait for the board to report the host's deauthentication")
    parser.add_argument("--sta-powersave", choices=("default", "disable", "enable"), default="enable",
                        help="--softap: the host station's power save (enable exercises the board's PS buffering)")
    parser.add_argument("--soak-min", type=float, default=0,
                        help="run a time-based load for this many minutes instead of the fixed counts")
    parser.add_argument("--window-s", type=int, default=60, help="soak statistics window")
    parser.add_argument("--soak-blob-kb", type=int, default=64)
    parser.add_argument("--restart-at", type=float, nargs="*", default=[],
                        help="soak minutes at which to take the rig AP (or the host station) away")
    parser.add_argument("--restart-down-s", type=float, default=10)
    parser.add_argument("--pcap", metavar="FILTER",
                        help="tcpdump the rig interface into each run's host.pcap (sudo -n), e.g. "
                             "'arp or port 67 or port 68 or (tcp[tcpflags] & (tcp-syn|tcp-rst) != 0)'")
    parser.add_argument("--idle-before", type=float, default=0,
                        help="seconds to stay connected and idle before the load (a board-counter baseline)")
    parser.add_argument("--idle-cycles", type=int, default=0,
                        help="after the load: idle/wake probe cycles (time to reach the board after idling)")
    parser.add_argument("--idle-cycle-s", type=float, default=20)
    parser.add_argument("--idle-arp-flush", action="store_true",
                        help="before each idle probe, delete the host's neighbour entry for the board, so the probe "
                             "needs a broadcast ARP request (held by the AP for DTIM while the board dozes)")
    parser.add_argument("--idle-probe-max-s", type=float, default=90)
    parser.add_argument("--sniffer", metavar="IFACE",
                        help="a monitor interface on the rig channel: tcpdump every frame to or from the BSSID "
                             "into each run's air.pcap (sudo -n); receive only")
    parser.add_argument("--ap-sample-s", type=float, default=0,
                        help="sample the AP's power-save state for the board (debugfs PS_STA, num_ps_buf_frames, "
                             "station counters) into each run's ap-ps.jsonl")
    parser.add_argument("--after-load-line", metavar="REGEX",
                        help="after the load, wait for a serial line matching REGEX (e.g. '^PWR ' for "
                             "ps-station's periodic power report) before ending the run")
    parser.add_argument("--after-load-s", type=float, default=15)
    parser.add_argument("--after-load-get", metavar="PATH",
                        help="after the load (and before --after-load-line), GET PATH once, e.g. /teardown; "
                             "a non-200 reply or no reply fails the run")
    parser.add_argument("--ap-tx-power", default="rig", metavar="DBM|rig|none",
                        help="fix the AP card's radio power for the run (iw phy, restored to auto; the "
                             "run fails if iw does not report it back). Default 'rig': the rig's "
                             "ap_tx_power_dbm from $BOARDQ_HOME/rigs.json, found by --interface; an "
                             "interface that is no rig's fails unless a number or 'none' is given")
    phy = parser.add_argument_group(
        "PHY phases", "after the load, in this order; the image must be coex-station built with "
        "CONFIG_APP_PHY_HOOKS (targets/esp32s3/phy_ab/build.sh). Each phase's wall-clock bounds go to "
        "run.json 'phases' for the board-to-board listener (phy_listen.py join)")
    phy.add_argument("--phy-txpower", type=int, nargs="+", default=[], metavar="DBM",
                     help="cap the board's TX power at each DBM (2..10) in turn, with short traffic per step: "
                          "read-back, AP-side signal of the board's frames (iw station dump), board RSSI, KiB/s")
    phy.add_argument("--phy-txpower-hello", type=int, default=40)
    phy.add_argument("--phy-txpower-blob", type=int, default=3)
    phy.add_argument("--phy-channels", type=int, nargs="+", default=[], metavar="CH",
                     help="move the AP to each channel in turn (1..10; never 11), then back to --channel: "
                          "time to reassociate / IP / reachable, KiB/s and RSSI per channel")
    phy.add_argument("--phy-channel-blob", type=int, default=5)
    phy.add_argument("--phy-rejoin-timeout", type=float, default=60)
    phy.add_argument("--phy-blob-kb", type=int, default=256)
    phy.add_argument("--phy-boots", type=int, default=0, metavar="N",
                     help="N chip resets, each to Wi-Fi ready: boot marks, calibration result, phy_init log")
    phy.add_argument("--phy-boot-cal", choices=("alternate", "full", "partial"), default="alternate",
                     help="calibration per boot: full (stored data erased first), partial (from the stored "
                          "data), or alternate starting with full")
    phy.add_argument("--phy-boot-traffic", type=int, default=0, metavar="N",
                     help="after each boot, N x /hello + one 64 KiB blob while sampling the AP-side signal")
    phy.add_argument("--phy-boot-reset", choices=("hard", "soft"), default="hard",
                     help="hard: USB-Serial-JTAG chip reset (RTS); soft: GET /reboot (esp_restart)")
    parser.add_argument("--ip-timeout", type=int, default=60)
    parser.add_argument("--lock-timeout", type=int, default=0)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    global CHIP
    CHIP = args.chip
    if not args.psk:
        parser.error("set C3_AP_PSK or --psk")
    if not args.softap and not args.bssid:
        parser.error("--bssid is required unless --softap")
    args.bssid = (args.bssid or "").lower()
    if args.phy_channels:
        bad = [c for c in [*args.phy_channels, args.channel] if c not in PHY_CHANNELS]
        if bad:
            parser.error(f"--phy-channels and --channel must be 1..10 (11 is reserved): {bad}")
    if any(not PHY_TX_POWER_RANGE[0] <= d <= PHY_TX_POWER_RANGE[1] for d in args.phy_txpower):
        parser.error(f"--phy-txpower steps must be {PHY_TX_POWER_RANGE[0]}..{PHY_TX_POWER_RANGE[1]} dBm")
    args.ap_tx_power, args.ap_tx_power_source = resolve_ap_tx_power(args.ap_tx_power, args.interface)
    print(f"AP power: {args.ap_tx_power if args.ap_tx_power is not None else 'card default'} "
          f"({args.ap_tx_power_source})", flush=True)
    images = []
    for item in args.image:
        name, _, path = item.partition("=")
        for security in args.security:
            if not Path(path.format(security=security)).is_file():
                parser.error(f"no image {path.format(security=security)}")
            problem = image_mismatch(path.format(security=security), args.chip)
            if problem:
                parser.error(f"refusing to flash: {problem}")
        images.append((name, path))
    args.output.mkdir(parents=True)
    summary = {"started_utc": datetime.now(timezone.utc).isoformat(), "argv": sys.argv[1:], "runs": [],
               "images": {n: str(p) for n, p in images}}
    started = time.monotonic()
    with ExitStack() as stack, (args.output / "rig.log").open("a") as log:
        lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
        lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
        try:
            for security in args.security:
                with ExitStack() as ap_stack:
                    t = time.monotonic()
                    if args.softap:
                        station, profile = SoftapStation(ap_stack, args, security, log), None
                        info = output("iw", "dev", args.interface, "info")
                    else:
                        station = None
                        profile, info = start_ap(ap_stack, args, security, log)
                    if args.ap_tx_power is not None:
                        power, info = set_ap_tx_power(ap_stack, args, log)
                    else:
                        power = {"set_dbm": None, "source": args.ap_tx_power_source}
                    summary.setdefault("ap_tx_power", {})[security] = power
                    (args.output / f"ap-{security}.txt").write_text(info + "\n")
                    summary.setdefault("ap_start_seconds", {})[security] = round(time.monotonic() - t, 1)
                    for round_index in range(args.rounds):
                        for name, image in images:
                            directory = args.output / f"{security}-r{round_index + 1}-{name}"
                            print(f"{security} round {round_index + 1}: {name}", flush=True)
                            try:
                                record = one_run(args, security, round_index + 1, name,
                                                 Path(image.format(security=security)), directory, station, profile)
                            except RigError as exc:
                                record = {"security": security, "round": round_index + 1, "image": name,
                                          "outcome": "inconclusive", "detail": str(exc)}
                            summary["runs"].append({k: record.get(k) for k in
                                                    ("security", "round", "image", "outcome", "detail", "authmode",
                                                     "seconds", "board_ip")} | {"directory": directory.name})
                            print(f"  -> {record.get('outcome')} {record.get('seconds')}", flush=True)
        finally:
            summary["seconds"] = round(time.monotonic() - started, 1)
            (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    outcomes = {r["outcome"] for r in summary["runs"]}
    return 0 if outcomes == {"passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
