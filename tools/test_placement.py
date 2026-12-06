# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rules = runpy.run_path(str(ROOT / "tools/gen-wifi-iram-lf.py"), run_name="test_placement")
audit = runpy.run_path(str(ROOT / "tools/placement_audit.py"), run_name="test_placement")


class PlacementTest(unittest.TestCase):
    def test_fragment_is_current(self):
        subprocess.run([sys.executable, "-B", str(ROOT / "tools/gen-wifi-iram-lf.py"), "--check"], check=True)
        subprocess.run([sys.executable, "-B", str(ROOT / "tools/gen-btdm-iram-lf.py"), "--check"], check=True)

    def test_rules_follow_the_esp_wifi_fragment(self):
        cond = rules["condition"]
        self.assertEqual(cond("libpp.a", ".iram1.12"), rules["ALWAYS"])
        self.assertEqual(cond("libpp.a", ".wifi0iram.23"), "ESP_WIFI_IRAM_OPT")
        self.assertEqual(cond("libpp.a", ".wifislprxiram.3"), "ESP_WIFI_RX_IRAM_OPT || ESP_WIFI_SLP_IRAM_OPT")
        self.assertEqual(cond("libpp.a", ".wifiorslpiram.1"), "ESP_WIFI_IRAM_OPT || ESP_WIFI_SLP_IRAM_OPT")
        self.assertIsNone(cond("libnet80211.a", ".wifiorslpiram.1"))  # no such mapping for net80211
        self.assertIsNone(cond("libpp.a", ".text.ppTxPkt"))

    def test_conditions(self):
        holds = audit["holds"]
        config = {"ESP_WIFI_IRAM_OPT": "y", "ESP_WIFI_RX_IRAM_OPT": "y"}
        self.assertTrue(holds("ESP_WIFI_RX_IRAM_OPT || ESP_WIFI_SLP_IRAM_OPT", config))
        self.assertFalse(holds("ESP_WIFI_EXTRA_IRAM_OPT", config))
        self.assertTrue(holds(rules["ALWAYS"], {}))

    def test_controller_variant_selects_the_ledger_family(self):
        # A flash-only controller build links libbtdm_app_flash.a, so the libbtdm_app.a entry
        # of the same name (a .iram1 body) must not be expected there, and the reverse.
        v = audit["variants"]
        flash = v["sdkconfig_variant"]("CONFIG_BT_ENABLED=y\nCONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=y\n")
        iram = v["sdkconfig_variant"]("CONFIG_BT_ENABLED=y\n")
        btdm = v["archive_family"]({"archive": "libbtdm_app.a"})
        btdm_flash = v["archive_family"]({"archive": "libbtdm_app_flash.a"})
        self.assertFalse(v["applies"](btdm, flash))
        self.assertTrue(v["applies"](btdm_flash, flash))
        self.assertTrue(v["applies"](btdm, iram))
        self.assertFalse(v["applies"](btdm_flash, iram))

    def test_ppCalTxAMPDULength_is_mapped(self):
        self.assertIn("ppCalTxAMPDULength (c3_wifi_iram)", (ROOT / "targets/esp32c3/baseline/main/wifi_iram.lf").read_text())

    def test_selectable_net80211_archives_have_dedicated_placement(self):
        for mode in ("c", "rust"):
            text = (ROOT / f"targets/esp32c3/baseline/main/net80211_{mode}_iram.lf").read_text()
            self.assertIn(f"archive: libnet80211_{mode}.a", text)
            self.assertIn("[scheme:c3_net80211_iram]", text)
            self.assertIn("    ieee80211_output_process (c3_net80211_iram)", text)
            self.assertNotIn("    ppTxPkt (c3_net80211_iram)", text)

    def test_override_scheme_places_explicit_coexist_sections(self):
        text = rules["render"](rom_override=True)
        self.assertIn("    coex_iram -> iram0_text", text)
        self.assertIn("    coex_sleep_iram -> iram0_text", text)
        self.assertIn("    coex_wifi_release (c3_wifi_iram)", text)

    def test_integration_supplies_coexist_section_classes_to_apps(self):
        # App wrappers can compile the shared coex replacements without linking the esp_coex
        # component. Keep its linker fragment available so the generated scheme's coex section
        # references are defined, while avoiding a duplicate when esp_coex is already linked.
        text = (ROOT / "tools/leaf-campaign/integration.cmake").read_text()
        self.assertIn('set(c3_coex_fragment "${IDF_PATH}/components/esp_coex/linker.lf")', text)
        self.assertIn("list(FIND c3_ldgen_fragments", text)
        self.assertIn("if(c3_coex_fragment_index EQUAL -1)", text)
        self.assertIn('__ldgen_add_fragment_files("${c3_coex_fragment}")', text)

    def test_bt_override_scheme_places_new_rom_bodies_in_iram(self):
        text = (ROOT / "targets/esp32c3/baseline/main/btdm_iram_rom_override.lf").read_text()
        self.assertIn("        btdm_disable_adv_delay_impl (noflash)", text)
        self.assertIn("        r_lld_init_evt_end_type_get (noflash)", text)


if __name__ == "__main__":
    unittest.main()
