#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""coverage_report.attribute: duplicate-name bodies are attributed by their own linked symbol, and a
hit two keys could claim credits neither (fail closed)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coverage_report as cr  # noqa: E402


def entry(source, member="m.o", coverage="candidate"):
    return {"source": f"targets/esp32c3/baseline/main/rate_helpers/{source}", "member": member,
            "coverage": coverage}


def keys(rows):
    return sorted(r["key"] for r in rows)


class AttributeTest(unittest.TestCase):
    def test_member_suffix_uses_its_own_symbol(self):
        # libnet80211's global and libpp lmac.o's local copy: the hit on the global's symbol must
        # not credit lmac.o's key (the 2026-12-19 offchan_in_progress case).
        ledger = {"offchan_in_progress": entry("offchan_in_progress.c", "wl_offchan.o", "whole"),
                  "offchan_in_progress@lmac.o": entry("lmac_offchan_in_progress.c", "lmac.o")}
        table = [(0x100, 0x40, "offchan_in_progress"), (0x200, 0x40, "lmac_offchan_in_progress")]
        reached, unreached, ambiguous = cr.attribute(ledger, table, {"offchan_in_progress": "caller_a"})
        self.assertEqual(keys(reached), ["offchan_in_progress"])
        self.assertEqual(keys(unreached), ["offchan_in_progress@lmac.o"])
        self.assertEqual(ambiguous, [])
        reached, _, _ = cr.attribute(ledger, table, {"lmac_offchan_in_progress": "lmacTxFrame"})
        self.assertEqual(keys(reached), ["offchan_in_progress@lmac.o"])

    def test_split_body_not_credited_with_the_base_hit(self):
        # sc_decode_data / sc_decode_data.part.0: the source labels the split body with its dotted
        # name; a hit on the base alone must not reach the .part key.
        ledger = {"sc_decode_data": entry("sc_decode_data.c", coverage="whole"),
                  "sc_decode_data.part.0": entry("sc_decode_data.part.0.c")}
        table = [(0x100, 0x40, "sc_decode_data"), (0x200, 0x40, "sc_decode_data.part.0")]
        reached, unreached, _ = cr.attribute(ledger, table, {"sc_decode_data": "sc_get_ssid_passwd"})
        self.assertEqual(keys(reached), ["sc_decode_data"])
        self.assertEqual(keys(unreached), ["sc_decode_data.part.0"])
        reached, _, _ = cr.attribute(ledger, table, {"sc_decode_data.part.0": "sc_decode_data"})
        self.assertEqual(keys(reached), ["sc_decode_data.part.0"])

    def test_stripped_fallback_when_no_base_key(self):
        # A split-body key whose source defines the plain name, with no ledger key of that name.
        ledger = {"chm_phy_change_channel.constprop.0": entry("chm_phy_change_channel.c")}
        table = [(0x100, 0x40, "chm_phy_change_channel")]
        reached, _, _ = cr.attribute(ledger, table, {"chm_phy_change_channel": "chm_change_channel"})
        self.assertEqual(keys(reached), ["chm_phy_change_channel.constprop.0"])

    def test_two_keys_one_symbol_fail_closed(self):
        # Two ledger keys built from one source: the hit cannot be attributed.
        ledger = {"a@x.o": entry("shared_body.c", "x.o"), "b@x.o": entry("shared_body.c", "x.o")}
        table = [(0x100, 0x40, "shared_body")]
        reached, unreached, ambiguous = cr.attribute(ledger, table, {"shared_body": "caller"})
        self.assertEqual(reached, [])
        self.assertEqual(keys(ambiguous), ["a@x.o", "b@x.o"])

    def test_two_definitions_of_one_name_fail_closed(self):
        # Two static functions of one name at different addresses: the probe's name is ambiguous.
        ledger = {"timeout_handler": entry("timeout_handler.c")}
        table = [(0x100, 0x40, "timeout_handler"), (0x300, 0x40, "timeout_handler")]
        reached, _, ambiguous = cr.attribute(ledger, table, {"timeout_handler": "k_work"})
        self.assertEqual(reached, [])
        self.assertEqual(ambiguous[0]["definitions"], 2)


if __name__ == "__main__":
    unittest.main()
