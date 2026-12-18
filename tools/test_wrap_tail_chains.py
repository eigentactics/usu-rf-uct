# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wrap_trace_report.py --tail-chains (evidence/c3-snowball-01): the static tail-closure walk and the
same-run consistency check, on synthetic programs shaped like objdump output. Positives: the two
libbtbb shapes (one tail jump; a tail jump through a static helper). Negative controls, each of
which must refuse: a second jump to F in the closure, one hidden behind a trampoline, an indirect
jump, a jump to an unknown target, and a caller G that was not traced with the same RA."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wrap_trace_report", HERE / "wrap_trace_report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class Program:
    """{name: (start, [(op, text)])}; each instruction is 2 bytes; text may name targets as @name."""

    def __init__(self, functions):
        self.functions = {}
        for name, (start, code) in functions.items():
            self.functions[name] = (start, start + 2 * len(code), code)

    def range(self, name):
        f = self.functions.get(name)
        return (f[0], f[1]) if f else None

    def name_at(self, address):
        return next((n for n, f in self.functions.items() if f[0] == address), None)

    def insns(self, name):
        start, _, code = self.functions[name]
        rows = []
        for i, (op, text) in enumerate(code):
            for target in sorted(self.functions, key=len, reverse=True):  # @G_impl before @G
                text = text.replace(f"@{target}", f"{self.functions[target][0]:08x} <{target}>")
            rows.append((start + 2 * i, op, text))
        return rows


def trampoline(start, body):
    return start, [("addi", "sp,sp,-16"), ("sw", "t0,12(sp)"), ("lui", "t0,0x3fc90"), ("sw", "ra,0(t0)"),
                   ("lw", "t0,12(sp)"), ("addi", "sp,sp,16"), ("j", f"@{body}")]


def base():
    return {
        "F": (0x42001000, [("lui", "a5,0x60000"), ("ret", "")]),
        "__wrap_F": trampoline(0x42002000, "F"),
        "H": (0x42003000, [("addi", "sp,sp,-16"), ("jal", "@__wrap_G"), ("ret", "")]),
        "G": (0x42004000, [("beqz", "a0,42004006 <G+0x6>"), ("li", "a0,1"), ("j", "@__wrap_F"), ("j", "@G_helper")]),
        "__wrap_G": trampoline(0x42005000, "G"),
        "G_helper": (0x42006000, [("lw", "a0,0(a1)"), ("ret", "")]),
    }


class TailClosureTest(unittest.TestCase):
    def walk(self, functions, start="__wrap_G"):
        return report.tail_closure(start, "F", Program(functions))

    def test_single_tail_jump_is_attributed(self):
        result = self.walk(base())
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["site"]["function"], "G")
        self.assertIn("G_helper", result["closure"])  # every leaving jump is walked, not just the first

    def test_tail_jump_through_a_static_helper(self):
        # bt_bb_v2_rx_set: "j rx_set_impl"; rx_set_impl: calls, then "j __wrap_bt_bb_rx_inter_opt".
        functions = base()
        functions["G"] = (0x42004000, [("j", "@G_impl")])
        functions["G_impl"] = (0x42007000, [("jal", "@G_helper"), ("jalr", "a5"), ("j", "@__wrap_F")])
        result = self.walk(functions)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["site"]["function"], "G_impl")

    def test_a_second_jump_to_f_refuses(self):
        functions = base()
        functions["G_helper"] = (0x42006000, [("bnez", "a0,@F"), ("ret", "")])
        result = self.walk(functions)
        self.assertFalse(result["ok"])
        self.assertIn("2 sites", result["why"])

    def test_a_second_route_behind_a_trampoline_refuses(self):
        # G -> j __wrap_G2 -> G2 -> j F: the walk follows the trampoline and finds the second site.
        functions = base()
        functions["G"] = (0x42004000, [("beqz", "a0,@__wrap_G2"), ("j", "@__wrap_F")])
        functions["__wrap_G2"] = trampoline(0x42008000, "G2")
        functions["G2"] = (0x42009000, [("j", "@F")])
        result = self.walk(functions)
        self.assertFalse(result["ok"])
        self.assertIn("G2", result["closure"])

    def test_an_indirect_jump_refuses(self):
        functions = base()
        functions["G_helper"] = (0x42006000, [("jr", "a5")])
        result = self.walk(functions)
        self.assertFalse(result["ok"])
        self.assertIn("indirect jump", result["why"])

    def test_jalr_zero_is_an_indirect_jump(self):
        functions = base()
        functions["G_helper"] = (0x42006000, [("jalr", "zero,0(a5)")])
        self.assertFalse(self.walk(functions)["ok"])

    def test_an_indirect_call_does_not_refuse(self):
        # jalr ra (a call) writes a fresh ra inside the closure: it cannot produce an F entry with H's RA.
        functions = base()
        functions["G_helper"] = (0x42006000, [("jalr", "a5"), ("ret", "")])
        self.assertTrue(self.walk(functions)["ok"])

    def test_an_unknown_target_refuses(self):
        functions = base()
        functions["G_helper"] = (0x42006000, [("j", "4200f000")])
        result = self.walk(functions)
        self.assertFalse(result["ok"])
        self.assertIn("unknown target", result["why"])

    def test_no_jump_to_f_refuses(self):
        functions = base()
        functions["G"] = (0x42004000, [("ret", "")])
        self.assertFalse(self.walk(functions)["ok"])


class ConsistencyTest(unittest.TestCase):
    """tail_attribution: G must have been traced in the same run with the same return address."""

    def setUp(self):
        self.program = Program(base())
        self.ra = 0x42003004
        self.rows = self.program.insns("H")[:2]  # ... jal __wrap_G, ending at RA
        self.by_name = {"G": 0x42004000, "F": 0x42001000}

    def attribute(self, observations):
        return report.tail_attribution("F", self.ra, self.rows, "H", self.by_name, observations, self.program)

    def test_attributed_when_g_has_the_same_ra(self):
        chain = self.attribute([(0x42001000, self.ra), (0x42004000, self.ra)])
        self.assertEqual(chain.get("site", {}).get("function"), "G", chain)
        self.assertEqual(chain["via"], "G")

    def test_refused_when_g_was_not_traced(self):
        chain = self.attribute([(0x42001000, self.ra)])
        self.assertNotIn("site", chain)
        self.assertIn("not traced", chain["refused"])

    def test_refused_when_g_has_another_ra(self):
        chain = self.attribute([(0x42001000, self.ra), (0x42004000, self.ra + 0x40)])
        self.assertNotIn("site", chain)

    def test_refused_when_ra_does_not_end_a_direct_call(self):
        rows = [(0x42003000, "addi", "sp,sp,-16")]
        chain = report.tail_attribution("F", self.ra, rows, "H", self.by_name, [(0x42004000, self.ra)], self.program)
        self.assertIn("not a direct call", chain["refused"])


if __name__ == "__main__":
    unittest.main()
