# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ledger_sources.py: a source is filled only when the build and receipt evidence agree with it."""
import runpy
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ls = runpy.run_path(str(HERE / "ledger_sources.py"), run_name="test_ledger_sources")
graded = ls["load"](HERE / "graded_built_audit.py", "test_ledger_sources_graded")
classify = ls["classify"]

RH, BF = "targets/esp32c3/baseline/main/rate_helpers", "targets/esp32c3/baseline/main/btdm_flash_helpers"
WIFI = {"build": "x/cumulative-check/removed", "variant": {"bt": True, "flash": False, "mesh": False, "mesh_lc": False}}
FLASH = {"build": "x/ble-check/removed-flash", "variant": {"bt": True, "flash": True, "mesh": False, "mesh_lc": False}}


def build(base, owners=None, objects=None):
    return {**base, "owners": owners or {}, "objects": objects or {}}


class Classify(unittest.TestCase):
    def run_one(self, key, entry, proposal, evidence, receipt=("none", None)):
        with mock.patch.dict(classify.__globals__, {"receipt_check": lambda *a: receipt}):
            return classify(key, entry, proposal, evidence, graded)

    def test_linked_body_verified_by_dwarf_owner(self):
        ev = [build(WIFI, owners={"foo": [f"{RH}/foo.c"]})]
        self.assertEqual(self.run_one("foo", {}, f"{RH}/foo.c", ev)[0], "verified")

    def test_linked_from_another_file_disagrees(self):
        ev = [build(WIFI, owners={"foo": [f"{RH}/bar.c"]}, objects={f"{RH}/bar.c": ["foo"]})]
        verdict, detail = self.run_one("foo", {}, f"{RH}/foo.c", ev)
        self.assertEqual(verdict, "disagrees")
        self.assertIn("bar.c", detail)

    def test_unlinked_body_verified_by_object(self):
        ev = [build(WIFI, objects={f"{RH}/foo.c": ["foo"]})]
        self.assertEqual(self.run_one("foo", {}, f"{RH}/foo.c", ev)[0], "verified")

    def test_nothing_defines_it_is_unverified(self):
        self.assertEqual(self.run_one("foo", {}, f"{RH}/foo.c", [build(WIFI)])[0], "unverified")

    def test_flash_build_does_not_judge_an_iram_controller_entry(self):
        # The IRAM controller's NAME (libbtdm_app.a) is graded from rate_helpers; the flash build
        # links btdm_flash_helpers/NAME.c for the btdm_flash:: entry of the same name.
        entry = {"archive": "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"}
        ev = [build(FLASH, owners={"h": [f"{BF}/h.c"]}), build(WIFI, objects={f"{RH}/h.c": ["h"]})]
        self.assertEqual(self.run_one("h", entry, f"{RH}/h.c", ev)[0], "verified")
        self.assertEqual(self.run_one("h", entry, f"{RH}/h.c", ev[:1])[0], "unverified")

    def test_same_name_statics_do_not_disagree(self):
        ev = [build(WIFI, owners={"timer_stop": [f"{RH}/sta_try_sa_query_process.c"]},
                    objects={f"{RH}/timer_stop.c": ["timer_stop"]})]
        with mock.patch.dict(classify.__globals__, {"static_only": lambda src, sym: "sta_try" in src}):
            self.assertEqual(self.run_one("timer_stop", {}, f"{RH}/timer_stop.c", ev)[0], "verified")
        with mock.patch.dict(classify.__globals__, {"static_only": lambda src, sym: False}):
            self.assertEqual(self.run_one("timer_stop", {}, f"{RH}/timer_stop.c", ev)[0], "disagrees")

    def test_receipt_naming_another_file_disagrees_even_when_linked(self):
        ev = [build(WIFI, owners={"foo": [f"{RH}/foo.c"]})]
        verdict, _ = self.run_one("foo", {}, f"{RH}/foo.c", ev, receipt=("mismatch", "ab" * 32))
        self.assertEqual(verdict, "disagrees")

    def test_no_proposal(self):
        self.assertEqual(self.run_one("foo", {}, None, [])[0], "no_proposal")

    def test_static_only_parses_definitions(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.c").write_text("static void timer_stop(void *t)\n{\n}\n")
            (root / "b.c").write_text("uint32_t timer_stop(void)\n{\n    return 0;\n}\n")
            with mock.patch.dict(ls["static_only"].__globals__, {"ROOT": root}):
                self.assertTrue(ls["static_only"]("a.c", "timer_stop"))
                self.assertFalse(ls["static_only"]("b.c", "timer_stop"))


class RepositoryLedger(unittest.TestCase):
    def test_every_function_entry_has_a_source(self):
        self.assertEqual(ls["sourceless"](), {})


if __name__ == "__main__":
    unittest.main()
