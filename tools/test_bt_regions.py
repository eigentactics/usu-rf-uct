# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""bt_regions.py and data_verify.py's BT region check, on hand-built images."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bt_regions as br  # noqa: E402
import data_verify as dv  # noqa: E402


def sym(value, bind="STB_GLOBAL", kind="STT_OBJECT", shndx=1):
    return {"st_value": value, "st_info": {"bind": bind, "type": kind}, "st_shndx": shndx}


class FakeImage:
    def __init__(self, bounds, inputs=(), symbols=None):
        self.by_name = {}
        for name, (s, e) in bounds.items():
            self.by_name[f"_{name}_start"] = [sym(s, kind="STT_NOTYPE", shndx="SHN_ABS")]
            self.by_name[f"_{name}_end"] = [sym(e, kind="STT_NOTYPE", shndx="SHN_ABS")]
        for name, value in (symbols or {}).items():
            self.by_name.setdefault(name, []).append(sym(value))
        self.inputs = sorted(inputs)

    def symbol(self, name):
        hits = self.by_name.get(name)
        return hits[0] if hits else None


# Retail's IRAM layout: libbt data then controller data (adjacent), libbt bss, an empty
# libbt COMMON, then controller bss.
RETAIL = {"bt_data": (0x100, 0x200), "bt_controller_data": (0x200, 0x2d0), "bt_bss": (0x1000, 0x1400),
          "bt_common": (0x1400, 0x1400), "bt_controller_bss": (0x1400, 0x16ec),
          "bt_controller_common": (0x16ec, 0x16ec)}


class RegionTest(unittest.TestCase):
    def test_release_merges_adjacent_areas(self):
        rel = br.released(RETAIL)
        self.assertEqual(rel["esp_bt_controller_mem_release"], [(0x200, 0x2d0), (0x1400, 0x16ec)])
        self.assertEqual(rel["esp_bt_mem_release"], [(0x1000, 0x16ec), (0x100, 0x2d0)])

    def test_empty_controller_regions_free_nothing(self):
        empty = dict(RETAIL, bt_controller_data=(0x200, 0x200), bt_controller_bss=(0x1400, 0x1400))
        self.assertEqual(br.released(empty)["esp_bt_controller_mem_release"], [])

    def test_data_verify_region_of_an_object(self):
        image = FakeImage(RETAIL)
        self.assertEqual(dv.bt_region(image, 0x1400), "bt_controller_bss")  # the empty COMMON is skipped
        self.assertEqual(dv.bt_region(image, 0x2cf), "bt_controller_data")
        self.assertIsNone(dv.bt_region(image, 0x2d0))

    def test_renamed_statics(self):
        image = FakeImage({}, symbols={"w57_arch_main_counter_0": 1, "w56_rwip_enc_in_buf": 2, "w56_lld_first_boot": 3})
        self.assertIn("w57_arch_main_counter_0", list(br.our_names(image, "counter.0", "arch_main.o")))
        self.assertIn("w56_rwip_enc_in_buf", list(br.our_names(image, "enc_in_buf.0", "rwip_driver.o")))
        self.assertIn("w56_lld_first_boot", list(br.our_names(image, "first_boot.0", "lld.o")))
        self.assertEqual(list(br.our_names(image, "plain", "lld.o")), ["plain"])

    def test_foreign_object_in_freed_range_fails(self):
        # The negative control: a Wi-Fi object inside the controller bss would be freed in use.
        ctl = br.controller_sources()
        self.assertEqual(br.classify("libbtdm_app_c3.a(btdm_data_lld.c.obj)", ctl), "controller")
        self.assertEqual(br.classify("esp-idf/main/libmain.a(btdm_data_lld.c.obj)", ctl), "controller")
        self.assertEqual(br.classify("esp-idf/main/libmain.a(libphy_phy_init.c.obj)", ctl), "other")
        self.assertEqual(br.classify("esp-idf/bt/libbt.a(bt.c.obj)", ctl), "libbt")


if __name__ == "__main__":
    unittest.main()
