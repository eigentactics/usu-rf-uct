# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Instruction parsing used by the C3 linked-caller audit."""

import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "tools" / "leaf-campaign"
sys.path.insert(0, str(CAMPAIGN))
spec = importlib.util.spec_from_file_location("leaf_campaign_audit", CAMPAIGN / "audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class DirectTransferTest(unittest.TestCase):
    def test_long_tail_call_through_temporary_register(self):
        line = "4201292a: e4030067 jr -448(t1) # 42012766 <ieee80211_regdomain_update>"
        self.assertEqual(
            audit.direct_transfer(line),
            (0x4201292A, 4, "jr", 0x42012766, "ieee80211_regdomain_update"),
        )

    def test_long_call_has_returning_opcode(self):
        line = "42010008: 123080e7 jalr 291(ra) # 4201012a <callee>"
        self.assertEqual(
            audit.direct_transfer(line),
            (0x42010008, 4, "jalr", 0x4201012A, "callee"),
        )


if __name__ == "__main__":
    unittest.main()
