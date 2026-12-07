# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/strength_audit.py: the strong-entry invariant and the never-executed ratchet (2026-12-06 audit)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("strength_audit", HERE / "strength_audit.py")
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)

TABLE_TEXT = '''
    assert_hangs = {
        "body_a": {0x10, 0x20},  # libbtdm_app: 2 never executed
        "body_b": {0x30},  # libphy: (x) 1 in another function of the same section
        "body_c": {0x40},  # libphy: 1 one-way, not reached by case_search.py search
        "body_d": {0x50},  # libmesh: 1 one-way, not reached by case_search.py search
        "wifi_body": {0x60},  # libnet80211: 1 never executed
    }
'''


def ledger(**strengths):
    archives = {"body_a": "x/libbtdm_app.a", "body_b": "x/libphy.a", "body_c": "x/libphy.a",
                "body_d": "x/libphy.a", "wifi_body": None}
    entries = {}
    for name, strength in strengths.items():
        entry = {"evidence_strength": strength, "coverage": "candidate", "member": "m.o"}
        if archives[name]:
            entry["archive"] = archives[name]
        entries[name] = entry
    return {"entries": entries}


class StrengthAuditTest(unittest.TestCase):
    def setUp(self):
        self.table = sa.exemption_table(TABLE_TEXT)

    def test_known_positive_strong_with_never_executed_sites(self):
        found = sa.violations(ledger(body_a="strong"), self.table, {})
        self.assertEqual(found, {"body_a": [0x10, 0x20]})

    def test_a_reviewed_proof_clears_its_site(self):
        found = sa.violations(ledger(body_c="strong"), self.table, {"body_c": {"0x40": {}}})
        self.assertEqual(found, {})
        found = sa.violations(ledger(body_a="strong"), self.table, {"body_a": {"0x10": {}}})
        self.assertEqual(found, {"body_a": [0x20]})

    def test_outside_the_body_and_other_archives_do_not_count(self):
        # "(x)" sites belong to another function; body_d's line names libmesh, the entry is libphy
        self.assertEqual(sa.violations(ledger(body_b="strong", body_d="strong"), self.table, {}), {})

    def test_partial_entries_are_not_violations(self):
        self.assertEqual(sa.violations(ledger(body_a="partial", body_c="none"), self.table, {}), {})

    def test_libnet80211_is_fenced_and_only_counted(self):
        led = ledger(wifi_body="strong")
        self.assertEqual(sa.violations(led, self.table, {}), {})
        self.assertEqual(sa.violations(led, self.table, {}, fenced=True), {"wifi_body": [0x60]})

    def test_never_executed_total_and_ratchet(self):
        self.assertEqual(sa.never_executed(self.table), 3)
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp, "baseline.json")
            led = Path(tmp, "ledger.json")
            led.write_text(json.dumps(ledger(body_a="partial")))
            for ceiling, expected in ((3, 0), (2, 1)):
                baseline.write_text(json.dumps({"never_executed_sites": ceiling, "unreproduced_entries": 0}))
                with mock.patch.object(sa, "BASELINE", baseline), mock.patch.object(sa, "LEDGER", led), \
                        mock.patch.object(sa, "exemption_table", lambda text=None: self.table), \
                        mock.patch.object(sa, "reviewed", lambda: {}), mock.patch("builtins.print"), \
                        mock.patch.object(sa, "revoked_problems", lambda *a: []), \
                        mock.patch.object(sa, "rom_override_selection", set):
                    self.assertEqual(sa.check(), expected)

    def test_unreproduced_ratchet(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp, "baseline.json")
            led = Path(tmp, "ledger.json")
            led.write_text(json.dumps(ledger(body_a="unreproduced", body_c="unreproduced")))
            for ceiling, expected in ((2, 0), (1, 1)):
                baseline.write_text(json.dumps({"never_executed_sites": 3, "unreproduced_entries": ceiling}))
                with mock.patch.object(sa, "BASELINE", baseline), mock.patch.object(sa, "LEDGER", led), \
                        mock.patch.object(sa, "exemption_table", lambda text=None: self.table), \
                        mock.patch.object(sa, "reviewed", lambda: {}), mock.patch("builtins.print"), \
                        mock.patch.object(sa, "revoked_problems", lambda *a: []), \
                        mock.patch.object(sa, "rom_override_selection", set):
                    self.assertEqual(sa.check(), expected)

    def test_failure_classes_name_the_pool(self):
        self.assertTrue(sa.failure_class({"outcome": "behavior_failure", "diagnostic": "x"}, ["p.json"]).startswith("behaviour"))
        self.assertTrue(sa.failure_class({"outcome": "infrastructure_failure", "diagnostic": "x"}, None).startswith("no pool"))
        got = sa.failure_class({"outcome": "infrastructure_failure", "diagnostic": "x"}, ["mesh_cases/f.json"])
        self.assertIn("mesh_cases/f.json", got)
        self.assertTrue(got.startswith("pool regenerates"))

    def test_downgrade_only_order(self):
        self.assertTrue(sa.weaker("strong", "partial"))
        self.assertTrue(sa.weaker("partial", "none"))
        self.assertFalse(sa.weaker("none", "partial"))
        self.assertTrue(sa.weaker("partial", "unreproduced"))
        self.assertTrue(sa.weaker("unreproduced", "revoked"))

    def test_revoked_bodies_are_never_linked_unsaid(self):
        led = {"entries": {"rom_body": {"evidence_strength": "revoked", "runs_from": "rom"},
                           "ram_body": {"evidence_strength": "revoked"},
                           "fine": {"evidence_strength": "partial"}}}
        named = "Known-divergent C in the removal images: `ram_body`\n"
        self.assertEqual(sa.revoked_problems(led, named, rom_selected={"fine"}), [])
        # a ROM-bound revoked body the ROM-override build would link as C
        self.assertEqual(len(sa.revoked_problems(led, named, rom_selected={"rom_body"})), 1)
        # the README must name exactly the revoked bodies linked as C
        self.assertEqual(len(sa.revoked_problems(led, "", rom_selected=set())), 1)
        self.assertEqual(len(sa.revoked_problems(led, named.replace("`ram_body`", "`ram_body`, `fine`"), set())), 1)

    def test_the_tree_passes(self):
        with mock.patch("builtins.print"):
            self.assertEqual(sa.check(), 0)


if __name__ == "__main__":
    unittest.main()
