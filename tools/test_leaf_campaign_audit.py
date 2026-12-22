# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Instruction parsing used by the C3 linked-caller audit."""

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "tools" / "leaf-campaign"
sys.path.insert(0, str(CAMPAIGN))
spec = importlib.util.spec_from_file_location("leaf_campaign_audit", CAMPAIGN / "audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class DirectTransferTest(unittest.TestCase):
    def test_long_tail_call_through_temporary_register(self):
        line = "4201292a: e4030067 jr -448(t1) # 42012766 <ieee80211_regdomain_update>"
        self.assertEqual(
            audit.direct_transfer(line),
            (0x4201292A, 4, "jr", 0x42012766, "ieee80211_regdomain_update"),
        )

    def test_long_call_has_returning_opcode(self):
        line = "42010008: 123080e7 jalr 291(ra) # 4201012a <callee>"
        self.assertEqual(
            audit.direct_transfer(line),
            (0x42010008, 4, "jalr", 0x4201012A, "callee"),
        )


class ObservationTest(unittest.TestCase):
    def test_duplicate_zero_slot_keeps_reached_observation(self):
        observed = {}
        audit.add_observation(observed, "helper", 0x42001234)
        audit.add_observation(observed, "helper", 0)
        self.assertEqual(observed, {"helper": 0x42001234})

    def test_duplicate_identical_reached_slots_are_coalesced(self):
        observed = {"helper": 0x42001234}
        audit.add_observation(observed, "helper", 0x42001234)
        self.assertEqual(observed, {"helper": 0x42001234})

    def test_conflicting_reached_slots_fail(self):
        observed = {"helper": 0x42001234}
        with self.assertRaisesRegex(ValueError, "conflicting observations for helper"):
            audit.add_observation(observed, "helper", 0x42005678)

    def test_exact_passed_raw_address_from_c_reach_is_known(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "helper.json"
            path.write_text(json.dumps({"observations": [
                {"caller": "0x4004094c", "result": "pass"},
                {"caller": "0x40040000", "result": "fail"},
            ]}))
            self.assertTrue(audit.known_raw_reach_return(
                "helper", 0x4004094C, Path(temporary)))
            self.assertFalse(audit.known_raw_reach_return(
                "helper", 0x40040000, Path(temporary)))
            self.assertFalse(audit.known_raw_reach_return(
                "other", 0x4004094C, Path(temporary)))


class TrustedUnitTest(unittest.TestCase):
    """C3_COVERAGE keeps static helpers out of line (fill_disconnect_event -> wl_clear_ap_no_lr)."""
    OWNER = "esp-idf/main/libmain.a(ieee80211_sta_new_state.c.obj)"
    UNITS = {"ieee80211_sta_new_state", "wl_clear_ap_no_lr"}

    def test_static_helper_of_trusted_unit_is_attributed_to_the_unit(self):
        self.assertEqual(audit.trusted_unit(self.OWNER, "fill_disconnect_event", True, self.UNITS),
                         "ieee80211_sta_new_state")

    def test_global_symbol_is_not_attributed(self):
        self.assertIsNone(audit.trusted_unit(self.OWNER, "fill_disconnect_event", False, self.UNITS))

    def test_untrusted_unit_is_not_attributed(self):
        self.assertIsNone(audit.trusted_unit(self.OWNER, "fill_disconnect_event", True, {"wl_clear_ap_no_lr"}))

    def test_function_in_its_own_unit_is_not_attributed(self):
        owner = "esp-idf/main/libmain.a(ieee80211_sta_new_state.c.obj)"
        self.assertIsNone(audit.trusted_unit(owner, "ieee80211_sta_new_state", True, self.UNITS))

    def test_non_c_objects_are_not_attributed(self):
        for owner in ("esp-idf/main/libmain.a(ieee80211_sta_new_state.o)",
                      "/sdk/libnet80211.a(ieee80211_sta_new_state.c.obj)",
                      "esp-idf/main/libmain.a(probe.c.obj)"):
            self.assertIsNone(audit.trusted_unit(owner, "fill_disconnect_event", True, self.UNITS), owner)


if __name__ == "__main__":
    unittest.main()
