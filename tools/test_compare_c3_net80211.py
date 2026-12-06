#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
COMPARE = runpy.run_path(
    str(ROOT / "tools/compare_c3_net80211.py"), run_name="test_compare_c3_net80211"
)


MAP = """Linker script and memory map
 .text.net 0x42000000 0x4 {net_owner}
 .text.app 0x42000004 0x4 {build}/esp-idf/main/libmain.a(app.c.obj)
Cross Reference Table
"""


class Net80211ImageComparisonTest(unittest.TestCase):
    def test_selected_archive_is_the_only_permitted_difference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            builds = {}
            for mode in ("retail", "c", "rust"):
                build = root / mode
                build.mkdir()
                (build / "config").mkdir()
                (build / "config/sdkconfig.json").write_text('{"IDF_TARGET":"esp32c3"}\n')
                net_owner = (f"/sdk/lib/esp32c3/libnet80211.a(net.o)" if mode == "retail" else
                             f"{build}/c3-net80211/libnet80211_{mode}.a(net.o)")
                (build / "c3_diagnostic.map").write_text(
                    MAP.format(net_owner=net_owner, build=build)
                )
                builds[mode] = build
            report = COMPARE["compare"](builds)
            self.assertTrue(report["config_identical"])
            self.assertTrue(report["non_net80211_owners_identical"])


if __name__ == "__main__":
    unittest.main()
