# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""domain_overrides.json labels matched by case digest ("match": "digest") are index-stable.

libbtdm_app hand fixtures come after the untracked searched pool (btdm_cases/<name>.json), so their stream
index moves when the pool is absent (r_lld_per_adv_dynamic_pti_process: hand cases 16/17 with the pool, 13/14
without). An index-keyed label then raises or misses; a digest label must find the same case in both modes,
and must still fail closed when no case matches. Controls on a synthetic stream (tier 1)."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import syspath_guard

with syspath_guard.rv32_capacity():
    import targets
    import domain_label

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

RV32 = Path(__file__).resolve().parent.parent / "oracle/rv32"
NAME = "r_lld_per_adv_dynamic_pti_process"


def stream(pool):
    """generic (3), searched pool (3, only when present), hand fixtures (2)"""
    generic = [((i,), bytes([i]) * 8) for i in range(3)]
    searched = [((10 + i,), bytes([10 + i]) * 8) for i in range(3)] if pool else []
    hand = [((20 + i,), bytes([20 + i]) * 8) for i in range(2)]
    return generic + searched + hand


class DigestEntries(unittest.TestCase):
    def run_with(self, table, pool):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "overrides.json")
            json.dump({NAME: table}, open(path, "w"))
            saved = (targets.DOMAIN_OVERRIDES, targets._cases_unlabelled)
            targets.DOMAIN_OVERRIDES = path   # an absolute path replaces the directory join
            targets._cases_unlabelled = lambda *a, **k: iter(stream(pool))
            try:
                return list(targets._cases_overridden(NAME, 0, None, None, None))
            finally:
                targets.DOMAIN_OVERRIDES, targets._cases_unlabelled = saved

    def labelled(self, out):
        return [args[0] for args, memory in out if domain_label.reason_of(memory)]

    def hand_table(self):
        return {f"hand:{i}": {"sha256": targets.case_digest(*stream(True)[-2 + i]), "reason": "r", "match": "digest"}
                for i in range(2)}

    def test_digest_label_found_with_and_without_the_pool(self):
        for pool in (True, False):
            self.assertEqual(self.labelled(self.run_with(self.hand_table(), pool)), [20, 21], pool)

    def test_index_label_breaks_without_the_pool(self):
        # the hazard: the same labels keyed by index (6, 7 with the pool) fail closed without it
        table = {str(i + 6): {"sha256": targets.case_digest(*stream(True)[6 + i]), "reason": "r"} for i in range(2)}
        self.assertEqual(self.labelled(self.run_with(table, True)), [20, 21])
        with self.assertRaises(ValueError):
            self.run_with(table, False)

    def test_digest_label_matching_nothing_fails_closed(self):
        table = {"hand:0": {"sha256": "0" * 64, "reason": "r", "match": "digest"}}
        with self.assertRaises(ValueError):
            self.run_with(table, True)

    def test_btdm_label_is_digest_keyed(self):
        entries = json.loads((RV32 / targets.DOMAIN_OVERRIDES).read_text())[NAME]
        self.assertEqual(sorted(entries), ["hand:0", "hand:1"])
        self.assertTrue(all(e["match"] == "digest" for e in entries.values()))


if __name__ == "__main__":
    unittest.main()
