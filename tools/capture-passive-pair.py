# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# /// script
# requires-python = ">=3.10"
# dependencies = ["esptool==5.6.0", "pyserial==3.5"]
# ///
"""Capture paired ESP32-C3 or ESP32-S3 diagnostics with one isolated NetworkManager test AP."""

import argparse
from contextlib import ExitStack, closing
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import signal
import struct
import subprocess
import sys
import threading
import time

from pinned_python import reexec_uv_script

if __name__ == "__main__":
    reexec_uv_script(__file__)

import serial

import esp_image
import owe_pair
import security_ap

try:
    from live_activity import activity
except ImportError:  # trees without the lane dashboard (the public tree): keep the board lease only
    from contextlib import contextmanager

    @contextmanager
    def activity(kind, identity, task, phase):
        """Exclusive flock lease on local/activity/KIND/IDENTITY.lock; phase updates are dropped."""
        if not identity or Path(identity).name != identity or identity in (".", ".."):
            raise ValueError("activity identity must be a single filename component")
        directory = Path(__file__).resolve().parents[1] / "local/activity" / kind
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / f"{identity}.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield lambda phase, task=task: None


# Override with C3_AP_BSSID when another rig shares the air; the firmware must match.
BSSID = os.environ.get("C3_AP_BSSID", "02:43:33:50:52:01").lower()
STATUS_LINE = b"=== diagnostic finished without test errors ==="
PLATFORM_LINE = re.compile(rb"^prime: .*timer_check=pass")
SCAN_DECISIONS = re.compile(
    rb"^SCAN DECISIONS channel=(\d+) later_source=(\d+) later_fallback=(\d+) later_insert=(\d+)$"
)
HEAP_MEASUREMENT = re.compile(rb" internal_free=(\d+) internal_largest=(\d+)$")
DIAGNOSTIC_FAILURES = (b"CPU FAIL ", b"RAM FAIL ", b"FLASH READ FAIL ",
                       b"WIFI FAIL ", b"BSS ABI FAIL ", b"SCAN ABI FAIL ")


class RigError(RuntimeError):
    """The rig, not the firmware under test, failed: busy lock, AP, host join, flashing."""


def run(*args, log=None):
    return subprocess.run(args, check=True, stdout=log, stderr=log)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def set_ap_tx_power(stack, interface, dbm):
    """Fix the AP card's radio power (all of its interfaces) for this capture; restore auto on exit.

    Radio-level (iw phy), because ath9k_htc ignores the per-interface form. Some drivers ignore
    both (mt7921u reports a constant 3 dBm, rtw88_8814au reports the request but transmits
    unchanged; boardq.md "AP power"), so the reported value is recorded, not trusted."""
    phy = os.path.basename(os.path.realpath(f"/sys/class/net/{interface}/phy80211"))
    run("sudo", "iw", "phy", phy, "set", "txpower", "fixed", str(dbm * 100))
    stack.callback(run, "sudo", "iw", "phy", phy, "set", "txpower", "auto")
    info = output("iw", "dev", interface, "info")
    reported = next((float(line.split()[1]) for line in info.splitlines() if line.strip().startswith("txpower")), None)
    return {"set_dbm": dbm, "reported_dbm": reported, "phy": phy}


def lock(stack, name, timeout=0):
    """Hold an advisory lock for the stack's lifetime, waiting up to timeout seconds."""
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


# The rig board's chip (--chip). esptool refuses a board of another chip, and every image is
# checked against it (esp_image.mismatch) before anything is flashed.
CHIP = "esp32c3"


def flash(port, image, log):
    with log.open("w") as stream:
        try:
            run(sys.executable, "-m", "esptool", "--chip", CHIP, "--port", str(port),
                "--after", "watchdog-reset", "write-flash", "0x10000", str(image), log=stream)
        except subprocess.CalledProcessError as exc:
            raise RigError(f"flashing {image.name} failed, see {log}") from exc


APP_OFFSET = 0x10000


FLASH_SIZE_LINE = re.compile(r"^Detected flash size: (\S+)$", re.M)


def check_board_flash(port, flash_size, directory):
    """Refuse a board whose detected flash size is not the rig's (a different board on the port)."""
    log = directory / "flash-id.log"
    with log.open("w") as stream:
        try:
            run(sys.executable, "-m", "esptool", "--chip", CHIP, "--port", str(port), "--after", "no-reset",
                "flash-id", log=stream)
        except subprocess.CalledProcessError as exc:
            raise RigError(f"could not read the board's flash id, see {log}") from exc
    found = FLASH_SIZE_LINE.search(log.read_text())
    if not found or found[1] != flash_size:
        raise RigError(f"the board reports {found[1] if found else 'no'} flash size, the rig says {flash_size}; "
                       f"see {log}")


def check_images(parser, images, chip, flash_size):
    """Refuse, before the board is touched, any image built for another chip or more flash."""
    for image in images:
        problem = esp_image.mismatch(image, chip, flash_size)
        if problem:
            parser.error(f"refusing to flash: {problem}")


def check_app_partition(port, images, directory):
    """Refuse images the board's partition table cannot hold.

    Only the app is flashed, so the bootloader and partition table are whatever the
    board was last provisioned with. A board still carrying a vendor table (an OTA
    layout with a 1.25 MB app0) silently boot-loops on a larger image.
    """
    table = directory / "partition-table.bin"
    with (directory / "partition-check.log").open("w") as stream:
        try:
            run(sys.executable, "-m", "esptool", "--chip", CHIP, "--port", str(port), "--after", "no-reset",
                "read-flash", "0x8000", "0xc00", str(table), log=stream)
        except subprocess.CalledProcessError as exc:
            raise RigError(f"could not read the partition table, see {directory / 'partition-check.log'}") from exc
    data = table.read_bytes()
    size = None
    for entry in range(0, len(data), 32):
        magic, kind, _subtype, offset, length = struct.unpack_from("<HBBII", data, entry)
        if magic != 0x50AA:
            break
        if kind == 0 and offset == APP_OFFSET:
            size = length
    if size is None:
        raise RigError(f"the board's partition table has no app partition at {APP_OFFSET:#x}; "
                       "flash the project's bootloader and partition table once")
    largest = max(images, key=lambda image: image.stat().st_size)
    if largest.stat().st_size > size:
        raise RigError(f"{largest.name} is {largest.stat().st_size} bytes but the board's app partition at "
                       f"{APP_OFFSET:#x} holds {size}; flash the project's bootloader and partition table once")


