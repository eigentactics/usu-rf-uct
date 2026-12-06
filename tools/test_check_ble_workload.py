# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""check-ble-workload.sh: C3_BLE_TX_DBM accepts only the controller's levels from -24 to 0 dBm, unset is 0.

The BLE images default to +9 dBm (CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_P9); the bench caps BLE at 0 dBm.
A bad value must stop the script before anything is built."""
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools/check-ble-workload.sh"


class BleTxPowerTest(unittest.TestCase):
    def run_with(self, value):
        env = {k: v for k, v in os.environ.items() if not k.startswith("C3_")}
        env["C3_BLE_TX_DBM"] = value
        return subprocess.run(["bash", str(SCRIPT), "no-such-variant"], env=env, cwd=ROOT,
                              capture_output=True, text=True, timeout=120)

    def test_positive_or_odd_levels_are_refused(self):
        for value in ("3", "9", "+0", "-1", "-27", "zero"):
            with self.subTest(value=value):
                run = self.run_with(value)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("C3_BLE_TX_DBM must be one of", run.stderr)

    def test_unset_means_zero_dbm(self):
        script = SCRIPT.read_text()
        self.assertIn("ble_tx=${C3_BLE_TX_DBM:-0}", script)
        # The level is always selected and checked: no path leaves the +9 dBm sdkconfig default.
        self.assertNotIn('[[ -n $ble_tx_option ]]', script)
        self.assertNotIn('[[ -n $ble_tx ]]', script)

    def test_empty_value_is_zero_not_an_error(self):
        env_script = 'C3_BLE_TX_DBM=; ble_tx=${C3_BLE_TX_DBM:-0}; echo "$ble_tx"'
        self.assertEqual(subprocess.run(["bash", "-c", env_script], capture_output=True, text=True).stdout.strip(), "0")

    def test_the_selected_level_is_checked_in_the_built_sdkconfig(self):
        script = SCRIPT.read_text()
        self.assertIn('CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_N${ble_tx#-}', script)
        self.assertIn('grep -qx "$ble_tx_option=y" "$build_dir/sdkconfig"', script)

    def test_provisioner_needs_the_bench_allowlist(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("C3_")}
        env["IDF_PATH"] = env.get("IDF_PATH", "/nonexistent")
        for value in ("", "zz:zz", "02:00:00:00:00"):
            env["C3_MESH_ALLOW"] = value
            run = subprocess.run(["bash", str(SCRIPT), "mesh-prov-retail"], env=env, cwd=ROOT,
                                 capture_output=True, text=True, timeout=120)
            if "No such file" in run.stderr and "provisioner" in run.stderr:
                self.skipTest("needs the pinned ESP-IDF provisioner example (tier 2)")
            self.assertEqual(run.returncode, 2, (value, run.stderr))
            self.assertIn("C3_MESH_ALLOW", run.stderr)
        for name in ("cycles.patch", "allowlist.patch"):
            self.assertTrue((ROOT / "tools/ble-mesh-prov" / name).is_file())


if __name__ == "__main__":
    unittest.main()
