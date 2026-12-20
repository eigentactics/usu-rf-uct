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

    def test_receipt_claims_follow_the_ledger(self):
        # claims audit R13: a raw receipt may not state more than the ledger without a recorded change
        row = {"evidence_strength": "partial", "coverage": "whole", "notes": ""}
        self.assertEqual(gr.claim_problems("x", {"evidence_strength": "partial", "coverage": "whole"}, row), [])
        self.assertEqual(len(gr.claim_problems("x", {"evidence_strength": "strong", "coverage": "whole"}, row)), 1)
        noted = dict(row, notes="2026-12-06 audit: evidence_strength strong -> partial (unproven sites)")
        self.assertEqual(gr.claim_problems("x", {"evidence_strength": "strong", "coverage": "whole"}, noted), [])
        # a coverage change is explained only by its promoted/demoted record
        self.assertEqual(len(gr.claim_problems("x", {"evidence_strength": "partial", "coverage": "candidate"}, row)), 1)
        self.assertEqual(gr.claim_problems("x", {"evidence_strength": "partial", "coverage": "candidate"},
                                           dict(row, promoted="2026-12-06 c3-reach-06: candidate -> whole")), [])
        # ledger_sync's unverified record: prior_coverage must be the receipt's, with a reason
        unv = dict(row, coverage="unverified", prior_coverage="candidate", unverified_reason="infrastructure_failure: x")
        cand = {"evidence_strength": "partial", "coverage": "candidate"}
        self.assertEqual(gr.claim_problems("x", cand, unv), [])
        self.assertEqual(len(gr.claim_problems("x", cand, dict(unv, prior_coverage="whole"))), 1)
        self.assertEqual(len(gr.claim_problems("x", cand, dict(unv, unverified_reason=""))), 1)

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

    def test_rust_archive_reach_binds_graded_and_traced_objects(self):
        import tempfile
        from pathlib import Path
        body = {"archive": "libnet80211.a", "archive_sha256": "c" * 64, "member": "m.o",
                "section": ".text.port", "offset": 0}
        row = dict(body, coverage="whole", object_sha256="a" * 64,
                   reach_receipt="tools/reach-receipts/esp32c3-rust/port.json")
        function = {"member": "m.o", "source_object": "c3-net80211/libnet80211_rust.a(port.o)",
                    "source_address": "0x42000010", "object_sha256": "a" * 64,
                    "traced_object_sha256": "b" * 64, "observed_caller": "caller_a",
                    "call_address": "0x42000000"}
        audit = {"schema": "c3-rust-link-audit/1", "workload": "w", "application_sha256": "e" * 64,
                 "outcomes": {"retail": "pass", "source": "pass"}, "functions": {"port": function}}
        receipt = {"schema": gr.RUST_REACH_SCHEMA, "ledger_key": "port", "body": body,
                   "observations": [{"method": "trace", "image_sha256": "e" * 64, "caller": "caller_a",
                                     "site": "0x42000000", "workload": "w", "result": "pass",
                                     "date": "2026-12-06", "evidence": "evidence/x/link-audit.json"}],
                   "observations_total": 1}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tools/reach-receipts/esp32c3-rust").mkdir(parents=True)
            (root / "evidence/x").mkdir(parents=True)
            (root / "tools/reach-receipts/esp32c3-rust/port.json").write_text(json.dumps(receipt))
            for graded, expect_problem in (("a" * 64, False), ("d" * 64, True)):
                function["object_sha256"] = graded
                (root / "evidence/x/link-audit.json").write_text(json.dumps(audit))
                with self.subTest(graded=graded):
                    problems = gr.rust_reach({"port": row}, root=root)
                    self.assertEqual(any("graded and traced" in p for p in problems), expect_problem, problems)
                    self.assertEqual(bool(problems), expect_problem, problems)

    def test_rust_whole_requires_its_own_receipt(self):
        entries = {"port": {"coverage": "whole"}}
        self.assertTrue(any("whole entry reach_receipt" in problem
                            for problem in gr.rust_reach(entries)))


if __name__ == "__main__":
    unittest.main()
