#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

from pathlib import Path
import runpy
import sys
import unittest


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools/leaf-campaign"))
module = runpy.run_path(
    str(ROOT / "tools/leaf-campaign/integration_targets.py"),
    run_name="test_integration_targets",
)


class IntegrationTargetsTest(unittest.TestCase):
    def test_selected_channel_callers_keep_set_snd_chan_linked(self):
        self.assertIn("ieee80211_set_phy_bw", module["DEFAULT_MEMBERS"])
        self.assertIn("chm_set_snd_chan", module["DEFAULT_MEMBERS"])

    def test_indirect_tsf_handler_requires_explicit_selection(self):
        symbol = "wifi_get_tsf_time_process"
        self.assertIn(symbol, module["MEMBERS"])
        self.assertIn(symbol, module["DEFAULT_EXCLUDED"])
        self.assertNotIn(symbol, module["DEFAULT_MEMBERS"])


if __name__ == "__main__":
    unittest.main()
