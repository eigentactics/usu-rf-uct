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

    def test_rust_receipts_bind_the_cfg_specific_object_not_current_crate_bytes(self):
        real = gr.sha
        rust_source = gr.ROOT / "targets/esp32c3/rust/src/lib.rs"

        def guarded(path):
            if path == rust_source:
                raise AssertionError("the whole crate is not a per-function identity")
            return real(path)

        with mock.patch.object(gr, "sha", guarded):
            self.assertEqual(gr.check(closure=False), [])

    def test_rust_candidate_cannot_claim_reach(self):
        entries = {"port": {"coverage": "candidate", "reach_receipt": "claimed.json"}}
        self.assertTrue(any("candidate has a reach_receipt" in problem
                            for problem in gr.rust_reach(entries)))

    def test_arm_review_cannot_clear_survivors_without_matching_evidence(self):
        receipt = {"evidence_strength": "strong", "fixture": {"held": False, "unclassified_survivors": 0},
                   "mutation_sweep": {"tried": 16, "caught": 14, "survivors": 2, "unreviewed_survivors": 0,
                                      "survivor_positions_sha256": gr.survivor_positions_sha256([(0, 1), (1, 2)])}}
        review = {"count": 2, "rules": {"R-PAD": 2}, "review_date": "2026-12-06", "evidence": gr.EFR32_REVIEW}
        upheld = [[0, 1, "R-PAD", "review"], [1, 2, "R-PAD", "review"]]
        reviews = {"review": ["2" * 64]}
        self.assertTrue(any("missing or malformed" in p for p in gr.arm_survivor_review("arm", receipt, upheld, reviews)))
        receipt["mutation_sweep"]["survivors_reviewed"] = review
        self.assertEqual(gr.arm_survivor_review("arm", receipt, upheld, reviews), [])
        for rows in (upheld[:1], [upheld[0], [1, 2, "R-PAD", "proposal"]], [upheld[0], [1, 3, "R-PAD", "review"]]):
            with self.subTest(rows=rows):
                problems = gr.arm_survivor_review("arm", receipt, rows, reviews)
                self.assertTrue(any("every survivor position" in p for p in problems), problems)
        review["rules"]["R-PAD"] = 1
        self.assertTrue(any("rule counts" in p for p in gr.arm_survivor_review("arm", receipt, upheld, reviews)))

    def test_rust_whole_requires_its_own_receipt(self):
        entries = {"port": {"coverage": "whole"}}
        self.assertTrue(any("whole entry reach_receipt" in problem
                            for problem in gr.rust_reach(entries)))


if __name__ == "__main__":
    unittest.main()
