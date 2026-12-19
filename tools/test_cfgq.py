# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py: CFG predecessors include straight-line
fall-through (the 2026-12-19 helper bug dropped them), and an indirect jump is reported. Assembles
a small object here; skipped without the RISC-V toolchain."""
import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "cfgq", ROOT / "evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py")
Q = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Q)

ASM = """
    .option norvc
    .section .text.f,"ax",@progbits
    .globl f
    .type f,@function
f:                      # 0x0
    li   a0, 1          # 0x0
    beqz a1, 1f         # 0x4: branches to 0xc, falls through to 0x8
    li   a0, 2          # 0x8: straight-line into 0xc
1:  addi a0, a0, 1      # 0xc: predecessors 0x4 (taken) and 0x8 (fall-through)
    ret                 # 0x10
    .size f, .-f

    .section .text.g,"ax",@progbits
    .globl g
    .type g,@function
g:
    jr   a1             # 0x0: indirect jump
    li   a0, 3          # 0x4
    ret                 # 0x8
    .size g, .-g
"""


@unittest.skipUnless(shutil.which("riscv32-esp-elf-as") and shutil.which("riscv32-esp-elf-objdump"),
                     "needs the RISC-V toolchain")
class CfgQuery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "t.S").write_text(ASM)
        cls.obj = str(d / "t.o")
        subprocess.run(["riscv32-esp-elf-as", "-march=rv32imc", str(d / "t.S"), "-o", cls.obj], check=True)
        cls.rd = Q.load_rd()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_fall_through_predecessor_is_reported(self):
        self.assertEqual(Q.preds(self.rd, self.obj, "f", 0xc), ["0x4", "0x8"])

    def test_branch_fall_through_successor(self):
        self.assertEqual(Q.preds(self.rd, self.obj, "f", 0x8), ["0x4"])

    def test_exit_is_no_predecessor(self):
        self.assertEqual(Q.preds(self.rd, self.obj, "f", 0x14), [])

    def test_indirect_jump_is_reported(self):
        self.assertIn("INDIRECT@0x0", Q.preds(self.rd, self.obj, "g", 0x4))

    def test_avoid_dominator(self):
        # every path to 0xc passes 0x0; 0x8 does not dominate 0xc (0x4 branches round it)
        self.assertEqual(Q.reachable_avoiding(self.rd, self.obj, "f", 0x0, 0xc), (False, False))
        self.assertEqual(Q.reachable_avoiding(self.rd, self.obj, "f", 0x8, 0xc), (True, False))

    def test_avoid_reports_indirect(self):
        self.assertEqual(Q.reachable_avoiding(self.rd, self.obj, "g", 0x8, 0x4), (False, True))

    def test_reaching_definitions(self):
        defs = Q.reaching(self.rd, self.obj, "f", 0xc, "a0")
        self.assertEqual(sorted(d[1] for d in defs), ["0x0", "0x8"])


if __name__ == "__main__":
    unittest.main()
