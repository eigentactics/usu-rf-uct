# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""domain_overrides.json labels on searched-pool cases ("pool") apply only while the pool is present.

The searched pools (oracle/rv32/<pool>/<name>.json) are untracked tier-3 data. A label on one of their
cases must not make targets.cases() raise in a tree without the pool (tier 2: generated tables, no
pools), and must stay fail-closed when the pool is present."""
import json
import unittest
from pathlib import Path

import syspath_guard

with syspath_guard.rv32_capacity():
    import targets

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

RV32 = Path(__file__).resolve().parent.parent / "oracle/rv32"


class PoolEntries(unittest.TestCase):
    def test_pool_entry_skipped_without_its_pool_file(self):
        table = {"3": {"sha256": "x", "reason": "r"},
                 "15": {"sha256": "y", "reason": "r", "pool": "no_such_pool_dir"}}
        self.assertEqual(set(targets.override_entries("mt_get_lmk", table)), {"3"})

    def test_pool_entry_kept_when_its_pool_file_exists(self):
        # A tracked file stands in for a present pool: the entry must then be enforced.
        name = sorted(p.stem for p in (RV32 / "fuzz_cases").glob("*.json"))[0]
        table = {"7": {"sha256": "y", "reason": "r", "pool": "fuzz_cases"}}
        self.assertEqual(set(targets.override_entries(name, table)), {"7"})

    def test_entries_without_pool_are_always_kept(self):
        table = {"0": {"sha256": "x", "reason": "r"}, "99": {"sha256": "z", "reason": "r"}}
        self.assertEqual(set(targets.override_entries("anything", table)), {"0", "99"})

    def test_mt_get_lmk_searched_label_names_its_pool(self):
        # The a0-NULL label (espnow-refresh, PROOF-mt_get_lmk-a0.md) is on searched case 15.
        entry = json.loads((RV32 / targets.DOMAIN_OVERRIDES).read_text())["mt_get_lmk"]["15"]
        self.assertEqual(entry["pool"], "espnow_cases")
        self.assertEqual(entry["sha256"][:16], "8f69898dd1331a14")


if __name__ == "__main__":
    unittest.main()
