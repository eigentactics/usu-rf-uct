#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the fuzzer files a shared wild fault far from every fixture region as needs-triage."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fuzz_triage", ROOT / "oracle/rv32/fuzz_triage.py")
FT = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FT)

ARENA, BYTES = 0x400000, 0x4000
REGIONS = ((ARENA, ARENA + BYTES), (0x10000, 0x30000), (0x800000, 0x804000))


class MatchedFaults(unittest.TestCase):
    def classify(self, address):
        return FT.matched_class(address, REGIONS, ARENA, BYTES)

    def test_near_the_arena_is_an_overrun_candidate(self):
        self.assertEqual(self.classify(ARENA + BYTES + 4), "matched-fault")
        self.assertEqual(self.classify(ARENA - 0x100), "matched-fault")

    def test_within_a_page_of_a_fixture_region_is_fixture_noise(self):
        self.assertEqual(self.classify(0x30000 + 0xfff), "matched-wild")
        self.assertEqual(self.classify(0x804000 + 0x10), "matched-wild")

    def test_far_from_every_region_needs_triage(self):
        for address in (0x4, 0x4381018, 0x30000 + 0x1000, 0x80000000):
            with self.subTest(hex(address)):
                self.assertEqual(self.classify(address), "needs-triage")

    def test_no_memory_fault_stays_matched_wild(self):
        self.assertEqual(self.classify(None), "matched-wild")


if __name__ == "__main__":
    unittest.main()
