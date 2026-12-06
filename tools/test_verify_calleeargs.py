# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's comparison of the argument registers each callee provably reads, calleeargs
(evidence/verifier-audit-01, class B; section-calleeargs.md).

calleeargs.py has no imports beyond re, so it is loaded by path here without touching sys.path.

- fold() maps compiler-generated name parts to a stable class.
- normalise(): stack -> "SP"; inside an allocated section -> the smallest covering symbol
  (+offset), folded; no symbol -> "IMG"; elsewhere -> the value. Counts symbol/folded/img.
- capture() records (ordinal, label, regs, values) for table callees only; every tuple record
  but "mmio_w" advances the ordinal.
- The opt-out table starts empty; an entry needs a written reason.
- calleeargs_live.json equals a fresh generation (needs the IDF toolchain and the archives).
- B1 survives on main and fails both modes here with a calleeargs diagnostic.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/calleeargs"


def load():
    spec = importlib.util.spec_from_file_location("calleeargs_under_test", RV / "calleeargs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeImage:
    """Stands in for calleeargs.Image without an ELF."""

    def __init__(self, module, code, symbols, rodata=()):
        self.m = module
        self.code, self.rodata, self.symbols = code, list(rodata), sorted(symbols)

    def normalise(self, value, counts, read=None):
        return self.m.Image.normalise(self, value, counts, read)


class FakeRv:
    UC_RISCV_REG_A0 = 10


class FakeCpu:
    def __init__(self, regs):
        self.regs = regs

    def reg_read(self, reg):
        return self.regs.get(reg, 0)


class Normalise(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.img = FakeImage(self.m, [(0x10000, 0x20000)],
                             [(0x10000, 0x10100, "f"), (0x10100, 0x10110, "CSWTCH.12"),
                              (0x10200, 0x10300, "g.part.0"), (0x10200, 0x10208, "inner")],
                             rodata=[(0x20000, 0x21000)])
        self.mem = {0x20000 + i: b for i, b in enumerate(b"MRX\0rest" + bytes(40))}
        self.read = lambda a, n: bytes(self.mem.get(a + i, 0) for i in range(n))

    def test_fold(self):
        cases = {"CSWTCH.12": "CSWTCH", ".LC7": ".LC", "f.part.0": "f", "f.constprop.0.isra.0": "f",
                 "counter.3": "counter", "plain": "plain", "__func__.5": "__func__"}
        for name, want in cases.items():
            self.assertEqual(self.m.fold(name)[0], want, name)
        self.assertFalse(self.m.fold("plain")[1])

    def test_values(self):
        counts = {}
        n = lambda v: self.img.normalise(v, counts)
        self.assertEqual(n(0x802f00), "SP")
        self.assertEqual(n(0x10000), "f")
        self.assertEqual(n(0x10004), "f+4")
        self.assertEqual(n(0x10104), "CSWTCH+4")
        self.assertEqual(n(0x10204), "inner+4")      # the smallest covering symbol
        self.assertEqual(n(0x10400), "IMG")
        self.assertEqual(n(0x401800), 0x401800)      # arena: exact
        self.assertEqual(n(7), 7)
        self.assertEqual(counts, {"symbol": 3, "folded": 1, "img": 1})

    def test_rodata_by_content(self):
        counts = {}
        self.assertEqual(self.img.normalise(0x20000, counts, self.read), ("RO", b"MRX\0".hex()))
        self.assertEqual(self.img.normalise(0x20004, counts, self.read)[1][:8], b"rest".hex())
        self.assertEqual(counts, {"rodata": 2})
        self.assertEqual(self.img.normalise(0x20000, counts), 0x20000)  # no reader: as is


class Capture(unittest.TestCase):
    def setUp(self):
        self.m = load()
        img = FakeImage(self.m, [], [])
        self.t = self.m.Tracker(FakeCpu({10: 1, 11: 2, 15: 6}), FakeRv, img, {"cb": [0, 5]})

    def test_capture(self):
        self.t.capture(("other", 1))
        self.t.capture(("mmio_w", 0x60000000, 4, 0))
        self.t.capture("hash-record")
        self.t.capture(("cb", 1))
        self.assertEqual(self.t.observed, [(1, "cb", (0, 5), (1, 6))])
        self.assertEqual(self.t.counts["regs"], 2)
        self.t.reset()
        self.assertEqual((self.t.observed, self.t.calls), ([], 0))

    def test_difference(self):
        a = [(0, "cb", (0, 5), (1, 6))]
        self.assertIsNone(self.m.difference(a, list(a)))
        d = self.m.difference(a, [(0, "cb", (0, 5), (1, 0))])
        self.assertEqual((d["retail"][3], d["candidate"][3]), (["0x1", "0x6"], ["0x1", "0x0"]))

    def test_exemptions(self):
        self.assertEqual(self.m.CALLEEARGS_EXEMPT, {})
        for bad in ("", "  ", 3):
            self.m.CALLEEARGS_EXEMPT["probe"] = bad
            with self.assertRaises(ValueError):
                self.m.exempt_reason("probe")


@unittest.skipUnless(shutil.which("riscv32-esp-elf-objdump"), "needs the IDF toolchain")
class Fresh(unittest.TestCase):
    def test_table_matches_a_fresh_generation(self):
        p = subprocess.run([sys.executable, "-B", str(RV / "calleeargs_live.py"), "--check"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-1000:])

    def test_known_entries(self):
        table = json.loads((RV / "calleeargs_live.json").read_text())
        self.assertEqual(table["hal_agreement_add_rx_ba"], [0, 1, 2, 3, 4, 5])
        self.assertNotIn("wifi_log", table)            # variadic (late va_start spill)
        self.assertEqual(table["ppRecycleRxPkt"], [0])  # forwards are not followed
        # g_phyFuns slots, checked by hand against the rev3 ROM disassembly:
        self.assertEqual(table["phyfun_slot_256"], [0])           # rom_abs_temp: srai/xor/sub a0
        self.assertEqual(table["phyfun_slot_440"], [3, 4])        # rom_i2c_readReg_Mask: a0..a2 only forwarded
        self.assertEqual(table["phyfun_slot_444"], list(range(6)))  # rom_i2c_writeReg_Mask
        self.assertNotIn("phyfun_slot_428", table)                # rom_i2c_readReg: jr through slot 400
        self.assertEqual(table["phyfun_slot_400"], [0, 2])        # overwritten: libphy rom1_chip_i2c_readReg
        # wifi_osi_funcs_t slots (byte offsets; +0 is _version):
        self.assertEqual(table["osi_slot_60"], [1])     # _semphr_take: wrapper compares block_time_tick with -1
        self.assertNotIn("osi_slot_332", table)         # _log_write is variadic
        self.assertEqual(table["osi_slot_404"], [0, 1]) # _coex_condition_set: NULL in the image, declared
        slots = json.loads((RV / "calleeargs_slots.json").read_text())
        self.assertEqual(slots["provenance"]["osi"]["osi_slot_404"][0], "declared")
        self.assertEqual(slots["provenance"]["osi"]["osi_slot_60"][:2], ["impl", "_semphr_take"])


class ClassBEvidence(unittest.TestCase):
    def test_b1_survives_main_and_fails_here(self):
        main = json.loads((EVIDENCE / "B1-ic_add_rx_ba-sixth-argument-dropped-main.json").read_text())
        here = json.loads((EVIDENCE / "B1-ic_add_rx_ba-sixth-argument-dropped.json").read_text())
        for mode in ("normal", "strict"):
            self.assertEqual(main[mode]["outcome"], "accepted", mode)
            self.assertEqual(here[mode]["outcome"], "behavior_failure", mode)
            self.assertIn("calleeargs", here[mode]["diagnostic"], mode)
        self.assertEqual(here["baseline"]["outcome"], "accepted")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
