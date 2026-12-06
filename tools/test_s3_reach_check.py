# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: tools/s3_reach_check.py passes on this tree and fails on each kind of broken S3 reach evidence."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("s3_reach_check", ROOT / "tools/s3_reach_check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class S3ReachCheck(unittest.TestCase):
    def setUp(self):
        self.ledger = json.loads((ROOT / "ledger/esp32s3.json").read_text())
        self.whole = sorted(k for k, e in self.ledger["entries"].items() if e.get("coverage") == "whole")

    def copy(self):
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work)
        for part in ("ledger/esp32s3.json", "tools/reach-receipts/esp32s3", "evidence/s3-reach-01"):
            source, target = ROOT / part, work / part
            target.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if source.is_dir() else shutil.copy)(source, target)
        return work

    def test_this_tree_passes(self):
        self.assertEqual(check.problems(), [])
        self.assertGreater(len(self.whole), 0)

    def test_a_whole_entry_without_its_receipt_fails(self):
        work = self.copy()
        key = self.whole[0]
        (work / self.ledger["entries"][key]["reach_receipt"]).unlink()
        self.assertTrue(any(p.startswith(f"{key}: whole without a receipt") for p in check.problems(work)))

    def test_a_receipt_for_other_source_bytes_fails(self):
        work = self.copy()
        ledger = json.loads((work / "ledger/esp32s3.json").read_text())
        key = self.whole[0]
        ledger["entries"][key]["source_sha256"] = "0" * 64           # the graded source changed since the board run
        self.assertTrue(any("source_sha256 is not the ledger's" in p for p in check.problems(work, ledger)))

    def test_an_image_the_run_did_not_flash_fails(self):
        work = self.copy()
        key = self.whole[0]
        path = work / self.ledger["entries"][key]["reach_receipt"]
        receipt = json.loads(path.read_text())
        receipt["observations"][0]["image_sha256"] = "f" * 64
        path.write_text(json.dumps(receipt))
        self.assertTrue(any(f"{key}: observation 0: image" in p for p in check.problems(work)))

    def test_missing_published_evidence_fails(self):
        work = self.copy()
        shutil.rmtree(work / "evidence/s3-reach-01/reach1")
        self.assertTrue(any("is not in the tree" in p for p in check.problems(work)))

    def test_a_failed_pairing_fails(self):
        work = self.copy()
        path = work / "evidence/s3-reach-01/reach1/run.json"
        run = json.loads(path.read_text())
        for row in run["rounds"]:
            if row["image"] == "retail":
                row["outcome"] = "failed"                            # ours passed, but retail did not in any round
        path.write_text(json.dumps(run))
        self.assertTrue(any("no round where" in p for p in check.problems(work)))

    def test_an_orphan_receipt_fails(self):
        work = self.copy()
        ledger = json.loads((work / "ledger/esp32s3.json").read_text())
        key = self.whole[0]
        ledger["entries"][key]["coverage"] = "candidate"
        ledger["entries"][key].pop("reach_receipt")
        self.assertTrue(any("receipt without a whole entry" in p for p in check.problems(work, ledger)))


if __name__ == "__main__":
    unittest.main()
