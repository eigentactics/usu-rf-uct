# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py / regress.py --case-edges: an opt-in diagnostic that must not change grading.

Without the flag nothing changes (regress.py's verifier argv is the same, and verify.py writes the
same receipt); with it, the per-case outcomes go only to the file the flag names."""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent


def load_regress():
    spec = importlib.util.spec_from_file_location("regress_under_test", HERE / "regress.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RegressArgv(unittest.TestCase):
    def run_job(self, case_edges, verifier="rv32-capacity"):
        regress = load_regress()
        seen = {}

        class Done(Exception):
            pass

        def fake_run(argv, **kwargs):
            seen["argv"] = argv
            raise Done

        job = dict(key="body", verifier=verifier, target="body", source="src.c",
                   argv=lambda name, src, receipt: ["oracle/rv32/verify.py", name, src, "--receipt", receipt])
        original = regress.subprocess.run
        regress.subprocess.run = fake_run
        try:
            with self.assertRaises(Done):
                regress.run(job, "/tmp/work", case_edges)
        finally:
            regress.subprocess.run = original
        return seen["argv"]

    def test_off_by_default_leaves_the_argv_unchanged(self):
        self.assertEqual(self.run_job(None),
                         ["uv", "run", "-q", "--script", "oracle/rv32/verify.py", "body", "src.c",
                          "--receipt", "/tmp/work/body.json"])

    def test_flag_adds_only_the_case_edges_path(self):
        argv = self.run_job("/tmp/edges")
        self.assertEqual(argv[-2:], ["--case-edges", "/tmp/edges/body.json"])
        self.assertNotIn("--case-edges", self.run_job("/tmp/edges", verifier="leaf-campaign"))


@unittest.skipUnless(shutil.which("uv") and os.environ.get("IDF_PATH")
                     and (Path(os.environ.get("IDF_PATH", "/")) / "components/esp_wifi/lib/esp32c3/libwapi.a").is_file()
                     and (ROOT / "oracle/rv32/calleeargs_live.json").is_file(),
                     "needs uv, ESP-IDF v6.1.1 (IDF_PATH) and the generated oracle tables (tier 3)")
class VerifyReceiptUnchanged(unittest.TestCase):
    BODY = "sms4_crypt"
    SOURCE = ROOT / "targets/esp32c3/baseline/main/rate_helpers/sms4_crypt.c"

    def verify(self, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "r.json"
            edges = Path(tmp) / "e.json"
            argv = ["uv", "run", "-q", "--script", "oracle/rv32/verify.py", self.BODY, str(self.SOURCE),
                    "--receipt", str(receipt), *[str(edges) if a == "EDGES" else a for a in extra]]
            proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            raw = receipt.read_bytes()
            return raw, json.loads(raw), (json.loads(edges.read_text()) if edges.is_file() else None)

    def test_receipt_is_identical_and_edges_go_only_to_the_file(self):
        plain_bytes, plain, none = self.verify()
        flagged_bytes, _, edges = self.verify("--case-edges", "EDGES")
        self.assertIsNone(none)
        self.assertEqual(plain_bytes, flagged_bytes)  # the receipt is byte-identical
        self.assertEqual(edges["function"], self.BODY)
        self.assertEqual(len(edges["cases"]), plain["cases"])
        merged = {}
        for case in edges["cases"]:
            for pc, targets in case["edges"].items():
                merged.setdefault(pc, set()).update(targets)
        self.assertEqual({pc: sorted(t) for pc, t in merged.items()},
                         {pc: t for pc, t in plain["conditional_branch_edges"].items() if t})


if __name__ == "__main__":
    unittest.main()
