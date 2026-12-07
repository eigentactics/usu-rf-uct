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

    def test_null_page_is_its_own_class(self):
        for address in (0x0, 0x4, 0xfff):
            with self.subTest(hex(address)):
                self.assertEqual(self.classify(address), "matched-null")

    def test_far_from_every_region_needs_triage(self):
        for address in (0x1000, 0x4381018, 0x30000 + 0x1000, 0x80000000):
            with self.subTest(hex(address)):
                self.assertEqual(self.classify(address), "needs-triage")

    def test_no_memory_fault_stays_matched_wild(self):
        self.assertEqual(self.classify(None), "matched-wild")


class TypedFields(unittest.TestCase):
    def test_gettid_slot_takes_only_values_the_real_callee_returns(self):
        for target in ("ccmp_decap", "gcmp_decap", "sms4_decap", "tkip_decap"):
            self.assertEqual(FT.typed_fields(target), {0x864: tuple(range(18))})
        # same fixture families, but +0x864 holds other data there
        for target in ("wep_decap", "ieee80211_ccmp_decrypt"):
            self.assertEqual(FT.typed_fields(target), {})

    def test_contract_matches_the_graded_gettid_reconstruction(self):
        # 17 management, 16 non-QoS, else the QoS TID (low four bits)
        source = (ROOT / "targets/esp32c3/baseline/main/rate_helpers/ieee80211_gettid.c").read_text()
        for needle in ("return 17;", "return 16;", "& 0x0f;"):
            self.assertIn(needle, source)
        self.assertEqual(max(FT.GETTID_VALUES), 17)


if __name__ == "__main__":
    unittest.main()
