# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""flash_iram_equiv.py: shim slot parsing, the table-offset rule and the contract note."""
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
fe = runpy.run_path(str(HERE / "flash_iram_equiv.py"), run_name="test_flash_iram_equiv")


class ShimSlots(unittest.TestCase):
    def test_parses_tables_and_their_pointers(self):
        text = ("static void *const ip_funcs[1024] = {\n    [581] = (void *)r_ble_ll_qa_config_get, /* x */\n};\n"
                "static void *const plf_funcs[70] = {\n    [15] = (void *)r_sdk_config_get_priv_opts,\n};\n"
                "void init(void)\n{\n    r_plf_funcs_p = plf_funcs;\n    r_ip_funcs_p = ip_funcs;\n}\n")
        slots = fe["shim_slots"](text)
        self.assertEqual(slots[("r_ip_funcs_p", 2324)], "r_ble_ll_qa_config_get")
        self.assertEqual(slots[("r_plf_funcs_p", 60)], "r_sdk_config_get_priv_opts")

    def test_repository_shim(self):
        slots = fe["shim_slots"]()
        self.assertEqual(slots[("r_ip_funcs_p", 4 * 581)], "r_ble_ll_qa_config_get")
        self.assertGreater(len(slots), 900)


class TableOffset(unittest.TestCase):
    def test_lui_constant_only(self):
        self.assertTrue(fe["table_offset_only"]({"consts": {"archive_only": [], "rom_only": ["4096"]}}))
        self.assertTrue(fe["table_offset_only"]({"consts": {"archive_only": [], "rom_only": ["2 x 4096"]}}))
        self.assertFalse(fe["table_offset_only"]({"consts": {"archive_only": [], "rom_only": ["4096", "37"]}}))
        self.assertFalse(fe["table_offset_only"]({"consts": {"archive_only": ["8"], "rom_only": ["4096"]}}))
        self.assertFalse(fe["table_offset_only"]({"consts": {"rom_only": ["4096"]}, "refs": {"rom_only": ["x"]}}))


class Note(unittest.TestCase):
    def test_note_round_trips(self):
        row = {"class": "differs", "sets": {"calls": {"archive_only": ["f"], "rom_only": []}}}
        base = "uint32_t g(...)"
        noted = base + fe["risk_note"](row)
        self.assertIn("(calls)", noted)
        self.assertEqual(fe["RISK"].sub("", noted).rstrip(), base)


if __name__ == "__main__":
    unittest.main()
