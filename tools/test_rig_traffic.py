# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rig_traffic.py, the host side of the CANDHOST traffic/agg/delba steps capture-passive-pair.py runs.

It was missing from the public tree, so every "traffic" step failed with exit 2 and no AP-to-board
data flowed (found by the C3 reach lane, 2026-12-06). These checks need no radio or root."""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rig_traffic", HERE / "rig_traffic.py")
rig_traffic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rig_traffic)


class RigTrafficTest(unittest.TestCase):
    def test_capture_tool_finds_the_helper_beside_it(self):
        capture = (HERE / "capture-passive-pair.py").read_text()
        self.assertIn('Path(__file__).with_name("rig_traffic.py")', capture)
        self.assertTrue((HERE / "rig_traffic.py").is_file())

    def test_mac_bytes(self):
        self.assertEqual(rig_traffic.mac_bytes("02:43:33:00:00:01"), bytes([2, 0x43, 0x33, 0, 0, 1]))

    def test_arp_request_is_well_formed(self):
        arp = rig_traffic.arp_request("02:43:33:00:00:01")
        self.assertEqual(len(arp), 28)
        self.assertEqual(arp[:8], bytes.fromhex("0001080006040001"))
        self.assertEqual(arp[14:18], bytes([169, 254, 67, 1]))
        self.assertEqual(arp[24:28], bytes([169, 254, 67, 2]))

    def test_full_queue_never_blocks_past_the_deadline(self):
        from unittest import mock
        import time as real_time
        sock = mock.Mock()
        sock.send.side_effect = BlockingIOError
        with mock.patch.object(rig_traffic.socket, "socket", return_value=sock), \
                mock.patch.object(rig_traffic.Path, "read_text", return_value="02:00:00:00:00:01\n"):
            start = real_time.monotonic()
            rig_traffic.send("wlan-test", "02:00:00:00:00:02", 0.3, 300, 100)
        sock.setblocking.assert_called_once_with(False)
        self.assertLess(real_time.monotonic() - start, 2)
        self.assertGreater(sock.send.call_count, 0)

    def test_rejects_unknown_actions(self):
        run = subprocess.run([sys.executable, "-I", str(HERE / "rig_traffic.py"), "inject", "lo", "02:00:00:00:00:01"],
                             capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)


if __name__ == "__main__":
    unittest.main()
