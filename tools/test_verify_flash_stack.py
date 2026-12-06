# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify_btdm_flash.py compares the caller's frame (verifier-audit-02/flash-stack).

The stack mapping STACK..STACK+0x4000 was never compared, so a body that stores into the
caller's frame through a pointer argument (a stack address a searched case may pass:
btdm_flash_search.py counts the stack mapping as a pointer target) was unchecked there. Like
verify.py's widemem, the flash verifier now compares [INITIAL_SP + 4 * stack args,
STACK + 0x4000) and leaves out the body's own frame below INITIAL_SP and the incoming
stack-argument slots (the callee's under the psABI).

Each test runs a hand-assembled "retail" and "candidate" body through FlashMachine.run() on a
real Unicorn cpu (the machine is set up without an ELF; run() writes all fixture memory itself).
test_caller_frame_store_differs fails on main's verifier: both observations are equal there.

    uv run --with unicorn==2.1.4 --with pyelftools==0.32 python3 -B -m unittest tools/test_verify_flash_stack.py
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "oracle/rv32"


def _load():
    saved = list(sys.path)
    sys.path.insert(0, str(HERE))
    try:
        spec = importlib.util.spec_from_file_location("vbf_stack_test", HERE / "verify_btdm_flash.py")
        vbf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vbf)
    finally:
        sys.path[:] = saved
    return vbf


# RV32I encodings (no compressed forms needed).
def sw(rs2, offset, rs1):
    imm = offset & 0xfff
    return ((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (2 << 12) | ((imm & 0x1f) << 7) | 0x23


def addi(rd, rs1, imm):
    return ((imm & 0xfff) << 20) | (rs1 << 15) | (rd << 7) | 0x13


RET = 0x00008067  # jalr x0, 0(ra)
SP, A0, A1, A2 = 2, 10, 11, 12


class FlashCallerFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import unicorn  # noqa: F401
            import elftools  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("needs unicorn and pyelftools (uv run --with ...)")
        cls.vbf = _load()

    def machine(self, words):
        """A FlashMachine whose body is `words`, mapped as FlashMachine.__init__ maps memory."""
        vbf = self.vbf
        uc = vbf.uc
        m = vbf.FlashMachine.__new__(vbf.FlashMachine)
        m.fn, m.altfill = "synthetic_flash_stack_body", False
        m.cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        rw = uc.UC_PROT_READ | uc.UC_PROT_WRITE
        m.cpu.mem_map(vbf.CODE, 0x20000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        m.cpu.mem_map(vbf.CB_BASE, 0x10000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        for base, size in ((vbf.STACK, 0x4000), (vbf.ARENA, 0x60000), (0x3fca0000, 0x60000),
                           (0x3f600000, 0x4000), (0x60000000, 0x44000), (0x600c0000, 0x4000)):
            m.cpu.mem_map(base, size, rw)
        for page in vbf.fx.MMIO_PAGES:
            m.cpu.mem_map(page, 0x1000, rw)
        m.entry = vbf.CODE + 0x100
        m.size = 4 * len(words)
        m.cpu.mem_write(m.entry, b"".join(w.to_bytes(4, "little") for w in words))
        m.band_calls, m.init_secs, m.symbols = [], [], {}
        return m

    def pair(self, retail, candidate, args):
        vbf = self.vbf
        mem = bytes(vbf.ARENA_BYTES)
        return (self.machine(retail).run(args, mem, 0, True), self.machine(candidate).run(args, mem, 0, True))

    def test_caller_frame_store_differs(self):
        """The body stores through a0 into the caller's frame; the candidate stores another value."""
        vbf = self.vbf
        target = vbf.INITIAL_SP + 0x100
        args = (target, 0x11111111, 0x22222222, 0, 0, 0, 0, 0)
        rr, cr = self.pair([sw(A1, 0, A0), RET], [sw(A2, 0, A0), RET], args)
        self.assertEqual(rr[:5], cr[:5])  # return, registers, arena, calls and MMIO agree
        self.assertNotEqual(rr[5], cr[5], "a store into the caller's frame went unchecked")
        self.assertEqual(vbf.wide_diff(rr[5], cr[5]), target)

    def test_caller_frame_missing_store(self):
        """Retail stores into the caller's frame, the candidate does not."""
        vbf = self.vbf
        args = (vbf.STACK + 0x3ffc, 0x11111111, 0, 0, 0, 0, 0, 0)
        rr, cr = self.pair([sw(A1, 0, A0), RET], [RET], args)
        self.assertEqual(vbf.wide_diff(rr[5], cr[5]), vbf.STACK + 0x3ffc)

    def test_same_caller_frame_store_matches(self):
        vbf = self.vbf
        args = (vbf.INITIAL_SP + 0x40, 0x11111111, 0, 0, 0, 0, 0, 0)
        rr, cr = self.pair([sw(A1, 0, A0), RET], [sw(A1, 0, A0), RET], args)
        self.assertEqual(rr, cr)

    def test_own_frame_not_compared(self):
        """Stores into the body's own frame (below INITIAL_SP) are dead after the return."""
        frame = [addi(SP, SP, -16), sw(A1, 12, SP), addi(SP, SP, 16), RET]
        other = [addi(SP, SP, -32), sw(A2, 4, SP), sw(A2, 28, SP), addi(SP, SP, 32), RET]
        rr, cr = self.pair(frame, other, (0, 0x11111111, 0x22222222, 0, 0, 0, 0, 0))
        self.assertEqual(rr, cr)

    def test_stack_argument_slots_not_compared(self):
        """The incoming stack-argument slots belong to the callee (psABI), which may reuse them,
        but the word above them is the caller's."""
        vbf = self.vbf
        args = (0, 0x11111111, 0x22222222, 0, 0, 0, 0, 0, 0xaaaa, 0xbbbb)  # two stack arguments
        rr, cr = self.pair([sw(A1, 0, SP), sw(A1, 4, SP), RET], [sw(A2, 0, SP), RET], args)
        self.assertEqual(rr, cr)
        rr, cr = self.pair([sw(A1, 8, SP), RET], [sw(A2, 8, SP), RET], args)
        self.assertEqual(vbf.wide_diff(rr[5], cr[5]), vbf.INITIAL_SP + 8)

    def test_caller_frame_compared_in_narrow_mode(self):
        """C3_BTDM_WIDE=0 (measurement only) still compares the caller's frame."""
        vbf = self.vbf
        saved = vbf.WIDE
        vbf.WIDE = False
        try:
            args = (vbf.INITIAL_SP + 0x100, 0x11111111, 0x22222222, 0, 0, 0, 0, 0)
            rr, cr = self.pair([sw(A1, 0, A0), RET], [sw(A2, 0, A0), RET], args)
            self.assertEqual(len(rr[5]), 1)
            self.assertEqual(vbf.wide_diff(rr[5], cr[5]), vbf.INITIAL_SP + 0x100)
        finally:
            vbf.WIDE = saved


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
