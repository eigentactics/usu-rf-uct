#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: standing fuzzer-found oracle cases are well formed and deduplicated."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fuzz_cases", ROOT / "oracle/rv32/fuzz_cases.py")
FC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FC)
CATALOG = (ROOT / "oracle/rv32/catalog.py").read_text()


class FuzzCases(unittest.TestCase):
    def test_committed_cases_are_well_formed(self):
        files = sorted(FC.DIRECTORY.glob("*.json"))
        self.assertTrue(files)
        for path in files:
            record = json.loads(path.read_text())
            with self.subTest(path.name):
                self.assertEqual(record["target"], path.stem)
                self.assertIn(f'"{path.stem}"', CATALOG)
                for case in record["cases"]:
                    self.assertIsInstance(case["base"], int)
                    self.assertTrue(case["origin"])
                    for offset, data in case["diff"]:
                        self.assertTrue(0 <= offset and offset + len(bytes.fromhex(data)) <= 0x4000)

    def test_add_skips_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            entry = FC.entry(3, ["0x401000"], [(0x1201, b"\xfe")], "test")
            self.assertEqual(FC.add_cases("t", [entry, entry], directory), 1)
            self.assertEqual(FC.add_cases("t", [entry], directory), 0)
            record = json.loads((Path(directory) / "t.json").read_text())
            self.assertEqual(record["cases"][0]["args"], [0x401000])
            self.assertEqual(record["cases"][0]["diff"], [[0x1201, "fe"]])


if __name__ == "__main__":
    unittest.main()
