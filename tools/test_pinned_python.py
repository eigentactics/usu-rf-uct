# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Pinned-environment bootstraps for board capture and parallel Rust grading."""

import importlib.util
from pathlib import Path
import sys
import unittest

from tools.pinned_python import uv_script_command


ROOT = Path(__file__).resolve().parents[1]


class PinnedPythonTest(unittest.TestCase):
    def test_uv_command_reexecs_once(self):
        script = ROOT / "tools/capture-passive-pair.py"
        command = uv_script_command(script, ["--help"], {})
        self.assertEqual(command, ["uv", "run", "--script", str(script), "--help"])
        self.assertIsNone(uv_script_command(script, [], {"UV_RUN_RECURSION_DEPTH": "1"}))

    def test_entry_points_bootstrap_before_optional_imports(self):
        capture = (ROOT / "tools/capture-passive-pair.py").read_text()
        self.assertLess(capture.index("reexec_uv_script(__file__)"), capture.index("import serial"))
        self.assertIn('"esptool==5.6.0"', capture)
        grader = (ROOT / "targets/esp32c3/rust/grade.py").read_text()
        self.assertLess(grader.index("reexec_uv_script(__file__)"), grader.index("def main"))
        self.assertIn('"unicorn==2.1.4"', grader)

    def test_parallel_grader_uses_current_pinned_interpreter(self):
        path = ROOT / "targets/esp32c3/rust/grade.py"
        spec = importlib.util.spec_from_file_location("c3_rust_grade", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        command = module.verifier_command("rsn_cipher", Path("objects"), Path("receipts"))
        self.assertEqual(command[0:2], [sys.executable, "-B"])
        self.assertEqual(command[-1], "receipts/rsn_cipher.receipt.json")

    def test_parallel_grader_maps_compiler_suffix_without_renaming_artifacts(self):
        path = ROOT / "targets/esp32c3/rust/grade.py"
        spec = importlib.util.spec_from_file_location("c3_rust_grade_suffix", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        name = "scan_set_global_scan_times.constprop.0"
        command = module.verifier_command(name, Path("objects"), Path("receipts"))
        self.assertEqual(command[3], "scan_set_global_scan_times")
        self.assertEqual(command[5], f"objects/{name}.o")
        self.assertEqual(command[7], f"objects/{name}.oracle.build.json")
        self.assertEqual(command[-1], f"receipts/{name}.receipt.json")


if __name__ == "__main__":
    unittest.main()
