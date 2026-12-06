# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's comparison of the image objects arguments name, imgref
(evidence/verifier-audit-01, class D; section-imgref.md).

imgref.py imports calleeargs and spmem (siblings with no third-party imports); they are loaded
by path with oracle/rv32 on sys.path only for the import, then restored.

- capture(): a "RODATA" field or a live register holding an image address gets a token from that
  side's image; a "RODATA" field off the image is None; a live register off the image is ("value",).
- tokens: code -> symbol; read-only -> ("RO", sized bytes or None, NUL-terminated string);
  writable data -> the value.
- compare(): equal raw values are equal outside code/read-only data, and inside them only when the
  word is a case input on both sides; read-only data by
  sized extent only when both sides are sized, else by string, counting size differences; image
  address on one side only fails; site lists must pair.
- The opt-out table starts empty.
- D3 and D6 survive main and fail both modes here; D4 is accepted on both (dead arguments).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/imgref"


def load():
    saved = sys.path[:]
    sys.path.insert(0, str(RV))
    try:
        spec = importlib.util.spec_from_file_location("imgref_under_test", RV / "imgref.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


class FakeRv:
    UC_RISCV_REG_A0 = 10


class FakeCpu:
    def __init__(self, regs, mem):
        self.regs, self.mem = regs, mem

    def reg_read(self, reg):
        return self.regs.get(reg, 0)

    def mem_read(self, address, size):
        return bytes(self.mem.get(address + i, 0) for i in range(size))


class FakeImage:
    def __init__(self, code, rodata, symbols):
        self.code, self.rodata, self.symbols = code, rodata, sorted(symbols)

    def normalise(self, value, counts, read=None):
        for lo, hi, name in self.symbols:
            if lo <= value < hi:
                return name if value == lo else f"{name}+{value - lo}"
        return "IMG"


def memory(base, data):
    return {base + i: b for i, b in enumerate(data)}


class Imgref(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.img = FakeImage([(0x10000, 0x12000)], [(0x20000, 0x21000)],
                             [(0x10000, 0x10100, "fn"), (0x20100, 0x2010a, "pool")])
        self.mem = {**memory(0x20000, b"MRX\0junk"), **memory(0x20100, b"MTX\0MTXON\0")}

    def sites(self, regs, item, live=None, img=None):
        t = self.m.Tracker(FakeCpu(regs, self.mem), FakeRv, img or self.img, live or {})
        t.capture(item)
        return t.observed

    def test_capture_tokens(self):
        got = self.sites({10: 0x20000, 11: 0x10000, 12: 0x7f0000, 13: 0x27000},
                         ("cb", "RODATA", "RODATA", "RODATA", 5), live={"cb": [3]})
        self.assertEqual([(s[2], s[3]) for s in got],
                         [(0, ("RO", None, b"MRX\0".hex())), (1, "fn"), (2, None), (3, 0x27000)])

    def test_live_register_without_token(self):
        got = self.sites({11: 0x20000, 12: 5}, ("plf_slot_8", 0), live={"plf_slot_8": [1, 2]})
        self.assertEqual([(s[2], s[3]) for s in got], [(1, ("RO", None, b"MRX\0".hex())), (2, ("value",))])

    def test_string_against_pool(self):
        r = self.sites({10: 0x20000}, ("cb", "RODATA"))
        self.mem.update(memory(0x20100, b"MRX\0MTXON\0"))
        c = self.sites({10: 0x20100}, ("cb", "RODATA"))
        counts = {}
        self.assertIsNone(self.m.compare(r, c, counts))
        self.assertEqual(counts.get("ro_size_differs"), 1)
        self.mem.update(memory(0x20100, b"MTX\0MTXON\0"))
        c = self.sites({10: 0x20100}, ("cb", "RODATA"))
        self.assertEqual(self.m.compare(r, c)["why"], "object differs")

    def sites_in(self, regs, item, inputs, img=None):
        t = self.m.Tracker(FakeCpu(regs, self.mem), FakeRv, img or self.img, {})
        t.reset(args=inputs)
        t.capture(item)
        return t.observed

    def test_same_value_in_code(self):
        other = FakeImage([(0x10000, 0x12000)], [], [(0x10000, 0x10100, "other_fn")])
        # Inside code, the same address names different objects: compared by symbol (#930) ...
        r = self.sites_in({10: 0x10000}, ("cb", "RODATA"), [])
        c = self.sites_in({10: 0x10000}, ("cb", "RODATA"), [], img=other)
        self.assertEqual(self.m.compare(r, c)["why"], "object differs")
        # ... unless the word is one of the case's own inputs on both sides.
        r = self.sites_in({10: 0x10000}, ("cb", "RODATA"), [0x10000])
        c = self.sites_in({10: 0x10000}, ("cb", "RODATA"), [0x10000], img=other)
        counts = {}
        self.assertIsNone(self.m.compare(r, c, counts))
        self.assertEqual(counts["input_word"], 1)

    def test_same_value_in_data(self):
        r = self.sites({10: 0x27000}, ("cb", "RODATA"))
        c = self.sites({10: 0x27000}, ("cb", "RODATA"))
        self.assertIsNone(self.m.compare(r, c))

    def test_one_side_only_and_pairing(self):
        r = self.sites({10: 0x7f0000}, ("cb", "RODATA"))
        c = self.sites({10: 0x20000}, ("cb", "RODATA"))
        self.assertEqual(self.m.compare(r, c)["why"], "image address on one side only")
        both_off = self.sites({10: 0x7f0004}, ("cb", "RODATA"))
        counts = {}
        self.assertIsNone(self.m.compare(r, both_off, counts))
        self.assertEqual(counts["outside_image"], 1)
        self.assertEqual(self.m.compare(r, [])["reason"], "site lists differ")

    def test_exemptions(self):
        self.assertEqual(self.m.IMGREF_EXEMPT, {})
        for bad in ("", "  ", 3):
            self.m.IMGREF_EXEMPT["probe"] = bad
            with self.assertRaises(ValueError):
                self.m.exempt_reason("probe")


class ClassDEvidence(unittest.TestCase):
    def test_d3_d6_survive_main_and_fail_here(self):
        for name in ("D3-esp_mesh_rx_task_init-task-name", "D6-r_lld_core_init-assert-file"):
            main = json.loads((EVIDENCE / f"{name}-main.json").read_text())
            here = json.loads((EVIDENCE / f"{name}.json").read_text())
            for mode in ("normal", "strict"):
                self.assertEqual(main[mode]["outcome"], "accepted", (name, mode))
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (name, mode))
                self.assertIn("imgref", here[mode]["diagnostic"], (name, mode))

    def test_d4_is_equivalent(self):
        here = json.loads((EVIDENCE / "D4-_mesh_roots_process_conflict_table-swapped-reasons.json").read_text())
        for mode in ("normal", "strict"):
            self.assertEqual(here[mode]["outcome"], "accepted", mode)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
