#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: every graded ledger entry has a public receipt that binds the published source bytes."""
import json
import unittest
from unittest import mock

import grade_receipts as gr


class Receipts(unittest.TestCase):
    def test_repository_receipts_pass(self):
        self.assertEqual(gr.check(), [])

    def test_counts_cover_all_ledgers(self):
        for target in gr.TARGETS:
            entries = json.loads((gr.ROOT / "ledger" / f"{target}.json").read_text())["entries"]
            self.assertEqual(len(list((gr.RECEIPTS / target).glob("*.json"))), len(entries))

    def test_raw_fields_are_refused(self):
        receipt = {"schema": gr.SCHEMA, "negative_control": {"was": "sext a11, a3, 7"},
                   "fixture": {"digest": None, "cases_inputs": [1, 2]}}
        problems = gr.shape("x", receipt)
        self.assertTrue(any("negative_control" in p for p in problems))
        self.assertTrue(any("cases_inputs" in p for p in problems))

    def test_changed_source_bytes_are_caught(self):
        real = gr.sha
        s3 = json.loads((gr.ROOT / "ledger/esp32s3.json").read_text())["entries"]
        victim = next(iter(s3.values()))["source"].split(":", 1)[-1]
        with mock.patch.object(gr, "sha", lambda p: "0" * 64 if p.as_posix().endswith(victim) else real(p)):
            problems = gr.check(closure=False)
        self.assertTrue(any("does not bind the published bytes" in p for p in problems), problems[:3])

    def test_rust_candidate_cannot_claim_reach(self):
        entries = {"port": {"coverage": "candidate", "reach_receipt": "claimed.json"}}
        self.assertTrue(any("candidate has a reach_receipt" in problem
                            for problem in gr.rust_reach(entries)))

    def test_rust_whole_requires_its_own_receipt(self):
        entries = {"port": {"coverage": "whole"}}
        self.assertTrue(any("whole entry reach_receipt" in problem
                            for problem in gr.rust_reach(entries)))


if __name__ == "__main__":
    unittest.main()
