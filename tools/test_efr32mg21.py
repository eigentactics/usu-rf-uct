# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pin and evidence checks that also replay the pilot when Simplicity SDK is available."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import _needs

_needs.guard_module(__name__)

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/efr32mg21.json"
RECEIPT = ROOT / "ledger/receipts/efr32mg21/sl_rail_get_first_channel.json"


class Ledger(unittest.TestCase):
    def test_pins_and_source_hashes(self):
        pins = ROOT / "sdk/efr32mg21-archives.sha256"
        archives = {Path(path).name: digest for line in pins.read_text().splitlines()
                    if line and not line.startswith("#") for digest, path in [line.split()]}
        ledger = json.loads(LEDGER.read_text())
        for row in (*ledger["entries"].values(), *ledger["data_entries"].values()):
            self.assertEqual(row["archive_sha256"], archives[row["archive"]])
            source = ROOT / row["source"]
            self.assertEqual(row["source_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
            closure = f"{source.name} {row['source_sha256']}\n".encode()
            self.assertEqual(row["source_closure_sha256"], hashlib.sha256(closure).hexdigest())

    def test_mutation_survivors_hold_the_pilot(self):
        receipt = json.loads(RECEIPT.read_text())
        row = json.loads(LEDGER.read_text())["entries"][receipt["ledger_key"]]
        self.assertEqual(receipt["evidence_strength"], row["evidence_strength"])
        self.assertEqual(receipt["branch_coverage"], row["branch_coverage"])
        self.assertEqual(receipt["coverage"], row["coverage"])
        oracle_files = sorted((ROOT / "oracle/armv8m").glob("*.py"))
        manifest = "".join(f"{p.relative_to(ROOT).as_posix()} {hashlib.sha256(p.read_bytes()).hexdigest()}\n"
                           for p in oracle_files)
        self.assertEqual(receipt["oracle"]["oracle_files_sha256"], hashlib.sha256(manifest.encode()).hexdigest())
        sweep = receipt["mutation_sweep"]
        self.assertEqual(sweep["tried"], sweep["caught"] + sweep["survivors"])
        if sweep["survivors"]:
            self.assertTrue(receipt["fixture"]["held"])
            self.assertEqual(receipt["evidence_strength"], "fixture-held")
            self.assertEqual(receipt["coverage"], "candidate")
            self.assertEqual(sweep["survivors"], receipt["fixture"]["unclassified_survivors"])


class SimplicityParity(unittest.TestCase):
    def command(self, *args):
        return subprocess.check_output([sys.executable, "-B", "-m", "oracle.armv8m", *args],
                                       cwd=ROOT, text=True)

    def test_pa_object_and_pinned_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIn("236 matching data bytes, 3 matching relocations", self.command("stage-pa", temp))
        inventories = json.loads(self.command("inventory"))
        counts = [(len(archive["members"]), sum(len(m["bodies"]) for m in archive["members"]))
                  for archive in inventories]
        self.assertEqual(counts, [(79, 1234), (3, 0)])

    def test_pa_wrong_calibration_is_rejected(self):
        from oracle.armv8m.objects import (CONFIG, TARGET, ELFFile, archives, compile_c,
                                          data_signature, read_member)

        pinned = archives(os.environ["SIMPLICITY_SDK_PATH"])
        expected = data_signature(read_member(pinned[CONFIG], "rail_pa_curves.o"))
        source = TARGET / "src/mgm210l-pa-curves.c"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / source.name
            path.write_text(source.read_text().replace("{180, 2187, -278405}", "{180, 2186, -278405}"))
            candidate = path.with_suffix(".o")
            compile_c(path, candidate)
            with candidate.open("rb") as stream:
                actual = data_signature(ELFFile(stream))
        self.assertNotEqual(actual, expected)

    def test_first_channel_replays_its_receipt(self):
        receipt = json.loads(RECEIPT.read_text())
        report = json.loads(self.command("pilot"))
        self.assertEqual(report["cases"], receipt["fixture"]["cases"])
        self.assertEqual(report["branch_coverage"], receipt["branch_coverage"])
        self.assertTrue(report["empty_body_rejected"])
        for key in ("tried", "caught", "survivors"):
            self.assertEqual(report["mutations"][key], receipt["mutation_sweep"][key])


_needs.apply(globals())
