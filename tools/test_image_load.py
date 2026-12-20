# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (iv), oracle/rv32/image_load.py: tier-1 tests on fakes, with negative controls
(a planted case-made pointer into code is labelled, a real heap pointer is not) and source mutants
that each test must catch."""
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "oracle/rv32/image_load.py"

SECTIONS = [(".text", 0x10000, 0x1C000, 0x6), (".rodata", 0x2C000, 0x2000, 0x2), (".data", 0x200000, 0x100, 0x3),
            (".comment", 0, 0x40, 0x0)]
ARENA, ARENA_BYTES = 0x400000, 0x10000


def load(text=None):
    mod = types.ModuleType("image_load_under_test")
    exec(compile(text or SOURCE.read_text(), str(SOURCE), "exec"), mod.__dict__)
    return mod


class Cpu:
    def __init__(self, mem):
        self.mem = mem

    def mem_read(self, a, n):
        return bytes(self.mem.get(a + i, 0) for i in range(n))


def lw(rd, rs1, imm=0):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | 0b010 << 12 | rd << 7 | 0x03).to_bytes(4, "little")


def c_lw(rd_, rs1_):          # c.lw with offset 0; registers x8..x15
    return (0b010 << 13 | (rs1_ - 8) << 7 | (rd_ - 8) << 2).to_bytes(2, "little") + b"\0\0"


def c_lwsp(rd):
    return (0b010 << 13 | rd << 7 | 0b10).to_bytes(2, "little") + b"\0\0"


def screen(m):
    s = m.ImageLoads(m.ranges_from_sections(SECTIONS), {0x2C100: 16}, ARENA, ARENA_BYTES)
    s.reset([0x400100])
    return s


# ---- facts: True when module m implements them --------------------------------------------------
def f_ranges(m):
    r = m.ranges_from_sections(SECTIONS)
    return r == [(0x10000, 0x2C000, m.CODE), (0x2C000, 0x2E000, m.RO)]


def f_base_register(m):
    b = m.base_register
    addi = (5 << 20 | 8 << 15 | 0 << 12 | 10 << 7 | 0x13).to_bytes(4, "little")
    return (b(lw(10, 8, 92)) == 8 and b(c_lw(14, 11)) == 11 and b(c_lwsp(10)) == 2 and b(addi) is None
            and b(bytes([0x01, 0x00, 0, 0])) is None)


def f_code_load_labelled(m):
    # negative control: a planted case-made pointer into .text is labelled, whatever the base
    s = screen(m)
    return s.decide(0x1005C, 0x10000) is not None and s.decide(0x10070, None) is not None


def f_heap_pointer_not_labelled(m):
    # negative control: a real heap (arena) pointer is not an image load
    s = screen(m)
    return s.decide(0x400120, 0x400100) is None and s.kind(0x400120) is None


def f_ro_through_supplied(m):
    # read-only data through a case-supplied base: labelled; a real object start: not; retail's own
    # reference (a base the case did not supply): not
    s = screen(m)
    s.arena_word(0x2C800)
    return (s.decide(0x2C807, 0x2C800) is not None and s.decide(0x2C800, 0x2C7F0) is None
            and not (s.arena_word(0x2C100) or s.decide(0x2C108, 0x2C100)) and s.decide(0x2C120, 0x2C100) is not None)


def f_misaligned_arena_word(m):
    # mesh_select_router: a misaligned word read from the case arena assembles an image address that
    # retail then follows; and scan_result_print's IE pointer 0x2bb59, beyond the old 0x2B000 window
    s = screen(m)
    cpu = Cpu({ARENA + 0x2CF2 + i: b for i, b in enumerate((0x2C810).to_bytes(4, "little"))})
    cpu.mem.update({0x10070 + i: b for i, b in enumerate(lw(15, 15, 4))})
    s.on_read(cpu, ARENA + 0x2CF2, 4, 0x10050, lambda n: 0)          # the misaligned arena read
    s.on_read(cpu, 0x2C814, 4, 0x10070, lambda n: 0x2C810)           # lw a5,4(a5) into read-only data
    first = s.reason is not None
    s.reset([])
    cpu.mem.update({0x10100 + i: b for i, b in enumerate(lw(10, 18, 7))})
    s.arena_word(0x2BB59)
    s.on_read(cpu, 0x2BB60, 1, 0x10100, lambda n: 0x2BB59 if n == 18 else 0)
    return first and s.reason is not None and "0x2bb60" in s.reason


def f_code_window(m):
    # mesh_select_router: retail's .text is one 0x42-byte function at 0x10000; the walk loads 0x1005c,
    # mapped code-window bytes no section covers: still a load from the image's code
    s = m.ImageLoads(m.ranges_from_sections([(".text", 0x10000, 0x42, 0x6)]), {}, ARENA, ARENA_BYTES,
                     window=(0x10000, 0x30000))
    s.reset([])
    return s.decide(0x1005C, 0x10000) is not None and s.decide(0x30000, 0x10000) is None


def f_first_reason_kept(m):
    s = screen(m)
    s.on_read(Cpu({}), 0x10004, 4, 0x10000, lambda n: 0)
    r = s.reason
    s.on_read(Cpu({}), 0x10008, 4, 0x10000, lambda n: 0)
    kept = s.reason == r
    s.reset([])
    return r is not None and "0x10004" in r and kept and s.reason is None


FACTS = {n[2:]: f for n, f in globals().items() if n.startswith("f_")}
MUTANTS = [
    ("ranges", "        elif not flags & SHF_WRITE:", "        elif True:"),
    ("base_register", "        return ((half >> 7) & 7) + 8", "        return (half >> 7) & 7"),
    ("code_load_labelled", "        if k == CODE:\n            return f", "        if k == CODE and False:\n            return f"),
    ("heap_pointer_not_labelled", "        if k == RO and base is not None and", "        if base is not None and"),
    ("ro_through_supplied", "            if size is not None and base <= address < base + size:",
     "            if base in self.supplied:"),
    ("misaligned_arena_word", "            if size == 4:\n", "            if size == 4 and address % 4 == 0:\n"),
    ("code_window", "        if self.window is not None and self.window[0] <= address < self.window[1]:",
     "        if False:"),
    ("first_reason_kept", "        if self.reason is not None or self.kind(address) is None:",
     "        if self.kind(address) is None:"),
]


class Facts(unittest.TestCase):
    pass


for _n, _f in FACTS.items():
    setattr(Facts, f"test_{_n}", (lambda f: lambda self: self.assertTrue(f(load())))(_f))


class NegativeControls(unittest.TestCase):
    def test_every_fact_has_a_mutant(self):
        self.assertEqual({m[0] for m in MUTANTS}, set(FACTS))

    def test_each_mutant_fails_its_fact(self):
        text = SOURCE.read_text()
        for fact, find, repl in MUTANTS:
            with self.subTest(fact=fact):
                self.assertEqual(text.count(find), 1, "mutation anchor not unique")
                try:
                    holds = FACTS[fact](load(text.replace(find, repl)))
                except Exception:
                    holds = False
                self.assertFalse(holds, f"mutant not caught: {fact}")


class MismatchRule(unittest.TestCase):
    """domain_label.mismatch_fails: the rule-1 change (coordinator ruling 2026-12-20)."""

    def rule(self, text=None):
        src = ROOT / "oracle/rv32/domain_label.py"
        mod = types.ModuleType("domain_label_under_test")
        exec(compile(text or src.read_text(), str(src), "exec"), mod.__dict__)
        return mod.mismatch_fails

    def facts(self, fails):
        r = {"case": 5, "diagnostic": {"x": 1}}
        labelled = fails(22, "out of domain", r, 5) is False and r.get("beyond_domain_mismatches") == [
            {"case": 5, "reason": "out of domain", "diagnostic": {"x": 1}}] and "case" not in r
        r2 = {"case": 6, "diagnostic": "d"}
        unlabelled = fails(22, None, r2, 6) is True and r2 == {"case": 6, "diagnostic": "d"}
        infra = fails(1, "out of domain", {}, 7) is True and fails(0, None, {}, 8) is False
        return labelled and unlabelled and infra

    def test_rule(self):
        self.assertTrue(self.facts(self.rule()))

    def test_mutants_caught(self):
        src = (ROOT / "oracle/rv32/domain_label.py").read_text()
        for find, repl in (("    if code == BEHAVIOUR and reason:", "    if reason:"),
                           ("    if code == BEHAVIOUR and reason:", "    if code == BEHAVIOUR:"),
                           ("        return False\n    return bool(code)", "        return True\n    return bool(code)")):
            with self.subTest(find=find, repl=repl):
                self.assertEqual(src.count(find), 1)
                self.assertFalse(self.facts(self.rule(src.replace(find, repl))))


if __name__ == "__main__":
    unittest.main()
