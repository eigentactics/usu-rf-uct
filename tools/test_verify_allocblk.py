# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bug C5-2 (r_lld_init env[219..256] fill): retail stores 38 bytes, and both verifiers
already compare the block p_lld_env points at (verifier-audit-02/allocblk/README.md).

- Retail fact: in both pinned archives, r_lld_init's 37-iteration loop is followed by a
  peeled store `sb a5,256(a2)` with a5 == 37, so env[219 + i] = i for i in 0..37 (38 bytes),
  the same as targets/esp32c3/baseline/main/rate_helpers/r_lld_init.c. Checked on the archive bytes when the
  pinned archives are present; the instruction run has no relocations.
- Committed evidence: the current C is accepted by verify.py (IRAM, libbtdm_app.a) and by
  verify_btdm_flash.py (libbtdm_app_flash.a), normal and strict; the 37-byte "fix"
  (mutant-37.patch) is a behavior_failure in all four, through verify.py's widemem page
  0x425000 and the flash verifier's wide memory at 0x445100 (p_lld_env + 256).

No verifier change goes with this: main's verifiers already fail the 37-byte version, so a test
that "fails on main and passes on the branch" does not exist for this bug. This file pins the
retail fact and the committed evidence, so the 38 -> 37 edit is caught here (test_current_c_fills_38_bytes).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/verifier-audit-02/allocblk"
SOURCE = ROOT / "targets/esp32c3/baseline/main/rate_helpers/r_lld_init.c"
ARCHIVES = {
    "libbtdm_app.a": "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7",
    "libbtdm_app_flash.a": "7b17f76f7e63554ecc4cbb72cc94e1203a80804bebf68461a888817d28ce6ecf",
}
# li a4,37; add a3,a2,a5; sb a5,219(a3); addi a5,a5,1; bne a5,a4,-6; sb a5,256(a2)
LOOP_AND_PEELED_STORE = bytes.fromhex("13075002" "b306f600" "a38df60c" "8507" "e39be7fe" "2300f610")
# The same run without the peeled store (what a 37-byte fill would compile to).
LOOP_ONLY = LOOP_AND_PEELED_STORE[:-4]


class RetailStores38Bytes(unittest.TestCase):
    def test_both_archives_have_the_peeled_store(self):
        idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
        lib = idf / "components/bt/controller/lib_esp32c3_family/esp32c3"
        for name, sha in ARCHIVES.items():
            archive = lib / name
            if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
                self.skipTest(f"pinned {name} not present")
            member = subprocess.run(["ar", "p", str(archive), "lld.o"], capture_output=True, check=True).stdout
            self.assertEqual(member.count(LOOP_AND_PEELED_STORE), 1, name)
            self.assertEqual(member.count(LOOP_ONLY), 1, name)  # the loop occurs once, always followed by the store

    def test_committed_disassembly(self):
        text = (EVIDENCE / "retail-loop.txt").read_text()
        for name, sha in ARCHIVES.items():
            self.assertIn(f"{sha} {name}", text)
        self.assertEqual(text.count("li\ta4,37"), 2)
        self.assertEqual(text.count("sb\ta5,256(a2)"), 2)

    def test_current_c_fills_38_bytes(self):
        self.assertIn("i < 38u", SOURCE.read_text())


class VerifiersAlreadyCompareTheBlock(unittest.TestCase):
    def load(self, name):
        return json.loads((EVIDENCE / f"{name}.json").read_text())

    def test_current_c_accepted(self):
        for side in ("iram", "flash"):
            for mode in ("normal", "strict"):
                self.assertEqual(self.load(f"{side}-38-{mode}")["outcome"], "accepted", (side, mode))

    def test_37_byte_fill_rejected(self):
        for mode in ("normal", "strict"):
            iram = self.load(f"iram-37-{mode}")
            self.assertEqual(iram["outcome"], "behavior_failure", mode)
            self.assertEqual(iram["diagnostic"]["widemem"]["retail"][0], "0x425000", mode)
            flash = self.load(f"flash-37-{mode}")
            self.assertEqual(flash["outcome"], "behavior_failure", mode)
            self.assertIn("memory diff at 0x445100", flash["diagnostic"], mode)

    def test_store_trace(self):
        # Ten of the 19 IRAM cases reach the loop; retail's env[256] = 37 comes from the
        # peeled store at body+0xb0, and the 37-byte mutant differs on exactly those cases.
        good = (EVIDENCE / "store-trace-38.txt").read_text()
        bad = (EVIDENCE / "store-trace-37.txt").read_text()
        self.assertEqual(good.count("('0x100b0', '0x425100', 37)"), 10)
        self.assertEqual(good.count("widemem_equal=False"), 0)
        self.assertEqual(bad.count("widemem_equal=False"), 10)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
