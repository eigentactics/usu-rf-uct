# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""shadow_audit.py: a C definition displacing an ESP-IDF one fails; owners per symbol are compared."""
import runpy
import unittest
from pathlib import Path

audit_module = runpy.run_path(str(Path(__file__).resolve().parent / "shadow_audit.py"), run_name="test_shadow_audit")
audit, kind = audit_module["audit"], audit_module["kind"]

IDF_CAL = "esp-idf/esp_wifi/libesp_wifi.a(ftm_load_calibration.c.obj)"
C_DATA = "esp-idf/main/libmain.a(ieee80211_ftm_data.c.obj)"
BLOB_PHY = "$IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a(phy_api.o)"
IDF_PHY = "esp-idf/esp_phy/libesp_phy.a(phy_common.c.obj)"


class ShadowAudit(unittest.TestCase):
    def test_linker_script_symbols_are_not_definitions(self):
        # __global_pointer$ is assigned by the linker script; attributing it to the input section at
        # its address named trc_data.c.obj in one layout (C3 reach UART-console build).
        text = ("                0x3fc94000                        __global_pointer$ = (. + 0x800)\n"
                "                0x40380000                PROVIDE (_iram_start = ABSOLUTE (.))\n"
                " .text.foo      0x42000000       0x10 esp-idf/main/libmain.a(foo.c.obj)\n"
                "                0x42000000                foo\n")
        assigned = audit_module["linker_assigned"](text)
        self.assertEqual(assigned, {"__global_pointer$", "_iram_start"})

    def test_object_defined_symbol_that_is_also_provided_stays_audited(self):
        # PROVIDE lines are printed whether or not they take effect: an object's own definition wins.
        text = (" .text.esp_log_timestamp\n"
                "                0x42001000       0x20 esp-idf/main/libmain.a(log_override.c.obj)\n"
                "                0x42001000                esp_log_timestamp\n"
                "                0x42001000                PROVIDE (esp_log_timestamp = 0x40000000)\n"
                "                0x3fc94000                __global_pointer$ = (. + 0x800)\n")
        self.assertEqual(audit_module["linker_assigned"](text), {"__global_pointer$"})

    def test_kinds(self):
        self.assertEqual(kind(C_DATA), "c")
        self.assertEqual(kind(IDF_CAL), "idf")
        self.assertEqual(kind(BLOB_PHY), "blob")
        self.assertEqual(kind("wifi-abi/0123/libnet80211.a(ieee80211_ftm.o)"), "blob")

    def test_weak_c_data_displacing_idf_calibration(self):
        # fixtures/ftm-fix-01: the weak zero in libmain kept ftm_load_calibration.c out of the link.
        retail = {"est_PHY_INIT_FTM_COMP_20_20U_MHZ": ("D", IDF_CAL)}
        source = {"est_PHY_INIT_FTM_COMP_20_20U_MHZ": ("V", C_DATA)}
        report = audit(retail, source, set())
        self.assertEqual([r["symbol"] for r in report["c_shadows_idf"]], ["est_PHY_INIT_FTM_COMP_20_20U_MHZ"])

    def test_same_owner_kind_passes(self):
        report = audit({"x": ("D", IDF_CAL), "y": ("T", BLOB_PHY)}, {"x": ("D", IDF_CAL), "y": ("T", C_DATA)}, {"y"})
        self.assertEqual(report, {"c_shadows_idf": [], "idf_default_not_c": []})

    def test_idf_weak_default_instead_of_c_body_is_reported(self):
        retail = {"phy_wait_freq_hw_hop_done": ("T", BLOB_PHY)}
        source = {"phy_wait_freq_hw_hop_done": ("W", IDF_PHY)}
        self.assertEqual(len(audit(retail, source, {"phy_wait_freq_hw_hop_done"})["idf_default_not_c"]), 1)
        self.assertEqual(audit(retail, source, set())["idf_default_not_c"], [])

    def test_directly_linked_main_object_is_c(self):
        # targets/esp32c3/baseline/CMakeLists.txt C3_WEAK_DEFAULT_PINS links the replacement's libmain object
        # itself, so the map names the object file, not a libmain.a member.
        direct = "esp-idf/main/CMakeFiles/__idf_main.dir/rate_helpers/phy_wait_freq_hw_hop_done.c.obj"
        self.assertEqual(kind(direct), "c")
        retail = {"phy_wait_freq_hw_hop_done": ("T", BLOB_PHY)}
        source = {"phy_wait_freq_hw_hop_done": ("T", direct)}
        self.assertEqual(audit(retail, source, {"phy_wait_freq_hw_hop_done"}),
                         {"c_shadows_idf": [], "idf_default_not_c": []})
        # Another component's object directory is not ours.
        self.assertNotEqual(kind("esp-idf/esp_phy/CMakeFiles/__idf_esp_phy.dir/src/phy_common.c.obj"), "c")
        m = audit_module["owners"]["C_MEMBER"].search(direct)
        self.assertEqual(m[1], "phy_wait_freq_hw_hop_done.c")


if __name__ == "__main__":
    unittest.main()
