#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Queue paired retail/source board runs on shared ESP32-C3 rigs.

A rig is one board, one test-AP interface and optionally one sniffer interface
on a rig host. The AP identity (channel, SSID, BSSID) is compiled into the
images, so every job names the rig it was built for; `rig-env` prints the
settings to build with and `pick` names the least-loaded rig.

A job is a frozen bundle: its images are copied at submission, so the
submitter can keep editing and rebuilding while it waits. The runner (`serve`)
takes jobs first-come-first-served per rig and runs them as rounds. Each round
captures retail and source once (alternating which goes first). A round whose
rig failed (busy lock, AP, host join, flashing) is retried and never counts as
a test result. If any image fails, the job is extended to --max-rounds so the
verdict rests on rates, not on one capture:

  pass          every round passed on both images
  noisy         failures, but source failed at most once more than retail
  fail          source failed at least twice more than retail
  inconclusive  fewer valid rounds than requested (the rig kept failing)

A job stops as soon as more rounds cannot change its verdict: a source image
that never works fails after two rounds instead of running all of them.

The timer firmware is restored once a rig's queue drains. A rig that fails
--rig-failures attempts in a row is marked down until `rig-up`.

Spool layout ($BOARDQ_HOME, default ~/.local/share/c3-boardq):
  rigs.json            rig definitions (see rigs.example.json)
  rigs/<rig>/          restore.bin, down (reason), history.jsonl, reservations.jsonl
  boards.json          optional: boards that aren't rigs (see "Holds" below)
  boards/<board>/      down (the hold), reservations.jsonl
  incoming/ queue/ running/ done/   one directory per job, moved atomically

Commands take --host HOST to act on a rig host over ssh (submit, status, wait,
fetch, cancel, stats, rigs, rig-env, pick); without it they act locally.

    boardq.py --host $RIG_HOST_2 pick
    eval "$(boardq.py --host $RIG_HOST_2 rig-env p11)"   # then build
    id=$(boardq.py --host $RIG_HOST_2 submit --rig p11 --retail r.bin --source s.bin \\
           --workload wpa2+softap --security wpa2-ccmp --softap-client --rounds 2)
    boardq.py --host $RIG_HOST_2 wait "$id" && boardq.py --host $RIG_HOST_2 fetch "$id" local/boardq

Holds: before touching any board or rig by hand (flashing, a serial session, an A/B outside the
queue), take a lease (a hold) and return it when done. Leases cover rigs and the boards in
boards.json (oracle boards, spares). They are firm: while `serve` runs, its gate keeps every
unleased gated port open with TIOCEXCL, so esptool, pyserial and idf.py monitor get EBUSY
without one. A lease needs --for and ends on its own: 10 min after it runs out, the gate
releases it and reflashes the board's restore image. `hold --wait` queues for a held unit (first
come, first served, bounded). No unbounded waits anywhere, so agents cannot deadlock on boards.

    boardq.py --host $RIG_HOST status --all-hosts            # who holds what, everywhere
    boardq.py --host $RIG_HOST hold S2 --by coord-32 --for 2h --reason "silicon conformance"
    boardq.py --host $RIG_HOST check S2 --by coord-32         # exit 0 if free or yours
    boardq.py --host $RIG_HOST renew S2 --by coord-32 --for 1h
    boardq.py --host $RIG_HOST release S2 --by coord-32 --note "idle image restored"
