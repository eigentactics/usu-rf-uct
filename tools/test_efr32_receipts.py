# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: EFR32 receipts are rebound to an oracle digest only by a sweep that reproduces them."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import efr32_receipts as er


def report_for(receipt):
    return {"engine": "Unicorn 2.1.4 Arm M33", "cases": receipt["fixture"]["cases"],
            "branch_coverage": receipt["branch_coverage"], "empty_body_rejected": True,
            "mutations": {key: receipt["mutation_sweep"][key] for key in er.MEASURED}}


class Regeneration(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads(next(iter(sorted(er.RECEIPTS.glob("*.json")))).read_text())

    def test_digest_matches_the_receipt_invariant(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "oracle/armv8m").mkdir(parents=True)
            (root / "oracle/armv8m/b.py").write_bytes(b"b\n")
            (root / "oracle/armv8m/a.py").write_bytes(b"a\n")
            (root / "oracle/armv8m/notes.txt").write_bytes(b"ignored\n")
            lines = "".join(f"oracle/armv8m/{name}.py {hashlib.sha256(name.encode() + bytes([10])).hexdigest()}\n"
                            for name in "ab")
            self.assertEqual(er.oracle_files_sha256(root), hashlib.sha256(lines.encode()).hexdigest())
        self.assertEqual(er.oracle_files_sha256(), self.receipt["oracle"]["oracle_files_sha256"])

    def test_reproduced_sweep_rebinds_the_digest_and_nothing_else(self):
        result = er.regenerated(self.receipt, report_for(self.receipt), "5" * 64)
        self.assertEqual(result["oracle"]["oracle_files_sha256"], "5" * 64)
        result["oracle"]["oracle_files_sha256"] = self.receipt["oracle"]["oracle_files_sha256"]
        result["engines"]["identities"]["unicorn"] = self.receipt["engines"]["identities"]["unicorn"]
        self.assertEqual(result, self.receipt)

    def test_changed_measurement_is_refused(self):
        for change in ("cases", "branch_coverage", "empty", *er.MEASURED):
            with self.subTest(change=change):
                report = report_for(self.receipt)
                if change == "cases":
                    report["cases"] += 1
                elif change == "branch_coverage":
                    report["branch_coverage"] = "0/9"
                elif change == "empty":
                    report["empty_body_rejected"] = False
                elif change == "survivor_positions_sha256":
                    report["mutations"][change] = "0" * 64
                else:
                    report["mutations"][change] += 1
                with self.assertRaisesRegex(ValueError, "sweep disagrees with the receipt"):
                    er.regenerated(self.receipt, report, "5" * 64)

    def held_receipt(self):
        receipt = json.loads(json.dumps(self.receipt))
        positions = [(0, 1), (1, 2), (2, 3)]
        receipt["fixture"].update(held=True, unclassified_survivors=1)
        receipt["evidence_strength"] = "fixture-held"
        receipt["mutation_sweep"] = {
            "tried": 64, "caught": 61, "survivors": 3, "unreviewed_survivors": 1,
            "survivor_positions_sha256": er_digest(positions),
            "survivors_reviewed": {"count": 2, "rules": {"R-PAD": 2}, "review_date": "2026-12-06",
                                   "evidence": "docs/efr32mg21-survivor-rules.md"}}
        return receipt, positions

    def test_accepted_drift_recounts_reviews_from_the_registry(self):
        receipt, positions = self.held_receipt()
        report = report_for(receipt)
        survivors = [*positions, (3, 4)]
        report["mutations"].update(caught=60, survivors=4, survivor_positions_sha256=er_digest(survivors))
        upheld = [[0, 1, "R-PAD", "review"], [1, 2, "R-FLAGS", "review"]]
        with self.assertRaisesRegex(ValueError, "sweep disagrees with the receipt"):
            er.regenerated(receipt, report, "5" * 64, upheld=upheld)
        result = er.regenerated(receipt, report, "5" * 64, survivors=survivors, upheld=upheld)
        sweep = result["mutation_sweep"]
        self.assertEqual((sweep["caught"], sweep["survivors"], sweep["unreviewed_survivors"]), (60, 4, 2))
        self.assertEqual(sweep["survivor_positions_sha256"], er_digest(survivors))
        self.assertEqual(sweep["survivors_reviewed"]["rules"], {"R-FLAGS": 1, "R-PAD": 1})
        self.assertEqual(result["fixture"]["unclassified_survivors"], 2)
        self.assertEqual(result["evidence_strength"], "fixture-held")

    def test_accepted_drift_cannot_promote_or_keep_stale_verdicts(self):
        receipt, positions = self.held_receipt()
        upheld = [[0, 1, "R-PAD", "review"], [1, 2, "R-PAD", "review"]]
        report = report_for(receipt)
        report["mutations"].update(caught=62, survivors=2, survivor_positions_sha256=er_digest(positions[:2]))
        with self.assertRaisesRegex(ValueError, "would change the body's strength"):
            er.regenerated(receipt, report, "5" * 64, survivors=positions[:2], upheld=upheld)
        report["mutations"].update(survivor_positions_sha256=er_digest(positions[1:]))
        with self.assertRaisesRegex(ValueError, "no longer survive"):
            er.regenerated(receipt, report, "5" * 64, survivors=positions[1:], upheld=upheld)
        with self.assertRaisesRegex(ValueError, "does not match the sweep report"):
            er.regenerated(receipt, report, "5" * 64, survivors=positions, upheld=upheld)
        with self.assertRaisesRegex(ValueError, "does not match the sweep report"):
            er.regenerated(receipt, report, "5" * 64, survivors=[(1, 2), (7, 7)], upheld=upheld)


def er_digest(positions):
    return er.survivor_positions_sha256(positions)


if __name__ == "__main__":
    unittest.main()
