# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""owe_pair's hostapd cleanup signals only exact, re-verified PIDs: never a pattern kill."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owe_pair  # noqa: E402


class TaggedHostapdPids(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proc = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, pid, *argv):
        (self.proc / str(pid)).mkdir()
        (self.proc / str(pid) / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")

    def populate(self):
        self.add(101, "/usr/sbin/hostapd", "-t", "-P", "/r/x.pid", "/r/c3-security-hostapd-wlan0.conf")
        self.add(102, "sudo", "hostapd", "-t", "/r/c3-security-hostapd-wlan0.conf")  # the sudo parent
        self.add(103, "/usr/sbin/hostapd", "/r/c3-security-hostapd-wlan1.conf")    # another card
        self.add(104, "/usr/sbin/hostapd", "/etc/hostapd/someone-else.conf")         # not ours
        self.add(105, "/usr/bin/vim", "/r/c3-security-hostapd-wlan0.conf")           # not hostapd
        (self.proc / "self").mkdir()

    def test_only_our_hostapd_on_this_interface(self):
        self.populate()
        self.assertEqual(owe_pair.tagged_hostapd_pids("c3-security-hostapd", "wlan0", self.proc), [101])

    def test_kill_refuses_a_pid_that_is_not_ours(self):
        self.populate()
        with mock.patch.object(owe_pair, "run") as run:
            self.assertFalse(owe_pair.kill_hostapd_pid(104, "c3-security-hostapd", "wlan0", "KILL", self.proc))
            self.assertTrue(owe_pair.kill_hostapd_pid(101, "c3-security-hostapd", "wlan0", "KILL", self.proc))
        self.assertEqual([c.args for c in run.call_args_list], [("sudo", "kill", "-KILL", "101")])

    def test_clear_signals_exact_pids_and_never_pkill(self):
        self.populate()

        def fake_run(*args, check=True):
            if args[:2] == ("sudo", "kill"):
                import shutil
                shutil.rmtree(self.proc / args[3])
            return mock.Mock(returncode=0, stdout="")
        with mock.patch.object(owe_pair, "run", side_effect=fake_run) as run, mock.patch.object(owe_pair.time, "sleep"):
            owe_pair.clear_tagged_hostapd("c3-security-hostapd", "wlan0", self.proc)
        self.assertEqual([c.args for c in run.call_args_list], [("sudo", "kill", "-TERM", "101")])
        for path in (Path(__file__).with_name("owe_pair.py"), Path(__file__).with_name("security_ap.py")):
            self.assertNotIn("pkill", path.read_text())

    def test_clear_raises_if_a_tagged_hostapd_survives(self):
        self.populate()
        with mock.patch.object(owe_pair, "run"), mock.patch.object(owe_pair.time, "sleep"):
            with self.assertRaises(RuntimeError):
                owe_pair.clear_tagged_hostapd("c3-security-hostapd", "wlan0", self.proc)


if __name__ == "__main__":
    unittest.main()