"""
import argparse
from contextlib import contextmanager
import fcntl
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import threading
import time

import esp_image

ANALYSIS = Path(__file__).resolve().parent
HOME = Path(os.environ.get("BOARDQ_HOME", Path.home() / ".local/share/c3-boardq"))
REMOTE_TOOL = ".local/share/c3-boardq/tool/current/tools/boardq.py"
# Rig hosts that `status --all-hosts` asks (space-separated; override with BOARDQ_HOSTS).
DEFAULT_HOSTS = ""  # set BOARDQ_HOSTS="hostA hostB ..."
USB_JTAG_PORT = "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_{mac}-if00"
# Leases (holds) are firm: the gate holds every unleased gated port open with TIOCEXCL, so any
# other open fails with EBUSY. A lease that runs out is reclaimed after the grace period.
MAX_LEASE_HOURS = 24
EXPIRY_GRACE_SECONDS = 600
GATE_POLL_SECONDS = 1.0
STATES = ("incoming", "queue", "running", "done")
# The last four are the opt-in hostapd profiles of security_ap.py (fixtures/candidates-02, -03).
SECURITIES = ("open", "wpa2-ccmp", "transition", "wpa3-transition-pmf", "wpa3-sae", "owe", "wpa2-hostapd")
ATTEMPT_SECONDS = 900
# ESP_PHY_MAX_WIFI_TX_POWER's Kconfig range. A rig's optional "max_tx_power_dbm" caps every image
# built for it, retail and source alike (ESP32-C3 Super Minis on plain USB data cables corrupt
# about half their frames at 20 dBm; rf-debug/README.md).
TX_POWER_RANGE = range(10, 21)
# A rig's optional "ap_tx_power_dbm" sets the rig AP card's radio power (iw phy ... txpower fixed)
# while a capture runs, so rigs on different hosts stop hearing each other (boardq.md, "AP power").
AP_TX_POWER_RANGE = range(0, 21)
# esp_phy's compiled-in phy_init_data (esp32c3/phy_init_data.c): two zero bytes, fourteen
# per-rate TX power limits in quarter dBm (each LIMIT(CONFIG_ESP_PHY_MAX_TX_POWER * 4, 0, ceiling)),
# then 0x00 0x00 0x00 and six 0xff.
PHY_TX_CEILINGS = (0x50, 0x50, 0x50, 0x4c, 0x4c, 0x48, 0x4c, 0x48, 0x48, 0x44, 0x4a, 0x46, 0x46, 0x42)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, value):
    """Write atomically so readers never see a partial file."""
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    os.replace(temporary, path)


def read_json(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


class Spool:
    def __init__(self, home=HOME):
        self.home = Path(home)
        for state in STATES:
            (self.home / state).mkdir(parents=True, exist_ok=True)

    def rigs(self):
        rigs = read_json(self.home / "rigs.json", {"rigs": []})["rigs"]
        names = [rig["name"] for rig in rigs]
        if len(set(names)) != len(names):
            raise SystemExit("rigs.json repeats a rig name")
        for rig in rigs:
            cap = rig.get("max_tx_power_dbm")
            if cap is not None and (type(cap) is not int or cap not in TX_POWER_RANGE):
                raise SystemExit(f"rig {rig['name']}: max_tx_power_dbm must be an integer from 10 to 20")
            if rig.setdefault("chip", "esp32c3") not in esp_image.CHIP_IDS:
                raise SystemExit(f"rig {rig['name']}: chip must be one of {sorted(esp_image.CHIP_IDS)}")
            flash_size = rig.get("flash_size")
            if flash_size is not None and flash_size not in esp_image.FLASH_SIZES:
                raise SystemExit(f"rig {rig['name']}: flash_size must be one of {list(esp_image.FLASH_SIZES)}")
            ap_power = rig.get("ap_tx_power_dbm")
            if ap_power is not None and (type(ap_power) is not int or ap_power not in AP_TX_POWER_RANGE):
                raise SystemExit(f"rig {rig['name']}: ap_tx_power_dbm must be an integer from 0 to 20")
        return {rig["name"]: rig for rig in rigs}

    def rig_dir(self, name):
        directory = self.home / "rigs" / name
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def boards(self):
        """Boards that aren't rigs (boards.json): {"boards": [{"name", "mac", "chip", "note", "port"?}]}."""
        boards = read_json(self.home / "boards.json", {"boards": []})["boards"]
        names = [board["name"] for board in boards]
        if len(set(names)) != len(names):
            raise SystemExit("boards.json repeats a board name")
        clash = set(names) & {rig["name"] for rig in read_json(self.home / "rigs.json", {"rigs": []})["rigs"]}
        if clash:
            raise SystemExit(f"boards.json reuses rig names: {sorted(clash)}")
        return {board["name"]: board for board in boards}

    def unit_dir(self, name):
        """rigs/<name> for a rig (or an unknown name), boards/<name> for a board in boards.json."""
        if name in self.boards():
            directory = self.home / "boards" / name
            directory.mkdir(parents=True, exist_ok=True)
            return directory
        return self.rig_dir(name)

    def down_reason(self, name):
        path = self.unit_dir(name) / "down"
        return path.read_text().strip() if path.exists() else None

    def find(self, job_id):
        if not job_id or Path(job_id).name != job_id:
            raise SystemExit(f"bad job id {job_id!r}")
        for state in STATES:
            if (self.home / state / job_id).is_dir():
                return state, self.home / state / job_id
        raise SystemExit(f"no job {job_id}")

    def jobs(self, state):
        return sorted(p for p in (self.home / state).iterdir() if p.is_dir() and not p.name.startswith("."))

    def accept(self, job_id):
        """Move a fully written incoming bundle into the queue."""
        source = self.home / "incoming" / job_id
        job = read_json(source / "job.json")
        if job is None:
            raise SystemExit(f"incoming/{job_id} has no job.json")
        rigs = self.rigs()
        if job["rig"] not in rigs:
            raise SystemExit(f"unknown rig {job['rig']!r}; have {sorted(rigs)}")
        for name, image in job["images"].items():
            if not (source / image).is_file():
                raise SystemExit(f"job image {name} missing: {image}")
        rig = rigs[job["rig"]]
        # A C3 image on an S3 rig (or the reverse) never boots: refuse it here, not on the board.
        for name, image in job["images"].items():
            problem = esp_image.mismatch(source / image, rig["chip"], rig.get("flash_size"))
            if problem:
                raise SystemExit(f"rig {job['rig']} is an {rig['chip']} board"
                                 + (f" with {rig['flash_size']} of flash" if rig.get("flash_size") else "")
                                 + f"; the {name} image: {problem}. Build with the rig's rig-env (C3_RIG_CHIP).")
        job["chip"] = rig["chip"]
        cap = rig.get("max_tx_power_dbm")
        if cap is not None:
            # Refuse an image built without the rig's cap rather than let it transmit louder.
            powers = {name: image_tx_power_dbm(source / image) for name, image in job["images"].items()}
            for name, power in powers.items():
                if power is None or power > cap:
                    found = "no phy_init_data table" if power is None else f"{power} dBm"
                    raise SystemExit(f"rig {job['rig']} caps TX power at {cap} dBm; the {name} image has "
                                     f"{found}. Build with the rig's rig-env (C3_MAX_TX_POWER_DBM).")
            job["max_tx_power_dbm"] = powers
        job["submitted"] = now()
        # FIFO order comes from the rig host's clock, not the submitter's job id.
        job["accepted_ns"] = time.time_ns()
        write_json(source / "job.json", job)
        os.replace(source, self.home / "queue" / job_id)
        return job_id

    def cancel(self, job_id):
        """Drop a queued job, or ask the runner to stop a running one after its round."""
        state, job_dir = self.find(job_id)
        if state == "queue":
            write_json(job_dir / "result.json", {"verdict": "cancelled", "finished": now(), "rounds": []})
            os.replace(job_dir, self.home / "done" / job_id)
        elif state == "running":
            (job_dir / "cancel").touch()
        return state

    def queued(self):
        """Queued job directories in acceptance order."""
        jobs = [(read_json(p / "job.json", {}), p) for p in self.jobs("queue")]
        return [p for _job, p in sorted(jobs, key=lambda item: (item[0].get("accepted_ns", 0), item[1].name))]

    def queued_for(self, rig):
        return [p for p in self.queued() if read_json(p / "job.json", {}).get("rig") == rig]


