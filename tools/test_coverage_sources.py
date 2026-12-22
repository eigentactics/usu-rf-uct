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

    def test_held_list_leaves_out_matching_bt_bodies(self):
        # A synthetic held list (the real one is the coordinator's and untracked): one member, one
        # body and one name fragment, checked against the whole archive's stems.
        import json
        import tempfile
        whole = stems("libbtdm_app.a")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"members": ["llm_adv.o"], "bodies": ["hci_le_rd_wl_size_cmd_handler"],
                       "substrings": ["_test_end_"]}, handle)
        try:
            kept = stems("libbtdm_app.a", "held=" + handle.name)
            # other archives are untouched by the BT held list
            self.assertEqual(stems("libpp.a", "held=" + handle.name), stems("libpp.a"))
        finally:
            Path(handle.name).unlink()
        self.assertIn("adv_itf_version_is_legacy", whole)
        self.assertNotIn("adv_itf_version_is_legacy", kept)       # member llm_adv.o
        self.assertNotIn("hci_le_rd_wl_size_cmd_handler", kept)   # body
        self.assertNotIn("hci_le_test_end_cmd_handler", kept)     # fragment
        self.assertIn("hci_le_rd_supp_states_cmd_handler", kept)  # unrelated body stays
        self.assertLess(len(kept), len(whole))

    def test_bad_shard_fails(self):
        result = subprocess.run([sys.executable, "-B", str(HERE / "coverage_sources.py"), "libpp.a@4/3"],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
