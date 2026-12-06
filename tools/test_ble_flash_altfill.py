# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BLE-mesh/flash varied-fill port checks (blemesh-flash-altfill-01)."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
EVIDENCE = ROOT / "evidence/blemesh-flash-altfill-01/focused.json"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHILD = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path(sys.argv[1]); sys.path.insert(0, str(here))
def load(name):
    spec = importlib.util.spec_from_file_location(name, here / (name + ".py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
mesh, flash = load("verify_ble_mesh"), load("verify_btdm_flash")
out = {"mesh_table": dict(mesh.ALTFILL_EXEMPT), "flash_table": dict(flash.ALTFILL_EXEMPT)}
mesh.ALTFILL_EXEMPT["body"] = "short"
try: mesh.altfill_exempt("body")
except ValueError as exc: out["mesh_short"] = str(exc)
flash.ALTFILL_EXEMPT["no_such_body"] = "a sufficiently long written explanation"
try: flash.altfill_exempt("no_such_body")
except ValueError as exc: out["flash_unknown"] = str(exc)
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class Exemptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python3", "-B", "-c", CHILD, str(RV)], cwd=ROOT,
                           capture_output=True, text=True)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_tables_start_empty_and_entries_are_validated(self):
        self.assertEqual(self.out["mesh_table"], {})
        self.assertEqual(self.out["flash_table"], {})
        self.assertIn("written reason", self.out["mesh_short"])
        self.assertIn("not a flash target", self.out["flash_unknown"])


class FocusedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(EVIDENCE.read_text())

    def test_current_sources_pass_with_varied_cases(self):
        for name in ("mesh_current", "flash_current"):
            row = self.data[name]
            self.assertEqual(row["outcome"], "accepted")
            self.assertGreater(row["altfill"]["cases"], 0)
            self.assertEqual(row["altfill"]["skipped"], [])

    def test_period_four_mutants_fail_only_in_added_pass(self):
        for name in ("mesh_mutant_std", "mesh_mutant_lc", "flash_mutant"):
            row = self.data[name]
            self.assertEqual(row["outcome"], "behavior_failure")
            self.assertTrue(row["altfill_failure"])
            self.assertTrue(row["diagnostic"].startswith("altfill "))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
