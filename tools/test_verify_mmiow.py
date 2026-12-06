# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's comparison of MMIO stores against the calls, mmiow
(evidence/verifier-audit-01, class K; section-mmiow.md).

mmiow.py has no imports, so it is loaded by path here without touching sys.path; the store hook
runs on a real Unicorn RV32 CPU in a child process (uv); verify.py's wiring is checked by the
committed mutant evidence.

- A store is recorded as (calls so far, address, size, value masked to its width).
- on_call() advances the ordinal, so the same store before and after a call differs.
- difference() reports nothing for equal lists, the first difference otherwise, and a missing
  or extra store.
- The opt-out table starts empty; an entry needs a written reason.
- K3, K4 and K5 survive on main (results/mmiow/*-main.json) and fail in both modes with an
  mmiow diagnostic on this verifier, with the unmutated copies accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "unicorn==2.1.4"]
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/mmiow"


def load():
    spec = importlib.util.spec_from_file_location("mmiow_under_test", RV / "mmiow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeUc:
    UC_HOOK_MEM_WRITE = 99


class FakeCpu:
    def __init__(self):
        self.hooks = []

    def hook_add(self, kind, fn, begin, end):
        self.hooks.append((kind, begin, end))


class Stores(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def tracker(self):
        cpu = FakeCpu()
        return self.m.Tracker(cpu, FakeUc), cpu

    def test_hook_window(self):
        _, cpu = self.tracker()
        self.assertEqual(cpu.hooks, [(99, self.m.PERIPH_LO, self.m.PERIPH_HI)])

    def test_record_and_ordinal(self):
        t, _ = self.tracker()
        t.on_write(None, None, 0x60042000, 4, 0x1_0000_0010, None)
        t.on_call()
        t.on_write(None, None, 0x600c0020, 1, 0x1ff, None)
        self.assertEqual(t.stores, [(0, 0x60042000, 4, 0x10), (1, 0x600c0020, 1, 0xff)])
        t.reset()
        self.assertEqual((t.stores, t.calls), ([], 0))

    def test_store_across_a_call_differs(self):
        a, _ = self.tracker()
        b, _ = self.tracker()
        a.on_write(None, None, 0x60042000, 4, 0, None)
        a.on_call()
        b.on_call()
        b.on_write(None, None, 0x60042000, 4, 0, None)
        d = self.m.difference(a.stores, b.stores)
        self.assertEqual((d["retail"][0], d["candidate"][0]), (0, 1))

    def test_differences(self):
        s = [(0, 0x60042000, 4, 0x10)]
        self.assertIsNone(self.m.difference(s, list(s)))
        self.assertEqual(self.m.difference(s, [(0, 0x60042000, 4, 0x0)])["position"], 0)
        extra = self.m.difference(s, s + [(0, 0x60042000, 4, 0)])
        self.assertEqual((extra["position"], extra["retail"], extra["candidate_stores"]), (1, None, 2))

    def test_exemptions(self):
        self.assertEqual(self.m.MMIOW_EXEMPT, {})
        self.assertIsNone(self.m.exempt_reason("anything"))
        for bad in ("", "   ", 3):
            self.m.MMIOW_EXEMPT["probe"] = bad
            with self.assertRaises(ValueError):
                self.m.exempt_reason("probe")


HOOK = r"""
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("mmiow_child", Path(sys.argv[1]) / "mmiow.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import unicorn as uc
from unicorn import riscv_const as rv
cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
cpu.mem_map(0x10000, 0x1000)
cpu.mem_map(0x60042000, 0x1000)
cpu.mem_map(0x400000, 0x1000)
cpu.mem_write(0x60042000, b"\x55" * 16)       # harness fill: not recorded
t = m.Tracker(cpu, uc)
code = b"".join(x.to_bytes(4, "little") for x in (
    0x00b52023,   # sw a1,0(a0)    MMIO
    0x00c50223,   # sb a2,4(a0)    MMIO
    0x00b62023))  # sw a1,0(a2)?   not MMIO: a2 points at RAM below
cpu.mem_write(0x10000, code)
cpu.reg_write(rv.UC_RISCV_REG_A0, 0x60042000)
cpu.reg_write(rv.UC_RISCV_REG_A1, 0x80000010)
cpu.reg_write(rv.UC_RISCV_REG_A2, 0x400000)
cpu.emu_start(0x10000, 0x1000c)
print(json.dumps([[c, hex(a), s, hex(v)] for c, a, s, v in t.stores]))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class UnicornHook(unittest.TestCase):
    def test_emulated_stores_only_in_the_window(self):
        p = subprocess.run([*UV, "python", "-B", "-c", HOOK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]),
                         [[0, "0x60042000", 4, "0x80000010"], [0, "0x60042004", 1, "0x0"]])


class ClassKEvidence(unittest.TestCase):
    def test_k3_k4_k5_survive_main_and_fail_here(self):
        for name in ("K3-r_rf_sleep_hack-spurious-pulse", "K4-r_rwip_wakeup-clear-after-timer",
                     "K5-r_rwip_wakeup-clear-across-call"):
            main = json.loads((EVIDENCE / f"{name}-main.json").read_text())
            here = json.loads((EVIDENCE / f"{name}.json").read_text())
            for mode in ("normal", "strict"):
                self.assertEqual(main[mode]["outcome"], "accepted", (name, mode, "main"))
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (name, mode))
                self.assertIn("mmiow", here[mode]["diagnostic"], (name, mode))
            self.assertEqual(here["baseline"]["outcome"], "accepted", name)

    def test_k5_differs_only_in_the_call_ordinal(self):
        here = json.loads((EVIDENCE / "K5-r_rwip_wakeup-clear-across-call.json").read_text())
        d = here["normal"]["diagnostic"]["mmiow"]
        self.assertEqual(d["retail"][1:], d["candidate"][1:])
        self.assertNotEqual(d["retail"][0], d["candidate"][0])


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
