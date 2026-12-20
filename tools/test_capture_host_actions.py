# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""capture-passive-pair.py HostActions: a host step that does not complete makes the scenario inconclusive.

tools/rig_traffic.py was missing from the public tree, so every "CANDHOST traffic" step exited 2
and the scenario still passed: no AP-to-board data flowed and nothing said so. A failed host action
is now recorded, and capture_scenario turns a passed scenario into an inconclusive one."""
import importlib.util
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
_saved_path = list(sys.path)
sys.path.insert(0, str(HERE))
try:
    spec = importlib.util.spec_from_file_location("capture_passive_pair_hosts", HERE / "capture-passive-pair.py")
    cpp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpp)
finally:
    sys.path[:] = _saved_path

PEER = "02:43:33:00:00:01"


class HostActionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "host-actions.log"

    def tearDown(self):
        self.tmp.cleanup()

    def run_line(self, line, hostapd=None, returncode=0):
        host = cpp.HostActions("wlan-test", hostapd, self.log)
        done = subprocess.CompletedProcess([], returncode, stdout="sent=0 errors=0", stderr="")
        with mock.patch.object(cpp.subprocess, "run", return_value=done) as run:
            host(line.encode())
            host.finish()
        return host, run

    def test_helper_exit_status_is_a_failure(self):
        host, run = self.run_line(f"CANDHOST traffic peer={PEER} seconds=3", returncode=2)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(host.failures, ["traffic: exit 2"])
        self.assertIn("FAILED traffic: exit 2", self.log.read_text())

    def test_bcast_sends_to_broadcast_and_fails_loudly(self):
        host, run = self.run_line(f"CANDHOST bcast peer={PEER} seconds=2")
        argv = run.call_args[0][0]
        self.assertIn("ff:ff:ff:ff:ff:ff", argv)
        self.assertEqual(argv[argv.index("--rate") + 1], "10")
        self.assertIn("--arp", argv)
        self.assertEqual(host.failures, [])
        self.assertEqual(self.run_line(f"CANDHOST bcast peer={PEER}", returncode=1)[0].failures, ["bcast: exit 1"])

    def test_successful_helper_is_not(self):
        host, _ = self.run_line(f"CANDHOST traffic peer={PEER} seconds=3")
        self.assertEqual(host.failures, [])

    def test_bad_requests_are_failures(self):
        self.assertTrue(self.run_line("CANDHOST traffic peer=nonsense")[0].failures)
        self.assertTrue(self.run_line(f"CANDHOST teleport peer={PEER}")[0].failures)

    def test_hostapd_step_without_hostapd_is_a_skip_not_a_failure(self):
        host, run = self.run_line(f"CANDHOST bss-tm peer={PEER}")
        self.assertEqual(host.failures, [])
        self.assertEqual(run.call_count, 0)
        self.assertIn("skipped, no hostapd profile", self.log.read_text())

    def test_ap_down_and_up_use_the_networkmanager_profile(self):
        ap = cpp.NetworkManagerAP("c3-prime-test")
        for action, verb in (("ap-down", "down"), ("ap-up", "up")):
            host = cpp.HostActions("wlan-test", None, self.log, ap=ap)
            with mock.patch.object(cpp, "run") as run:
                host(f"CANDHOST {action} peer={PEER}".encode())
                host.finish()
            self.assertEqual(host.failures, [])
            argv = run.call_args[0]
            self.assertEqual(argv[argv.index("connection") + 1], verb)
            self.assertEqual(argv[-1], "c3-prime-test")
            self.assertIn(f"{action}: done", self.log.read_text())

    def test_ap_down_without_the_networkmanager_ap_is_a_failure(self):
        host, run = self.run_line(f"CANDHOST ap-down peer={PEER}")
        self.assertEqual(host.failures, ["ap-down: needs the NetworkManager AP"])
        self.assertEqual(run.call_count, 0)

    def test_softap_join_wrong_adds_brings_up_and_deletes_a_profile(self):
        host = cpp.HostActions("wlan-test", None, self.log, softap_client=("c3-k-ssid", "wrong-psk"))
        up = subprocess.CompletedProcess([], 4)
        with mock.patch.object(cpp, "run") as run, mock.patch.object(cpp.subprocess, "run", side_effect=[up, up]) as sub:
            host(f"CANDHOST softap-join-wrong peer={PEER}".encode())
            host.finish()
        self.assertEqual(host.failures, [])
        add = run.call_args[0]
        profile = add[add.index("con-name") + 1]
        self.assertEqual(add[add.index("ssid") + 1], "c3-k-ssid")
        self.assertEqual(add[add.index("802-11-wireless-security.psk") + 1], "wrong-psk")
        self.assertEqual(sub.call_args_list[0].args[0], ["nmcli", "--wait", "25", "connection", "up", profile])
        self.assertEqual(sub.call_args_list[1].args[0], ["nmcli", "connection", "delete", profile])
        self.assertIn("softap-join-wrong: nmcli up exit 4 (a failed join is expected)", self.log.read_text())

    def test_softap_join_wrong_without_softap_client_is_a_failure(self):
        host, run = self.run_line(f"CANDHOST softap-join-wrong peer={PEER}")
        self.assertEqual(host.failures, ["softap-join-wrong: needs softap_client (the SoftAP's SSID and a wrong PSK)"])
        self.assertEqual(run.call_count, 0)

    def test_beacon_pause_stops_then_updates_and_is_capped(self):
        hostapd = mock.Mock(channel=1)
        hostapd.cli.return_value = (0, "OK")
        with mock.patch.object(cpp.time, "sleep") as sleep:
            host, _ = self.run_line(f"CANDHOST beacon-pause peer={PEER} seconds=9", hostapd=hostapd)
        self.assertEqual([c.args for c in hostapd.cli.call_args_list], [("stop_ap",), ("update_beacon",)])
        sleep.assert_called_once_with(3)
        self.assertEqual(host.failures, [])

    def test_beacon_pause_falls_back_to_disable_enable(self):
        hostapd = mock.Mock(channel=1)
        hostapd.cli.side_effect = [(0, "OK"), (1, "FAIL"), (0, "OK"), (0, "OK")]
        with mock.patch.object(cpp.time, "sleep"):
            host, _ = self.run_line(f"CANDHOST beacon-pause peer={PEER} seconds=2", hostapd=hostapd)
        self.assertEqual([c.args[0] for c in hostapd.cli.call_args_list], ["stop_ap", "update_beacon", "disable", "enable"])
        self.assertEqual(host.failures, [])
        self.assertIn("beacon-pause fallback disable", self.log.read_text())

    def test_beacon_pause_without_an_ap_it_can_drive_is_a_failure(self):
        host, _ = self.run_line(f"CANDHOST beacon-pause peer={PEER} seconds=2")
        self.assertEqual(host.failures, ["beacon-pause: needs a hostapd profile or the NetworkManager AP"])

    def supplicant_pause(self, replies):
        ap = mock.Mock(spec=cpp.NetworkManagerAP)
        host = cpp.HostActions("wlan-test", None, self.log, ap)
        runs = [subprocess.CompletedProcess([], 0, stdout=r, stderr="") for r in replies]
        with mock.patch.object(cpp.subprocess, "run", side_effect=runs) as run, mock.patch.object(cpp.time, "sleep") as sleep:
            host(f"CANDHOST beacon-pause peer={PEER} seconds=2".encode())
            host.finish()
        return host, ap, run, sleep

    def test_beacon_pause_on_the_networkmanager_ap_uses_its_supplicant(self):
        host, ap, run, sleep = self.supplicant_pause(["OK\n", "OK\n"])
        commands = [c.args[0] for c in run.call_args_list]
        self.assertEqual([c[-1] for c in commands], ["STOP_AP", "UPDATE_BEACON"])
        for argv in commands:
            self.assertEqual(argv[:6], ["sudo", "-n", "wpa_cli", "-p", "/run/wpa_supplicant", "-i"])
            self.assertEqual(argv[6], "wlan-test")
        sleep.assert_called_once_with(2)
        ap.down.assert_not_called()
        self.assertEqual(host.failures, [])

    def test_failed_update_beacon_falls_back_to_nmcli_down_up(self):
        host, ap, _, _ = self.supplicant_pause(["OK\n", "FAIL\n"])
        ap.down.assert_called_once()
        ap.up.assert_called_once()
        self.assertEqual(host.failures, [])
        self.assertIn("beacon-pause fallback: nmcli down/up", self.log.read_text())

    def test_failed_stop_ap_is_a_failure_and_touches_nothing_else(self):
        host, ap, run, sleep = self.supplicant_pause(["FAIL\n"])
        self.assertEqual(host.failures, ["beacon-pause: STOP_AP failed"])
        self.assertEqual(run.call_count, 1)
        sleep.assert_not_called()
        ap.down.assert_not_called()

    def test_failed_hostapd_cli_is_a_failure(self):
        hostapd = mock.Mock(channel=1)
        hostapd.cli.return_value = (1, "FAIL")
        host, _ = self.run_line(f"CANDHOST sa-query peer={PEER}", hostapd=hostapd)
        self.assertEqual(host.failures, ["sa-query: hostapd_cli exit 1"])

    def test_capture_scenario_turns_a_pass_inconclusive(self):
        source = (HERE / "capture-passive-pair.py").read_text()
        self.assertIn('if host.failures and result and result[0] == "passed":', source)
        self.assertIn('result = ("inconclusive", "host action failed: "', source)


class FakeSerial:
    """Each opened port reads from the next script: bytes chunks, or an exception to raise."""
    scripts = []
    opened = []

    def __init__(self, *args, **kwargs):
        self.script = list(FakeSerial.scripts.pop(0))
        self.in_waiting = 0

    def __enter__(self):
        FakeSerial.opened.append((self.dtr, self.rts))
        return self

    def __exit__(self, *exc):
        return False

    def read(self, n):
        if not self.script:
            return b""
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class FakeSerialException(OSError):
    pass


class SleepWindowTest(unittest.TestCase):
    # Patch the module's whole `serial` name: in a full discover run, tests of run_ab install a stub
    # `serial` module before this file loads it, and the stub has neither Serial nor SerialException.
    def setUp(self):
        patch = mock.patch.object(cpp, "serial", types.SimpleNamespace(Serial=FakeSerial,
                                                                     SerialException=FakeSerialException))
        patch.start()
        self.addCleanup(patch.stop)

    def lines(self, scripts, seconds=1.5, assert_lines=False):
        FakeSerial.scripts = scripts
        FakeSerial.opened = []
        port = mock.Mock()
        port.exists.return_value = True
        out = []
        with mock.patch.object(cpp.time, "sleep"):
            for line in cpp.serial_lines(port, cpp.time.monotonic() + seconds, assert_lines):
                out.append(line)
        return out

    def test_announced_window_reconnects(self):
        lost = FakeSerialException("device disconnected")
        out = self.lines([[b"SLEEPWINDOW ms=500\n", lost], [b"LS after 0\n"]])
        self.assertIn(b"HOST serial reconnected after an announced sleep window", out)
        self.assertIn(b"LS after 0", out)

    def test_silent_link_is_reopened_after_the_window(self):
        out = self.lines([[b"SLEEPWINDOW ms=200\n"], [b"LS after 0\n"]], seconds=1.0)
        self.assertIn(b"HOST serial reopened after an announced sleep window", out)
        self.assertIn(b"LS after 0", out)

    def test_silent_reopen_is_retried(self):
        # The first reopen lands while the chip is still waking: retry while silent within the grace.
        out = self.lines([[b"SLEEPWINDOW ms=200\n"], [], [b"LS after 0\n"]], seconds=2.5)
        self.assertGreaterEqual(out.count(b"HOST serial reopened after an announced sleep window"), 2)
        self.assertIn(b"LS after 0", out)

    def test_console_adapter_asserts_dtr_from_the_first_open(self):
        self.lines([[b"x\n"]], seconds=0.2, assert_lines=True)
        self.assertEqual(FakeSerial.opened[0], (True, True))
        self.lines([[b"x\n"]], seconds=0.2)
        self.assertEqual(FakeSerial.opened[0], (False, False))  # the board's own port: unchanged

    def test_unannounced_loss_still_raises(self):
        lost = FakeSerialException("device disconnected")
        with self.assertRaises(FakeSerialException):
            self.lines([[b"ordinary line\n", lost], [b"never read\n"]])



class ReconnectRetriesTest(unittest.TestCase):
    def test_counts_extra_attempts_per_reconnect(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "source-serial.log"
            log.write_bytes(b"CANDINFO reach reconnect after restart attempt=1 err=0x0\n"
                            b"CANDINFO reach reconnect after restart attempt=2 err=0x0\n"
                            b"CAND reach reconnect after restart connected=1\n"
                            b"CANDINFO reach ps reconnect listen 3 attempt=1 err=0x0\n"
                            b"CANDINFO reach ps reconnect after pause attempt=1 err=0x0\n"
                            b"CANDINFO reach ps reconnect after pause attempt=2 err=0x3007\n"
                            b"CANDINFO reach ps reconnect after pause attempt=3 err=0x0\n")
            self.assertEqual(cpp.reconnect_retries(log), {"reconnects": 3, "retries": 3})
            self.assertEqual(cpp.reconnect_retries(Path(tmp) / "missing.log"), {"reconnects": 0, "retries": 0})


class SecurityProfilesTest(unittest.TestCase):
    """Group C (2026-12-19): a TKIP-only NetworkManager AP, and PMF on the SoftAP joiner's profile."""

    def nmcli_add(self, call, *args, **kwargs):
        import contextlib
        calls = []
        outputs = {"GENERAL.STATE": "30 (disconnected)", "radio": "enabled", "GENERAL.AUTOCONNECT": "yes"}

        def output(*argv):
            return next(v for k, v in outputs.items() if k in argv)
        with contextlib.ExitStack() as stack, mock.patch.object(cpp, "run", side_effect=lambda *a, **k: calls.append(a)), \
                mock.patch.object(cpp, "output", side_effect=output), mock.patch.object(cpp, "clear_stale_profiles"):
            call(stack, *args, **kwargs)
            added = next(c for c in calls if c[:3] == ("nmcli", "connection", "add"))
            stack.pop_all()
        return list(added)

    def test_tkip_ap_is_tkip_only_without_pmf(self):
        argv = self.nmcli_add(cpp.add_access_point, "wlan-test", 1, "wpa2-tkip", "S", False, "fake-psk-0")
        settings = dict(zip(argv[::2], argv[1::2])) | dict(zip(argv[1::2], argv[2::2]))
        self.assertEqual(settings["802-11-wireless-security.pairwise"], "tkip")
        self.assertEqual(settings["802-11-wireless-security.group"], "tkip")
        self.assertEqual(settings["802-11-wireless-security.pmf"], "disable")
        self.assertNotIn("ccmp", argv)
        self.assertFalse(any("frag" in str(a) for a in argv))

    def test_softap_client_pmf_only_when_asked(self):
        plain = self.nmcli_add(cpp.add_softap_client, "wlan-test", "S", "fake-psk-0")
        pmf = self.nmcli_add(cpp.add_softap_client, "wlan-test", "S", "fake-psk-0", None, True)
        self.assertNotIn("802-11-wireless-security.pmf", plain)
        self.assertEqual(pmf[pmf.index("802-11-wireless-security.pmf") + 1], "required")


class SoftapLeaveRejoinTest(unittest.TestCase):
    def test_leave_then_rejoin_after_the_first_join(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            joiner = cpp.SoftapJoiner(mock.Mock(), "sta-profile", Path(tmp) / "softap.log")
            joiner.thread = mock.Mock()  # the first join, already finished
            with mock.patch.object(cpp, "run", side_effect=lambda *a, **k: calls.append(a)), \
                    mock.patch.object(cpp.time, "sleep"):
                joiner(b"RATE softap leave-rejoin")
                joiner.thread.join(10)
            self.assertEqual([c[:3] for c in calls], [("nmcli", "connection", "down"), ("nmcli", "--wait", "15")])
            self.assertIn("rejoined on attempt 1", (Path(tmp) / "softap.log").read_text())
            self.assertIsNone(joiner.error)

    def test_leave_rejoin_before_any_join_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            joiner = cpp.SoftapJoiner(mock.Mock(), "sta-profile", Path(tmp) / "softap.log")
            joiner(b"RATE softap leave-rejoin")
            self.assertIsNone(joiner.thread)

if __name__ == "__main__":
    unittest.main()
