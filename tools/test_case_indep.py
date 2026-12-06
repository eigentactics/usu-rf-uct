# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py runs every case independently of the cases before it (verifier-audit-02/case-indep.md).

rv32-capacity/case_indep.py runs a body's retail cases on one reused Machine and on a fresh
Machine per case and compares every graded observation. On main before the fix, three leak
classes made later cases depend on earlier ones; this test runs one body of each, enough cases
to reach the first dependent case:

- mesh_parent_select_done (wave51): the allocator bump offset (_w51_bump) carried over, so case 3
  got a different arena block (first dependent case 3);
- bt_get_channel_pwr_set (wave46): the 0x6000e0c4 poll counter lived in a closure (case 2);
- rx_data_check (wave52): page 0x2000 was never reset (case 13).

A planted leftover store (case_indep.py --plant) is the positive control: the tool must see it.
case_indep.py and verify.py run in a child process (uv); this process never changes sys.path.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "oracle/rv32/case_indep.py"
BODIES = ("mesh_parent_select_done", "bt_get_channel_pwr_set", "rx_data_check")
CASES = {"mesh_parent_select_done": 16, "bt_get_channel_pwr_set": 12, "rx_data_check": 16}  # --max-cases 16
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))


def _toolchain():
    if not shutil.which("uv") or not SDK.is_dir():
        return False
    return bool(shutil.which("riscv32-esp-elf-gcc") or list(
        (Path.home() / ".espressif/tools/riscv32-esp-elf").glob("*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc")))


def _run(out, *args):
    p = subprocess.run(["uv", "run", "-q", "--script", str(TOOL), "--out", str(out), "--passes", "main", *args],
                       capture_output=True, text=True, cwd=ROOT)
    if p.returncode:
        raise AssertionError(p.stderr[-2000:])
    return {path.stem: json.loads(path.read_text()) for path in Path(out).glob("*.json")}


@unittest.skipUnless(_toolchain(), "needs uv, riscv32-esp-elf-gcc and ESP-IDF")
class CaseIndependence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.records = _run(Path(work) / "r", "--max-cases", "16", *BODIES)
            cls.planted = _run(Path(work) / "p", "--max-cases", "4", "--plant", "0x60035100", "add_mic_ie_bip")

    def test_positive_control(self):
        main = self.planted["add_mic_ie_bip"]["passes"]["main"]
        self.assertEqual(main["n_dependent"], 3)  # cases 1..3 see case 0..2's planted byte
        self.assertEqual(main["dependent"][0]["detail"]["widemem"]["pages"], ["0x60035000"])

    def test_no_case_depends_on_history(self):
        for name in BODIES:
            record = self.records[name]
            self.assertNotIn("error", record, name)
            self.assertEqual(record["cases"], CASES[name], name)
            main = record["passes"]["main"]
            self.assertEqual(main["run_cases"], CASES[name], name)
            self.assertEqual(main["n_dependent"], 0, (name, main["dependent"][:1]))
            self.assertFalse(main.get("py_state_keys"), (name, main.get("py_state_keys")))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
