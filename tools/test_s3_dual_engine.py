# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the dual-engine rule holds for every recorded S3 result.

Every strong S3 ledger entry, every S3 grading receipt and every fixture validation names both engines
(xtemu and the Unicorn adapter) in agreement. Each receipt also carries the identity of the libunicorn build
that actually loaded (oracle/xtensa/oracle/engines.build_identity): a grade run without the Unicorn build
reports "pending" and has no library identity, so it cannot pass here. The build must be the pinned fork commit
(oracle-proto/unicorn/build_unicorn.sh PIN)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOTH = ["xtemu", "unicorn"]


def pinned_commit():
    text = (ROOT / "oracle/xtensa/oracle-proto/unicorn/build_unicorn.sh").read_text()
    return re.search(r"^PIN=([0-9a-f]{40})$", text, re.M)[1]


class S3DualEngine(unittest.TestCase):
    def test_strong_entries_name_both_engines_in_agreement(self):
        entries = json.loads((ROOT / "ledger/esp32s3.json").read_text())["entries"]
        bad = [k for k, v in entries.items() if v["evidence_strength"] == "strong"
               and (v.get("engines") != BOTH or v.get("dual_engine") != "agree")]
        self.assertEqual(bad, [])

    def test_receipts_carry_the_unicorn_build_that_ran(self):
        pin = pinned_commit()[:12]
        bad = []
        for path in sorted((ROOT / "ledger/receipts/esp32s3").glob("*.json")):
            engines = json.loads(path.read_text()).get("engines") or {}
            ids = engines.get("identities") or {}
            if (engines.get("used") != BOTH or engines.get("dual_engine") != "agree" or "libunicorn.so.2" not in ids
                    or f"commit {pin}" not in ids.get("BUILD_INFO", "")):
                bad.append(path.stem)
        self.assertEqual(bad, [])

    def test_fixture_validations_are_dual_engine(self):
        book = json.loads((ROOT / "oracle/xtensa/oracle/fixture-validations.json").read_text())["validations"]
        bad = [(name, r["kind"], r["source"]) for name, rows in book.items() for r in rows
               if r.get("engines") != BOTH or r.get("dual_engine") != "agree"]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
