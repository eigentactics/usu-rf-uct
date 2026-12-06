# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Observer arity sweep (#1273): wave25 records net80211_hostap_input_cb with a4.

ampdu_dispatch (ieee80211_ht.o) tail-calls net80211_funcs->[132] (hostap_input, five
arguments: callee reads a0..a4; baseline hostap_input.c takes five) with a4 = its own a0.
The observer recorded only a0..a3, so a C caller passing four arguments matched retail. The
raised observer records a4: such a caller differs from retail. Main's observer (4b71bfb7, the
sweep's base) is loaded from Git and shown NOT to catch it, so the test fails if the raise is
undone. Evidence: evidence/verifier-audit-02/arity/README.md.
"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
RV = HERE / "rv32-capacity"
BASE = "4b71bfb7"
PATH = "oracle/rv32/wave25_callbacks.py"


class Rv:
    UC_RISCV_REG_A0, UC_RISCV_REG_A1, UC_RISCV_REG_A2, UC_RISCV_REG_A3 = 11, 12, 13, 14
    UC_RISCV_REG_A4, UC_RISCV_REG_A5, UC_RISCV_REG_A6, UC_RISCV_REG_A7 = 15, 16, 17, 18


class Cpu:
    def __init__(self, regs):
        self.regs = {Rv.UC_RISCV_REG_A0 + k: v for k, v in enumerate(regs)}

    def reg_read(self, r):
        return self.regs.get(r, 0)

    def reg_write(self, r, v):
        self.regs[r] = v

    def mem_read(self, a, n):
        return bytearray(n)

    def mem_write(self, a, b):
        pass


class Machine:
    def __init__(self):
        self.band_calls = []
        self.name = "ampdu_dispatch"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record(mod, regs):
    m = Machine()
    mod.observe(m, "net80211_hostap_input_cb", 0x400000, Cpu(regs), Rv)
    return m.band_calls


# Retail: (ni->vap's ic? a0, ebuf a1, 0, 0, ni a4); the four-argument C leaves a4 holding
# whatever it last computed (here the net80211_funcs table word), as the pre-fix C did.
RETAIL = [0x401400, 0x401100, 0, 0, 0x401000, 0x2a840, 0, 0]
FOUR_ARG = [0x401400, 0x401100, 0, 0, 0x2a840, 0x2a840, 0, 0]


class HostapInputArity(unittest.TestCase):
    def test_raised_observer_catches_four_argument_caller(self):
        sys.path.insert(0, str(RV))
        try:
            raised = load(RV / "wave25_callbacks.py", "w25_raised")
        finally:
            sys.path.remove(str(RV))
        self.assertEqual(record(raised, RETAIL), [("net80211_hostap_input_cb", *RETAIL[:5])])
        self.assertNotEqual(record(raised, RETAIL), record(raised, FOUR_ARG))

    def test_main_observer_misses_it(self):
        try:
            text = subprocess.run(["git", "show", f"{BASE}:{PATH}"], cwd=HERE, capture_output=True,
                                  text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("no Git history here (a testq slot copy)")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "wave25_callbacks_main.py"
            p.write_text(text)
            main = load(p, "w25_main")
        self.assertEqual(record(main, RETAIL), [("net80211_hostap_input_cb", *RETAIL[:4])])
        self.assertEqual(record(main, RETAIL), record(main, FOUR_ARG))


if __name__ == "__main__":
    unittest.main()
