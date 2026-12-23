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
    def test_transition_disable_profiles(self):
        sae = security_ap.config_text("wpa3-sae-td", "wlan0", 1, "S", FAKE_PSK)
        self.assertIn("wpa_key_mgmt=SAE\n", sae)
        self.assertIn("transition_disable=0x01\n", sae)
        self.assertIn("group_mgmt_cipher=BIP-GMAC-256\n", sae)
        self.assertIn("ieee80211w=2\n", sae)
        owe = security_ap.config_text("owe-td", "wlan0", 1, "S", None)
        self.assertIn("wpa_key_mgmt=OWE\n", owe)
        self.assertIn("transition_disable=0x08\n", owe)
        self.assertIn("group_mgmt_cipher=AES-128-CMAC\n", owe)
        self.assertNotIn("wpa_passphrase", owe)
        for profile in ("wpa3-sae", "owe", "wpa3-transition-pmf"):
            self.assertNotIn("transition_disable", security_ap.config_text(profile, "wlan0", 1, "S", FAKE_PSK))

    def test_owe_hidden_transition_option(self):
        plain = security_ap.config_text("owe", "wlan0", 1, "S", None)
        self.assertIn("ignore_broadcast_ssid=0\n", plain)
        self.assertNotIn("owe_transition", plain)
        for profile in security_ap.OWE_PROFILES:
            text = security_ap.config_text(profile, "wlan0", 1, "S", None, owe_transition=("S-o", "02:43:33:50:52:AA"))
            self.assertIn("ignore_broadcast_ssid=1\n", text)
            self.assertNotIn("ignore_broadcast_ssid=0", text)
            self.assertIn('owe_transition_ssid="S-o"\n', text)
            self.assertIn("owe_transition_bssid=02:43:33:50:52:aa\n", text)
            self.assertIn("wpa_key_mgmt=OWE\n", text)
            self.assertIn("ieee80211w=2\n", text)
            self.assertNotIn("wpa_passphrase", text)
        with self.assertRaises(ValueError):
            security_ap.config_text("wpa3-sae", "wlan0", 1, "S", FAKE_PSK, owe_transition=("S-o", "02:43:33:50:52:aa"))
        for bad in (("S", "02:43:33:50:52:aa"), ("", "02:43:33:50:52:aa"), ("S-o", "02:43:33:50:52")):
            with self.assertRaises(ValueError):
                security_ap.config_text("owe", "wlan0", 1, "S", None, owe_transition=bad)

    def test_legacy_cipher_profiles(self):
        wep = security_ap.config_text("wep-hostapd", "wlan0", 1, "S", FAKE_PSK + "0123456789abc")
        self.assertIn("wpa=0\n", wep)
        self.assertIn(f'wep_key0="{(FAKE_PSK + "0123456789abc")[:13]}"\n', wep)
        self.assertIn("ieee80211n=0\n", wep)
        self.assertNotIn("ieee80211n=1", wep)
        self.assertNotIn("rsn_pairwise=CCMP", wep)
        self.assertNotIn("ieee80211w", wep)
        tkip = security_ap.config_text("tkip-hostapd", "wlan0", 1, "S", FAKE_PSK + "0123456789abc")
        self.assertIn("rsn_pairwise=TKIP\n", tkip)
        self.assertIn("wpa_pairwise=TKIP\n", tkip)
        self.assertNotIn("CCMP", tkip)
        self.assertIn("ieee80211n=0\n", tkip)
        self.assertNotIn("ieee80211w", tkip)
        with self.assertRaises(ValueError):
            security_ap.config_text("wep-hostapd", "wlan0", 1, "S", "short")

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

    def test_wpa2_psk_profile_and_dtim(self):
        text = security_ap.config_text("wpa2-plain", "wlan0", 1, "S", FAKE_PSK, dtim=3)
        for line in ("wpa_key_mgmt=WPA-PSK", "rsn_pairwise=CCMP", "dtim_period=3", "wpa_passphrase=" + FAKE_PSK):
            self.assertIn(line + "\n", text)
        for absent in ("ieee80211w", "ieee8021x", "eap_server", "wps_state", "sae_pwe"):
            self.assertNotIn(absent, text)
        self.assertNotIn("dtim_period", security_ap.config_text("wpa2-plain", "wlan0", 1, "S", FAKE_PSK))
        self.assertNotIn("dtim_period", security_ap.config_text("wpa3-sae", "wlan0", 1, "S", FAKE_PSK))
        with self.assertRaises(ValueError):
            security_ap.config_text("wpa2-plain", "wlan0", 1, "S", "")
        with self.assertRaises(ValueError):
            security_ap.config_text("wpa2-plain", "wlan0", 1, "S", FAKE_PSK, dtim=11)

    def test_csa_stays_on_rig_channels(self):
        self.assertEqual(security_ap.csa_channel(11), 6)
        self.assertEqual(security_ap.csa_channel(1), 6)
        self.assertEqual(security_ap.csa_channel(6), 1)
        self.assertEqual(security_ap.frequency(6), 2437)


if __name__ == "__main__":
    unittest.main()
