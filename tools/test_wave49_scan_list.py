# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bodies that run the real sc_cmp_bssid_crc (wave49_callbacks.KEEP_REAL) see only scan lists
sc_add_bss builds (C3 snowball 07, coordinator approval 2026-12-19): in every case, the list from
pAPListHead is walkable and buildable (targets._w49_scan_list_problem finds nothing), and every case
whose list targets._w49_scan_list_domain emptied says so (LIST_REPAIRED, "list repaired: ..."), so
no repair is silent. No other body is repaired."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"

SCAN = r"""
import sys, json, importlib.util
from pathlib import Path
sys.path.insert(0, sys.argv[1])
_spec = importlib.util.spec_from_file_location("rv32_verify", Path(sys.argv[1]) / "verify.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
import targets as T, wave49_callbacks as w49
A = V.shared.ARENA
walkers = sorted(n for n, cbs in w49.KEEP_REAL.items() if "sc_cmp_bssid_crc" in cbs)
out = {"walkers": walkers, "cases": {}, "problems": [], "repaired": {}, "unmarked": [], "other": []}
for name in walkers:
    n = 0
    for i, (args, mem) in enumerate(T.cases(name, A, V.NVS, V.IC, V.case)):
        n += 1
        why = T._w49_scan_list_problem(bytes(mem), A)
        if why:
            out["problems"].append([name, i, why])
        mark = getattr(mem, T.LIST_REPAIRED, None)
        if mark:
            if not mark.startswith("list repaired: "):
                out["unmarked"].append([name, i, mark])
            out["repaired"][name] = out["repaired"].get(name, 0) + 1
    out["cases"][name] = n
for name in ("sc_get_ssid_passwd", "sc_cmp_bssid_crc", "KISS_Deal_with_ht20"):
    for i, (args, mem) in enumerate(T.cases(name, A, V.NVS, V.IC, V.case)):
        if getattr(mem, T.LIST_REPAIRED, None):
            out["other"].append([name, i])
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv") and (RV / "calleeargs_live.json").is_file(),
                     "needs uv and the generated oracle tables")
class ScanLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", SCAN, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.scan = json.loads(p.stdout.strip().splitlines()[-1])

    def test_walkers(self):
        self.assertEqual(self.scan["walkers"], ["sc_recv_completed"])
        self.assertGreater(self.scan["cases"]["sc_recv_completed"], 50)

    def test_every_list_is_buildable(self):
        self.assertEqual(self.scan["problems"], [])

    def test_repairs_are_marked(self):
        self.assertEqual(self.scan["unmarked"], [])
        self.assertGreater(self.scan["repaired"].get("sc_recv_completed", 0), 0)

    def test_only_walkers_are_repaired(self):
        self.assertEqual(self.scan["other"], [])


_needs.apply(globals())
