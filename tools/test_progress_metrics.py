# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from progress_metrics import load_attempts, summarize


ANALYSIS = Path(__file__).resolve().parent


def row(number, body, outcome, **changes):
    return dict({
        "id": f"request-{number}", "at": f"2026-11-26T18:00:{number:02d}Z",
        "model": "test-model", "cohort": "prospective", "category": "scan queue",
        "function": f"symbol-{body}", "body": ("a" * 64, "member.o", ".text", body),
        "outcome": outcome, "cost_usd": "0.01",
        "evidence": "evidence/getter-model-trial/receipt.json",
    }, **changes)


class ProgressMetricsTest(unittest.TestCase):
    def test_getter_trial_has_one_calibration_body_and_three_model_attempts(self):
        with TemporaryDirectory() as directory:
            ledger = Path(directory) / "attempts.jsonl"
            ledger.touch()
            attempts = load_attempts(ANALYSIS, ledger)
        self.assertEqual(len({r["body"] for r in attempts}), 1)
        groups = summarize(attempts)
        self.assertEqual(len(groups), 3)
        self.assertTrue(all((g["cohort"], g["first_pass"], g["signal"]) ==
                            ("calibration", 1, "calibration") for g in groups))

    def test_first_verdict_survives_aliases_retries_and_unscored_spend(self):
        rows = [
            row(0, 0, "infrastructure_failure"),
            row(1, 0, "compile_failure"),
            row(2, 0, "accepted", function="alias"),
            row(3, 4, "missing_evidence"),
            row(4, 8, "accepted"),
        ]
        with TemporaryDirectory() as directory:
            ledger = Path(directory) / "attempts.jsonl"
            ledger.write_text("\n".join(json.dumps(r) for r in [*reversed(rows), rows[2]]))
            groups = summarize(load_attempts(ANALYSIS, ledger))
        group, = [g for g in groups if g["cohort"] == "prospective"]
        self.assertEqual([group[k] for k in ("attempts", "functions", "scored", "first_pass", "eventual")],
                         [5, 3, 2, 1, 2])
        self.assertEqual(group["cost_per_accepted_usd"], 0.025)
        self.assertEqual(group["outcomes"]["missing_evidence"], 1)
        with self.subTest("unpriced requests"):
            group, = summarize([rows[2], row(5, 12, "infrastructure_failure", cost_usd=None)])
            self.assertEqual(group["unknown_costs"], 1)
            self.assertIsNone(group["cost_per_accepted_usd"])

    def test_thresholds_use_distinct_first_verdicts_in_the_same_cohort(self):
        failed = [row(n, n, "behavior_failure") for n in range(3)]
        group, = summarize(failed + [row(5, 0, "accepted"), row(6, 1, "accepted")])
        self.assertEqual((group["signal"], group["consecutive_rejections"]), ("review", 3))
        other = row(7, 7, "accepted", category="parser")
        self.assertEqual({g["category"]: g["signal"] for g in summarize([*failed, other])},
                         {"scan queue": "review", "parser": "insufficient_data"})
        series = [row(n, n, "accepted" if n % 2 else "link_failure") for n in range(10)]
        group, = summarize(series)
        self.assertEqual((group["recent_n"], group["recent_first_pass"], group["signal"]), (10, 5, "review"))
        group, = summarize(series + [row(10, 10, "accepted")])
        self.assertEqual((group["recent_n"], group["recent_first_pass"], group["signal"]), (10, 6, "within_range"))

    def test_conflicting_request_ids_fail_with_file_and_line(self):
        data = [row(0, 0, outcome) for outcome in ["accepted", "compile_failure"]]
        with TemporaryDirectory() as directory:
            ledger = Path(directory) / "attempts.jsonl"
            ledger.write_text("\n".join(json.dumps(r) for r in data))
            with self.assertRaisesRegex(ValueError, r"attempts.jsonl:2: conflicting receipt"):
                load_attempts(ANALYSIS, ledger)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
