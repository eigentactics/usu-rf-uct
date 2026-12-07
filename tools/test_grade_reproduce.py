# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/grade_reproduce.py: labels only go down, failures are classed, coverage never moves."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("grade_reproduce", HERE / "grade_reproduce.py")
gr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gr)


class GradeReproduceTest(unittest.TestCase):
    def test_strength_only_goes_down(self):
        self.assertEqual(gr.weaker("strong", "partial"), "partial")
        self.assertEqual(gr.weaker("partial", "strong"), "partial")  # a better measurement never raises the label
        self.assertEqual(gr.weaker("partial", "unreproduced"), "unreproduced")
        self.assertEqual(gr.weaker("revoked", "unreproduced"), "revoked")
        self.assertEqual(gr.weaker(None, "strong"), "strong")

    def test_branch_coverage_only_goes_down(self):
        self.assertEqual(gr.lower_branches("20/28", "18/28"), "18/28")
        self.assertEqual(gr.lower_branches("18/28", "20/28"), "18/28")
        self.assertEqual(gr.lower_branches("5/5", "5/6"), "5/6")   # same both-ways, more sites: weaker
        self.assertEqual(gr.lower_branches(None, "3/4"), None)

    def test_failure_classes(self):
        self.assertEqual(gr.failure_class({"outcome": "behavior_failure"}), "behaviour")
        self.assertEqual(gr.failure_class({"outcome": "infrastructure_failure",
                                           "diagnostic": "fixture lacks cases, mutant detection, or both outcomes"}), "pool")
        self.assertEqual(gr.failure_class({"outcome": "infrastructure_failure",
                                           "diagnostic": "[Errno 2] No such file"}), "harness")
        # a fixture that needs searched cases the manifest has no pool for is the harness's gap
        self.assertEqual(gr.failure_class({"outcome": "infrastructure_failure",
                                           "diagnostic": "fixture lacks cases, mutant detection"}, has_pool=False), "harness")

    def test_diagnostics_lose_paths(self):
        tb = 'Traceback\n  File "/srv/build/tree/oracle/rv32/x.py", line 4, in cases\nValueError: bad seed'
        self.assertEqual(gr.clean(tb), "ValueError: bad seed")
        self.assertEqual(gr.clean("open /srv/a/b/c.json failed"), "open c.json failed")

    def test_fenced_archive(self):
        self.assertEqual(gr.archive({}), "libnet80211.a")
        self.assertEqual(gr.archive({"archive": "x/libpp.a"}), "libpp.a")


if __name__ == "__main__":
    unittest.main()
