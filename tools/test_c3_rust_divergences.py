#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Named Rust security divergences: well formed (tier 1) and replayed on the graded objects (tier 2)."""
import json
from pathlib import Path
import re
import subprocess
import unittest

import _needs
from test_c3_rust_current_objects import pinned_toolchain_missing

_needs.guard_module(__name__)
ROOT = Path(__file__).resolve().parent.parent
RECORD = json.loads((ROOT / "targets/esp32c3/rust/divergences.json").read_text())
LEDGER = json.loads((ROOT / "ledger/esp32c3-rust.json").read_text())["entries"]
HEX = re.compile(r"^0x[0-9a-f]+$")


class DivergenceRecord(unittest.TestCase):
    def test_entries_are_well_formed(self):
        ids = [entry["id"] for entry in RECORD["divergences"]]
        self.assertEqual(len(ids), len(set(ids)))
        for entry in RECORD["divergences"]:
            with self.subTest(entry["id"]):
                self.assertRegex(entry["id"], r"^DIV-[A-Za-z0-9_.]+-\d+$")
                self.assertIn(entry["port"], LEDGER)
                self.assertIn(entry["kind"], ("retail-overread", "retail-overwrite", "retail-overflow"))
                witness, expect = entry["witness"], entry["expect"]
                self.assertIsInstance(witness["seed_case"], int)
                for value in witness["args"] + [v for pair in witness["arena_changes"] for v in pair]:
                    self.assertRegex(value, HEX)
                # A divergence names the retail unsafe access it is about.
                self.assertTrue(expect.get("retail_reads") or expect.get("retail_writes"))

    def test_safety_record_names_every_divergence(self):
        doc = (ROOT / "docs/c3-rust-safety.md").read_text()
        for entry in RECORD["divergences"]:
            self.assertIn(entry["id"], doc)


class DivergenceReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = pinned_toolchain_missing()
        if missing:
            raise unittest.SkipTest("tier 2 rebuilds the graded Rust objects; " + missing)

    def test_every_witness_replays(self):
        result = subprocess.run(["uv", "run", "--script", str(ROOT / "oracle/rv32/rust_divergences.py"), "check"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


_needs.apply(globals())
