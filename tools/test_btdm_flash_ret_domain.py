# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""btdm_flash_search.RET_DOMAIN: searched callee results stay inside what retail can return.

The table holds only callees whose return values are confirmed from their retail return paths in
libbtdm_app_flash.a (rulings #1215, #1291). A stored case outside it is out of the ABI domain.
"""
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "rv32-capacity/btdm_flash_search.py").read_text()
NS = {}
exec(SRC[SRC.index("RET_DOMAIN = {"):SRC.index("def forged_pointer(")], NS)


class RetDomain(unittest.TestCase):
    def test_confirmed_domains(self):
        d = NS["RET_DOMAIN"]
        self.assertEqual(d["r_sch_arb_insert"], (0, 1))
        self.assertEqual(d["r_sch_arb_remove"], (0, 2))
        self.assertEqual(d["r_llm_is_non_con_act_ongoing_check"], (0, 1))
        self.assertEqual(max(d["r_llm_activity_free_get"]), 255)

    def test_out_of_width(self):
        oow = NS["out_of_width"]
        self.assertTrue(oow({"ret_by_cb": {"r_sch_arb_insert": 3}}))
        self.assertTrue(oow({"ret_by_cb": {"r_sch_arb_remove": 1}}))       # retail returns 0 or 2 only
        self.assertTrue(oow({"ret_by_cb": {"r_llm_activity_free_get": [0, 65535]}}))
        self.assertFalse(oow({"ret_by_cb": {"r_sch_arb_insert": 1, "r_lld_aa_gen": 999}}))  # unconfirmed: uncapped
        self.assertFalse(oow({}))

    def test_stored_cases_are_in_domain(self):
        import json
        for path in sorted((HERE / "rv32-capacity/btdm_flash_cases").glob("*.json")):
            for case in json.loads(path.read_text())["cases"]:
                self.assertFalse(NS["out_of_width"](case), path.name)


if __name__ == "__main__":
    unittest.main()