def image_tx_power_dbm(path):
    """The maximum Wi-Fi TX power compiled into an ESP32-C3 app image, or None if not found.

    Searches for esp_phy's phy_init_data table; its fourteen limits are min(cap * 4, ceiling).
    The table is a word-aligned struct, so a candidate must start on a 4-byte boundary (app-image
    segments keep their load alignment in the .bin), and an all-zero limit run is no TX cap: it is
    other data that happens to precede six 0xff bytes (archive-out-11: rate_table_11b's zero tail
    and broadcast_mac.0). Several distinct caps, or none, still give None, and the queue refuses.
    """
    data = Path(path).read_bytes()
    tail = bytes(3) + b"\xff" * 6
    found = set()
    start = 0
    while (index := data.find(tail, start)) >= 0:
        start = index + 1
        if index < 16 or (index - 16) % 4:
            continue
        table = data[index - 14:index]
        if data[index - 16:index - 14] != bytes(2):
            continue
        cap = max(table)
        if cap and cap % 4 == 0 and all(value == min(cap, ceiling) for value, ceiling in zip(table, PHY_TX_CEILINGS)):
            found.add(cap // 4)
    return found.pop() if len(found) == 1 else None


def new_job_id():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(3)


def build_job(args, directory):
    """Write a job bundle (job.json and copied images) into directory."""
    images = {}
    (directory / "images").mkdir(parents=True)
    for name in ("retail", "mixed", "source"):
        path = getattr(args, name)
        if path:
            path = Path(path)
            if not path.is_file():
                raise SystemExit(f"--{name} image not found: {path}")
            shutil.copy2(path, directory / "images" / f"{name}.bin")
            images[name] = f"images/{name}.bin"
    if args.rounds < 1 or args.max_rounds < args.rounds:
        raise SystemExit("need 1 <= --rounds <= --max-rounds")
    job = {
        "id": directory.name,
        "rig": args.rig,
        "task": args.task,
        "owner": args.owner,
        "workload": args.workload,
        "security": args.security,
        "psk": args.psk,
        "softap_client": args.softap_client,
        "probe_psk": args.probe_psk,
        "rounds": args.rounds,
        "max_rounds": args.max_rounds,
        "attempts": args.attempts,
        "images": images,
    }
    write_json(directory / "job.json", job)
    return job


def verdict(rounds, requested):
    """Classify a job from its rounds; each round maps image -> final outcome."""
    valid = [r for r in rounds if r["valid"]]
    failures = {name: sum(r["outcomes"].get(name) != "passed" for r in valid) for name in ("retail", "source")}
    summary = {"valid_rounds": len(valid), "requested_rounds": requested,
               "retail_failures": failures["retail"], "source_failures": failures["source"],
               "inconclusive_attempts": sum(r["attempts"] - 1 + (not r["valid"]) for r in rounds)}
    excess = failures["source"] - failures["retail"]
    if excess >= 2:
        summary["verdict"] = "fail"
    elif len(valid) < requested:
        summary["verdict"] = "inconclusive"
    elif failures["retail"] or failures["source"]:
        summary["verdict"] = "noisy"
    else:
        summary["verdict"] = "pass"
    return summary


def decided(rounds, requested, target):
    """True once more rounds cannot change the verdict."""
    summary = verdict(rounds, requested)
    if summary["verdict"] == "fail":
        return True
    remaining = target - len(rounds)
    excess = summary["source_failures"] - summary["retail_failures"]
    return summary["valid_rounds"] >= requested and excess + remaining < 2


class Runner:
    """Run one rig's queue. One thread per rig; jobs move queue -> running -> done."""

    def __init__(self, spool, rig, rig_failures, idle_poll=5):
        self.spool, self.rig, self.rig_failures, self.idle_poll = spool, rig, rig_failures, idle_poll
        self.name = rig["name"]
        self.consecutive_rig_failures = 0
        self.needs_restore = True
        self.stopping = threading.Event()
        self.child = None

    def capture_command(self, job, job_dir, output, source_first, restore_only=False):
        rig = self.rig
        command = [rig.get("python", sys.executable), "-B", str(ANALYSIS / "capture-passive-pair.py"),
                   "--port", rig["port"], "--output", str(output), "--lock-timeout", "600",
                   "--task", f"boardq {job['id'] if job else 'restore'}"]
        if rig.get("capture"):  # tests replace the board with a stub
            command = [rig.get("python", sys.executable), rig["capture"], "--output", str(output)]
        command += ["--chip", rig.get("chip", "esp32c3")]
        if rig.get("flash_size"):
            command += ["--flash-size", rig["flash_size"]]
        if restore_only:
            return command + ["--restore-only", "--restore", str(self.spool.rig_dir(self.name) / "restore.bin")]
        command += ["--interface", rig["interface"], "--channel", str(rig["channel"]),
                    "--ssid", rig["ssid"], "--security", job["security"], "--no-restore"]
        if rig.get("ap_tx_power_dbm") is not None:
            command += ["--ap-tx-power", str(rig["ap_tx_power_dbm"])]
        for name, image in job["images"].items():
            command += [f"--{name}", str(job_dir / image)]
        if source_first:
            command.append("--source-first")
        if job["softap_client"]:
            command += ["--softap-client", "--probe-ssid", rig["probe_ssid"]]
        if rig.get("sniffer"):
            command += ["--sniffer", rig["sniffer"]]
        if rig.get("owe"):
            owe = rig["owe"]
            command += ["--owe-interface", owe["interface"], "--owe-open-ssid", owe["open_ssid"],
                        "--owe-open-bssid", owe["open_bssid"], "--owe-ssid", owe["ssid"], "--owe-bssid", owe["bssid"]]
        return command

    def environment(self, job):
        env = dict(os.environ, C3_AP_BSSID=self.rig["bssid"], PYTHONUNBUFFERED="1")
        for key, value in (("C3_AP_PSK", job and job.get("psk")), ("C3_PROBE_PSK", job and job.get("probe_psk"))):
            env.pop(key, None)
            if value:
                env[key] = value
        return env

    def execute(self, command, env, log):
        gate = getattr(self, "gate", None)
        if gate is None:
            return self.run_child(command, env, log)
        with gate.lend(self.name):
            return self.run_child(command, env, log)

    def run_child(self, command, env, log):
        with log.open("w") as stream:
            self.child = subprocess.Popen(command, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                          start_new_session=True)
            try:
                return self.child.wait(ATTEMPT_SECONDS)
            except subprocess.TimeoutExpired:
                os.killpg(self.child.pid, signal.SIGTERM)
                try:
                    self.child.wait(60)
                except subprocess.TimeoutExpired:
                    os.killpg(self.child.pid, signal.SIGKILL)
                    self.child.wait()
                return None
            finally:
                self.child = None

    def attempt(self, job, job_dir, output, source_first):
        """Run one capture; return image -> outcome, or None when the rig failed."""
        code = self.execute(self.capture_command(job, job_dir, output, source_first),
                            self.environment(job), output.parent / f"{output.name}.log")
        result = read_json(output / "outcome.json")
        if code is None or result is None:
            return None, "runner timeout" if code is None else f"capture exited {code} without outcome.json"
        outcomes = {name: s["outcome"] for name, s in result["scenarios"].items()}
        if result.get("rig_error") or "inconclusive" in outcomes.values() or set(outcomes) != set(job["images"]):
            return None, (result.get("rig_error") or result.get("error")
                          or f"incomplete capture {json.dumps(result['scenarios'])} (see {output.name}.log)")
        return outcomes, None

    def run_job(self, job_dir):
        job = read_json(job_dir / "job.json")
        started = time.monotonic()
        state = {"rig": self.name, "started": now(), "rounds": []}
        target = job["rounds"]
        round_number = 0
        while round_number < target and not self.stopping.is_set():
            if (job_dir / "cancel").exists():
                state["cancelled"] = True
                break
            round_number += 1
            source_first = round_number % 2 == 0
            record = {"round": round_number, "source_first": source_first, "attempts": 0, "valid": False,
                      "outcomes": {}, "rig_errors": []}
            for attempt in range(1, job["attempts"] + 1):
                if self.stopping.is_set():
                    return  # left in running/; serve() requeues it on restart
                record["attempts"] = attempt
                output = job_dir / "rounds" / f"{round_number:02d}.{attempt}"
                output.parent.mkdir(exist_ok=True)
                write_json(job_dir / "progress.json", {"round": round_number, "attempt": attempt, "target": target})
                outcomes, error = self.attempt(job, job_dir, output, source_first)
                self.needs_restore = True
                if self.stopping.is_set():
                    return
                if outcomes is not None:
                    self.consecutive_rig_failures = 0
                    record.update(valid=True, outcomes=outcomes, directory=f"rounds/{output.name}")
                    break
                record["rig_errors"].append(error)
                self.consecutive_rig_failures += 1
                if self.consecutive_rig_failures >= self.rig_failures:
                    self.mark_down(f"{self.consecutive_rig_failures} rig failures in a row; last: {error}")
                    break
                self.backoff(min(30, 5 * attempt))
            state["rounds"].append(record)
            if record["valid"] and set(record["outcomes"].values()) != {"passed"}:
                target = job["max_rounds"]  # any failure: gather enough rounds to compare rates
            if self.spool.down_reason(self.name) or decided(state["rounds"], job["rounds"], target):
                break
        if self.stopping.is_set() and not state.get("cancelled"):
            return  # left in running/; serve() requeues it on restart
        result = {**state, **verdict(state["rounds"], job["rounds"]), "finished": now(),
                  "board_seconds": round(time.monotonic() - started, 1)}
        if state.get("cancelled"):
            result["verdict"] = "cancelled"
        write_json(job_dir / "result.json", result)
        (job_dir / "progress.json").unlink(missing_ok=True)
        with (self.spool.rig_dir(self.name) / "history.jsonl").open("a") as history:
            history.write(json.dumps({"id": job["id"], "workload": job["workload"], "owner": job["owner"],
                                      "submitted": job.get("submitted"), "started": result["started"],
                                      "finished": result["finished"], "board_seconds": result["board_seconds"],
                                      "verdict": result["verdict"],
                                      "rounds": [{"outcomes": r["outcomes"], "valid": r["valid"],
                                                  "attempts": r["attempts"]} for r in result["rounds"]]}) + "\n")
        os.replace(job_dir, self.spool.home / "done" / job_dir.name)

    def backoff(self, seconds):
        self.stopping.wait(seconds)

    def mark_down(self, reason):
        (self.spool.rig_dir(self.name) / "down").write_text(f"{now()} {reason}\n")

    def restore(self):
        output = self.spool.rig_dir(self.name) / "restore" / now().replace(":", "")
        output.parent.mkdir(exist_ok=True)
        code = self.execute(self.capture_command(None, None, output, False, restore_only=True),
                            self.environment(None), output.parent / f"{output.name}.log")
        if code == 0:
            self.needs_restore = False
        else:
            self.mark_down(f"timer firmware restore failed (see {output}.log)")

    def take(self):
        for job_dir in self.spool.queued_for(self.name):
            claimed = self.spool.home / "running" / job_dir.name
            try:
                os.rename(job_dir, claimed)
            except FileNotFoundError:
                continue  # cancelled meanwhile
            return claimed
        return None

    def loop(self):
        while not self.stopping.is_set():
            if self.spool.down_reason(self.name):
                self.consecutive_rig_failures = 0  # counted afresh once rig-up clears the mark
                self.stopping.wait(self.idle_poll)
                continue
            job_dir = self.take()
            if job_dir:
                self.run_job(job_dir)
            elif self.needs_restore and self.rig.get("restore", True):
                self.restore()
            else:
                self.stopping.wait(self.idle_poll)


class Gate:
    """Hold every unleased gated port open with TIOCEXCL so nothing else can open it (EBUSY).

    A unit is gated unless its rigs.json/boards.json entry says "gate": false (a board with its own
    long-running owner, e.g. a logger). The gate lets go of a port while the unit is held (a lease)
    or while the rig's runner is using it, and takes it back afterwards. A lease that ran out more
    than the grace period ago is released ("expired"); a board is then reflashed with
    boards/<name>/restore.bin if it has one, and a rig's runner restores its timer firmware.
    State goes to gate.json for `status`. Output from held ports is read and discarded."""

    def __init__(self, spool, runners=(), poll=GATE_POLL_SECONDS, opener=None):
        self.spool, self.poll = spool, poll
        self.runners = {runner.name: runner for runner in runners}
        self.fds, self.lent, self.state = {}, set(), {}
        self.lock = threading.Lock()
        self.stopping = threading.Event()
        self.opener = opener or self.open_exclusive
        for runner in runners:
            runner.gate = self

    @staticmethod
    def open_exclusive(port):
        fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            fcntl.ioctl(fd, termios.TIOCEXCL)
        except OSError:
            os.close(fd)
            raise
        return fd

    def units(self):
        units = {name: (rig["port"], rig) for name, rig in self.spool.rigs().items()}
        units.update({name: (board_port(board), board) for name, board in self.spool.boards().items()})
        return {name: unit for name, unit in units.items() if unit[1].get("gate", True)}

    def drop(self, name):
        fd = self.fds.pop(name, None)
        if fd is not None:
            try:
                fcntl.ioctl(fd, termios.TIOCNXCL)  # exclusivity outlives our fd if anything else has it open
            except OSError:
                pass  # the device vanished
            os.close(fd)

    @contextmanager
    def lend(self, name):
        """For the runner: release the port for the duration of a capture."""
        with self.lock:
            self.lent.add(name)
            self.drop(name)
        try:
            yield
        finally:
            with self.lock:
                self.lent.discard(name)

    def expire(self, name, entry, hold):
        release(self.spool, name, f"expired (lease until {hold['until']})", by="gate", force=True)
        image = self.spool.unit_dir(name) / "restore.bin"
        if name in self.spool.boards() and image.is_file():
            command = [entry.get("python", sys.executable), "-m", "esptool", "--chip", entry.get("chip", "auto"),
                       "-p", board_port(entry), "write-flash", "0x0", str(image)]
            log = self.spool.unit_dir(name) / "restore.log"
            with log.open("a") as stream:
                stream.write(f"{now()} {shlex.join(command)}\n")
                stream.flush()
                code = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, timeout=300).returncode
            if code:
                (self.spool.unit_dir(name) / "down").write_text(f"{now()} restore after expiry failed (see {log})\n")
        elif name in self.runners:
            self.runners[name].needs_restore = True

    def step(self):
        state = {}
        for name, (port, entry) in self.units().items():
            hold = current_hold(self.spool, name)
            if hold and lease_expired(hold):
                with self.lock:
                    self.drop(name)
                try:
                    self.expire(name, entry, hold)
                except Exception as error:
                    print(f"gate: expiring {name} failed: {error}", file=sys.stderr, flush=True)
                hold = current_hold(self.spool, name)
            with self.lock:
                if name in self.lent:
                    state[name] = "lent to the queue"
                elif hold:
                    self.drop(name)
                    state[name] = f"leased to {hold['by']}"
                elif not os.path.exists(port):
                    self.drop(name)
                    state[name] = "absent"
                else:
                    if name in self.fds:
                        try:
                            os.read(self.fds[name], 4096)  # discard output; also notices a vanished device
                        except BlockingIOError:
                            pass
                        except OSError:
                            self.drop(name)
                    if name not in self.fds:
                        try:
                            self.fds[name] = self.opener(port)
                        except OSError as error:
                            state[name] = f"UNGATED: {error.strerror or error} (someone has it open without a lease)"
                            continue
                    state[name] = "gated"
        if state != self.state:
            self.state = state
            write_json(self.spool.home / "gate.json", {"at": now(), "units": state})
        return state

    def loop(self):
        while not self.stopping.is_set():
            try:
                self.step()
            except Exception as error:  # never let the gate thread die quietly
                print(f"gate: {error}", file=sys.stderr, flush=True)
            self.stopping.wait(self.poll)
        with self.lock:
            for name in list(self.fds):
                self.drop(name)


