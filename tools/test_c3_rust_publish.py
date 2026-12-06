# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Stable per-object provenance in the C3 Rust receipt publisher."""

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "targets" / "esp32c3" / "rust" / "publish.py"
spec = importlib.util.spec_from_file_location("c3_rust_publish", path)
publish = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publish)


def receipt(object_hash="a" * 64, source_hash="b" * 64, coverage="candidate"):
    return {
        "body": {"member": "member.o"},
        "branch_coverage": "2/2",
        "build": {"object_bytes": 12, "object_sha256": object_hash, "target": "rv32",
                  "manifest_sha256": "c" * 64},
        "coverage": coverage,
        "evidence_strength": "strong",
        "fixture": {"cases": 4, "digest": None},
        "language": "rust",
        "ledger_key": "port",
        "mutation_sweep": {"caught": 1, "survivors": 0, "tried": 1},
        "oracle": {"oracle_files_sha256": "d" * 64},
        "outcome": "accepted",
        "schema": "usu-grade-receipt/1",
        "source": {"sha256": source_hash},
        "target": "C3 Rust",
    }


class StableObjectReceiptTest(unittest.TestCase):
    def test_unchanged_object_retains_grade_provenance(self):
        old = receipt()
        current = receipt(source_hash="e" * 64, coverage="whole")
        current["build"]["manifest_sha256"] = "f" * 64
        current["oracle"]["oracle_files_sha256"] = "0" * 64
        old_row = {field: field + "-old" for field in publish.GRADE_LEDGER_FIELDS}
        row = {field: field + "-new" for field in publish.GRADE_LEDGER_FIELDS}
        row["coverage"] = "whole"

        kept = publish.retain_grade_provenance(row, old_row, old, current)

        self.assertEqual(kept["source"]["sha256"], "b" * 64)
        self.assertEqual(kept["build"]["manifest_sha256"], "c" * 64)
        self.assertEqual(kept["oracle"]["oracle_files_sha256"], "d" * 64)
        self.assertEqual(kept["coverage"], "whole")
        self.assertEqual({field: row[field] for field in publish.GRADE_LEDGER_FIELDS}, old_row)

    def test_changed_object_uses_current_grade(self):
        old = receipt()
        current = receipt(object_hash="9" * 64, source_hash="e" * 64)
        old_row = {field: field + "-old" for field in publish.GRADE_LEDGER_FIELDS}
        row = {field: field + "-new" for field in publish.GRADE_LEDGER_FIELDS}

        kept = publish.retain_grade_provenance(row, old_row, old, current)

        self.assertIs(kept, current)
        self.assertEqual(row["source_sha256"], "source_sha256-new")


if __name__ == "__main__":
    unittest.main()
