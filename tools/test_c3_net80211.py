#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)

import json
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
module = runpy.run_path(str(ROOT / "tools/c3_net80211.py"), run_name="test_c3_net80211")


class Net80211PlanTest(unittest.TestCase):
    def test_real_plan_partitions_all_bodies(self):
        plan = module["make_plan"]("rust")
        rust_entries = json.loads(
            (ROOT / "ledger/esp32c3-rust.json").read_text()
        )["entries"]
        self.assertEqual(plan["total_bodies"], 1222)
        self.assertEqual(plan["rust_bodies"], len(rust_entries))
        self.assertEqual(plan["bridged_bodies"], plan["total_bodies"] - len(rust_entries))
        self.assertEqual(set(plan["rust"]) & set(plan["bridge"]), set())
        self.assertEqual(len(plan["rust"]) + len(plan["bridge"]), 1222)
        self.assertEqual(len(plan["data_sources"]), 29)
        self.assertEqual(len(plan["required_weak_fallbacks"]), 19)
        self.assertIn("wifi_assert", plan["required_weak_fallbacks"])
        self.assertIn(
            "targets/esp32c3/baseline/main/rate_helpers/ieee80211_ht_data.c",
            plan["data_sources"],
        )
        self.assertIn(
            "targets/esp32c3/baseline/main/rate_helpers/ieee80211_ioctl_data.c",
            plan["data_sources"],
        )

    def test_c_mode_is_a_complete_c_bridge(self):
        plan = module["make_plan"]("c")
        self.assertEqual(plan["rust_bodies"], 0)
        self.assertEqual(plan["bridged_bodies"], plan["total_bodies"])
        self.assertEqual(len(plan["c_sources"]), 1221)

    def test_cmake_records_hash_bearing_rust_objects(self):
        plan = module["make_plan"]("rust")
        text = module["render_cmake"](plan)
        name, row = next(iter(plan["rust"].items()))
        self.assertIn(f'"{name}|{row["object_sha256"]}"', text)
        self.assertIn(
            f"set(C3_NET80211_BRIDGED_BODIES {plan['bridged_bodies']})", text
        )
        self.assertIn('    "wifi_assert"', text)

    def test_foreign_rust_body_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "rust.json"
            path.write_text(json.dumps({"entries": {"not_net80211": {
                "archive": "libpp.a", "object_sha256": "00"
            }}}))
            with self.assertRaisesRegex(ValueError, "non-libnet80211"):
                module["make_plan"]("rust", rust_ledger=path)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
