# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""regress.py's evidence strength counts only the body's own branch sites (ledger-truth-03)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regress  # noqa: E402


class InBodyEdges(unittest.TestCase):
    # phy_dig_reg_backup's shape: its only recorded site is a branch 0x100 bytes before it, in
    # another function of the same .text; phy_i2c_enter_critical's also has sites past its end.
    def test_sites_before_the_body_are_not_counted(self):
        receipt = {"conditional_branch_edges": {"-0x100": ["-0xfc"]}, "body_size": 0x40}
        self.assertEqual(regress.in_body_edges(receipt), {})

    def test_sites_past_the_body_end_are_not_counted(self):
        receipt = {"conditional_branch_edges": {"0x10": ["0x12", "0x20"], "0xd6": ["0xd8"], "0x2a6": ["0x2a8"]},
                   "body_size": 0x30}
        self.assertEqual(regress.in_body_edges(receipt), {"0x10": ["0x12", "0x20"]})

    def test_one_way_site_in_the_body_still_counts(self):
        # The correction never hides a real gap: a one-way site inside the body stays counted.
        receipt = {"conditional_branch_edges": {"0x4": ["0x6"], "-0x30": ["-0x2e"]}, "body_size": 0x40}
        edges = regress.in_body_edges(receipt)
        self.assertEqual(edges, {"0x4": ["0x6"]})
        self.assertEqual(sum(len(v) == 2 for v in edges.values()), 0)

    def test_receipt_without_body_size_drops_only_negative_offsets(self):
        # verify_btdm_flash.py / verify_ble_mesh.py receipts record no body_size.
        receipt = {"conditional_branch_edges": {"-0x8": ["-0x6"], "0x900": ["0x902"]}}
        self.assertEqual(regress.in_body_edges(receipt), {"0x900": ["0x902"]})


class PartialClassesArchive(unittest.TestCase):
    def test_archive_resolution(self):
        import runpy
        pc = runpy.run_path(str(Path(__file__).resolve().parent / "partial_classes.py"), run_name="test_pc")
        pinned = {"aa": "components/bt/esp_ble_mesh/lib/lib/esp32c3/libble_mesh.a",
                  "bb": "components/bt/esp_ble_mesh/lib/lib/esp32c3/log_compressed/libble_mesh.a",
                  "cc": "components/esp_wifi/lib/esp32c3/libmesh.a"}
        self.assertEqual(pc["archive_of"]({}, {"archive_sha256": "cc"}, pinned), pinned["cc"])
        # The two ble_mesh archives share a basename; the ledger spelling picks one exactly.
        self.assertEqual(pc["archive_of"]({"archive": "libble_mesh.a"}, {}, pinned), pinned["aa"])
        self.assertEqual(pc["archive_of"]({"archive": "log_compressed/libble_mesh.a"}, {}, pinned), pinned["bb"])
        with self.assertRaises(LookupError):
            pc["archive_of"]({"archive": "libnope.a"}, {}, pinned)


class OracleNames(unittest.TestCase):
    def test_each_mapping_is_the_plain_name_its_source_defines(self):
        import json
        import re
        root = Path(__file__).resolve().parent.parent
        ledger = json.loads((root / "ledger/esp32c3.json").read_text())["entries"]
        for key, plain in regress.ORACLE_NAMES.items():
            self.assertEqual(regress.SUFFIX.sub("", key), plain, key)
            source = regress.resolve_source(key, ledger[key])
            text = (root / source).read_text()
            self.assertRegex(text, rf"(?m)^\w[\w\s\*]*\b{re.escape(plain)}\s*\(", key)


if __name__ == "__main__":
    unittest.main()
