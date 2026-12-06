# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import unittest

from sweep_survey import WIFI, archive_rates, ledger_names


class LedgerNamesTest(unittest.TestCase):
    def test_entry_without_source_uses_the_rate_helpers_fallback(self):
        # Every libcoexist.a entry (and hundreds of libnet80211.a ones) has no
        # "source" field; regress.py grades targets/esp32c3/baseline/main/rate_helpers/<name>.c.
        entries = {
            "coex_bt_release": {"archive": "libcoexist.a", "coverage": "whole"},
            "no_such_body_anywhere": {"archive": "libcoexist.a", "coverage": "whole"},
            "coex_bt_request": {"archive": "libcoexist.a", "coverage": "partial"},
            "ieee80211_find_ie": {"coverage": "candidate"},  # archive None is libnet80211.a
        }
        self.assertEqual(ledger_names(WIFI, entries), ["coex_bt_release", "ieee80211_find_ie"])
        self.assertEqual(ledger_names(("libpp.a",), entries), [])

    def test_the_ledger_includes_libcoexist(self):
        self.assertTrue(any(name.startswith("coex_") for name in ledger_names(("libcoexist.a",))))

    def test_report_reuse_requires_current_verifier_fingerprint(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest import mock
        import sweep_survey
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "report.json"
            path.write_text(json.dumps({"verifier_script": "verify.py", "verifier_target": "f",
                                        "verifier_sha256": "current"}))
            with mock.patch.object(sweep_survey, "source_is_current", return_value=True), \
                    mock.patch.object(sweep_survey, "current_verifier_sha256", return_value="current"):
                self.assertTrue(sweep_survey.reusable_report(path))
            with mock.patch.object(sweep_survey, "source_is_current", return_value=True), \
                    mock.patch.object(sweep_survey, "current_verifier_sha256", return_value="changed"):
                self.assertFalse(sweep_survey.reusable_report(path))
            path.write_text("{}")  # legacy reports are stale rather than silently reused
            self.assertFalse(sweep_survey.reusable_report(path))


class ArchiveRatesTest(unittest.TestCase):
    def test_unsweepable_and_empty_reports_are_counted_apart(self):
        entries = {"a": {"archive": "libpp.a"}, "b": {"archive": "libpp.a"}, "c": {"archive": "libpp.a"},
                   "d": {}}
        reports = [
            {"function": "a", "mutants": 10, "killed": 6, "survivors": ["x", "y"], "uncompilable": 1,
             "other": [["z", "no-receipt"]]},
            {"function": "b", "mutants": 0, "killed": 0, "survivors": [], "no_mutable_body": "empty"},
            {"function": "c", "mutants": 0, "killed": 0, "survivors": [], "unsweepable": "board-only"},
            {"function": "d", "mutants": 2, "killed": 0, "survivors": ["s", "t"]},
        ]
        rows = archive_rates(reports, entries)
        pp = rows["libpp.a"]
        self.assertEqual((pp["reports"], pp["mutants"], pp["killed"], pp["survivors"], pp["uncompilable"],
                          pp["other"], pp["no_mutants"], pp["unsweepable"]), (3, 10, 6, 2, 1, 1, 1, 1))
        self.assertEqual(pp["kill_rate"], 0.75)
        self.assertEqual(rows["libnet80211.a"]["kill_rate"], 0.0)


    def test_log_compressed_is_selected_and_ranked_apart(self):
        # log_compressed/libble_mesh.a is a second pinned archive (different SHA-256) with the
        # same members: a survey must be able to select it alone, and rank must not pool it
        # with the standard build. Install paths still reduce to the file name.
        entries = {
            "bt_mesh_x": {"archive": "libble_mesh.a", "coverage": "whole",
                          "source": "tools/sweep_survey.py"},
            "ble_mesh_lc::bt_mesh_x": {"archive": "log_compressed/libble_mesh.a", "coverage": "whole",
                                       "source": "tools/sweep_survey.py"},
            "rf_y": {"archive": "components/esp_phy/lib/esp32c3/librftest.a", "coverage": "whole",
                     "source": "tools/sweep_survey.py"},
        }
        self.assertEqual(ledger_names(("libble_mesh.a",), entries), ["ble_mesh_lc::bt_mesh_x", "bt_mesh_x"])
        self.assertEqual(ledger_names(("log_compressed/libble_mesh.a",), entries), ["ble_mesh_lc::bt_mesh_x"])
        self.assertEqual(ledger_names(("librftest.a",), entries), ["rf_y"])
        reports = [{"function": "bt_mesh_x", "mutants": 4, "killed": 4, "survivors": []},
                   {"function": "ble_mesh_lc::bt_mesh_x", "mutants": 4, "killed": 2, "survivors": ["a", "b"]}]
        rows = archive_rates(reports, entries)
        self.assertEqual(rows["libble_mesh.a"]["kill_rate"], 1.0)
        self.assertEqual(rows["log_compressed/libble_mesh.a"]["kill_rate"], 0.5)

    def test_a_dead_chunk_reports_its_missing_names(self):
        """A testq job that dies prints nothing for names it never reached: they must
        count as missing, not as a clean chunk."""
        import tempfile
        from pathlib import Path
        from unittest import mock
        import sweep_survey
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(sweep_survey, "MUT", Path(d)):
                sweep_survey.report("a", True).write_text("{}")
                missing = sweep_survey.missing_names(
                    ["a", "b", "c", "d"], True, ["survey-fail c 1"], ["survey-unsweepable d"])
        self.assertEqual(missing, ["b"])


if __name__ == "__main__":
    unittest.main()