def serve(spool, args):
    rigs = spool.rigs()
    if not rigs:
        raise SystemExit(f"no rigs in {spool.home / 'rigs.json'}")
    # A job left in running/ by a crash goes back to the head of the queue.
    for job_dir in spool.jobs("running"):
        shutil.rmtree(job_dir / "rounds", ignore_errors=True)
        os.replace(job_dir, spool.home / "queue" / job_dir.name)
    runners = [Runner(spool, rig, args.rig_failures) for rig in rigs.values()
               if not args.rig or rig["name"] in args.rig]
    for runner in runners:
        if runner.rig.get("restore", True) and not (spool.rig_dir(runner.name) / "restore.bin").is_file():
            raise SystemExit(f"rig {runner.name} has no rigs/{runner.name}/restore.bin (see install-restore)")

    gate = Gate(spool, runners)

    def stop(_signum, _frame):
        gate.stopping.set()
        for runner in runners:
            runner.stopping.set()
            if runner.child:
                os.killpg(runner.child.pid, signal.SIGTERM)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    threads = [threading.Thread(target=r.loop, name=r.name) for r in runners]
    threads.append(threading.Thread(target=gate.loop, name="gate"))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


def status(spool):
    lines = []
    for name, rig in spool.rigs().items():
        down = spool.down_reason(name)
        cap = rig.get("max_tx_power_dbm")
        lines.append(f"rig {name}: {rig['chip']} channel {rig['channel']} {rig['ssid']} {rig['bssid']}"
                     + (f" max {cap} dBm" if cap is not None else "")
                     + (f" AP {rig['ap_tx_power_dbm']} dBm" if rig.get("ap_tx_power_dbm") is not None else "")
                     + (f"  DOWN: {down}" if down else "")
                     + (" OVERDUE" if down and (h := current_hold(spool, name)) and "OVERDUE" in hold_text(h) else ""))
    for name, board in spool.boards().items():
        hold = current_hold(spool, name)
        down = spool.down_reason(name)
        present = "present" if os.path.exists(board_port(board)) else "ABSENT"
        state = f"HELD {hold_text(hold)}" if hold else (f"DOWN: {down}" if down else (
            "free" if board.get("gate", True) else "NOT GATED (has its own long-running owner; lease it anyway)"))
        lines.append(f"board {name}: {board.get('chip', '?')} {board.get('mac', '')} {present}  {state}"
                     + (f"  ({board['note']})" if board.get("note") else ""))
    gate = read_json(spool.home / "gate.json")
    if gate:
        lines.append(f"gate ({gate['at'][11:19]}Z): " + ", ".join(f"{n} {st}" for n, st in sorted(gate["units"].items())))
    else:
        lines.append("gate: not running (holds are advisory only)")
    for state in ("running", "queue"):
        for position, job_dir in enumerate(spool.jobs(state) if state == "running" else spool.queued(), 1):
            job = read_json(job_dir / "job.json", {})
            progress = read_json(job_dir / "progress.json")
            detail = f"round {progress['round']}/{progress['target']} attempt {progress['attempt']}" \
                if progress else ("" if state == "running" else f"#{position}")
            lines.append(f"{state:7} {job_dir.name} rig={job.get('rig')} owner={job.get('owner')} "
                         f"workload={job.get('workload')} {detail}")
    return "\n".join(lines)


