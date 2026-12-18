# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ble-board-pair.py --adv-only (C3_BLE_ADV_ONLY images, evidence/c3-snowball-01): scoring without a
host peer, and the BLE PASS step-list comparison. The functions are compiled alone with a fake
flash/serial (the script imports serial at load), so nothing touches a board or an adapter."""
import ast
import hashlib
import json
import re
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
SOURCE = (HERE / "ble-board-pair.py").read_text()
WANTED = {"DONE", "FAILED", "READY", "START", "CRASH", "HostCheck", "capture_scenario", "pass_marker_comparison"}


class FakeRig:
    class RigError(Exception):
        pass

    def __init__(self, lines):
        self.lines = lines

    def flash(self, port, image, log):
        pass

    def serial_lines(self, port, deadline):
        yield from self.lines


def load(lines):
    tree = ast.parse(SOURCE)
    nodes = [n for n in tree.body
             if (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in WANTED)
             or (isinstance(n, ast.Assign) and any(getattr(t, "id", None) in WANTED for t in n.targets))]
    namespace = {"re": re, "json": json, "time": time, "hashlib": hashlib, "threading": threading,
                 "closing": closing, "Path": Path, "cpp": FakeRig(lines), "ANALYSIS": HERE,
                 "subprocess": None, "sys": None}
    exec(compile(ast.Module(nodes, []), "ble-board-pair.py", "exec"), namespace)
    return namespace


GOOD = [b"=== BLE diagnostic start variant=removed ===",
        b"BLE PASS controller_init status=1",
        b"BLE PASS host_synced",
        b"BLE READY name=C3P-BLE-0000 addr=00:00:00:00:00:00 type=0 token=c3p:00000000",
        b"BLE PASS advertising",
        b"BLE PASS adv_only seconds=20",
        b"=== BLE diagnostic finished without test errors ==="]


def run(lines, adv_only=True, pass_marker="adv_only"):
    ns = load(lines)
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "img.bin"
        image.write_bytes(b"\0")
        args = SimpleNamespace(adv_only=adv_only, port=Path("/dev/null"), output=Path(tmp), serial_timeout=5,
                               linger=0, peer_port=None, pass_marker=pass_marker)
        return ns["capture_scenario"](args, "removed", image, lambda message: None)


class AdvOnlyScoringTest(unittest.TestCase):
    def test_passes_on_markers_alone(self):
        record = run(GOOD)
        self.assertEqual(record["outcome"], "passed", record)
        self.assertEqual(record["host"]["skipped"], "--adv-only: no host peer")

    def test_needs_the_adv_only_marker(self):
        record = run([line for line in GOOD if b"adv_only" not in line])
        self.assertEqual(record["outcome"], "failed")

    def test_a_fail_marker_fails(self):
        record = run(GOOD[:-1] + [b"BLE FAIL adv_only_adv_stop rc=2", GOOD[-1]])
        self.assertEqual(record["outcome"], "failed")

    def test_no_completion_line_is_a_timeout(self):
        self.assertEqual(run(GOOD[:-1])["outcome"], "timeout")

    def test_without_adv_only_a_missing_host_still_fails(self):
        # The default GATT scoring is unchanged: firmware markers alone never pass it. (No READY
        # line, so no host checker is started.)
        lines = [line for line in GOOD if not line.startswith(b"BLE READY")]
        self.assertEqual(run(lines, adv_only=False)["outcome"], "failed")


class EspnowLocalTest(unittest.TestCase):
    LINES = [b"=== BLE diagnostic start variant=removed ===",
             b"BLE PASS espnow_init", b"BLE VALUE peers_total=1 peers_encrypted=1",
             b"BLE PASS espnow_local", b"=== BLE diagnostic finished without test errors ==="]

    def test_passes_on_its_own_marker(self):
        record = run(self.LINES, pass_marker="espnow_local")
        self.assertEqual(record["outcome"], "passed", record)
        self.assertEqual(record["markers"]["value"], ["peers_total=1 peers_encrypted=1"])

    def test_the_default_marker_is_still_adv_only(self):
        self.assertEqual(run(self.LINES)["outcome"], "failed")

    def test_differing_values_fail_the_comparison(self):
        compare = load([])["pass_marker_comparison"]
        a = {"markers": {"pass": ["espnow_local"], "value": ["peers_total=1 peers_encrypted=1"]}}
        b = {"markers": {"pass": ["espnow_local"], "value": ["peers_total=1 peers_encrypted=0"]}}
        self.assertTrue(compare({"x": a, "y": dict(a)})["pass_markers_match"])
        self.assertFalse(compare({"x": a, "y": b})["pass_markers_match"])


class PassMarkerComparisonTest(unittest.TestCase):
    def compare(self, scenarios):
        return load([])["pass_marker_comparison"](scenarios)

    def test_identical_lists_match(self):
        scenarios = {n: {"markers": {"pass": ["controller_init", "advertising", "adv_only"]}} for n in ("a", "b")}
        self.assertTrue(self.compare(scenarios)["pass_markers_match"])

    def test_a_difference_is_reported(self):
        scenarios = {"a": {"markers": {"pass": ["controller_init", "advertising", "adv_only"]}},
                     "b": {"markers": {"pass": ["controller_init", "advertising"]}}}
        result = self.compare(scenarios)
        self.assertFalse(result["pass_markers_match"])
        self.assertEqual(result["pass_marker_differences"][0]["scenario"], "b")


class WiringTest(unittest.TestCase):
    def test_build_options_reach_the_firmware(self):
        root = HERE.parent
        self.assertIn("C3_BLE_ADV_ONLY=1", (root / "targets/esp32c3/baseline/main/CMakeLists.txt").read_text())
        self.assertIn("#if C3_BLE_ADV_ONLY", (root / "targets/esp32c3/baseline/main/ble_diagnostic.c").read_text())
        script = (HERE / "check-ble-workload.sh").read_text()
        self.assertIn('-D "C3_BLE_ADV_ONLY=$ble_adv_only"', script)
        self.assertIn('grep -qx "CONFIG_BT_BLE_CCA_MODE=1"', script)
        self.assertIn("C3_ESPNOW_LOCAL=1", (root / "targets/esp32c3/baseline/main/CMakeLists.txt").read_text())
        self.assertIn('-D "C3_ESPNOW_LOCAL=$espnow_local"', script)
        local = (root / "targets/esp32c3/baseline/main/ble_espnow_local.c").read_text()
        self.assertNotIn("esp_now_send", local.split("*/", 2)[-1])  # the code never transmits ESP-NOW
        self.assertIn("ESPNOW_LOCAL_CHANNEL 1", local)
        self.assertIn("ESPNOW_LOCAL_MAX_TX_QDBM 40", local)
        self.assertIn("C3_WAPI_LOCAL=1", (root / "targets/esp32c3/baseline/main/CMakeLists.txt").read_text())
        self.assertIn('-D "C3_WAPI_LOCAL=$wapi_local"', script)
        self.assertIn('grep -qx "CONFIG_ESP_WIFI_WAPI_PSK=y"', script)
        wapi = (root / "targets/esp32c3/baseline/main/ble_wapi_local.c").read_text()
        self.assertIn("WAPI_LOCAL_CHANNEL 1", wapi)
        self.assertIn("WAPI_LOCAL_MAX_TX_QDBM 40", wapi)
        self.assertIn("cfg.sta.threshold.authmode = WIFI_AUTH_WAPI_PSK", wapi)
        self.assertNotIn("esp_wifi_scan_get_ap_record", wapi)  # only the count is read
        self.assertIn("CONFIG_ESP_WIFI_WAPI_PSK=y",
                      (root / "targets/esp32c3/baseline/sdkconfig.wapi").read_text().splitlines())
        self.assertIn("C3_PHY_LOCAL=1", (root / "targets/esp32c3/baseline/main/CMakeLists.txt").read_text())
        self.assertIn('-D "C3_PHY_LOCAL=$phy_local"', script)
        self.assertIn('grep -qx "CONFIG_ESP_WIFI_CSI_ENABLED=y"', script)
        phy = (root / "targets/esp32c3/baseline/main/ble_phy_local.c").read_text()
        self.assertIn("PHY_LOCAL_CHANNEL 1", phy)
        self.assertIn("PHY_LOCAL_MAX_TX_QDBM 40", phy)
        self.assertNotIn("esp_wifi_connect", phy)
        self.assertNotIn("esp_wifi_scan_get_ap_record", phy)
        self.assertIn("CONFIG_ESP_WIFI_CSI_ENABLED=y",
                      (root / "targets/esp32c3/baseline/sdkconfig.phy").read_text().splitlines())
        layer = (root / "targets/esp32c3/baseline/sdkconfig.ble-hwcca").read_text()
        self.assertIn("CONFIG_BT_BLE_CCA_MODE_HW=y", layer.splitlines())


if __name__ == "__main__":
    unittest.main()
