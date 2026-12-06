# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tests for coverage_sources.py: archive shards (ARCHIVE@K/N) and exclusions (!STEM)."""
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stems(*args):
    out = subprocess.run([sys.executable, "-B", str(HERE / "coverage_sources.py"), *args],
                         capture_output=True, text=True, check=True).stdout.strip()
    return set(out.split(";")) if out else set()


class CoverageSourcesTest(unittest.TestCase):
    def test_shards_partition_the_archive(self):
        whole = stems("libpp.a")
        parts = [stems(f"libpp.a@{k}/3") for k in (1, 2, 3)]
        self.assertEqual(set().union(*parts), whole)
        self.assertEqual(sum(map(len, parts)), len(whole))
        self.assertEqual(stems("libpp.a@1/3", "libpp.a@2/3", "libpp.a@3/3"), whole)

    def test_shard_leaves_other_archives_whole(self):
        self.assertEqual(stems("libpp.a@1/2", "libphy.a"), stems("libpp.a@1/2") | stems("libphy.a"))

    def test_exclusion_removes_one_stem(self):
        whole = stems("libphy.a")
        victim = sorted(whole)[0]
        self.assertEqual(stems("libphy.a", "!" + victim), whole - {victim})

    def test_naked_sources_are_never_instrumented(self):
        self.assertNotIn("pm_disconnected_wake", stems("libpp.a"))
        self.assertNotIn("pm_disconnected_wake", stems("all"))

    def test_bad_shard_fails(self):
        result = subprocess.run([sys.executable, "-B", str(HERE / "coverage_sources.py"), "libpp.a@4/3"],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