def wait(spool, job_id, timeout):
    deadline = time.monotonic() + timeout
    last = None
    while True:
        state, job_dir = spool.find(job_id)
        if state == "done":
            result = read_json(job_dir / "result.json")
            print(json.dumps({k: v for k, v in result.items() if k != "rounds"}, indent=2))
            return {"pass": 0, "noisy": 0, "fail": 1}.get(result["verdict"], 75)
        position = None
        if state == "queue":
            mine = read_json(job_dir / "job.json")["rig"]
            position = [p.name for p in spool.queued_for(mine)].index(job_id) + 1
        note = f"{state}" + (f" #{position}" if position else "")
        if note != last:
            print(f"{now()} {job_id} {note}", file=sys.stderr, flush=True)
            last = note
        if time.monotonic() >= deadline:
            return 75
        time.sleep(5)


RESERVED = "reserved by "


def parse_duration(text):
    """'90m', '2h', '45s' or plain minutes -> seconds."""
    text = text.strip().lower()
    units = {"s": 1, "m": 60, "h": 3600}
    try:
        if text[-1:] in units:
            seconds = float(text[:-1]) * units[text[-1]]
        else:
            seconds = float(text) * 60
    except ValueError:
        raise SystemExit(f"bad duration {text!r} (use e.g. 45m or 2h)")
    if seconds <= 0:
        raise SystemExit("duration must be positive")
    if seconds > MAX_LEASE_HOURS * 3600:
        raise SystemExit(f"leases are at most {MAX_LEASE_HOURS} h; renew instead")
    return seconds


def board_port(board):
    return board.get("port") or USB_JTAG_PORT.format(mac=board["mac"].upper())


def resolve(spool, ref):
    """A rig or board name, a board's MAC, or a rig's or board's serial port -> its name."""
    rigs, boards = spool.rigs(), spool.boards()
    if ref in rigs or ref in boards:
        return ref
    want = ref.upper()
    for name, board in boards.items():
        if want in (board.get("mac", "").upper(), board_port(board).upper()):
            return name
    for name, rig in rigs.items():
        if want == rig["port"].upper() or (len(want) == 17 and want in rig["port"].upper()):
            return name
    raise SystemExit(f"unknown rig or board {ref!r}; rigs {sorted(rigs)}, boards {sorted(boards)}")


def current_hold(spool, name):
    """The open reservation for NAME as logged ({by, reason, at, until?}), or None."""
    path = spool.unit_dir(name) / "reservations.jsonl"
    opened = None
    if path.exists():
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            if entry["event"] == "reserve":
                opened = entry
            elif entry["event"] == "renew" and opened:
                opened = dict(opened, until=entry["until"])
            elif entry["event"] == "release":
                opened = None
    mark = spool.down_reason(name)
    if not mark or RESERVED not in mark:
        return None
    if opened is None:  # a mark without a log entry (hand-written): recover what the mark says
        at, _, rest = mark.partition(" ")
        by, _, reason = rest[len(RESERVED):].partition(": ")
        opened = {"by": by, "reason": reason, "at": at}
    return opened


