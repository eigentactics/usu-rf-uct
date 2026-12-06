# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the per-port Rust object builder."""

from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
BUILDER = runpy.run_path(str(ROOT / "targets/esp32c3/rust/build-object.py"))


class RustObjectBuilderTest(unittest.TestCase):
    def test_compiler_suffix_is_sanitized_for_rust_crate_name(self):
        self.assertEqual(
            BUILDER["crate_name"]("chm_phy_change_channel.constprop.0"),
            "usu_c3_radio_chm_phy_change_channel_constprop_0",
        )


if __name__ == "__main__":
    unittest.main()
