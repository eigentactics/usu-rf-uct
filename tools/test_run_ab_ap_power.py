# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""run_ab.py --ap-tx-power resolution: the rig's ap_tx_power_dbm by default, fail closed otherwise."""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_run_ab():
    sys.modules.setdefault("serial", types.ModuleType("serial"))  # run_ab imports pyserial at top level
    saved = list(sys.path)
    sys.path.insert(0, str(HERE / "app-ab"))
    try:
        import run_ab
        return run_ab
    finally:
        sys.path[:] = saved


class ResolveApTxPower(unittest.TestCase):
    def setUp(self):
        self.run_ab = load_run_ab()
        self.tmp = tempfile.TemporaryDirectory()
        self.rigs = Path(self.tmp.name) / "rigs.json"
        self.rigs.write_text(json.dumps({"rigs": [
            {"name": "k6b", "interface": "wlxAP0", "ap_tx_power_dbm": 0},
            {"name": "v6a", "interface": "wlp10s0"},
        ]}))

    def tearDown(self):
        self.tmp.cleanup()

    def resolve(self, value, interface):
        return self.run_ab.resolve_ap_tx_power(value, interface, self.rigs)

    def test_rig_default_uses_rig_power(self):
        self.assertEqual(self.resolve("rig", "wlxAP0"), (0, "rig k6b"))

    def test_rig_without_field_leaves_card(self):
        dbm, source = self.resolve("rig", "wlp10s0")
        self.assertIsNone(dbm)
        self.assertIn("v6a", source)

    def test_unknown_interface_fails_closed(self):
        with self.assertRaises(SystemExit):
            self.resolve("rig", "wlxUNKNOWN")

    def test_missing_rigs_file_fails_closed(self):
        with self.assertRaises(SystemExit):
            self.run_ab.resolve_ap_tx_power("rig", "wlxAP0", Path(self.tmp.name) / "absent.json")

    def test_explicit_number_and_none(self):
        self.assertEqual(self.resolve("10", "wlxUNKNOWN"), (10, "--ap-tx-power"))
        self.assertEqual(self.resolve("none", "wlxUNKNOWN")[0], None)
        with self.assertRaises(SystemExit):
            self.resolve("loud", "wlxAP0")


if __name__ == "__main__":
    unittest.main()
