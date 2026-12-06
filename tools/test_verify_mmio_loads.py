# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's MMIO load-trace comparison (evidence/verifier-tighten-01).

verify.py is loaded by path in a child process (its sibling modules resolve the way they do
when it runs as a script); this test process never puts oracle/rv32 on sys.path.

- mmio_load_difference reports nothing for equal traces and the first differing load
  otherwise, including a trace that is a prefix of the other.
- The exemption table is opt-out: every entry needs a written reason and ranges inside the
  MMIO window; a body without an entry masks nothing.
- The E1 mutant's result (wrong register read) is a behavior_failure in both modes on the
  committed evidence, and the unmutated copy is accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4"]

CHILD = r"""
import importlib.util, json, sys
from pathlib import Path
here = Path(sys.argv[1])
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("verify_rv32_mmio", here / "verify.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
out = {}
a = [(0x6003100c, 4, 0), (0x60031010, 4, 7)]
out["equal"] = v.mmio_load_difference(a, list(a))
out["addr"] = v.mmio_load_difference(a, [(0x60031008, 4, 0), (0x60031010, 4, 7)])
out["width"] = v.mmio_load_difference(a, [(0x6003100c, 1, 0), (0x60031010, 4, 7)])
out["value"] = v.mmio_load_difference(a, [(0x6003100c, 4, 0), (0x60031010, 4, 8)])
out["order"] = v.mmio_load_difference(a, a[::-1])
out["prefix"] = v.mmio_load_difference(a, a[:1])
# Records carry the call ordinal first (verifier-audit-02 R5): the same load after one more call differs.
b = [(1, 0x60031020, 4, 0), (2, 0x60031024, 4, 5)]
out["ord_equal"] = v.mmio_load_difference(b, list(b))
out["ord_moved"] = v.mmio_load_difference(b, [(2, 0x60031020, 4, 0), (2, 0x60031024, 4, 5)])
out["table"] = {k: [r, [[hex(lo), hex(hi)] for lo, hi in rs]] for k, (r, rs) in v.MMIO_LOAD_EXEMPT.items()}
for k in v.MMIO_LOAD_EXEMPT:
    v.mmio_load_exempt_ranges(k)
out["none"] = list(v.mmio_load_exempt_ranges("no_such_body"))
errors = []
for entry in [("", ((0x60000000, 0x60000003),)), ("why", ()), ("why", ((0x3fc80000, 0x3fc80003),))]:
    v.MMIO_LOAD_EXEMPT["probe"] = entry
    try:
        v.mmio_load_exempt_ranges("probe")
        errors.append(None)
    except ValueError as exc:
        errors.append(str(exc))
out["errors"] = errors
print(json.dumps(out))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class MmioLoadTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHILD, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_call_ordinal(self):
        self.assertIsNone(self.out["ord_equal"])
        d = self.out["ord_moved"]
        self.assertEqual((d["position"], d["retail"][0], d["candidate"][0]), (0, 1, 2))

    def test_r5_fails_both_modes_and_survives_main(self):
        base = ROOT / "evidence/verifier-audit-02/results-r5"
        here = json.loads((base / "R5-r_rwip_time_get.json").read_text())
        main = json.loads((base / "R5-r_rwip_time_get-main.json").read_text())
        for mode in ("normal", "strict"):
            self.assertEqual(main[mode]["outcome"], "accepted", mode)
            self.assertEqual(here[mode]["outcome"], "behavior_failure", mode)
            self.assertIn("mmio_loads", here[mode]["diagnostic"], mode)

    def test_equal_traces_pass(self):
        self.assertIsNone(self.out["equal"])

    def test_each_field_and_order_is_compared(self):
        self.assertEqual(self.out["addr"]["retail"], ["0x6003100c", 4, "0x0"])
        self.assertEqual(self.out["addr"]["candidate"], ["0x60031008", 4, "0x0"])
        self.assertEqual(self.out["width"]["candidate"][1], 1)
        self.assertEqual(self.out["value"]["position"], 1)
        self.assertEqual(self.out["order"]["position"], 0)

    def test_missing_load_is_a_difference(self):
        d = self.out["prefix"]
        self.assertEqual((d["position"], d["retail_loads"], d["candidate_loads"], d["candidate"]), (1, 2, 1, None))

    def test_exemptions_need_reason_and_mmio_ranges(self):
        self.assertEqual(self.out["none"], [])
        self.assertTrue(all(e and "MMIO_LOAD_EXEMPT" in e for e in self.out["errors"]), self.out["errors"])
        for name, (reason, ranges) in self.out["table"].items():
            self.assertTrue(reason.strip(), name)
            self.assertTrue(ranges, name)


class E1Evidence(unittest.TestCase):
    def test_e1_fails_both_modes_and_unmutated_passes(self):
        r = json.loads((ROOT / "evidence/verifier-tighten-01/results/E1-after.json").read_text())
        self.assertEqual(r["baseline"]["outcome"], "accepted")
        for mode in ("normal", "strict"):
            self.assertEqual(r[mode]["outcome"], "behavior_failure", mode)
            self.assertIn("mmio_loads", r[mode]["diagnostic"], mode)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
