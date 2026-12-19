# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import importlib.util
from pathlib import Path
import tempfile
import unittest

ANALYSIS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("verify_scan_profiles", ANALYSIS / "verify-scan-profiles.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

PRIMARY, OPEN, HIDDEN, OTHER = "024333455801", "024333455811", "024333455812", "a0b1c2d3e4f5"
RUN = {"bssid": "02:43:33:45:58:01",
       "owe_pair": {"open": {"ssid": "O", "bssid": "02:43:33:45:58:11"},
                    "owe": {"ssid": "H", "bssid": "02:43:33:45:58:12"}}}
VISIBLE = [(PRIMARY, "5072", -30, 3), (OPEN, "4f", -40, 0), (HIDDEN, "", -41, 9), (OTHER, "78", -80, 3)]


def log(profiles, owe=True):
    lines = ["SCANPROF station owe_enabled=1 ssid_hex=4f status=ESP_OK" if owe else
             "SCANPROF station owe_enabled=0 reason=no-owe-pair-configured"]
    for name in verify.REQUIRED:
        aps = profiles.get(name, VISIBLE[:2] if name == "eviction" else VISIBLE)
        cap = 2 if name == "eviction" else 0
        lines.append(f"SCANPROF begin profile={name} type=passive show_hidden=0 cap={cap} ssid_hex=")
        for i, (bssid, ssid, rssi, auth) in enumerate(aps):
            if bssid is None:  # the firmware's redacted record for a BSS that is not the rig's own
                lines.append(f"SCANPROF ap profile={name} index={i} other channel=11 rssi={rssi}")
                continue
            lines.append(f"SCANPROF ap profile={name} index={i} bssid={bssid} ssid_hex={ssid} channel=11 "
                         f"rssi={rssi} authmode={auth} pairwise=4 group=4")
        lines.append(f"SCANPROF end profile={name} count={len(aps)} records={len(aps)} status=ESP_OK")
    lines.append("SCANPROF done status=ESP_OK restore=ESP_OK")
    return "\n".join(lines) + "\n"


class VerifyScanProfilesTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def compare(self, retail, removed, run=RUN):
        (self.root / "r.log").write_text(retail)
        (self.root / "s.log").write_text(removed)
        return verify.check(self.root / "r.log", self.root / "s.log", run)

    def test_identical_rounds_pass_and_ignore_uncontrolled_aps(self):
        moved = [ap if ap[0] != OTHER else (OTHER, "79", -70, 4) for ap in VISIBLE]
        result = self.compare(log({}), log({"active_wildcard": moved}))
        self.assertEqual(result["verdict"], "pass", result)
        self.assertEqual(result["owe"]["status"], "compared")

    def test_hidden_owe_bss_missing_from_both_images_fails(self):
        # A profile that must return the hidden OWE BSS, reported by neither image: not a silent pass.
        without = [ap for ap in VISIBLE if ap[0] != HIDDEN]
        result = self.compare(log({"passive_hidden": without}), log({"passive_hidden": without}))
        self.assertEqual(result["verdict"], "fail")
        self.assertIn("passive_hidden: owe_hidden 02:43:33:45:58:12 reported by neither image", result["differences"])

    def test_hidden_owe_bss_absent_where_not_expected_is_fine(self):
        without = [ap for ap in VISIBLE if ap[0] != HIDDEN]
        result = self.compare(log({"passive_visible": without}), log({"passive_visible": without}))
        self.assertEqual(result["verdict"], "pass", result)

    def test_redacted_other_records_parse_count_and_rank(self):
        # Firmware since the on-board redaction: a BSS that is not the rig's prints no identity.
        redacted = [ap if ap[0] != OTHER else (None, None, -80, None) for ap in VISIBLE]
        rounds = {name: redacted for name in verify.REQUIRED if name != "eviction"}
        result = self.compare(log(rounds), log(rounds))
        self.assertEqual(result["verdict"], "pass", result)
        self.assertEqual(result["profiles"]["passive_visible"]["counts"], {"retail": 4, "removed": 4})
        profiles, _, _ = verify.parse(self.root / "r.log")
        other = profiles["passive_visible"]["aps"][3]
        self.assertEqual(other, {"index": 3, "bssid": None, "channel": 11, "rssi": -80})

    def test_wrong_authmode_on_a_controlled_bss_fails(self):
        # Negative control: an implementation that drops the OWE BSS's RSN classification.
        wrong = [ap if ap[0] != HIDDEN else (HIDDEN, "", -41, 0) for ap in VISIBLE]
        result = self.compare(log({}), log({"passive_visible": wrong}))
        self.assertEqual(result["verdict"], "fail")
        self.assertIn("passive_visible: owe_hidden authmode retail=9 removed=0", result["differences"])

    def test_hidden_bss_kept_only_by_one_image_fails(self):
        dropped = [ap for ap in VISIBLE if ap[0] != HIDDEN]
        result = self.compare(log({}), log({"passive_hidden": dropped}))
        self.assertEqual(result["verdict"], "fail")

    def test_eviction_over_the_cap_fails(self):
        result = self.compare(log({}), log({"eviction": VISIBLE[:3]}))
        self.assertEqual(result["verdict"], "fail")

    def test_near_tie_eviction_difference_is_noisy(self):
        # OPEN (-40) and HIDDEN (-41) share a radio: which one survives a cap of 2 is RSSI noise.
        result = self.compare(log({}), log({"eviction": [VISIBLE[0], VISIBLE[2]]}))
        self.assertEqual(result["verdict"], "noisy", result)

    def test_unambiguous_eviction_difference_fails(self):
        clear = [(PRIMARY, "5072", -30, 3), (OPEN, "4f", -40, 0), (HIDDEN, "", -60, 9)]
        profiles = {"passive_visible": clear, "eviction": clear[:2]}
        result = self.compare(log(profiles), log(dict(profiles, eviction=[clear[0], clear[2]])))
        self.assertEqual(result["verdict"], "fail", result)

    def test_rounds_without_the_pair_skip_the_owe_comparison(self):
        run = {"bssid": RUN["bssid"], "owe_pair": None}
        result = self.compare(log({}, owe=False), log({"passive_visible": VISIBLE[:1]}, owe=False), run)
        self.assertEqual(result["owe"]["status"], "skipped")
        self.assertEqual(result["verdict"], "pass", result)


if __name__ == "__main__":
    unittest.main()
