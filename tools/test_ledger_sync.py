# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("ledger_sync", Path(__file__).resolve().parent / "ledger_sync.py")
ledger_sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger_sync)


class LedgerSyncTest(unittest.TestCase):
    def test_demote_restore_and_strict_flags(self):
        ledger = {"entries": {"a": {"coverage": "whole", "reach_receipt": "tools/reach-receipts/a.json"},
                              "b": {"coverage": "candidate", "evidence": "doc.md#b"},
                              "c": {"coverage": "whole"}}}
        changes = ledger_sync.sync(ledger, {"a": ("behavior_failure", "ret differs"), "b": ("passed", None, {"total": 4, "both_ways": 1})},
                                   {"a": ("behavior_failure", ""), "b": ("passed", None)})
        self.assertEqual(ledger["entries"]["a"]["coverage"], "unverified")
        self.assertEqual(ledger["entries"]["a"]["prior_coverage"], "whole")
        self.assertIn("behavior_failure", ledger["entries"]["a"]["unverified_reason"])
        self.assertEqual(ledger["entries"]["b"], {"coverage": "candidate", "evidence": "doc.md#b", "strict_logs": True,
                                                   "branch_coverage": "1/4", "evidence_strength": "partial"})
        self.assertEqual(ledger["entries"]["c"], {"coverage": "whole"})  # not graded: untouched
        ledger_sync.sync(ledger, {"c": ("passed", None, {"total": 2, "both_ways": 2, "no_negative_control": True})})
        self.assertEqual(ledger["entries"]["c"]["evidence_strength"], "none")
        self.assertEqual(changes["unverified"], 1)
        ledger_sync.sync(ledger, {"a": ("passed", None)})
        self.assertEqual(ledger["entries"]["a"]["coverage"], "whole")
        self.assertNotIn("prior_coverage", ledger["entries"]["a"])
        self.assertNotIn("unverified_reason", ledger["entries"]["a"])

    def test_branchless_body_drops_stale_branch_coverage(self):
        # phy-power-01: "0/6" counted sites of other functions in the body's section; the
        # in-body total is 0, so the entry is strong and carries no branch_coverage.
        ledger = {"entries": {"r": {"coverage": "whole", "branch_coverage": "0/6", "evidence_strength": "strong"},
                              "s": {"coverage": "whole", "branch_coverage": "3/4"}}}
        changes = ledger_sync.sync(ledger, {"r": ("passed", None, {"total": 0, "both_ways": 0}),
                                            "s": ("passed", None)})  # no branch report: left alone
        self.assertEqual(ledger["entries"]["r"], {"coverage": "whole", "evidence_strength": "strong"})
        self.assertEqual(ledger["entries"]["s"]["branch_coverage"], "3/4")
        self.assertEqual(changes["branch_coverage"], 1)

    def test_reviewed_infeasible_sites_count_toward_strong(self):
        proven = {"k": {"0xa2": {"site": "0xa2"}}}
        one_way = {"total": 11, "both_ways": 10, "one_way_sites": ["0xa2"]}
        ledger = {"entries": {"k": {"coverage": "whole"}}}
        ledger_sync.sync(ledger, {"k": ("passed", None, one_way)}, infeasible=proven)
        self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "strong")
        self.assertEqual(ledger["entries"]["k"]["infeasible_sites"], ["0xa2"])
        self.assertEqual(ledger["entries"]["k"]["branch_coverage"], "10/11")  # still visible
        # a different one-way site, an unproven extra site, or an old report without the site list: partial
        for branches in ({"total": 11, "both_ways": 10, "one_way_sites": ["0xb0"]},
                         {"total": 11, "both_ways": 9, "one_way_sites": ["0xa2", "0xb0"]},
                         {"total": 11, "both_ways": 10}):
            ledger_sync.sync(ledger, {"k": ("passed", None, branches)}, infeasible=proven)
            self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "partial")
            self.assertNotIn("infeasible_sites", ledger["entries"]["k"])

    def test_approved_never_executed_site_does_not_count(self):
        # Review 40 (coordinator, 2026-12-19): an infeasible entry may close the NULL arm of a site
        # that no in-domain case executes yet. Such a site is neither both-ways nor one-way, so the
        # body stays partial and branch_coverage counts only both-ways sites.
        proven = {"k": {"0xa2": {"site": "0xa2"}, "0xc0": {"site": "0xc0"}}}   # 0xc0 never executes
        branches = {"total": 12, "both_ways": 10, "one_way_sites": ["0xa2"]}   # 0xc0 in neither set
        ledger = {"entries": {"k": {"coverage": "whole"}}}
        ledger_sync.sync(ledger, {"k": ("passed", None, branches)}, infeasible=proven)
        self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "partial")
        self.assertEqual(ledger["entries"]["k"]["branch_coverage"], "10/12")
        self.assertNotIn("infeasible_sites", ledger["entries"]["k"])
        # once a case executes 0xc0 (live arm only), the approved entry closes it
        branches = {"total": 12, "both_ways": 10, "one_way_sites": ["0xa2", "0xc0"]}
        ledger_sync.sync(ledger, {"k": ("passed", None, branches)}, infeasible=proven)
        self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "strong")
        self.assertEqual(ledger["entries"]["k"]["branch_coverage"], "10/12")
    def test_strength_hold_keeps_partial(self):
        # Claims audit 2026-12-19: a held entry never goes strong, even with every site both ways.
        ledger = {"entries": {"k": {"coverage": "whole", "evidence_strength": "partial", "strength_hold": "pools"}}}
        ledger_sync.sync(ledger, {"k": ("passed", None, {"total": 4, "both_ways": 4})})
        self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "partial")
        self.assertEqual(ledger["entries"]["k"]["branch_coverage"], "4/4")
        del ledger["entries"]["k"]["strength_hold"]
        ledger_sync.sync(ledger, {"k": ("passed", None, {"total": 4, "both_ways": 4})})
        self.assertEqual(ledger["entries"]["k"]["evidence_strength"], "strong")

    def test_only_reviewed_proofs_count(self):
        import json, tempfile
        recs = {"sites": {"k": [{"site": "0xa2", "argument": "x", "author": "w", "reviewer": "w"},
                                {"site": "0xb0", "argument": "y", "author": "w", "reviewer": ""},
                                {"site": "0xc4", "argument": "z", "author": "w", "reviewer": "r"},
                                {"site": "0xd8", "argument": "", "author": "w", "reviewer": "r"}]}}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(recs, f)
        self.assertEqual(set(ledger_sync.reviewed_infeasible(f.name)["k"]), {"0xc4"})


if __name__ == "__main__":
    unittest.main()
