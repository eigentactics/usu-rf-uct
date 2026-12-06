# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import security_ap  # noqa: E402
import secrets

FAKE_PSK = "fake-psk-" + secrets.token_hex(4)  # generated per run; never a real network key


class ConfigTextTest(unittest.TestCase):
    def test_pmf_profiles_unchanged(self):
        text = security_ap.config_text("wpa3-sae", "wlan0", 11, "S", FAKE_PSK)
        self.assertIn("ieee80211w=2\n", text)
        self.assertIn("group_mgmt_cipher=AES-128-CMAC\n", text)
        self.assertNotIn("wps_state", text)

    def test_wpa2_hostapd_profile(self):
        eap = (Path("/r/k"), Path("/r/c"), Path("/r/u"))
        text = security_ap.config_text("wpa2-hostapd", "wlan0", 11, "S", FAKE_PSK, eap)
        for line in ("wpa_key_mgmt=WPA-PSK WPA-EAP", "ieee8021x=1", "eap_server=1", "eap_user_file=/r/u",
                     "server_cert=/r/c", "private_key=/r/k", "wps_state=2", "config_methods=push_button",
                     "wpa_passphrase=" + FAKE_PSK + ""):
            self.assertIn(line + "\n", text)
        self.assertNotIn("ieee80211w", text)
        with self.assertRaises(ValueError):
            security_ap.config_text("wpa2-hostapd", "wlan0", 11, "S", FAKE_PSK)

    def test_csa_stays_on_rig_channels(self):
        self.assertEqual(security_ap.csa_channel(11), 6)
        self.assertEqual(security_ap.csa_channel(1), 6)
        self.assertEqual(security_ap.csa_channel(6), 1)
        self.assertEqual(security_ap.frequency(6), 2437)


if __name__ == "__main__":
    unittest.main()
