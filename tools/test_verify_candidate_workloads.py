# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import importlib.util
from pathlib import Path
import tempfile
import unittest

ANALYSIS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("vcw", ANALYSIS / "verify-candidate-workloads.py")
vcw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vcw)

GOOD = """I (1) wifi: noise
CAND get scan parameters err=0x0
CANDINFO ssid scan records=3
CAND ssid scan found=1
CAND sta workloads passed
RATE softap client passed rssi=-40
CAND ap workloads passed
"""


class CompareTest(unittest.TestCase):
    def run_pair(self, retail, source):
        with tempfile.TemporaryDirectory() as tmp:
            r, s = Path(tmp, "r.log"), Path(tmp, "s.log")
            r.write_text(retail)
            s.write_text(source)
            return vcw.compare(r, s)

    def test_info_lines_may_differ(self):
        report = self.run_pair(GOOD, GOOD.replace("records=3", "records=5"))
        self.assertEqual(report["problems"], [])
        self.assertTrue(report["matching"])

    def test_value_difference_is_reported(self):
        report = self.run_pair(GOOD, GOOD.replace("found=1", "found=0"))
        self.assertIn("first difference at CAND line 1", report["problems"][0])

    def test_unfinished_softap_block(self):
        report = self.run_pair(GOOD, GOOD.replace("CAND ap workloads passed\n", ""))
        self.assertIn("source: SoftAP candidate block did not finish", report["problems"])

    def test_unfinished_candidate3_block(self):
        cand3 = GOOD.replace("CAND sta workloads passed\n", "CAND sta workloads passed\nCAND cand3 sta mac err=0x0\n"
                             "CAND ftm session success=1\nCAND cand3 sta workloads passed\n")
        self.assertEqual(self.run_pair(cand3, cand3)["problems"], [])
        # The FTM divergence of fixtures/candidates-03: source stops after its failed session.
        stopped = cand3.replace("success=1\nCAND cand3 sta workloads passed\n", "success=0\n")
        report = self.run_pair(cand3, stopped)
        self.assertIn("source: candidate-03 STA block did not finish", report["problems"])
        self.assertFalse(report["matching"])

    def test_unfinished_reach_block(self):
        reach = GOOD.replace("CAND sta workloads passed\n", "CAND sta workloads passed\nCAND reach sta mac err=0x0\n"
                             "CAND reach txpower 40 readback=40\nCAND reach sta workloads passed\n")
        self.assertEqual(self.run_pair(reach, reach)["problems"], [])
        stopped = reach.replace("CAND reach sta workloads passed\n", "")
        self.assertIn("source: reach STA block did not finish", self.run_pair(reach, stopped)["problems"])
        self.assertIn("retail: reach STA block did not finish", self.run_pair(stopped, reach)["problems"])


if __name__ == "__main__":
    unittest.main()
