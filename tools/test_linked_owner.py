# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Link-map owner lookup for input sections merged into IRAM output sections."""

from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
OWNER = runpy.run_path(str(ROOT / "tools/audit-getter-link.py"))


class LinkedOwnerTest(unittest.TestCase):
    def test_falls_back_to_exact_address_for_merged_input_section(self):
        map_body = """\
 .wifislprxiram.23
                0x403909a2      0x30e esp-idf/main/libmain.a(wDev_ProcessRxSucData.c.obj)
                0x403909a2                wDev_ProcessRxSucData
"""
        self.assertEqual(
            OWNER["linked_owner_by_address"](map_body, 0x403909A2),
            "esp-idf/main/libmain.a(wDev_ProcessRxSucData.c.obj)",
        )

    def test_ambiguous_address_fails_closed(self):
        map_body = """\
 0x42000000 0x10 lib.a(one.o)
 0x42000000 0x20 lib.a(two.o)
"""
        with self.assertRaisesRegex(ValueError, "cannot identify owner"):
            OWNER["linked_owner_by_address"](map_body, 0x42000000)


if __name__ == "__main__":
    unittest.main()