def start_sniffer(stack, interface, channel, destination):
    """Record the rig's channel in monitor mode for the whole session (needs sudo)."""
    run("nmcli", "device", "set", interface, "managed", "no")
    run("sudo", "ip", "link", "set", interface, "down")
    run("sudo", "iw", "dev", interface, "set", "type", "monitor")
    run("sudo", "ip", "link", "set", interface, "up")
    run("sudo", "iw", "dev", interface, "set", "channel", str(channel), "HT20")
    log = (destination.parent / "sniffer.log").open("w")
    stack.callback(log.close)
    pcap = destination.open("wb")
    stack.callback(pcap.close)
    # tcpdump writes to stdout and we save the file: Ubuntu's AppArmor profile for
    # tcpdump denies writes under hidden directories such as ~/.local, even with -Z.
    process = subprocess.Popen(["sudo", "tcpdump", "-i", interface, "-s", "512", "-U", "-w", "-"],
                               stdout=pcap, stderr=log)

    def stop():
        subprocess.run(["sudo", "kill", "-INT", str(process.pid)], check=False)
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            subprocess.run(["sudo", "kill", "-KILL", str(process.pid)], check=False)
    stack.callback(stop)


SLEEP_WINDOW = re.compile(rb"^SLEEPWINDOW ms=(\d+)")


def serial_lines(port, deadline, assert_lines=False):
    """Lines from the board's USB serial port until `deadline`.

    The C3's USB-Serial-JTAG link does not survive light sleep. A firmware that announces a bounded
    sleep with "SLEEPWINDOW ms=N" (N at most 10000) gets N ms plus 5 s of grace: a serial error in that
    window reopens the port (logged as a "HOST serial reconnected" line) instead of ending the capture.
    The link can also go silent without an error (the open descriptor stops delivering), so once the
    announced N ms have passed the port is reopened, and again after each further second of silence
    while the grace period lasts (the chip may still be waking at the first reopen). Outside an
    announced window a serial error propagates as before (a board reset)."""
    while not port.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    grace_until = 0.0
    reopen_at = None
    pending = b""
    first = True
    first_read_seen = True  # False after a SLEEPWINDOW line until the board is heard again
    while time.monotonic() < deadline:
        reader = serial.Serial(baudrate=115200, timeout=0.5)
        reader.port = str(port)
        # USB-Serial-JTAG resets the chip when RTS is asserted with DTR deasserted. Opening a port
        # asserts both and pyserial then drops DTR before RTS, passing through that state. That is
        # harmless on the first open (the image has just been flashed and reset), but a reopen after a
        # sleep window must not reset the running firmware: keep both asserted there.
        # A console adapter (--console-port) has no wired control lines, and the Pico debugprobe forwards
        # UART data only while the host asserts DTR (the CDC "terminal connected" signal): assert both.
        reader.dtr = reader.rts = assert_lines or not first
        first = False
        try:
            with reader:
                opened = time.monotonic()
                while time.monotonic() < deadline:
                    now = time.monotonic()
                    if reopen_at is not None and now >= reopen_at:
                        reopen_at = None
                        break  # the announced window has passed: reopen
                    if reopen_at is None and not first_read_seen and now < grace_until and now - opened > 1.0:
                        break  # still silent inside the grace period: reopen again
                    chunk = reader.read(reader.in_waiting or 1)
                    if chunk:
                        first_read_seen = True
                    pending += chunk
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        line = line.rstrip(b"\r")
                        if (m := SLEEP_WINDOW.match(line)):
                            window = min(int(m[1]), 10000) / 1000
                            grace_until = time.monotonic() + window + 5
                            reopen_at = time.monotonic() + window
                            first_read_seen = False
                        yield line
                else:
                    return
            time.sleep(0.2)
            yield b"HOST serial reopened after an announced sleep window"
            continue
        except (serial.SerialException, OSError):
            if time.monotonic() > grace_until:
                raise
            reopen_at = None
            pending = b""
            while not port.exists() and time.monotonic() < grace_until:
                time.sleep(0.05)
            time.sleep(0.2)
            yield b"HOST serial reconnected after an announced sleep window"


def capture(port, destination, done, on_line=None, timeout=35, assert_lines=False):
    with closing(serial_lines(port, time.monotonic() + timeout, assert_lines)) as lines, destination.open("wb") as stream:
        for line in lines:
            stream.write(line + b"\n")
            if on_line:
                on_line(line)
            if done(line):
                return
            if line == b"=== diagnostic failed ===":
                raise RuntimeError(f"diagnostic failed, see {destination}")
    raise TimeoutError(f"serial completion timed out, see {destination}")


def ap_record(line):
    return [field for field in line.split() if not field.startswith(b"rssi=")]


