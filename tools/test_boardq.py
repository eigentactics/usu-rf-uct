# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest

ANALYSIS = Path(__file__).resolve().parent
# boardq and capture-passive-pair.py import their siblings (esp_image, live_activity, ...) the way
# they do when run as scripts from tools/; restore sys.path once they are loaded.
_saved_path = list(sys.path)
sys.path.insert(0, str(ANALYSIS))
try:
    spec = importlib.util.spec_from_file_location("boardq", ANALYSIS / "boardq.py")
    boardq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(boardq)
    spec = importlib.util.spec_from_file_location("capture_passive_pair", ANALYSIS / "capture-passive-pair.py")
    capture_passive_pair = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(capture_passive_pair)
    import esp_image
finally:
    sys.path[:] = _saved_path


def app_header(chip="esp32c3", flash_size="4MB"):
    """A 24-byte esp_image_header_t: magic, flash size nibble, chip id at bytes 12-13."""
    head = bytearray(24)
    head[0], head[1], head[2] = 0xE9, 3, 2
    head[3] = esp_image.FLASH_SIZES.index(flash_size) << 4 | 0xf
    head[12:14] = esp_image.CHIP_IDS[chip].to_bytes(2, "little")
    return bytes(head)

# Stands in for capture-passive-pair.py: pops the next planned outcome per call.
STUB = textwrap.dedent('''
    import argparse, json, os, sys
    from pathlib import Path
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--restore-only", action="store_true")
    parser.add_argument("--source-first", action="store_true")
    args, rest = parser.parse_known_args()
    plan_path = Path(os.environ["BOARDQ_STUB_PLAN"])
    plan = json.loads(plan_path.read_text())
    with open(os.environ["BOARDQ_STUB_CALLS"], "a") as calls:
        calls.write(json.dumps({"restore": args.restore_only, "source_first": args.source_first,
                                "argv": sys.argv[1:], "bssid": os.environ.get("C3_AP_BSSID"),
                                "psk": os.environ.get("C3_AP_PSK")}) + "\\n")
    args.output.mkdir(parents=True)
    if args.restore_only:
        sys.exit(0)
    step = plan.pop(0)
    plan_path.write_text(json.dumps(plan))
    order = ["source", "retail"] if args.source_first else ["retail", "source"]
    if step == "rig":
        outcome = {"order": order, "scenarios": {}, "rig_error": "test AP could not start"}
    else:
        retail, source = step
        outcome = {"order": order, "rig_error": None,
                   "scenarios": {"retail": {"outcome": retail}, "source": {"outcome": source}}}
    (args.output / "outcome.json").write_text(json.dumps(outcome))
    sys.exit(0 if step != "rig" and step == ["passed", "passed"] else 1)
''')


class BoardQueueTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.spool = boardq.Spool(root / "spool")
        stub = root / "stub.py"
        stub.write_text(STUB)
        self.rig = {"name": "r1", "port": "/dev/null", "interface": "wlan9", "channel": 1,
                    "ssid": "Rig-1", "bssid": "02:43:33:50:52:31", "probe_ssid": "Rig-1-Probe",
                    "capture": str(stub)}
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
        self.plan = root / "plan.json"
        self.calls = root / "calls.jsonl"
        self.calls.touch()
        os.environ.update(BOARDQ_STUB_PLAN=str(self.plan), BOARDQ_STUB_CALLS=str(self.calls))
        self.images = root / "images"
        self.images.mkdir()
        for name in ("retail", "source"):
            (self.images / f"{name}.bin").write_bytes(app_header() + name.encode())
        self.backoff = boardq.Runner.backoff
        boardq.Runner.backoff = lambda _runner, _seconds: None

    def tearDown(self):
        boardq.Runner.backoff = self.backoff
        self.temporary.cleanup()

    def submit(self, rounds=1, max_rounds=None, attempts=3, psk=None):
        args = argparse.Namespace(rig="r1", retail=self.images / "retail.bin", source=self.images / "source.bin",
                                  mixed=None, workload="test", task="t", owner="o", security="open", psk=psk,
                                  softap_client=False, probe_psk=None, rounds=rounds,
                                  max_rounds=max_rounds or rounds + 4, attempts=attempts)
        job_id = boardq.new_job_id()
        boardq.build_job(args, self.spool.home / "incoming" / job_id)
        return self.spool.accept(job_id)

    def run_queue(self, plan, rig_failures=4):
        self.plan.write_text(json.dumps(plan))
        runner = boardq.Runner(self.spool, self.rig, rig_failures)
        while (job_dir := runner.take()):
            runner.run_job(job_dir)
        return runner

    def result(self, job_id):
        return boardq.read_json(self.spool.home / "done" / job_id / "result.json")

    def calls_made(self):
        return [json.loads(line) for line in self.calls.read_text().splitlines()]

    def test_reserve_and_release_are_logged_and_counted(self):
        name = self.rig["name"]
        boardq.reserve(self.spool, name, "lane-x", "manual A/B")
        self.assertIn("reserved by lane-x", self.spool.down_reason(name))
        with self.assertRaises(SystemExit):  # already down
            boardq.reserve(self.spool, name, "someone-else", "clash")
        seconds, count = boardq.reserved_seconds(self.spool, name)
        self.assertEqual(count, 1)  # an open reservation counts up to now
        boardq.release(self.spool, name, "done")
        self.assertFalse(self.spool.down_reason(name))
        with self.assertRaises(SystemExit):  # nothing reserved any more
            boardq.release(self.spool, name)
        seconds, count = boardq.reserved_seconds(self.spool, name)
        self.assertEqual(count, 1)
        self.assertGreaterEqual(seconds, 0)
        report = boardq.stats(self.spool)
        self.assertEqual(report["rigs"][name]["reservations"], 1)

    def add_board(self, name="S2", mac="02:00:00:00:00:09"):
        boardq.write_json(self.spool.home / "boards.json",
                          {"boards": [{"name": name, "mac": mac, "chip": "esp32s3", "note": "oracle"}]})

    def test_board_hold_check_release(self):
        self.add_board()
        self.assertEqual(boardq.check(self.spool, "S2", "w1"), 0)  # free
        boardq.reserve(self.spool, "S2", "w1", "silicon run", seconds=3600)
        self.assertTrue((self.spool.home / "boards" / "S2" / "down").exists())
        self.assertFalse((self.spool.home / "rigs" / "S2").exists())
        self.assertEqual(boardq.check(self.spool, "S2", "w1"), 0)  # the holder may proceed
        self.assertEqual(boardq.check(self.spool, "S2", "w2"), 1)  # anyone else may not
        # lookups by MAC (any case) and by the derived USB-JTAG port reach the same board
        self.assertEqual(boardq.check(self.spool, "02:00:00:00:00:09", "w2"), 1)
        port = boardq.USB_JTAG_PORT.format(mac="02:00:00:00:00:09".upper())
        self.assertEqual(boardq.resolve(self.spool, port), "S2")
        with self.assertRaises(SystemExit):  # double hold
            boardq.reserve(self.spool, "S2", "w2", "clash")
        with self.assertRaises(SystemExit):  # someone else's release is refused
            boardq.release(self.spool, "S2", by="w2")
        status = boardq.status(self.spool)
        self.assertIn("board S2: esp32s3", status)
        self.assertIn("HELD by w1", status)
        self.assertNotIn("OVERDUE", status)
        boardq.release(self.spool, "S2", "done", by="w1")
        self.assertEqual(boardq.check(self.spool, "S2", "w2"), 0)
        self.assertIn("free", boardq.status(self.spool))
        self.assertEqual(boardq.reserved_seconds(self.spool, "S2")[1], 1)

    def test_overdue_and_forced_release_are_visible(self):
        self.add_board()
        boardq.reserve(self.spool, "S2", "w1", "long run", seconds=60)
        hold = boardq.current_hold(self.spool, "S2")
        later = (boardq.datetime.fromisoformat(hold["at"]) + boardq.timedelta(minutes=5)).isoformat()
        self.assertIn("OVERDUE", boardq.hold_text(hold, at=later))
        self.assertNotIn("OVERDUE", boardq.hold_text(hold, at=hold["at"]))
        boardq.release(self.spool, "S2", "owner override", by="owner", force=True)
        last = (self.spool.home / "boards" / "S2" / "reservations.jsonl").read_text().splitlines()[-1]
        self.assertEqual(json.loads(last)["forced_from"], "w1")

    def test_rig_hold_by_mac_and_overdue_on_rig_line(self):
        self.rig["port"] = boardq.USB_JTAG_PORT.format(mac="02:00:00:00:00:0A")
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
        boardq.reserve(self.spool, "02:00:00:00:00:0a", "w1", "manual", seconds=1)
        self.assertIn("reserved by w1", self.spool.down_reason("r1"))
        mark = self.spool.home / "rigs" / "r1" / "down"
        log = self.spool.home / "rigs" / "r1" / "reservations.jsonl"
        entry = json.loads(log.read_text().splitlines()[-1])
        entry["until"] = "2000-01-01T00:00:00+00:00"  # force overdue
        log.write_text(json.dumps(entry) + "\n")
        self.assertIn("OVERDUE", boardq.status(self.spool))
        self.assertTrue(mark.exists())

    def test_boards_may_not_reuse_rig_names_and_unknown_names_fail(self):
        self.add_board(name="r1")
        with self.assertRaises(SystemExit):
            self.spool.boards()
        self.add_board()
        with self.assertRaises(SystemExit):
            boardq.reserve(self.spool, "nope", "w1", "x")

    def test_parse_duration(self):
        self.assertEqual(boardq.parse_duration("2h"), 7200)
        self.assertEqual(boardq.parse_duration("45m"), 2700)
        self.assertEqual(boardq.parse_duration("30"), 1800)
        for bad in ("soon", "-5m", "0", "25h"):
            with self.assertRaises(SystemExit):
                boardq.parse_duration(bad)

    def pty_board(self, **extra):
        import pty
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        port = os.ttyname(slave)
        board = {"name": "S2", "mac": "02:00:00:00:00:09", "chip": "esp32s3", "port": port, **extra}
        boardq.write_json(self.spool.home / "boards.json", {"boards": [board]})
        return port

    def can_open(self, port):
        try:
            os.close(os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK))
            return True
        except OSError:
            return False

    def test_gate_blocks_unleased_ports_and_lets_go_for_a_lease(self):
        port = self.pty_board()
        gate = boardq.Gate(self.spool)
        self.addCleanup(lambda: [gate.drop(n) for n in list(gate.fds)])
        self.assertEqual(gate.step()["S2"], "gated")
        self.assertFalse(self.can_open(port))  # EBUSY for everyone else: the negative control
        boardq.reserve(self.spool, "S2", "w1", "flash", seconds=600)
        self.assertEqual(gate.step()["S2"], "leased to w1")
        self.assertTrue(self.can_open(port))
        boardq.release(self.spool, "S2", by="w1")
        self.assertEqual(gate.step()["S2"], "gated")
        self.assertFalse(self.can_open(port))
        self.assertIn("S2 gated", boardq.status(self.spool))

    def test_gate_lends_a_rig_port_to_its_runner(self):
        port = self.pty_board()
        self.rig["port"] = port
        self.rig["name"] = "r1"
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
        boardq.write_json(self.spool.home / "boards.json", {"boards": []})
        runner = boardq.Runner(self.spool, self.rig, 4)
        gate = boardq.Gate(self.spool, [runner])
        self.addCleanup(lambda: [gate.drop(n) for n in list(gate.fds)])
        gate.step()
        self.assertFalse(self.can_open(port))
        with gate.lend("r1"):
            self.assertEqual(gate.step()["r1"], "lent to the queue")
            self.assertTrue(self.can_open(port))
        gate.step()
        self.assertFalse(self.can_open(port))

    def test_gate_skips_opted_out_boards_and_reports_absent_ones(self):
        port = self.pty_board(gate=False)
        gate = boardq.Gate(self.spool)
        self.assertNotIn("S2", gate.step())
        self.assertTrue(self.can_open(port))
        self.assertIn("NOT GATED", boardq.status(self.spool))
        boardq.write_json(self.spool.home / "boards.json",
                          {"boards": [{"name": "S9", "mac": "02:00:00:00:00:0b", "port": "/nonexistent/tty"}]})
        self.assertEqual(gate.step()["S9"], "absent")

    def test_gate_reports_a_port_someone_opened_without_a_lease(self):
        self.pty_board()
        gate = boardq.Gate(self.spool, opener=lambda port: (_ for _ in ()).throw(OSError(16, "Device or resource busy")))
        self.assertIn("UNGATED", gate.step()["S2"])

    def test_expired_lease_is_reclaimed_and_the_board_restored(self):
        root = Path(self.temporary.name)
        fake = root / "fakepy"
        record = root / "esptool-args"
        fake.write_text(f"#!/bin/sh\necho \"$@\" > {record}\n")
        fake.chmod(0o755)
        port = self.pty_board(python=str(fake))
        (self.spool.unit_dir("S2") / "restore.bin").write_bytes(b"idle")
        boardq.reserve(self.spool, "S2", "w1", "forgot to release", seconds=60)
        log = self.spool.unit_dir("S2") / "reservations.jsonl"
        lines = log.read_text().splitlines()
        entry = json.loads(lines[-1])
        entry["until"] = "2000-01-01T00:00:00+00:00"
        log.write_text("\n".join(lines[:-1] + [json.dumps(entry)]) + "\n")
        self.assertEqual(boardq.check(self.spool, "S2", "w1"), 1)  # the holder is told to renew
        gate = boardq.Gate(self.spool)
        self.addCleanup(lambda: [gate.drop(n) for n in list(gate.fds)])
        self.assertEqual(gate.step()["S2"], "gated")
        self.assertIn("write-flash 0x0", record.read_text())
        self.assertIn(port, record.read_text())
        last = json.loads(log.read_text().splitlines()[-1])
        self.assertEqual((last["by"], last["forced_from"]), ("gate", "w1"))

    def test_renew_extends_only_your_own_lease(self):
        self.add_board()
        boardq.reserve(self.spool, "S2", "w1", "run", seconds=60)
        with self.assertRaises(SystemExit):
            boardq.renew(self.spool, "S2", "w2", 3600)
        boardq.renew(self.spool, "S2", "w1", 7200)
        hold = boardq.current_hold(self.spool, "S2")
        left = boardq.datetime.fromisoformat(hold["until"]) - boardq.datetime.fromisoformat(boardq.now())
        self.assertGreater(left.total_seconds(), 7000)
        self.assertIn("(until ", self.spool.down_reason("S2"))
        self.assertEqual(self.spool.down_reason("S2").count("(until "), 1)

    def test_wait_queues_first_come_first_served(self):
        self.add_board()
        boardq.reserve(self.spool, "S2", "w1", "run", seconds=60)
        self.assertEqual(boardq.wait_and_reserve(self.spool, "S2", "w2", "next", 60, timeout=0, poll=0), 75)
        self.assertEqual(list((self.spool.unit_dir("S2") / "requests").iterdir()), [])  # cleaned up
        boardq.release(self.spool, "S2", by="w1")
        # an older live request from another process goes first
        requests = self.spool.unit_dir("S2") / "requests"
        (requests / "0.000001-1").write_text(json.dumps({"by": "w0", "pid": os.getppid()}))
        self.assertEqual(boardq.wait_and_reserve(self.spool, "S2", "w2", "next", 60, timeout=0, poll=0), 75)
        (requests / "0.000001-1").write_text(json.dumps({"by": "w0", "pid": 2 ** 22 + 7}))  # dead waiter
        self.assertEqual(boardq.wait_and_reserve(self.spool, "S2", "w2", "next", 60, timeout=0, poll=0), 0)
        self.assertEqual(boardq.current_hold(self.spool, "S2")["by"], "w2")

    def test_release_refuses_a_non_reservation_down_mark(self):
        name = self.rig["name"]
        (self.spool.rig_dir(name) / "down").write_text("2026-01-01T00:00:00+00:00 TX check failed\n")
        with self.assertRaises(SystemExit):
            boardq.release(self.spool, name)
        self.assertTrue(self.spool.down_reason(name))

    def test_clean_run_passes_and_freezes_images(self):
        job_id = self.submit(rounds=2)
        (self.images / "source.bin").write_bytes(b"rebuilt meanwhile")
        self.run_queue([["passed", "passed"], ["passed", "passed"]])
        result = self.result(job_id)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["valid_rounds"], 2)
        frozen = self.spool.home / "done" / job_id / "images" / "source.bin"
        self.assertEqual(frozen.read_bytes(), app_header() + b"source")
        calls = self.calls_made()
        self.assertEqual([c["source_first"] for c in calls], [False, True])  # rounds alternate
        self.assertEqual(calls[0]["bssid"], "02:43:33:50:52:31")
        self.assertIn("--no-restore", calls[0]["argv"])

    def test_rig_failures_retry_and_do_not_count(self):
        job_id = self.submit(rounds=1)
        self.run_queue(["rig", "rig", ["passed", "passed"]])
        result = self.result(job_id)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["inconclusive_attempts"], 2)
        self.assertEqual(len(result["rounds"][0]["rig_errors"]), 2)

    def test_exhausted_attempts_are_inconclusive(self):
        job_id = self.submit(rounds=1, attempts=2)
        self.run_queue(["rig", "rig"], rig_failures=10)
        self.assertEqual(self.result(job_id)["verdict"], "inconclusive")

    def test_one_source_failure_extends_and_reads_as_noisy(self):
        job_id = self.submit(rounds=1, max_rounds=4)
        self.run_queue([["passed", "failed"]] + [["passed", "passed"]] * 3)
        result = self.result(job_id)
        self.assertEqual(result["valid_rounds"], 4)
        self.assertEqual(result["verdict"], "noisy")

    def test_consistent_source_failure_fails_after_two_rounds(self):
        job_id = self.submit(rounds=1, max_rounds=6)
        self.run_queue([["passed", "failed"], ["passed", "timeout"]] + [["passed", "failed"]] * 4)
        result = self.result(job_id)
        self.assertEqual(result["verdict"], "fail")
        self.assertEqual(result["valid_rounds"], 2)

    def test_extension_stops_once_fail_is_out_of_reach(self):
        job_id = self.submit(rounds=2, max_rounds=6)
        self.run_queue([["failed", "passed"]] + [["passed", "passed"]] * 5)
        result = self.result(job_id)
        self.assertEqual(result["verdict"], "noisy")
        # source is one failure behind retail: after 4 rounds, 2 remaining cannot make it 2 ahead
        self.assertEqual(result["valid_rounds"], 4)

    def test_stop_leaves_the_job_for_requeue(self):
        job_id = self.submit(rounds=1, attempts=3)
        self.plan.write_text(json.dumps(["rig", "rig", "rig"]))
        runner = boardq.Runner(self.spool, self.rig, rig_failures=10)
        job_dir = runner.take()
        runner.stopping.set()
        runner.run_job(job_dir)
        self.assertEqual(self.spool.find(job_id)[0], "running")
        self.assertEqual(self.calls_made(), [])

    def test_failures_on_both_images_stay_noisy(self):
        job_id = self.submit(rounds=4, max_rounds=4)
        self.run_queue([["failed", "failed"], ["passed", "passed"], ["failed", "passed"], ["passed", "failed"]])
        result = self.result(job_id)
        self.assertEqual((result["retail_failures"], result["source_failures"]), (2, 2))
        self.assertEqual(result["verdict"], "noisy")

    def test_repeated_rig_failures_mark_the_rig_down(self):
        first = self.submit(rounds=1, attempts=5)
        second = self.submit(rounds=1)
        self.plan.write_text(json.dumps(["rig"] * 3))
        runner = boardq.Runner(self.spool, self.rig, rig_failures=3)
        runner.run_job(runner.take())
        self.assertIn("3 rig failures", self.spool.down_reason("r1"))
        self.assertEqual(self.result(first)["verdict"], "inconclusive")
        self.assertEqual(self.spool.find(second)[0], "queue")  # waits for rig-up
        with self.assertRaises(SystemExit):
            boardq.pick(self.spool)

    def test_restore_runs_once_when_the_queue_drains(self):
        self.submit()
        self.submit()
        self.plan.write_text(json.dumps([["passed", "passed"]] * 2))
        runner = boardq.Runner(self.spool, self.rig, 4)
        (self.spool.rig_dir("r1") / "restore.bin").write_bytes(b"timer")
        for _ in range(4):  # two jobs, one restore, then idle
            if (job_dir := runner.take()):
                runner.run_job(job_dir)
            elif runner.needs_restore:
                runner.restore()
        self.assertEqual([c["restore"] for c in self.calls_made()], [False, False, True])
        self.assertFalse(runner.needs_restore)

    def test_job_psk_reaches_the_capture_environment(self):
        os.environ["C3_AP_PSK"] = "from-the-runner-shell"
        try:
            self.submit(psk="job-psk")
            self.run_queue([["passed", "passed"]])
        finally:
            del os.environ["C3_AP_PSK"]
        self.assertEqual(self.calls_made()[0]["psk"], "job-psk")

    def test_owe_pair_reaches_the_capture_and_the_build(self):
        self.rig["owe"] = {"interface": "wlan8", "open_ssid": "Rig-1-OWE-Open", "open_bssid": "02:43:33:50:52:41",
                           "ssid": "Rig-1-OWE", "bssid": "02:43:33:50:52:42"}
        self.submit()
        self.run_queue([["passed", "passed"]])
        argv = self.calls_made()[0]["argv"]
        for flag, value in (("--owe-interface", "wlan8"), ("--owe-open-ssid", "Rig-1-OWE-Open"),
                            ("--owe-open-bssid", "02:43:33:50:52:41"), ("--owe-ssid", "Rig-1-OWE"),
                            ("--owe-bssid", "02:43:33:50:52:42")):
            self.assertEqual(argv[argv.index(flag) + 1], value)
        exports = boardq.rig_env(self.rig)
        self.assertIn("export C3_OWE_OPEN_SSID=Rig-1-OWE-Open", exports)
        self.assertIn("export C3_OWE_SSID=Rig-1-OWE", exports)
        self.assertIn("export C3_OWE_BSSID=02:43:33:50:52:42", exports)

    def test_rig_without_owe_pair_builds_and_captures_without_it(self):
        self.submit()
        self.run_queue([["passed", "passed"]])
        self.assertNotIn("--owe-interface", self.calls_made()[0]["argv"])
        self.assertIn("export C3_OWE_OPEN_SSID=''", boardq.rig_env(self.rig))
        self.assertIn("export C3_OWE_BSSID=''", boardq.rig_env(self.rig))

    @staticmethod
    def phy_image(dbm):
        """A stand-in app image holding esp_phy's phy_init_data table built for dbm."""
        limits = bytes(min(dbm * 4, ceiling) for ceiling in boardq.PHY_TX_CEILINGS)
        return app_header() + b"\x5a" * 40 + bytes(2) + limits + bytes(3) + b"\xff" * 6 + b"\x5a" * 64

    def test_image_tx_power_reads_the_phy_init_table(self):
        for dbm in (10, 15, 17, 20):
            path = self.images / f"p{dbm}.bin"
            path.write_bytes(self.phy_image(dbm))
            self.assertEqual(boardq.image_tx_power_dbm(path), dbm)
        self.assertIsNone(boardq.image_tx_power_dbm(self.images / "retail.bin"))

    def test_image_tx_power_ignores_unaligned_and_all_zero_candidates(self):
        false_hit = bytes(16) + bytes(3) + b"\xff" * 6  # rate_table_11b's zero tail + broadcast_mac.0
        real10 = self.phy_image(10)
        self.assertEqual(len(real10) % 4, 1)
        unaligned = real10 + b"\x5a" * 2  # 155: the false hit's start is not a multiple of 4
        # archive-out-11's layout: the real 10 dBm table plus an unaligned all-zero false hit.
        self.assertEqual(boardq.image_tx_power_dbm(self.write("mixed.bin", unaligned + false_hit)), 10)
        # The same all-zero hit word-aligned is still no cap: the zero rule alone rejects it.
        self.assertEqual(boardq.image_tx_power_dbm(self.write("mixed4.bin", real10 + b"\x5a" * 3 + false_hit)), 10)
        # A real table above the cap still reads as its own power, which the queue refuses.
        self.assertEqual(boardq.image_tx_power_dbm(self.write("loud.bin", self.phy_image(20) + b"\x5a" * 2 + false_hit)), 20)
        # No table: None. An aligned all-zero table alone: None as well (no cap at all).
        self.assertIsNone(boardq.image_tx_power_dbm(self.write("none.bin", b"\x5a" * 66 + false_hit)))
        self.assertIsNone(boardq.image_tx_power_dbm(self.write("zero.bin", b"\x5a" * 64 + false_hit + b"\x5a" * 64)))
        # A real-looking table off word alignment is not esp_phy's struct.
        self.assertIsNone(boardq.image_tx_power_dbm(self.write("odd.bin", b"\x5a" * 2 + self.phy_image(10))))
        # Two aligned real caps stay ambiguous.
        self.assertIsNone(boardq.image_tx_power_dbm(self.write("two.bin", real10 + b"\x5a" * 3 + self.phy_image(20))))

    def write(self, name, data):
        path = self.images / name
        path.write_bytes(data)
        return path

    def test_tx_power_cap_reaches_the_build_and_gates_images(self):
        self.rig["max_tx_power_dbm"] = 10
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
        self.assertIn("export C3_MAX_TX_POWER_DBM=10", boardq.rig_env(self.rig))
        self.assertIn("max 10 dBm", boardq.status(self.spool))
        # Images without the table, or built louder than the cap, never reach the queue.
        with self.assertRaisesRegex(SystemExit, "no phy_init_data table"):
            self.submit()
        (self.images / "retail.bin").write_bytes(self.phy_image(10))
        (self.images / "source.bin").write_bytes(self.phy_image(20))
        with self.assertRaisesRegex(SystemExit, "source image has 20 dBm"):
            self.submit()
        (self.images / "source.bin").write_bytes(self.phy_image(10))
        job_id = self.submit()
        job = boardq.read_json(self.spool.home / "queue" / job_id / "job.json")
        self.assertEqual(job["max_tx_power_dbm"], {"retail": 10, "source": 10})
        self.run_queue([["passed", "passed"]])
        self.assertEqual(self.result(job_id)["verdict"], "pass")

    def test_rig_without_tx_power_cap_builds_at_the_default(self):
        self.assertIn("export C3_MAX_TX_POWER_DBM=''", boardq.rig_env(self.rig))
        self.assertNotIn("dBm", boardq.status(self.spool))
        job_id = self.submit()  # stand-in images carry no phy table and are still accepted
        self.assertNotIn("max_tx_power_dbm", boardq.read_json(self.spool.home / "queue" / job_id / "job.json"))
        for bad in (25, 9, "10"):
            self.rig["max_tx_power_dbm"] = bad
            boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
            with self.assertRaisesRegex(SystemExit, "max_tx_power_dbm"):
                self.spool.rigs()

    def test_ap_tx_power_reaches_the_capture_and_status(self):
        runner = boardq.Runner(self.spool, self.rig, 1)
        job = {"id": "j", "security": "open", "images": {}, "softap_client": False}
        self.assertNotIn("--ap-tx-power", runner.capture_command(job, self.spool.home, self.spool.home, False))
        self.rig["ap_tx_power_dbm"] = 0
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
        command = runner.capture_command(job, self.spool.home, self.spool.home, False)
        self.assertEqual(command[command.index("--ap-tx-power") + 1], "0")
        self.assertIn("AP 0 dBm", boardq.status(self.spool))
        for bad in (21, -1, "3", 2.5):
            self.rig["ap_tx_power_dbm"] = bad
            boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})
            with self.assertRaisesRegex(SystemExit, "ap_tx_power_dbm"):
                self.spool.rigs()

    def use_s3_rig(self, **extra):
        self.rig.update(chip="esp32s3", flash_size="4MB", **extra)
        boardq.write_json(self.spool.home / "rigs.json", {"rigs": [self.rig]})

    def test_chip_defaults_to_c3_and_reaches_the_capture(self):
        self.assertEqual(self.spool.rigs()["r1"]["chip"], "esp32c3")  # existing rigs are unchanged
        self.assertIn("export C3_RIG_CHIP=esp32c3", boardq.rig_env(self.spool.rigs()["r1"]))
        job_id = self.submit()
        self.assertEqual(boardq.read_json(self.spool.home / "queue" / job_id / "job.json")["chip"], "esp32c3")
        self.run_queue([["passed", "passed"]])
        argv = self.calls_made()[0]["argv"]
        self.assertEqual(argv[argv.index("--chip") + 1], "esp32c3")
        self.assertNotIn("--flash-size", argv)

    def test_c3_image_on_an_s3_rig_is_refused_before_the_board(self):
        self.use_s3_rig()
        self.assertIn("rig r1: esp32s3 channel", boardq.status(self.spool))
        with self.assertRaisesRegex(SystemExit, "retail image: retail.bin is built for esp32c3, not esp32s3"):
            self.submit()
        (self.images / "retail.bin").write_bytes(app_header("esp32s3") + b"retail")
        with self.assertRaisesRegex(SystemExit, "source image: source.bin is built for esp32c3, not esp32s3"):
            self.submit()
        self.assertEqual(self.spool.jobs("queue"), [])
        self.assertEqual(self.calls_made(), [])  # nothing reached the capture
        (self.images / "source.bin").write_bytes(app_header("esp32s3", "8MB") + b"source")
        with self.assertRaisesRegex(SystemExit, "built for 8MB of flash; the board has 4MB"):
            self.submit()
        (self.images / "source.bin").write_bytes(b"\x00" * 64)
        with self.assertRaisesRegex(SystemExit, "not an ESP app image"):
            self.submit()
        (self.images / "source.bin").write_bytes(app_header("esp32s3", "2MB") + b"source")
        job_id = self.submit()  # an image for less flash than the board has runs
        self.run_queue([["passed", "passed"]])
        self.assertEqual(self.result(job_id)["verdict"], "pass")
        argv = self.calls_made()[0]["argv"]
        self.assertEqual(argv[argv.index("--chip") + 1], "esp32s3")
        self.assertEqual(argv[argv.index("--flash-size") + 1], "4MB")
        exports = boardq.rig_env(self.spool.rigs()["r1"])
        self.assertIn("export C3_RIG_CHIP=esp32s3", exports)
        self.assertIn("export C3_RIG_FLASH_SIZE=4MB", exports)

    def test_s3_restore_carries_the_chip(self):
        self.use_s3_rig()
        (self.spool.rig_dir("r1") / "restore.bin").write_bytes(app_header("esp32s3"))
        self.plan.write_text("[]")
        boardq.Runner(self.spool, self.spool.rigs()["r1"], 4).restore()
        call, = self.calls_made()
        self.assertTrue(call["restore"])
        self.assertEqual(call["argv"][call["argv"].index("--chip") + 1], "esp32s3")

    def test_rig_chip_and_flash_size_are_validated(self):
        for field, bad in (("chip", "esp32"), ("chip", "ESP32S3"), ("flash_size", "4M"), ("flash_size", 4)):
            rig = dict(self.rig, **{field: bad})
            boardq.write_json(self.spool.home / "rigs.json", {"rigs": [rig]})
            with self.assertRaisesRegex(SystemExit, field):
                self.spool.rigs()

    def test_capture_refuses_a_mismatched_image_before_flashing(self):
        class Parser:
            def error(self, message):
                raise SystemExit(message)
        c3 = self.images / "retail.bin"
        s3 = self.write("s3.bin", app_header("esp32s3"))
        capture_passive_pair.check_images(Parser(), [s3], "esp32s3", "4MB")
        with self.assertRaisesRegex(SystemExit, "refusing to flash: retail.bin is built for esp32c3, not esp32s3"):
            capture_passive_pair.check_images(Parser(), [s3, c3], "esp32s3", "4MB")
        with self.assertRaisesRegex(SystemExit, "built for 4MB of flash; the board has 2MB"):
            capture_passive_pair.check_images(Parser(), [s3], "esp32s3", "2MB")
        self.assertEqual(esp_image.header(s3), ("esp32s3", "4MB"))
        self.assertIsNone(esp_image.mismatch(c3, "esp32c3"))  # no flash size given: chip only

    def test_cancel_and_stats(self):
        kept = self.submit()
        dropped = self.submit()
        self.assertEqual(self.spool.cancel(dropped), "queue")
        self.assertEqual(self.spool.find(dropped)[0], "done")
        self.run_queue([["passed", "passed"]])
        report = boardq.stats(self.spool)
        self.assertEqual(report["workloads"][0]["jobs"], 1)  # the cancelled job never ran
        self.assertEqual(report["workloads"][0]["source_pass_rate"], "1/1")
        self.assertEqual(self.result(kept)["verdict"], "pass")

    def test_verdict_rules(self):
        def rounds(*pairs):
            return [{"valid": True, "attempts": 1, "outcomes": {"retail": r, "source": s}} for r, s in pairs]
        self.assertEqual(boardq.verdict(rounds(("passed", "passed")), 1)["verdict"], "pass")
        self.assertEqual(boardq.verdict(rounds(("passed", "failed")), 1)["verdict"], "noisy")
        self.assertEqual(boardq.verdict(rounds(("passed", "failed"), ("passed", "failed")), 1)["verdict"], "fail")
        self.assertEqual(boardq.verdict([], 1)["verdict"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
