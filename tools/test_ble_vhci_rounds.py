# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""VHCI board rounds (targets/esp32c3/baseline/main/ble_vhci_rounds.c, evidence/c3-snowball-08/libbtdm_app/ROUNDS.md).

- check-ble-workload.sh refuses a bad C3_BLE_VHCI, a peer image for a non-connection round and coverage
  shards without coverage, before anything is built;
- the round source sends no opcode outside its allowed set: no scanning or initiating outside the
  connection rounds, none of the extended-scan, periodic-sync, periodic-advertiser-list or P-256 commands,
  and none of Espressif's internal test vendor commands; periodic advertising only in round 3b;
- rounds.json is current (rounds.py --check).
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools/check-ble-workload.sh"
SOURCE = ROOT / "targets/esp32c3/baseline/main/ble_vhci_rounds.c"
ROUNDS = ROOT / "evidence/c3-snowball-08/libbtdm_app/rounds.py"

# LE OCFs no round may send: LE Read Local P-256 Public Key, LE Generate DHKey, LE Set Extended Scan
# Response Data, LE Set Extended Scan Parameters/Enable, and the periodic sync and periodic advertiser
# list commands (0x44-0x4a).
FORBIDDEN_LE = {0x25, 0x26, 0x38, 0x41, 0x42} | set(range(0x44, 0x4b))
# Vendor OCFs the rounds may send: the five bt.c enables with a host linked, and one unused OCF.
ALLOWED_VS = {0x108, 0x109, 0x10a, 0x10c, 0x112, 0x17f}


def run_script(**env_overrides):
    env = {k: v for k, v in os.environ.items() if not k.startswith("C3_")}
    env.update(env_overrides)
    return subprocess.run(["bash", str(SCRIPT), "no-such-variant"], env=env, cwd=ROOT,
                          capture_output=True, text=True, timeout=120)


class ScriptOptionsTest(unittest.TestCase):
    def test_bad_round_is_refused(self):
        for value in ("all", "conn", "sweep;dtm", "SWEEP"):
            with self.subTest(value=value):
                run = run_script(C3_BLE_VHCI=value)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("C3_BLE_VHCI must be one of", run.stderr)

    def test_peer_only_for_connection_rounds(self):
        run = run_script(C3_BLE_VHCI="sweep", C3_BLE_VHCI_PEER="ON")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("C3_BLE_VHCI_PEER=ON needs", run.stderr)
        run = run_script(C3_BLE_VHCI="conn-central", C3_BLE_VHCI_PEER="yes")
        self.assertEqual(run.returncode, 2, run.stderr)

    def test_shards_need_coverage(self):
        run = run_script(C3_BLE_COV_SHARDS="4")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("C3_BLE_COV_SHARDS", run.stderr)
        run = run_script(C3_BLE_COV_SHARDS="0", C3_COVERAGE="ON")
        self.assertEqual(run.returncode, 2, run.stderr)

    def test_shards_need_the_held_list(self):
        run = run_script(C3_BLE_COV_SHARDS="4", C3_COVERAGE="ON")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("C3_BT_HELD_JSON", run.stderr)
        run = run_script(C3_BLE_COV_SHARDS="4", C3_COVERAGE="ON", C3_BT_HELD_JSON="/nonexistent/held.json")
        self.assertEqual(run.returncode, 2, run.stderr)

    def test_valid_options_reach_the_variant_check(self):
        run = run_script(C3_BLE_VHCI="conn-peripheral", C3_BLE_VHCI_PEER="ON", C3_BLE_COV_SHARDS="4",
                         C3_COVERAGE="ON", C3_BT_HELD_JSON=str(SCRIPT))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("unknown variant no-such-variant", run.stderr)


class OpcodeGuardTest(unittest.TestCase):
    def setUp(self):
        self.text = SOURCE.read_text()

    def test_no_forbidden_le_opcode(self):
        sent = {int(m, 16) for m in re.findall(r"\bLE\((0x[0-9a-fA-F]+)\)", self.text)}
        self.assertGreater(len(sent), 50)
        self.assertFalse(sent & FORBIDDEN_LE, sorted(hex(x) for x in sent & FORBIDDEN_LE))

    def test_vendor_opcodes(self):
        sent = {int(m, 16) for m in re.findall(r"\bVS\((0x[0-9a-fA-F]+)\)", self.text)}
        self.assertEqual(sent, ALLOWED_VS)

    def test_scanning_never_enabled_and_initiating_only_in_connection_rounds(self):
        # LE Set Scan Enable appears once, with enable 0.
        self.assertEqual(len(re.findall(r"LE\(0x000c\)", self.text)), 1)
        self.assertIn("const uint8_t scan_off[2] = {0x00, 0x00};", self.text)
        # LE (Extended) Create Connection only inside the connection rounds' central code.
        for ocf in ("0x000d", "0x0043"):
            for match in re.finditer(rf"LE\({ocf}\)", self.text):
                before = self.text[:match.start()]
                function = re.findall(r"^static \w+ (\w+)\(", before, re.M)[-1]
                self.assertIn(function, {"central_connect", "central_session"}, ocf)

    def test_periodic_advertising_only_in_peradv(self):
        # LE Set Periodic Advertising Parameters/Data/Enable only in round 3b (held-adjacent, not run): the sweep's
        # periodic steps were dropped as a block after a retail fault (coordinator ruling 2026-12-22).
        for ocf in ("0x003e", "0x003f", "0x0040"):
            for match in re.finditer(rf"LE\({ocf}\)", self.text):
                function = re.findall(r"^static \w+ (\w+)\(", self.text[:match.start()], re.M)[-1]
                self.assertEqual(function, "round_peradv", ocf)

    def test_tx_power_capped_at_compile_time(self):
        self.assertIn("#if CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_EFF > 8", self.text)


class RoundsManifestTest(unittest.TestCase):
    def test_rounds_json_current(self):
        run = subprocess.run([sys.executable, "-B", str(ROUNDS), "--check"], capture_output=True, text=True,
                             timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
