# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM g_phyFuns slot models of the wave43/wave44 libphy fixtures (phy-clamp family audit).

Slot 40 (rom_get_data_sat), slot 256 (rom_abs_temp), slot 272 (rom_set_chan_cal_interp) and
libphy get_iq_value are computed from the call's arguments; slots 428, 440, 464 and 336 map the
stub's value into the ROM routine's result range.  Each applies to every target and wins over a
RET_MAP constant or a phy_hooks RET entry (observe).  Controls: the constants the review-84 cases
used are values the clamp cannot return, and with a model disabled the constant goes through."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
from pathlib import Path
import shutil
import struct
import subprocess
import unittest
from unittest import mock

import syspath_guard

with syspath_guard.rv32_capacity():
    try:
        import wave43_callbacks as w43
        import wave44_callbacks as w44
        from unicorn import riscv_const as rv
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

ARENA = 0x400000


class FakeCpu:
    """Registers and a sparse byte memory (zero elsewhere): enough for handle()/observe()."""

    def __init__(self):
        self.regs, self.mem = {}, {}

    def reg_read(self, r):
        return self.regs.get(r, 0)

    def reg_write(self, r, v):
        self.regs[r] = v & 0xFFFFFFFF

    def mem_read(self, addr, n):
        return bytearray(self.mem.get(addr + i, 0) for i in range(n))

    def mem_write(self, addr, data):
        for i, b in enumerate(bytes(data)):
            self.mem[addr + i] = b


class Machine:
    def __init__(self, name):
        self.name, self.band_calls = name, []


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (UnderUv runs these with it)")
class SlotModels(unittest.TestCase):
    def call(self, mod, callback, args, ret, target="get_power_atten"):
        cpu = FakeCpu()
        for i, a in enumerate(args):
            cpu.reg_write(getattr(rv, f"UC_RISCV_REG_A{i}"), a)
        cpu.mem_write(mod.RET_MAP[callback], struct.pack("<I", ret & 0xFFFFFFFF))
        mod.observe(Machine(target), callback, ARENA, cpu, rv)
        return cpu, cpu.reg_read(rv.UC_RISCV_REG_A0)

    def test_clamp(self):
        s = lambda v: v & 0xFFFFFFFF
        self.assertEqual(w43.slot40_clamp(5, 10, 0), 5)
        self.assertEqual(w43.slot40_clamp(12, 10, 0), 10)
        self.assertEqual(w43.slot40_clamp(s(-3), 10, 0), 0)
        self.assertEqual(w43.slot40_clamp(s(-30), 20, s(-20)), s(-20))   # signed compare
        for mod in (w43, w44):
            # every target, whatever the RET_MAP constant (review 84: 0xfff0 with the cap in [0, 511])
            self.assertEqual(self.call(mod, "phyfun_slot_40", (300, 511, 0), 0xfff0)[1], 300)
            self.assertEqual(self.call(mod, "phyfun_slot_40", (900, 511, 0), 0x105)[1], 511)
            # control: with the model disabled the impossible constant goes through
            with mock.patch.object(mod, "slot40_clamp", lambda a0, a1, a2: 0xfff0):
                self.assertEqual(self.call(mod, "phyfun_slot_40", (300, 511, 0), 0xfff0)[1], 0xfff0)

    def test_abs(self):
        for mod in (w43, w44):
            self.assertEqual(self.call(mod, "phyfun_slot_256", (0xFFFFFFF6,), 77, target="txiq_cover")[1], 10)
            self.assertEqual(self.call(mod, "phyfun_slot_256", (0x80000000,), 1)[1], 0x80000000)  # wraps as ROM

    def test_chan_cal_interp(self):
        cpu = FakeCpu()
        t = ARENA + 0x100
        cpu.mem_write(t, bytes([0, 10, 20]))
        self.assertEqual([w43.chan_cal_interp(cpu, t, c) for c in (1, 6, 8, 11, 12, 14)], [0, 10, 14, 20, 20, 20])
        cpu.mem_write(t, bytes([0, 0xF9, 0]))           # t1 = -7: (-7 * 2) / 5 truncates to -2, not -3
        self.assertEqual(w43.chan_cal_interp(cpu, t, 3), (-2) & 0xFFFFFFFF)
        cpu.mem_write(t, bytes([0x80, 0x7F, 0]))         # -128 .. 127 stays a sign-extended byte
        self.assertEqual(w43.chan_cal_interp(cpu, t, 6), 127)
        self.assertEqual(w43.chan_cal_interp(cpu, t, 0), 0)  # chan 0: c = 255 > 10 -> t2
        self.assertIsNone(w43.chan_cal_interp(cpu, 0x10, 1))  # outside fixture RAM: left alone

    def test_ranges(self):
        for mod in (w43, w44):
            self.assertEqual(self.call(mod, "phyfun_slot_428", (0x66, 0, 9), 0x7FD)[1], 0xFD)
            self.assertEqual(self.call(mod, "phyfun_slot_428", (0x66, 0, 9), 0x3C)[1], 0x3C)  # in range: unchanged
            self.assertEqual(self.call(mod, "phyfun_slot_440", (0x66, 0, 9, 7, 4), 0x10FC)[1], 0xC)
            self.assertEqual(self.call(mod, "phyfun_slot_440", (0x66, 0, 9, 7, 0), 0x41)[1], 0x41)
            self.assertEqual(self.call(mod, "phyfun_slot_464", (1, 2), 0xFFFFF636)[1], 0x36)
            self.assertEqual(self.call(mod, "phyfun_slot_464", (1, 2), 0x1B4)[1], 0x1B4)
            self.assertEqual(self.call(mod, "phyfun_slot_336", (0,), 0xFFFFF716)[1], 0xF716)

    def test_iq_value(self):
        out = ARENA + 0x200
        word = (0x1D << 6) | 0x21        # 5-bit field 0x1d = -3, 6-bit field 0x1d = 29; Q 0x21 = -31
        for mod in (w43, w44):
            cpu, _ = self.call(mod, "get_iq_value", (out, word, 0), 0)
            self.assertEqual(bytes(cpu.mem_read(out, 2)), bytes([(-3) & 0xFF, (-31) & 0xFF]))
            cpu, _ = self.call(mod, "get_iq_value", (out, word, 1), 0)
            self.assertEqual(bytes(cpu.mem_read(out, 2)), bytes([29, (-31) & 0xFF]))


class UnderUv(unittest.TestCase):
    def test_models_with_pinned_unicorn(self):
        if HAVE_UNICORN:
            self.skipTest("unicorn importable: SlotModels ran directly")
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_phy_slot_models.SlotModels"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        for n in [n for n in dir(SlotModels) if n.startswith("test_")]:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            self.assertTrue(line.endswith(" ok"), (n, line))


if __name__ == "__main__":
    unittest.main()
