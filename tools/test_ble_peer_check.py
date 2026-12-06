# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ble_peer_check.py: the C3 central peer stands in for the host adapter (a bench host's adapter can hear almost
nothing). Result parsing, argument checks, and ble-board-pair.py's --peer-port wiring."""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ble_peer_check", HERE / "ble_peer_check.py")
peer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(peer)


class PeerCheckTest(unittest.TestCase):
    def test_pass(self):
        lines = ["PEER STEP connected", "PEER STEP found", "PEER STEP read", "PEER STEP write", "PEER STEP verify",
                 "PEER STEP disconnected", "PEER RESULT pass token=c3p:0123abcd written=aa echoed=aa"]
        passed, steps, fields = peer.parse_result(lines)
        self.assertTrue(passed)
        self.assertEqual(steps[-1], "disconnected")
        self.assertEqual(fields["token"], "c3p:0123abcd")

    def test_fail_and_missing(self):
        passed, steps, fields = peer.parse_result(["PEER STEP connected", "PEER RESULT fail step=token rc=0 token=x"])
        self.assertFalse(passed)
        self.assertEqual(fields["step"], "token")
        self.assertIsNone(peer.parse_result(["PEER STEP connected"])[0])

    def test_bad_arguments_are_refused(self):
        for extra in (["--addr", "nope", "--token", "c3p:0123abcd"], ["--addr", "02:00:00:00:00:01", "--token", "x"]):
            run = subprocess.run([sys.executable, "-B", str(HERE / "ble_peer_check.py"), "--port", "/nonexistent",
                                  "--name", "n", *extra], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2, run.stderr)

    def test_pair_runner_uses_the_peer_when_given(self):
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--peer-port"', source)
        self.assertIn('ANALYSIS / "ble_peer_check.py"', source)

    def test_rich_arguments(self):
        base = [sys.executable, "-B", str(HERE / "ble_peer_check.py"), "--port", "/nonexistent", "--name", "n",
                "--addr", "02:00:00:00:00:01", "--token", "c3p:0123abcd"]
        for extra in (["--rich", "501"], ["--smp"], ["--rich", "-1"]):
            run = subprocess.run(base + extra, capture_output=True, text=True)
            self.assertEqual(run.returncode, 2, (extra, run.stderr))
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--peer-rich"', source)
        self.assertIn('command += ["--rich", str(self.args.peer_rich)', source)

    def test_pair_runner_lingers_for_a_coverage_dump(self):
        source = (HERE / "ble-board-pair.py").read_text()
        self.assertIn('"--linger"', source)
        self.assertIn('extra.startswith(b"COVER done")', source)


if __name__ == "__main__":
    unittest.main()