def soak(port, directory, duration, channel):
    start = last_cycle = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    passed = scan_passed = failed = resets = 0
    max_gap = 0.0
    current = None
    prefix = b"STOCK bssid=" + BSSID.replace(":", "").encode() + b" "
    expected, = [ap_record(line) for line in (directory / "source-serial.log").read_bytes().splitlines()
                 if line.startswith(prefix)]
    with closing(serial_lines(port, start + duration)) as lines, (directory / "soak.jsonl").open("w", buffering=1) as stream:
        for line in lines:
            if line.startswith(b"ESP-ROM:"):
                resets += 1
            if line == b"=== ESP32-C3 diagnostic ===":
                current = {"source_repeats": 0, "fallbacks": 0, "late_insertions": 0,
                           "target_records": 0, "matching_records": 0, "trace_passed": False,
                           "diagnostic_failures": []}
            if current is None:
                continue
            heap = HEAP_MEASUREMENT.search(line)
            if line.startswith(b"CPU configured_hz=") and heap:
                free_bytes, largest_block = map(int, heap.groups())
                current.update(heap_free_bytes=free_bytes, largest_block_bytes=largest_block)
            decisions = SCAN_DECISIONS.fullmatch(line)
            if decisions and int(decisions[1]) == channel:
                repeats, fallbacks, insertions = map(int, decisions.groups()[1:])
                current.update(source_repeats=repeats, fallbacks=fallbacks, late_insertions=insertions)
            if line.startswith(prefix):
                current["target_records"] += 1
                current["matching_records"] += ap_record(line) == expected
            if line == b"SCAN ABI PASS samples=2":
                current["trace_passed"] = True
            if line.startswith(DIAGNOSTIC_FAILURES):
                current["diagnostic_failures"].append(line.decode(errors="replace"))
            if line in {STATUS_LINE, b"=== diagnostic failed ==="}:
                now = time.monotonic()
                max_gap = max(max_gap, now - last_cycle)
                last_cycle = now
                scan_ok = (current["trace_passed"] and current["source_repeats"] > 0 and
                           current["fallbacks"] == current["late_insertions"] == 0 and
                           current["target_records"] == current["matching_records"] == 1)
                good = line == STATUS_LINE and scan_ok
                scan_passed += scan_ok
                passed += good
                failed += not good
                current.update(elapsed_seconds=round(now - start, 2), passed=good, scan_passed=scan_ok)
                stream.write(json.dumps(current) + "\n")
                current = None
    max_gap = max(max_gap, time.monotonic() - last_cycle)
    summary = {
        "started_at_utc": started_at,
        "elapsed_seconds": round(time.monotonic() - start, 2),
        "passed": passed,
        "scan_passed": scan_passed,
        "failed": failed,
        "resets": resets,
        "max_cycle_gap_seconds": round(max_gap, 2),
    }
    (directory / "soak-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if not passed or failed or resets or max_gap > 60:
        raise RuntimeError(f"soak failed, see {directory / 'soak-summary.json'}")


def clear_stale_profiles(interface):
    """Remove test profiles a killed run left active; callers hold the interface's AP lock."""
    for line in output("nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active").splitlines():
        name, _, device = line.rpartition(":")
        if device == interface and name.startswith("c3-prime-"):
            # The previous attempt's own cleanup can delete it between the listing and here
            # ("unknown connection", exit 10); that is not a rig failure.
            subprocess.run(["nmcli", "connection", "delete", name], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def add_access_point(stack, interface, channel, security, ssid, hidden, psk=None):
    clear_stale_profiles(interface)
    # Some USB cards (mt7921u, rtw88_8814au) stay "deactivating" (110) for several seconds after
    # the previous capture tore its profile down; let that settle before calling the card busy.
    deadline = time.monotonic() + 30
    while (state := output("nmcli", "-g", "GENERAL.STATE", "device", "show", interface)).split()[0] == "110" \
            and time.monotonic() < deadline:
        time.sleep(1)
    if state.split()[0] not in {"20", "30"}:
        raise RigError(f"{interface} must be idle, found {state}")
    radio = output("nmcli", "radio", "wifi")
    autoconnect = output("nmcli", "-g", "GENERAL.AUTOCONNECT", "device", "show", interface)
    if radio not in {"enabled", "disabled"} or autoconnect not in {"yes", "no"}:
        raise RuntimeError("could not determine original Wi-Fi settings")

    profile = "c3-prime-" + secrets.token_hex(5)
    stack.callback(run, "nmcli", "device", "set", interface, "autoconnect", autoconnect)
    stack.callback(run, "nmcli", "radio", "wifi", "on" if radio == "enabled" else "off")
    run("nmcli", "device", "set", interface, "autoconnect", "no")
    run("nmcli", "radio", "wifi", "on")
    options = ["802-11-wireless.hidden", "yes"] if hidden else []
    if security != "open":
        options += [
            "802-11-wireless-security.key-mgmt", "wpa-psk",
            "802-11-wireless-security.proto", "rsn",
            "802-11-wireless-security.psk", psk or secrets.token_hex(16),
        ]
    if security == "wpa2-tkip":
        # TKIP only (C3 libpp group C, coordinator-approved 2026-12-19): our own card, throwaway PSK,
        # no fragmentation threshold on either side. TKIP-only means a non-HT BSS.
        options += [
            "802-11-wireless-security.pairwise", "tkip",
            "802-11-wireless-security.group", "tkip",
            "802-11-wireless-security.pmf", "disable",
        ]
    if security == "wpa2-ccmp":
        options += [
            "802-11-wireless-security.pairwise", "ccmp",
            "802-11-wireless-security.group", "ccmp",
            "802-11-wireless-security.pmf", "disable",
        ]
    run("nmcli", "connection", "add", "save", "no", "type", "wifi", "ifname", interface,
        "con-name", profile, "ssid", ssid, "connection.autoconnect", "no",
        "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg",
        "802-11-wireless.channel", str(channel), "802-11-wireless.cloned-mac-address", BSSID,
        *options, "ipv4.method", "disabled", "ipv6.method", "disabled")
    stack.callback(run, "nmcli", "connection", "delete", profile)
    run("nmcli", "--wait", "20", "connection", "up", profile)
    return profile


# The board's SoftAP security under each opt-in profile (probe.c, C3_AP_SECURITY): PMF
# required under the transition profile, SAE (with PMF) under the SAE profile, WPA2 otherwise.
SOFTAP_CLIENT_SECURITY = {
    "wpa3-transition-pmf": ["802-11-wireless-security.key-mgmt", "wpa-psk", "802-11-wireless-security.pmf", "required"],
    "wpa3-sae": ["802-11-wireless-security.key-mgmt", "sae", "802-11-wireless-security.pmf", "required"],
}


def add_softap_client(stack, interface, ssid, psk, security=None, pmf=False):
    """A saved-nowhere STA profile for joining the board's hidden SoftAP (PMF required with pmf=True,
    for a C3_SOFTAP_PMF image)."""
    profile = "c3-prime-sta-" + secrets.token_hex(5)
    run("nmcli", "connection", "add", "save", "no", "type", "wifi", "ifname", interface,
        "con-name", profile, "ssid", ssid, "connection.autoconnect", "no",
        "802-11-wireless.mode", "infrastructure", "802-11-wireless.hidden", "yes",
        *SOFTAP_CLIENT_SECURITY.get(security, ["802-11-wireless-security.key-mgmt", "wpa-psk"]),
        *(["802-11-wireless-security.pmf", "required"] if pmf and security not in SOFTAP_CLIENT_SECURITY else []),
        "802-11-wireless-security.psk", psk,
        "ipv4.method", "disabled", "ipv6.method", "disabled")
    stack.callback(run, "nmcli", "connection", "delete", profile)
    return profile


class NetworkManagerAP:
    """The default test AP: a NetworkManager hotspot profile."""

    def __init__(self, profile):
        self.profile = profile

    def down(self, stream):
        run("nmcli", "connection", "down", self.profile, log=stream)

    def up(self, stream):
        run("nmcli", "--wait", "20", "connection", "up", self.profile, log=stream)


class HostapdAP:
    """An opt-in security profile's hostapd BSS (security_ap.SecurityAP)."""

    def __init__(self, ap):
        self.ap = ap

    def down(self, stream):
        self.ap.stop()

    def up(self, stream):
        if self.ap.process is None:  # the joiner never took the card (the board failed earlier)
            self.ap.start()


class HostActions:
    """Host-side steps the candidate-02 workload asks for with "CANDHOST <action> peer=<mac>" lines.

    Every action stays on the rig's own AP and is addressed to the board (or, for bcast-deauth,
    to the rig BSS's own broadcast group, whose only member is the board):
      traffic       AP-to-board Ethernet frames for the A-MPDU step (rig_traffic.py, sudo)
      bcast         AP-to-broadcast ARP requests, 10/s (the C3 reach modem-sleep broadcast probe)
      delba         tear down the AP's TX block-ack session to the board (mac80211 debugfs)
      sa-query      hostapd SA Query request (PMF profiles)
      bss-tm        hostapd BSS Transition Management request (an action frame the board receives)
      bcast-deauth  hostapd broadcast deauthentication, BIP-protected under PMF
      csa, csa-back hostapd channel switch announcement to the rig's second channel and back
                    (security_ap.csa_channel; candidates-03, wpa2-hostapd profile)
      wps-pbc, wps-cancel  hostapd's internal WPS registrar: push button, then cancel
      beacon-pause      stop beaconing, at most 3 s, resume (C3 libpp power-save round): hostapd_cli
                        stop_ap/update_beacon (disable/enable fallback), or on the NetworkManager AP
                        wpa_cli STOP_AP/UPDATE_BEACON on its wpa_supplicant (nmcli down/up fallback)
      ap-down, ap-up    the NetworkManager AP goes away and comes back (nmcli connection down/up of its
                        profile): an ordinary AP disappearing, for the libnet80211 timer-handler round
                        (evidence/c3-snowball-08/libnet80211)
      softap-join-wrong the rig card joins the board's own SoftAP (softap_client: its SSID and a wrong
                        PSK) with a saved-nowhere nmcli profile, so the SoftAP's 4-way handshake fails;
                        a failed join is the expected outcome; the profile is deleted afterwards (the
                        libnet80211 lifecycle round, scenario k; the rig AP must already be down)
    hostapd actions are skipped (and logged) on the default NetworkManager AP.

    Any other action that does not complete (a helper exiting non-zero, a missing helper, a bad
    request) is recorded in `failures`; capture_scenario then makes the scenario inconclusive, so a
    step the workload depends on can never fail silently (tools/rig_traffic.py was missing from the
    public tree and every traffic step exited 2 unnoticed).
    """

    def __init__(self, interface, hostapd, log, ap=None, softap_client=None):
        self.interface, self.hostapd, self.log, self.ap = interface, hostapd, log, ap
        self.softap_client = softap_client  # (ssid, psk) for softap-join-wrong
        self.threads = []
        self.failures = []

    def __call__(self, line):
        if not line.startswith(b"CANDHOST "):
            return
        fields = line.decode(errors="replace").split()
        action = fields[1] if len(fields) > 1 else ""
        options = dict(field.split("=", 1) for field in fields[2:] if "=" in field)
        thread = threading.Thread(target=self._run, args=(action, options), daemon=True)
        thread.start()
        self.threads.append(thread)

    def _run(self, action, options):
        peer = options.get("peer", "")
        if not re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", peer):
            self._fail(f"{action}: bad peer {peer!r}")
            return
        helper = [sys.executable, "-I", str(Path(__file__).with_name("rig_traffic.py"))]
        try:
            if action == "bcast":
                # AP-to-broadcast frames (the C3 reach modem-sleep broadcast probe): the AP holds them
                # for the DTIM beacon while the board sleeps, as it would an ARP request.
                seconds = str(min(float(options.get("seconds", 2)), 5))
                result = subprocess.run(["sudo", "-n", *helper, "send", self.interface, "ff:ff:ff:ff:ff:ff", seconds,
                                         "--rate", "10", "--arp"],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
                self._note(f"bcast: exit {result.returncode} {result.stdout.strip()}")
                if result.returncode:
                    self._fail(f"bcast: exit {result.returncode}")
            elif action == "traffic":
                seconds = str(min(float(options.get("seconds", 4)), 10))
                result = subprocess.run(["sudo", "-n", *helper, "send", self.interface, peer, seconds],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
                self._note(f"traffic {peer}: exit {result.returncode} {result.stdout.strip()}")
                if result.returncode:
                    self._fail(f"traffic: exit {result.returncode}")
            elif action in {"delba", "agg"}:
                result = subprocess.run(["sudo", "-n", *helper, action, self.interface, peer],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
                self._note(f"{action} {peer}: exit {result.returncode}\n{result.stdout.strip()}")
                if result.returncode:
                    self._fail(f"{action}: exit {result.returncode}")
            elif action in {"ap-down", "ap-up"}:
                if not isinstance(self.ap, NetworkManagerAP):
                    self._fail(f"{action}: needs the NetworkManager AP")
                    return
                with self.log.open("a") as stream:
                    (self.ap.down if action == "ap-down" else self.ap.up)(stream)
                self._note(f"{action}: done")
            elif action == "softap-join-wrong":
                if not self.softap_client:
                    self._fail(f"{action}: needs softap_client (the SoftAP's SSID and a wrong PSK)")
                    return
                ssid, psk = self.softap_client
                profile = "c3-prime-sta-" + secrets.token_hex(5)
                with self.log.open("a") as stream:
                    run("nmcli", "connection", "add", "save", "no", "type", "wifi", "ifname", self.interface,
                        "con-name", profile, "ssid", ssid, "connection.autoconnect", "no",
                        "802-11-wireless.mode", "infrastructure", "802-11-wireless-security.key-mgmt", "wpa-psk",
                        "802-11-wireless-security.psk", psk, "ipv4.method", "disabled", "ipv6.method", "disabled",
                        log=stream)
                    try:
                        result = subprocess.run(["nmcli", "--wait", "25", "connection", "up", profile],
                                                stdout=stream, stderr=stream, timeout=40)
                        self._note(f"{action}: nmcli up exit {result.returncode} (a failed join is expected)")
                    finally:
                        subprocess.run(["nmcli", "connection", "delete", profile], stdout=stream, stderr=stream)
            elif action == "beacon-pause":
                # The test AP stops beaconing for up to 3 s, then resumes (C3 libpp power-save round).
                # hostapd profiles: hostapd_cli stop_ap / update_beacon, disable/enable as fallback. The
                # default NetworkManager AP: the same commands through NetworkManager's wpa_supplicant
                # control socket, nmcli down/up of the AP profile as fallback (that deauthenticates).
                # The log says which ran.
                seconds = min(float(options.get("seconds", 2)), 3)
                if self.hostapd:
                    self._beacon_pause_hostapd(seconds)
                elif isinstance(self.ap, NetworkManagerAP):
                    self._beacon_pause_supplicant(seconds)
                else:
                    self._fail("beacon-pause: needs a hostapd profile or the NetworkManager AP")
            elif action in {"sa-query", "bss-tm", "bcast-deauth", "csa", "csa-back", "wps-pbc", "wps-cancel"}:
                if not self.hostapd:
                    self._note(f"{action}: skipped, no hostapd profile")
                    return
                home = self.hostapd.channel
                command = {"sa-query": ["sa_query", peer], "bss-tm": ["bss_tm_req", peer, "pref=1"],
                           "bcast-deauth": ["deauthenticate", "ff:ff:ff:ff:ff:ff"],
                           "csa": ["chan_switch", "5", str(security_ap.frequency(security_ap.csa_channel(home))), "ht"],
                           "csa-back": ["chan_switch", "5", str(security_ap.frequency(home)), "ht"],
                           "wps-pbc": ["wps_pbc"], "wps-cancel": ["wps_cancel"]}[action]
                status, text = self.hostapd.cli(*command)
                self._note(f"{action} {peer}: exit {status} {text}")
                if status:
                    self._fail(f"{action}: hostapd_cli exit {status}")
            else:
                self._fail(f"unknown action {action}")
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            self._fail(f"{action}: {exc}")

    def _beacon_pause_hostapd(self, seconds):
        status, text = self.hostapd.cli("stop_ap")
        self._note(f"beacon-pause stop_ap: exit {status} {text}")
        if status:
            self._fail(f"beacon-pause: stop_ap exit {status}")
            return
        time.sleep(seconds)
        status, text = self.hostapd.cli("update_beacon")
        self._note(f"beacon-pause update_beacon: exit {status} {text}")
        if status:
            status, text = self.hostapd.cli("disable")
            self._note(f"beacon-pause fallback disable: exit {status} {text}")
            status, text = self.hostapd.cli("enable")
            self._note(f"beacon-pause fallback enable: exit {status} {text}")
            if status:
                self._fail(f"beacon-pause: enable exit {status}")

    def _supplicant(self, command):
        """One raw wpa_supplicant control command; wpa_cli exits 0 even on FAIL, so the reply decides."""
        result = subprocess.run(["sudo", "-n", "wpa_cli", "-p", "/run/wpa_supplicant", "-i", self.interface,
                                 "raw", command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                timeout=15)
        reply = result.stdout.strip()
        self._note(f"beacon-pause {command}: exit {result.returncode} {reply}")
        return result.returncode == 0 and reply.splitlines()[-1:] == ["OK"]

    def _beacon_pause_supplicant(self, seconds):
        if not self._supplicant("STOP_AP"):
            self._fail("beacon-pause: STOP_AP failed")
            return
        time.sleep(seconds)
        if self._supplicant("UPDATE_BEACON"):
            return
        self._note("beacon-pause fallback: nmcli down/up of the AP profile")
        try:
            with self.log.open("a") as stream:
                self.ap.down(stream)
                self.ap.up(stream)
        except (subprocess.SubprocessError, OSError, RuntimeError) as exc:
            self._fail(f"beacon-pause: nmcli fallback: {exc}")

    def _fail(self, text):
        self._note("FAILED " + text)
        self.failures.append(text)

    def _note(self, text):
        with self.log.open("a") as stream:
            stream.write(f"{time.strftime('%H:%M:%S')} {text}\n")

    def finish(self):
        for thread in self.threads:
            thread.join(40)
        self.threads = []


class SoftapJoiner:
    """Switch the host from AP to STA when the board announces its SoftAP."""

    def __init__(self, ap, sta_profile, log):
        self.ap, self.sta_profile, self.log = ap, sta_profile, log
        self.thread, self.error = None, None

    def __call__(self, line):
        if line.startswith(b"RATE softap ready") and self.thread is None:
            self.thread = threading.Thread(target=self._join, daemon=True)
            self.thread.start()
        elif line.startswith(b"RATE softap leave-rejoin") and self.thread is not None:
            # C3_SOFTAP_STAY (group C2): leave the board's SoftAP (a protected deauth when PMF is in
            # use), then rejoin it, after the first join has finished.
            first = self.thread
            self.thread = threading.Thread(target=self._leave_rejoin, args=(first,), daemon=True)
            self.thread.start()

    def _leave_rejoin(self, first):
        first.join(130)
        if self.error:
            return
        try:
            with self.log.open("a") as stream:
                run("nmcli", "connection", "down", self.sta_profile, log=stream)
                stream.write("left the SoftAP\n")
                time.sleep(3)
                for attempt in range(6):
                    try:
                        run("nmcli", "--wait", "15", "connection", "up", self.sta_profile, log=stream)
                        stream.write(f"rejoined on attempt {attempt + 1}\n")
                        return
                    except subprocess.CalledProcessError:
                        time.sleep(2)
                raise RigError("host could not rejoin the board SoftAP")
        except Exception as exc:  # reported by finish()
            self.error = exc

    def _join(self):
        try:
            with self.log.open("a") as stream:
                self.ap.down(stream)
                # One ath10k card switches from AP to STA here; the first attempts can miss.
                for attempt in range(6):
                    subprocess.run(["nmcli", "device", "wifi", "rescan"], stdout=stream, stderr=stream)
                    time.sleep(2)
                    try:
                        run("nmcli", "--wait", "15", "connection", "up", self.sta_profile, log=stream)
                        stream.write(f"joined on attempt {attempt + 1}\n".encode() if "b" in stream.mode
                                     else f"joined on attempt {attempt + 1}\n")
                        return
                    except subprocess.CalledProcessError:
                        time.sleep(1)
                raise RigError("host could not join the board SoftAP")
        except Exception as exc:  # reported by finish()
            self.error = exc

    def finish(self):
        if self.thread:
            self.thread.join(130)
        with self.log.open("a") as stream:
            subprocess.run(["nmcli", "connection", "down", self.sta_profile], stdout=stream, stderr=stream)
            self.ap.up(stream)
        if self.thread is None:
            raise RuntimeError("board never announced its SoftAP")
        if self.error:
            raise self.error


def restore_platform(port, image, directory, update):
    update("Restoring timer firmware")
    flash(port, image, directory / "restore-flash.log")
    capture(port, directory / "restore-serial.log", PLATFORM_LINE.search)


def interrupt(_signum, _frame):
    raise KeyboardInterrupt


RETRY_LINE = re.compile(rb"^CANDINFO reach (.+) attempt=(\d+) err=")


def reconnect_retries(serial_log):
    """Reconnect attempts the reach workloads needed (reach_reconnect_retry's CANDINFO lines): the
    number of reconnects and the extra attempts beyond the first. Coordinator ruling 2026-12-19: a
    round where either image needed more than one retry in all is flagged in outcome.json, so the
    retry cannot quietly hide a real regression."""
    attempts = {}
    if serial_log.is_file():
        for line in serial_log.read_bytes().splitlines():
            match = RETRY_LINE.match(line)
            if match:
                what = match.group(1).decode(errors="replace")
                attempts[what] = max(attempts.get(what, 0), int(match.group(2)))
    return {"reconnects": len(attempts), "retries": sum(n - 1 for n in attempts.values())}


def capture_scenario(name, image, args, ap, sta_profile, update, hostapd=None):
    """Flash and capture one image; return (outcome, detail) instead of raising on test failures.

    outcome is "passed", "failed" (the diagnostic reported a failure), "timeout" (no completion
    line) or "inconclusive" (RigError: the rig, not the firmware, failed).
    """
    try:
        update(f"Flashing {name} firmware")
        flash(args.port, image, args.output / f"{name}-flash.log")
        update(f"Capturing {name} firmware")
        joiner = SoftapJoiner(ap, sta_profile, args.output / f"{name}-softap.log") \
            if sta_profile else None
        host = HostActions(args.interface, hostapd, args.output / f"{name}-host-actions.log", ap)

        def on_line(line):
            host(line)
            if joiner:
                joiner(line)
        result = None
        try:
            # The candidate-02 steps (CANDHOST lines) add about 40 s to the STA phase, and the
            # candidate-03 peer and wpa2-hostapd steps (WPS, PEAP, CSA) up to two minutes more.
            capture(args.console_port or args.port, args.output / f"{name}-serial.log", lambda line: line == STATUS_LINE,
                    assert_lines=bool(args.console_port),
                    on_line=on_line, timeout=(150 if joiner else 35) + 180)
            result = ("passed", None)
        except TimeoutError as exc:
            result = ("timeout", str(exc))
        except (serial.SerialException, OSError) as exc:
            log = args.output / f"{name}-serial.log"
            if log.exists() and log.stat().st_size:
                # The USB serial port re-enumerates when the chip resets: the firmware rebooted.
                result = ("failed", f"serial port lost mid-capture (the board reset): {exc}")
            else:
                raise RigError(f"serial port unavailable: {exc}") from exc
        except RuntimeError as exc:
            result = ("failed", str(exc))
        finally:
            host.finish()
            if host.failures and result and result[0] == "passed":
                # The rig did not do what the workload asked: the run says nothing either way.
                result = ("inconclusive", "host action failed: " + "; ".join(host.failures))
            if joiner:
                try:
                    joiner.finish()
                except RigError as exc:
                    # The host never joined: the firmware's SoftAP result says nothing.
                    result = ("inconclusive", str(exc))
                except RuntimeError as exc:
                    if result and result[0] == "passed":
                        result = ("failed", str(exc))
        return result
    except RigError as exc:
        return ("inconclusive", str(exc))
    except (subprocess.CalledProcessError, OSError) as exc:
        return ("inconclusive", f"rig command failed: {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=Path, help="attached /dev/serial/by-id link")
    parser.add_argument("--chip", default="esp32c3", choices=sorted(esp_image.CHIP_IDS),
                        help="the board's chip (boardq rig 'chip'); every image must be built for it")
    parser.add_argument("--flash-size", choices=esp_image.FLASH_SIZES,
                        help="the board's flash size (boardq rig 'flash_size'); checked on the board and images")
    parser.add_argument("--task", default="Paired Wi-Fi diagnostic", help="workload name on the dashboard")
    parser.add_argument("--interface", help="idle local Wi-Fi interface for test AP")
    parser.add_argument("--retail", type=Path, help="retail trace application image")
    parser.add_argument("--mixed", type=Path, help="optional intermediate retail/C comparison image")
    parser.add_argument("--source", type=Path, help="source trace application image")
    parser.add_argument("--console-port", type=Path,
                        help="read the scenario console here (a USB-UART adapter on the board's UART0, for images "
                             "built with C3_UART_CONSOLE) instead of --port; flashing and the restore stay on --port")
    parser.add_argument("--restore", type=Path, help="timer platform application image")
    parser.add_argument("--no-restore", action="store_true",
                        help="leave the last test image on the board (a queue restores once it drains)")
    parser.add_argument("--restore-only", action="store_true", help="only flash and check --restore")
    parser.add_argument("--source-first", action="store_true",
                        help="capture source before retail (alternate rounds so drift hits both)")
    parser.add_argument("--lock-timeout", type=int, default=0,
                        help="seconds to wait for the board and AP locks (default: fail at once)")
    parser.add_argument("--sniffer", help="monitor-mode capable interface to record the channel into air.pcap")
    parser.add_argument("--output", required=True, type=Path, help="new output directory under ignored local/")
    parser.add_argument("--channel", type=int, default=6, choices=range(1, 12))
    parser.add_argument("--ap-tx-power", type=int, choices=range(0, 21), metavar="DBM",
                        help="fix the test AP card's radio TX power for the capture (rig ap_tx_power_dbm)")
    parser.add_argument("--security", default="transition",
                        choices=("open", "wpa2-ccmp", "wpa2-tkip", "transition", *security_ap.PROFILES),
                        help="test AP security; the security_ap.py profiles run hostapd instead of NetworkManager")
    parser.add_argument("--ap-dtim", type=int, default=None,
                        help="DTIM period of a security_ap.py hostapd AP (1-10; hostapd's default 2 when omitted)")
    parser.add_argument("--ssid", default="C3-Prime-Oracle")
    parser.add_argument("--hidden", action="store_true", help="suppress the SSID in AP beacons")
    parser.add_argument("--psk", default=os.environ.get("C3_AP_PSK") or None,
                        help="WPA2 PSK for the test AP (default random); must match the firmware's C3_AP_PSK")
    parser.add_argument("--softap-client", action="store_true",
                        help="join the board's SoftAP as a WPA2 station when it prints 'RATE softap ready'")
    parser.add_argument("--softap-pmf", action="store_true",
                        help="with --softap-client: join with PMF required (a C3_SOFTAP_PMF image)")
    parser.add_argument("--probe-ssid", default=os.environ.get("C3_PROBE_SSID"))
    parser.add_argument("--probe-psk", default=os.environ.get("C3_PROBE_PSK"))
    parser.add_argument("--owe-interface",
                        help="spare AP card for the optional OWE-transition pair (open + hidden OWE BSS, hostapd)")
    parser.add_argument("--owe-open-ssid", default="C3-Explore-OWE-Open")
    parser.add_argument("--owe-open-bssid", default="02:43:33:45:58:11")
    parser.add_argument("--owe-ssid", default="C3-Explore-OWE")
    parser.add_argument("--owe-bssid", default="02:43:33:45:58:12")
    parser.add_argument("--soak-seconds", type=int, default=0,
                        help="observe successive source scans for this long before restoring")
    args = parser.parse_args()
    global CHIP
    CHIP = args.chip
    if args.port.parent != Path("/dev/serial/by-id") or not args.port.is_char_device():
        parser.error("--port must name an attached character device under /dev/serial/by-id")
    if args.restore_only:
        if not args.restore or not args.restore.is_file():
            parser.error("--restore-only needs an existing --restore image")
        check_images(parser, [args.restore], args.chip, args.flash_size)
        args.output.mkdir(parents=True, mode=0o700)
        with ExitStack() as stack:
            lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
            update = stack.enter_context(activity("board", args.port.name, args.task, "Restoring"))
            restore_platform(args.port, args.restore, args.output, update)
        return
    for required in ("interface", "retail", "source"):
        if not getattr(args, required):
            parser.error(f"--{required} is required")
    if not args.no_restore and not args.restore:
        parser.error("--restore is required unless --no-restore is given")
    if args.softap_client and not (args.probe_ssid and args.probe_psk):
        parser.error("--softap-client needs --probe-ssid and --probe-psk (or C3_PROBE_SSID/C3_PROBE_PSK)")
    if args.soak_seconds and args.soak_seconds < 30:
        parser.error("--soak-seconds must be at least 30 when supplied")
    if args.softap_pmf and not args.softap_client:
        parser.error("--softap-pmf needs --softap-client")
    if args.ap_dtim is not None and (args.security not in security_ap.PROFILES or not 1 <= args.ap_dtim <= 10):
        parser.error("--ap-dtim needs a security_ap.py hostapd profile and a period of 1-10")
    order = ["retail", "mixed", "source"]
    if args.source_first:
        order.reverse()
    paths = {"retail": args.retail, "mixed": args.mixed, "source": args.source}
    scenarios = {name: paths[name] for name in order if paths[name]}
    images = dict(scenarios)
    if args.restore:
        images["restore"] = args.restore
    for image in images.values():
        if not image.is_file():
            parser.error(f"image does not exist: {image}")
    check_images(parser, images.values(), args.chip, args.flash_size)

    signal.signal(signal.SIGTERM, interrupt)
    args.output.mkdir(parents=True, mode=0o700)
    outcome = {"order": list(scenarios), "scenarios": {}, "rig_error": None}
    started = time.monotonic()
    try:
        with ExitStack() as stack:
            lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
            update = stack.enter_context(activity("board", args.port.name, args.task, "Preparing test access point"))
            owe = None
            if args.owe_interface:
                # Before the primary AP: starting the pair reloads NetworkManager's configuration.
                lock(stack, f"c3-ap-{args.owe_interface}.lock", args.lock_timeout)
                pair = {"open": {"ssid": args.owe_open_ssid, "bssid": args.owe_open_bssid.lower()},
                        "owe": {"ssid": args.owe_ssid, "bssid": args.owe_bssid.lower()}}
                try:
                    owe = owe_pair.start(stack, args.owe_interface, args.channel, pair, args.output, RigError)
                except subprocess.CalledProcessError as exc:
                    raise RigError(f"OWE AP pair could not start: {exc}") from exc
            lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
            hostapd = None
            try:
                if args.security in security_ap.PROFILES:
                    clear_stale_profiles(args.interface)
                    hostapd = security_ap.SecurityAP(stack, args.security, args.interface, args.channel, args.ssid,
                                                     BSSID, args.psk, args.output, RigError, args.ap_dtim)
                    ap = HostapdAP(hostapd)
                else:
                    ap = NetworkManagerAP(add_access_point(stack, args.interface, args.channel, args.security,
                                                           args.ssid, args.hidden, args.psk))
            except subprocess.CalledProcessError as exc:
                raise RigError(f"test AP could not start: {exc}") from exc
            ap_power = None
            if args.ap_tx_power is not None:
                try:
                    ap_power = set_ap_tx_power(stack, args.interface, args.ap_tx_power)
                except subprocess.CalledProcessError as exc:
                    raise RigError(f"test AP TX power could not be set: {exc}") from exc
            sta_profile = add_softap_client(stack, args.interface, args.probe_ssid, args.probe_psk, args.security,
                                            args.softap_pmf) \
                if args.softap_client else None
            metadata = {
                "port": str(args.port),
                "chip": args.chip,
                "flash_size": args.flash_size,
                "interface": args.interface,
                "bssid": BSSID,
                "ssid": args.ssid,
                "hidden": args.hidden,
                "channel": args.channel,
                "ap_tx_power": ap_power,
                "security": args.security,
                "softap_client": bool(args.softap_client),
                "owe_pair": owe,
                "security_ap": hostapd.metadata() if hostapd else None,
                "sniffer": args.sniffer,
                "images": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in images.items()},
            }
            (args.output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
            ap_info = output("iw", "dev", args.interface, "info")
            (args.output / "ap.txt").write_text(ap_info + "\n")
            if (not re.search(rf"(?m)^\s*addr {BSSID}$", ap_info) or
                    not re.search(rf"(?m)^\s*channel {args.channel} \(", ap_info)):
                raise RigError("test AP did not activate on the requested BSSID and channel")
            update("Checking the board's partition table")
            if args.flash_size:
                check_board_flash(args.port, args.flash_size, args.output)
            check_app_partition(args.port, list(images.values()), args.output)
            if not args.no_restore:
                stack.callback(restore_platform, args.port, args.restore, args.output, update)
            if args.sniffer:
                try:
                    start_sniffer(stack, args.sniffer, args.channel, args.output / "air.pcap")
                except (subprocess.CalledProcessError, OSError) as exc:
                    outcome["sniffer_error"] = str(exc)  # a missing recording never voids a run
            for name, image in scenarios.items():
                result, detail = capture_scenario(name, image, args, ap, sta_profile, update, hostapd)
                outcome["scenarios"][name] = {"outcome": result, "detail": detail,
                                              "reconnect": reconnect_retries(args.output / f"{name}-serial.log")}
            flagged = [name for name, s in outcome["scenarios"].items() if s["reconnect"]["retries"] > 1]
            if flagged:
                outcome["retry_flag"] = f"more than one reconnect retry in {', '.join(flagged)}: check for a regression"
            if args.soak_seconds and outcome["scenarios"]["source"]["outcome"] == "passed":
                update("Running source soak")
                soak(args.port, args.output, args.soak_seconds, args.channel)
    except RigError as exc:
        outcome["rig_error"] = str(exc)
    except Exception as exc:
        outcome["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        outcome["seconds"] = round(time.monotonic() - started, 1)
        (args.output / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    results = {name: s["outcome"] for name, s in outcome["scenarios"].items()}
    if outcome["rig_error"] or "inconclusive" in results.values():
        raise SystemExit(f"inconclusive: {outcome['rig_error'] or results} (see {args.output / 'outcome.json'})")
    if set(results.values()) != {"passed"}:
        raise SystemExit(f"diagnostic did not pass: {results} (see {args.output})")


if __name__ == "__main__":
    main()
