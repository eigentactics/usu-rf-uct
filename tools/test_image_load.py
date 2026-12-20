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

SECTIONS = [(".text", 0x10000, 0x40, 0x6), (".rodata", 0x10040, 0x100, 0x2), (".data", 0x200000, 0x100, 0x3),
            (".comment", 0, 0x40, 0x0)]
WINDOW = (0x10000, 0x30000)


def load(text=None):
    mod = types.ModuleType("image_load_under_test")
    exec(compile(text or SOURCE.read_text(), str(SOURCE), "exec"), mod.__dict__)
    return mod


def screen(m):
    s = m.ImageLoads(m.ranges_from_sections(SECTIONS), WINDOW)
    s.reset()
    return s


# ---- facts: True when module m implements them --------------------------------------------------
def f_ranges(m):
    r = m.ranges_from_sections(SECTIONS)
    return r == [(0x10000, 0x10040, m.CODE), (0x10040, 0x10140, m.RO)]


def f_code_load_labelled(m):
    # negative control: a planted case-made pointer into .text is labelled
    s = screen(m)
    return s.decide(0x10004) is not None and s.decide(0x1003C) is not None


def f_heap_pointer_not_labelled(m):
    # negative control: a real heap (arena) pointer is not an image load
    s = screen(m)
    return s.decide(0x400120) is None and s.kind(0x400120) is None


def f_ro_not_labelled(m):
    # review 45 R3 negative control: esp_mesh_set_vote_percentage called with a0 = 0x10000 (a valid denormal
    # float) makes retail's own lui/lw of a constant read .rodata at 0x1004c through a register equal to the
    # case value; read-only data is never labelled
    s = screen(m)
    s.on_read(0x1004C)
    return s.reason is None and s.kind(0x1004C) == m.RO


def f_code_window(m):
    # mesh_select_router: retail's .text is one 0x42-byte function at 0x10000; the walk loads 0x1005c,
    # mapped code-window bytes no section covers: still a load from the image's code
    s = m.ImageLoads(m.ranges_from_sections([(".text", 0x10000, 0x42, 0x6)]), window=WINDOW)
    s.reset()
    return s.decide(0x1005C) is not None and s.decide(0x30000) is None


def f_first_reason_kept(m):
    s = screen(m)
    s.on_read(0x10004)
    r = s.reason
    s.on_read(0x10008)
    kept = s.reason == r
    s.reset()
    return r is not None and "0x10004" in r and kept and s.reason is None


FACTS = {n[2:]: f for n, f in globals().items() if n.startswith("f_")}
MUTANTS = [
    ("ranges", "        elif not flags & SHF_WRITE:", "        elif True:"),
    ("code_load_labelled", "        if self.kind(address) == CODE:\n            return f", "        if False:\n            return f"),
    ("heap_pointer_not_labelled", "        if self.window is not None and self.window[0] <= address < self.window[1]:",
     "        if self.window is not None and self.window[0] <= address:"),
    ("ro_not_labelled", "        if self.kind(address) == CODE:\n            return f", "        if self.kind(address):\n            return f"),
    ("code_window", "        if self.window is not None and self.window[0] <= address < self.window[1]:",
     "        if False:"),
    ("first_reason_kept", "        if self.reason is None:\n            self.reason = self.decide(address)",
     "        if True:\n            self.reason = self.decide(address)"),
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
    """domain_label.mismatch_fails (coordinator rulings 2026-12-20; review 45): only a label realized on the
    retail run (screen iv's code load) excuses a behaviour mismatch."""

    def rule(self, text=None):
        src = ROOT / "oracle/rv32/domain_label.py"
        mod = types.ModuleType("domain_label_under_test")
        exec(compile(text or src.read_text(), str(src), "exec"), mod.__dict__)
        return mod.mismatch_fails

    def facts(self, fails):
        r = {"case": 5, "diagnostic": {"x": 1}}
        realized = fails(22, "static", r, 5, "code load") is False and r.get("beyond_domain_mismatches") == [
            {"case": 5, "reason": "code load", "label": "static", "diagnostic": {"x": 1}}] and "case" not in r
        r2 = {"case": 6, "diagnostic": "d"}
        static_only = fails(22, "out of domain", r2, 6) is True and r2 == {"case": 6, "diagnostic": "d"}
        unlabelled = fails(22, None, {}, 6) is True
        infra = fails(1, "out of domain", {}, 7, "code load") is True and fails(0, None, {}, 8) is False
        return realized and static_only and unlabelled and infra

    def test_rule(self):
        self.assertTrue(self.facts(self.rule()))

    def test_mutants_caught(self):
        src = (ROOT / "oracle/rv32/domain_label.py").read_text()
        for find, repl in (("    if code == BEHAVIOUR and realized:", "    if realized:"),
                           ("    if code == BEHAVIOUR and realized:", "    if code == BEHAVIOUR and (realized or reason):"),
                           ("        return False\n    return bool(code)", "        return True\n    return bool(code)")):
            with self.subTest(find=find, repl=repl):
                self.assertEqual(src.count(find), 1)
                self.assertFalse(self.facts(self.rule(src.replace(find, repl))))


if __name__ == "__main__":
    unittest.main()
