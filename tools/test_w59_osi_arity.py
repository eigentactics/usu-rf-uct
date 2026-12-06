# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave59_callbacks records an OSI slot call with only the parameters bt.c declares for it.

observe() records ARITY.get(name, 2) registers. An OSI slot whose struct osi_funcs_t member
declares fewer than two parameters used to record a dead a1 (r_rwip_sleep: osi_slot_148 is
_btdm_sleep_check_duration(int32_t *), and retail's a1 is leftover `lui` junk). The arity now
comes from btdm_live_args.osi_slots() (rulings #1167, #1174): lowered to the declared count,
never raised, variadic slots untouched.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
RV = HERE / "rv32-capacity"
UV = ["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python3", "-B", "-c"]

SCRIPT = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import wave59_callbacks as W
from unicorn import riscv_const as rv

class Cpu:
    def __init__(self, regs):
        self.regs = regs
    def reg_read(self, r):
        return self.regs.get(r, 0)
    def reg_write(self, r, v):
        self.regs[r] = v
    def mem_write(self, a, b):
        pass
    def mem_read(self, a, n):
        return bytearray(n)

class Machine:
    def __init__(self):
        self.band_calls = []
        self.ret_by_cb = None
        self._ret_idx = {}

def record(name):
    m = Machine()
    regs = {rv.UC_RISCV_REG_A0: 0x123, rv.UC_RISCV_REG_A1: 0x8000000, rv.UC_RISCV_REG_A2: 0x77,
            rv.UC_RISCV_REG_A3: 0x66, rv.UC_RISCV_REG_A4: 0x55, rv.UC_RISCV_REG_A5: 0x44}
    W.observe(m, name, 0x400000, Cpu(regs), rv)
    return list(m.band_calls[0])

print(json.dumps(dict(
    arity={k: W.ARITY.get(k, 2) for k in W.OSI_DECLARED},
    declared=W.OSI_DECLARED, variadic=sorted(W.OSI_VARIADIC), call_arity=sorted(W.CALL_ARITY),
    rec148=record("osi_slot_148"), rec156=record("osi_slot_156"), rec112=record("osi_slot_112"))))
'''


@unittest.skipUnless(shutil.which("uv"), "needs uv (unicorn)")
class OsiArity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(UV + [SCRIPT, str(RV)], capture_output=True, text=True, timeout=600, check=True).stdout
        cls.r = json.loads(out.strip().splitlines()[-1])

    def test_sleep_check_records_only_its_pointer_argument(self):
        # _btdm_sleep_check_duration(int32_t *slot_cnt): one parameter, so a1 is not recorded.
        self.assertEqual(self.r["arity"]["osi_slot_148"], 1)
        self.assertEqual(self.r["rec148"], ["osi_slot_148", 0x123])

    def test_void_slot_records_no_registers(self):
        # _btdm_sleep_enter_phase2(void)
        self.assertEqual(self.r["rec156"], ["osi_slot_156"])

    def test_two_parameter_slot_unchanged(self):
        self.assertEqual(self.r["declared"]["osi_slot_112"], 2)
        self.assertEqual(self.r["rec112"], ["osi_slot_112", 0x123, 0x8000000])

    def test_every_lowered_slot_equals_its_declaration(self):
        # A parser regression in osi_slots() must fail here, not silently change what is compared.
        for slot, n in self.r["declared"].items():
            if n < 2 and slot not in self.r["variadic"] and slot not in self.r["call_arity"]:
                self.assertEqual(self.r["arity"][slot], n, slot)
            else:
                self.assertGreaterEqual(self.r["arity"][slot], min(n, 2), slot)

    def test_no_variadic_slot_is_lowered(self):
        for slot in self.r["variadic"]:
            self.assertGreaterEqual(self.r["arity"][slot], 2, slot)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