def reserve(spool, rig, by, reason, seconds=None):
    """Hold a rig or board outside the queue: marks it down (the runner skips a held rig) and logs it."""
    rig = resolve(spool, rig)
    if spool.down_reason(rig):
        raise SystemExit(f"{rig} is already down: {spool.down_reason(rig)}")
    if [p for p in spool.jobs("running") if read_json(p / "job.json", {}).get("rig") == rig]:
        raise SystemExit(f"rig {rig} is running a queued job; wait for it")
    start = now()
    until = None
    if seconds:
        until = (datetime.fromisoformat(start) + timedelta(seconds=seconds)).isoformat(timespec="seconds")
    (spool.unit_dir(rig) / "down").write_text(
        f"{start} {RESERVED}{by}: {reason}" + (f" (until {until})" if until else "") + "\n")
    entry = {"event": "reserve", "by": by, "reason": reason, "at": start}
    if until:
        entry["until"] = until
    with (spool.unit_dir(rig) / "reservations.jsonl").open("a") as log:
        log.write(json.dumps(entry) + "\n")
    print(f"{rig} reserved by {by}" + (f" until {until}" if until else ""))
    return rig


def release(spool, rig, note="", by=None, force=False):
    rig = resolve(spool, rig)
    mark = spool.down_reason(rig) or ""
    if RESERVED not in mark:
        raise SystemExit(f"{rig} is not reserved (down mark: {mark or 'none'}); use rig-up for other marks")
    holder = (current_hold(spool, rig) or {}).get("by")
    if by and holder and by != holder and not force:
        raise SystemExit(f"{rig} is held by {holder}, not {by}; ask them, or use --force (logged)")
    end = now()
    started = mark.split(" ", 1)[0]
    seconds = round((datetime.fromisoformat(end) - datetime.fromisoformat(started)).total_seconds(), 1)
    entry = {"event": "release", "at": end, "seconds": seconds, "note": note}
    if by:
        entry["by"] = by
    if force and by != holder:
        entry["forced_from"] = holder
    with (spool.unit_dir(rig) / "reservations.jsonl").open("a") as log:
        log.write(json.dumps(entry) + "\n")
    (spool.unit_dir(rig) / "down").unlink(missing_ok=True)
    print(f"{rig} released after {seconds / 60:.1f} min")
    return rig


def renew(spool, ref, by, seconds):
    name = resolve(spool, ref)
    hold = current_hold(spool, name)
    if not hold or hold["by"] != by:
        raise SystemExit(f"{name} is not held by {by}" + (f" (held by {hold['by']})" if hold else ""))
    until = (datetime.fromisoformat(now()) + timedelta(seconds=seconds)).isoformat(timespec="seconds")
    mark = spool.unit_dir(name) / "down"
    text = mark.read_text().split(" (until ")[0].rstrip("\n")
    mark.write_text(f"{text} (until {until})\n")
    with (spool.unit_dir(name) / "reservations.jsonl").open("a") as log:
        log.write(json.dumps({"event": "renew", "by": by, "at": now(), "until": until}) + "\n")
    print(f"{name} renewed by {by} until {until}")


def lease_expired(hold, at=None, grace=EXPIRY_GRACE_SECONDS):
    if not hold or not hold.get("until"):
        return False
    return datetime.fromisoformat(at or now()) > datetime.fromisoformat(hold["until"]) + timedelta(seconds=grace)


def wait_and_reserve(spool, ref, by, reason, seconds, timeout, poll=2.0):
    """Queue for a held unit; take it when it's free and this is the oldest live request."""
    name = resolve(spool, ref)
    requests = spool.unit_dir(name) / "requests"
    requests.mkdir(exist_ok=True)
    mine = requests / f"{time.time():.6f}-{os.getpid()}"
    mine.write_text(json.dumps({"by": by, "pid": os.getpid(), "at": now()}))
    deadline = time.monotonic() + timeout
    try:
        while True:
            live = []
            for request in sorted(requests.iterdir()):
                pid = read_json(request, {}).get("pid")
                try:
                    os.kill(pid, 0)
                    live.append(request)
                except (OSError, TypeError):
                    request.unlink(missing_ok=True)  # its waiter died
            if live and live[0] == mine and not spool.down_reason(name):
                try:
                    reserve(spool, name, by, reason, seconds)
                    return 0
                except SystemExit:
                    pass  # lost a race with a hand reservation or a queued job; keep waiting
            if time.monotonic() >= deadline:
                print(f"{name}: still held after {timeout} s; gave up", file=sys.stderr)
                return 75
            time.sleep(poll)
    finally:
        mine.unlink(missing_ok=True)


def check(spool, ref, by):
    """0 if REF is free or held by BY; 1 (and who holds it) otherwise. Run before touching a board."""
    name = resolve(spool, ref)
    hold = current_hold(spool, name)
    if hold is None:
        down = spool.down_reason(name)
        if down:
            print(f"{name} is down: {down}")
            return 1
        print(f"{name} is free: take a lease with `hold {name} --by {by} --for DURATION --reason ...` to use it")
        return 0
    if hold["by"] == by:
        if lease_expired(hold, grace=0):
            print(f"{name}: your lease ran out at {hold['until']}; renew it now (the gate reclaims it "
                  f"{EXPIRY_GRACE_SECONDS // 60} min after)")
            return 1
        print(f"{name} is held by you ({by}) since {hold['at']}" + (f" until {hold['until']}" if hold.get("until") else ""))
        return 0
    print(f"{name} is held by {hold['by']} since {hold['at']}: {hold['reason']}")
    return 1


def hold_text(hold, at=None):
    """ 'by X since HH:MM (N min), until HH:MM OVERDUE: reason' """
    at = datetime.fromisoformat(at or now())
    since = datetime.fromisoformat(hold["at"])
    text = f"by {hold['by']} since {hold['at'][11:16]}Z ({(at - since).total_seconds() / 60:.0f} min)"
    if hold.get("until"):
        text += f", until {hold['until'][11:16]}Z"
        if at > datetime.fromisoformat(hold["until"]):
            text += " OVERDUE"
    return text + f": {hold['reason']}"


def reserved_seconds(spool, rig, since=None):
    """Closed reservations' seconds, plus an open one counted up to now."""
    path = spool.unit_dir(rig) / "reservations.jsonl"
    total, count, opened = 0.0, 0, None
    if path.exists():
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            if entry["event"] == "reserve":
                opened = entry["at"]
            elif entry["event"] == "release" and opened:
                if not since or opened >= since:
                    total += entry["seconds"]
                    count += 1
                opened = None
    if opened and (not since or opened >= since):
        total += (datetime.fromisoformat(now()) - datetime.fromisoformat(opened)).total_seconds()
        count += 1
    return round(total, 1), count


