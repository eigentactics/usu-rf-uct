# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the published S3 stack-fill and arena-seed re-grading (ledger/esp32s3-fill-variants.json) is bound to
the ledger.  Every row names an S3 ledger entry, holds only the reduced fields, and passed; where the entry's
source is unchanged since the run, the row's source_sha256 is the entry's (a source graded again later has a new
hash and is covered by its own receipt instead).  Every entry that is strong now was in the run with its current
bytes, or was graded on or after 2026-12-06, when every grade runs the variants itself."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "ledger/esp32s3-fill-variants.json"
FIELDS = {"source_sha256", "outcome", "dual_engine", "cases", "stack_fill_runs", "arena_seed_runs", "arena_seed_skipped"}


class S3FillVariants(unittest.TestCase):
    def setUp(self):
        self.run = json.loads(RUN.read_text())
        self.ledger = json.loads((ROOT / "ledger/esp32s3.json").read_text())["entries"]

    def test_rows_are_reduced_passed_and_name_ledger_entries(self):
        self.assertEqual(self.run["schema"], "usu-s3-fill-variants/1")
        for key, row in self.run["entries"].items():
            self.assertIn(key, self.ledger, key)
            self.assertEqual(set(row), FIELDS, key)
            self.assertEqual((row["outcome"], row["dual_engine"]), ("accepted", "agree"), key)
            self.assertGreater(row["stack_fill_runs"], 0, key)
        summary = self.run["summary"]
        self.assertEqual(summary["entries"], len(self.run["entries"]))
        self.assertEqual(summary["stack_fill_runs"], sum(r["stack_fill_runs"] for r in self.run["entries"].values()))

    def test_supplements_name_their_rows_commit_and_engines(self):
        for sup in self.run.get("supplements", []):
            self.assertEqual(set(sup), {"entries", "recorded_in_commit", "date", "reason", "engine_identities"})
            self.assertTrue(sup["entries"] and set(sup["entries"]) <= set(self.run["entries"]))
            self.assertEqual(set(sup["engine_identities"]), set(self.run["engine_identities"]))

    def test_every_strong_entry_was_in_the_run_or_graded_since_with_the_variants(self):
        # grades recorded from 2026-12-06 on (oracle/xtensa/oracle/receipt.py) run the variants themselves
        later = []
        for key, entry in self.ledger.items():
            if entry["evidence_strength"] != "strong":
                continue
            row = self.run["entries"].get(key)
            if row and row["source_sha256"] == entry["source_sha256"]:
                continue
            receipt = json.loads((ROOT / "ledger/receipts/esp32s3" / f"{key}.json").read_text())
            if receipt["date"] < "2026-12-06" or receipt["source"]["sha256"] != entry["source_sha256"]:
                later.append(key)
        self.assertEqual(later, [])


if __name__ == "__main__":
    unittest.main()
