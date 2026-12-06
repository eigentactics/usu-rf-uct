#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parent.parent
AUDIT = runpy.run_path(str(ROOT / "tools/audit_c3_net80211.py"), run_name="test_audit_c3_net80211")


def fixture(owner):
    map_text = """Linker script and memory map
 .text.foo     0x42000000       0x10 %s
 .data.state   0x3fc80000        0x4 %s
Cross Reference Table
""" % (owner, owner)
    plan = {
        "total_bodies": 2,
        "rust_bodies": 1,
        "bridged_bodies": 1,
        "rust": {"foo": {}},
        "bridge": {"bar": {}},
    }
    ledger = {
        "entries": {
            "foo": {"archive": "libnet80211.a"},
            "bar": {"archive": "libnet80211.a"},
        },
        "data_entries": {"state": {"archive": "libnet80211.a"}},
    }
    return map_text, plan, ledger


class Net80211OwnershipAuditTest(unittest.TestCase):
    def test_rust_receipt_object_is_accepted(self):
        map_text, plan, ledger = fixture("c3-net80211/libnet80211_rust.a(foo.o)")
        report = AUDIT["audit"](
            "rust", map_text, {"foo": 0x42000000}, {"state": 0x3fc80000}, plan, ledger
        )
        self.assertEqual(report["wrong_owners"], [])
        self.assertEqual(report["linked_rust_bodies"], 1)

    def test_c_object_cannot_masquerade_as_rust(self):
        map_text, plan, ledger = fixture("c3-net80211/libnet80211_rust.a(foo.c.obj)")
        report = AUDIT["audit"](
            "rust", map_text, {"foo": 0x42000000}, {}, plan, ledger
        )
        self.assertEqual(report["wrong_owners"][0][0], "foo")

    def test_retail_section_fails_nonretail_selection(self):
        owner = "/sdk/components/esp_wifi/lib/esp32c3/libnet80211.a(foo.o)"
        map_text, plan, ledger = fixture(owner)
        report = AUDIT["audit"](
            "c", map_text, {"foo": 0x42000000}, {}, plan, ledger
        )
        self.assertTrue(report["wrong_owners"])
        self.assertTrue(report["retail_sections"])

    def test_named_platform_override_is_owner_bound(self):
        owner = "esp-idf/esp_hw_support/libesp_hw_support.a(adc_share_hw_ctrl.c.obj)"
        map_text, plan, ledger = fixture(owner)
        ledger["entries"] = {
            "adc2_wifi_acquire": {"archive": "libnet80211.a"},
        }
        report = AUDIT["audit"](
            "c", map_text, {"adc2_wifi_acquire": 0x42000000}, {}, plan, ledger
        )
        self.assertEqual(report["wrong_owners"], [])
        self.assertEqual(report["platform_overrides"][0][0], "adc2_wifi_acquire")

    def test_required_weak_fallback_must_be_linked(self):
        map_text, plan, ledger = fixture("c3-net80211/libnet80211_c.a(foo.c.obj)")
        plan["required_weak_fallbacks"] = ["wifi_assert"]
        report = AUDIT["audit"](
            "c", map_text, {"foo": 0x42000000}, {}, plan, ledger
        )
        self.assertIn(
            ("wifi_assert", "(required weak fallback is not linked)"),
            report["wrong_owners"],
        )

    def test_panic_reference_is_reported(self):
        map_text, plan, ledger = fixture("c3-net80211/libnet80211_rust.a(foo.o)")
        report = AUDIT["audit"](
            "rust", map_text, {"foo": 0x42000000}, {}, plan, ledger,
            ["core::panicking::panic_bounds_check"],
        )
        self.assertEqual(
            report["panic_symbols"], ["core::panicking::panic_bounds_check"]
        )


if __name__ == "__main__":
    unittest.main()