def stats(spool, rig_filter=None, since=None):
    rows = {}
    for name in spool.rigs():
        if rig_filter and name != rig_filter:
            continue
        path = spool.rig_dir(name) / "history.jsonl"
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            if since and entry["started"] < since:
                continue
            row = rows.setdefault((name, entry["workload"]), {
                "jobs": 0, "verdicts": {}, "retail": [0, 0], "source": [0, 0], "inconclusive_attempts": 0,
                "board_seconds": 0.0, "wait_seconds": 0.0, "first": entry["started"], "last": entry["finished"]})
            row["jobs"] += 1
            row["verdicts"][entry["verdict"]] = row["verdicts"].get(entry["verdict"], 0) + 1
            row["board_seconds"] += entry["board_seconds"]
            if entry.get("submitted"):
                row["wait_seconds"] += (datetime.fromisoformat(entry["started"])
                                        - datetime.fromisoformat(entry["submitted"])).total_seconds()
            row["last"] = max(row["last"], entry["finished"])
            for record in entry["rounds"]:
                row["inconclusive_attempts"] += record["attempts"] - 1 + (not record["valid"])
                if record["valid"]:
                    for image in ("retail", "source"):
                        if image in record["outcomes"]:
                            row[image][0] += record["outcomes"][image] == "passed"
                            row[image][1] += 1
    report = {"rigs": {}, "workloads": []}
    for (name, workload), row in sorted(rows.items()):
        report["workloads"].append({
            "rig": name, "workload": workload, "jobs": row["jobs"], "verdicts": row["verdicts"],
            "retail_pass_rate": f"{row['retail'][0]}/{row['retail'][1]}",
            "source_pass_rate": f"{row['source'][0]}/{row['source'][1]}",
            "inconclusive_attempts": row["inconclusive_attempts"],
            "mean_board_seconds": round(row["board_seconds"] / row["jobs"], 1),
            "mean_wait_seconds": round(row["wait_seconds"] / row["jobs"], 1),
        })
        rig = report["rigs"].setdefault(name, {"jobs": 0, "board_seconds": 0.0, "first": row["first"],
                                               "last": row["last"]})
        rig["jobs"] += row["jobs"]
        rig["board_seconds"] += row["board_seconds"]
        rig["first"], rig["last"] = min(rig["first"], row["first"]), max(rig["last"], row["last"])
    for name in spool.rigs():
        if rig_filter and name != rig_filter:
            continue
        seconds, count = reserved_seconds(spool, name, since)
        if count:
            rig = report["rigs"].setdefault(name, {"jobs": 0, "board_seconds": 0.0, "first": now(), "last": now()})
            rig["reserved_seconds"], rig["reservations"] = seconds, count
    for rig in report["rigs"].values():
        span = (datetime.fromisoformat(rig["last"]) - datetime.fromisoformat(rig["first"])).total_seconds()
        rig["busy_fraction"] = round(rig["board_seconds"] / span, 3) if span > 0 else None
        rig["board_seconds"] = round(rig["board_seconds"], 1)
    return report


def pick(spool):
    candidates = [(len(spool.queued_for(n)) + len(
        [p for p in spool.jobs("running") if read_json(p / "job.json", {}).get("rig") == n]), n)
        for n in spool.rigs() if not spool.down_reason(n)]
    if not candidates:
        raise SystemExit("every rig is down")
    return min(candidates)[1]


def rig_env(rig):
    owe = rig.get("owe") or {}
    values = {"C3_SCAN_CHANNEL": rig["channel"], "C3_AP_SSID": rig["ssid"], "C3_AP_BSSID": rig["bssid"],
              "C3_PROBE_SSID": rig["probe_ssid"], "C3_RIG": rig["name"],
              # The board's chip and flash size; images for the rig must be built for them.
              "C3_RIG_CHIP": rig.get("chip", "esp32c3"), "C3_RIG_FLASH_SIZE": rig.get("flash_size", ""),
              # Optional TX power cap for every image built for the rig; empty builds at the default.
              "C3_MAX_TX_POWER_DBM": rig.get("max_tx_power_dbm", ""),
              # Optional OWE-transition pair on a spare card; empty when the rig has none.
              "C3_OWE_OPEN_SSID": owe.get("open_ssid", ""), "C3_OWE_SSID": owe.get("ssid", ""),
              # The hidden OWE BSS's BSSID: the diagnostic keeps that BSS's identity as the rig's own.
              "C3_OWE_BSSID": owe.get("bssid", "")}
    return "\n".join(f"export {k}={shlex.quote(str(v))}" for k, v in values.items())


def remote(host, *arguments, check=True, capture=False):
    command = ["ssh", host, shlex.join(["python3", "-B", REMOTE_TOOL, *arguments])]
    return subprocess.run(command, check=check, text=True, stdout=subprocess.PIPE if capture else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", help="rig host to act on over ssh (default: this machine)")
    commands = parser.add_subparsers(dest="command", required=True)

    submit = commands.add_parser("submit", help="copy images into a new job and queue it; prints the job id")
    submit.add_argument("--rig", required=True)
    submit.add_argument("--retail", required=True)
    submit.add_argument("--source", required=True)
    submit.add_argument("--mixed")
    submit.add_argument("--workload", required=True, help="label for statistics, e.g. wpa2+softap+extra")
    submit.add_argument("--task", default="Paired Wi-Fi diagnostic")
    submit.add_argument("--owner", default=os.environ.get("BOARDQ_OWNER") or os.environ.get("USER", "unknown"))
    submit.add_argument("--security", default="open", choices=SECURITIES)
    submit.add_argument("--psk", default=os.environ.get("C3_AP_PSK") or None)
    submit.add_argument("--softap-client", action="store_true")
    submit.add_argument("--probe-psk", default=os.environ.get("C3_PROBE_PSK") or None)
    submit.add_argument("--rounds", type=int, default=1)
    submit.add_argument("--max-rounds", type=int, help="rounds to reach once any image fails (default rounds+4)")
    submit.add_argument("--attempts", type=int, default=3, help="tries per round when the rig fails")

    commands.add_parser("accept", help=argparse.SUPPRESS).add_argument("job")
    st = commands.add_parser("status", help="rigs, boards, holds and pending jobs")
    st.add_argument("--all-hosts", action="store_true",
                    help=f"ask every rig host over ssh (BOARDQ_HOSTS, default: {DEFAULT_HOSTS})")
    waiter = commands.add_parser("wait", help="block until a job finishes; exit 0 pass/noisy, 1 fail, 75 other")
    waiter.add_argument("job")
    waiter.add_argument("--timeout", type=int, default=6 * 3600)
    fetch = commands.add_parser("fetch", help="copy a finished job's results (not its images) to a directory")
    fetch.add_argument("job")
    fetch.add_argument("destination", type=Path)
    commands.add_parser("cancel", help="drop a queued job or stop a running one after its round").add_argument("job")
    statistics = commands.add_parser("stats", help="per rig and workload: pass rates, board time, waits")
    statistics.add_argument("--rig")
    statistics.add_argument("--since", help="ISO timestamp")
    commands.add_parser("rigs", help="rig definitions as JSON")
    commands.add_parser("rig-env", help="shell exports to build images for a rig").add_argument("rig")
    commands.add_parser("pick", help="name the up rig with the fewest pending jobs")
    res = commands.add_parser("reserve", aliases=["hold"],
                              help="hold a rig or board by hand (outside the queue), logged")
    res.add_argument("rig", help="rig or board name, board MAC, or serial port")
    res.add_argument("--by", required=True, help="who (lane or worker)")
    res.add_argument("--reason", required=True)
    res.add_argument("--for", dest="duration", required=True,
                     help=f"lease length, e.g. 45m or 2h (at most {MAX_LEASE_HOURS} h); the gate reclaims the "
                          f"board {EXPIRY_GRACE_SECONDS // 60} min after it runs out, so renew in time")
    res.add_argument("--wait", type=int, metavar="SECONDS",
                     help="if it's held, queue for it (first come, first served) for up to SECONDS")
    ren = commands.add_parser("renew", help="extend your lease from now")
    ren.add_argument("rig")
    ren.add_argument("--by", required=True)
    ren.add_argument("--for", dest="duration", required=True)
    rel = commands.add_parser("release", help="end a hold, logged")
    rel.add_argument("rig")
    rel.add_argument("--note", default="")
    rel.add_argument("--by", help="who is releasing; refused if someone else holds it")
    rel.add_argument("--force", action="store_true", help="release someone else's hold (logged)")
    chk = commands.add_parser("check", help="exit 0 if a rig/board is free or held by --by, else 1")
    chk.add_argument("rig")
    chk.add_argument("--by", required=True)
    up = commands.add_parser("rig-up", help="clear a rig's down mark")
    up.add_argument("rig")
    install = commands.add_parser("install-restore", help="freeze a rig's timer firmware image")
    install.add_argument("rig")
    install.add_argument("image", type=Path)
    server = commands.add_parser("serve", help="run the rigs' queues (one thread per rig)")
    server.add_argument("--rig", action="append", help="serve only these rigs")
    server.add_argument("--rig-failures", type=int, default=4, help="consecutive rig failures before marking down")
    args = parser.parse_args()
    if args.command == "hold":
        args.command = "reserve"
    if args.command == "submit" and args.max_rounds is None:
        args.max_rounds = args.rounds + 4

    if args.command == "status" and args.all_hosts:
        return all_hosts_status()
    if args.host and args.command not in ("serve", "accept", "install-restore", "rig-up"):
        return remote_main(args)
    spool = Spool()
    if args.command == "submit":
        job_id = new_job_id()
        build_job(args, spool.home / "incoming" / job_id)
        print(spool.accept(job_id))
    elif args.command == "accept":
        print(spool.accept(args.job))
    elif args.command == "status":
        print(status(spool))
    elif args.command == "wait":
        return wait(spool, args.job, args.timeout)
    elif args.command == "fetch":
        state, job_dir = spool.find(args.job)
        if state != "done":
            raise SystemExit(f"{args.job} is {state}")
        shutil.copytree(job_dir, args.destination / args.job, ignore=shutil.ignore_patterns("images"),
                        dirs_exist_ok=True)
        print(args.destination / args.job)
    elif args.command == "cancel":
        print(f"{args.job}: was {spool.cancel(args.job)}")
    elif args.command == "stats":
        print(json.dumps(stats(spool, args.rig, args.since), indent=2))
    elif args.command == "rigs":
        print(json.dumps(spool.rigs(), indent=2))
    elif args.command == "rig-env":
        rigs = spool.rigs()
        if args.rig not in rigs:
            raise SystemExit(f"unknown rig {args.rig!r}; have {sorted(rigs)}")
        print(rig_env(rigs[args.rig]))
    elif args.command == "pick":
        print(pick(spool))
    elif args.command == "reserve":
        seconds = parse_duration(args.duration)
        if args.wait is not None:
            return wait_and_reserve(spool, args.rig, args.by, args.reason, seconds, args.wait)
        reserve(spool, args.rig, args.by, args.reason, seconds)
    elif args.command == "renew":
        renew(spool, args.rig, args.by, parse_duration(args.duration))
    elif args.command == "release":
        release(spool, args.rig, args.note, args.by, args.force)
    elif args.command == "check":
        return check(spool, args.rig, args.by)
    elif args.command == "rig-up":
        (spool.rig_dir(args.rig) / "down").unlink(missing_ok=True)
    elif args.command == "install-restore":
        rigs = spool.rigs()
        if args.rig not in rigs:
            raise SystemExit(f"unknown rig {args.rig!r}")
        problem = esp_image.mismatch(args.image, rigs[args.rig]["chip"], rigs[args.rig].get("flash_size"))
        if problem:
            raise SystemExit(f"rig {args.rig}: {problem}")
        shutil.copy2(args.image, spool.rig_dir(args.rig) / "restore.bin")
    elif args.command == "serve":
        serve(spool, args)
    return 0


def remote_main(args):
    host = args.host
    if args.command == "submit":
        job_id = new_job_id()
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary) / job_id
            build_job(args, bundle)
            subprocess.run(["rsync", "-a", f"{bundle}/", f"{host}:.local/share/c3-boardq/incoming/{job_id}/"],
                           check=True)
        result = remote(host, "accept", job_id, capture=True)
        print(result.stdout.strip())
        return 0
    if args.command == "fetch":
        args.destination.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rsync", "-a", "--exclude", "images/",
                        f"{host}:.local/share/c3-boardq/done/{args.job}/", f"{args.destination / args.job}/"],
                       check=True)
        print(args.destination / args.job)
        return 0
    forwarded = [args.command]
    if args.command in ("wait", "cancel", "rig-env"):
        forwarded.append(args.job if args.command != "rig-env" else args.rig)
    if args.command == "wait":
        forwarded += ["--timeout", str(args.timeout)]
    if args.command == "reserve":
        parse_duration(args.duration)
        forwarded += [args.rig, "--by", args.by, "--reason", args.reason, "--for", args.duration] + (
            ["--wait", str(args.wait)] if args.wait is not None else [])
    if args.command == "renew":
        parse_duration(args.duration)
        forwarded += [args.rig, "--by", args.by, "--for", args.duration]
    if args.command == "release":
        forwarded += [args.rig, "--note", args.note] + (["--by", args.by] if args.by else []) + (
            ["--force"] if args.force else [])
    if args.command == "check":
        forwarded += [args.rig, "--by", args.by]
    if args.command == "stats":
        forwarded += (["--rig", args.rig] if args.rig else []) + (["--since", args.since] if args.since else [])
    return remote(host, *forwarded, check=False).returncode


def all_hosts_status():
    code = 0
    for host in os.environ.get("BOARDQ_HOSTS", DEFAULT_HOSTS).split():
        print(f"== {host}", flush=True)
        if remote(host, "status", check=False).returncode:
            print(f"(status on {host} failed)")
            code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
