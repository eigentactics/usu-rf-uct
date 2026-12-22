# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/rom-override/jtag_ocd.py, hermetic (a fake openocd Tcl endpoint and a canned symbol table).

- A hit at a target address prints a C3HIT line that jtag_reach.py parses, after "C3JTAG armed"; the
  breakpoint is removed on its first hit and the target resumed.
- A halt elsewhere is resumed and logged, not counted.
- Negatives: no "armed" line when the target is not halted after reset, when a bp is refused, or when the
  target does not run after resume (so jtag_reach.py counts nothing)."""
import importlib.util
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools/rom-override" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ocd_mod = load("jtag_ocd")
reach = load("jtag_reach")
TABLE = [(0x40380000, 0x40, "caller_fn"), (0x4205d7c8, 0x20, "body_a"), (0x4205d800, 0x20, "body_b")]


class FakeOcd:
    """Scripted target: `halts` is a list of (pc, ra) the target stops at, one per poll after resume."""

    def __init__(self, halts, reset_state="halted", bp_answer="", run_after_resume=True):
        self.halts, self.reset_state, self.bp_answer, self.run_after_resume = list(halts), reset_state, bp_answer, run_after_resume
        self.state, self.current, self.bps, self.log, self.resumed = "running", None, set(), [], False

    def __call__(self, command):
        self.log.append(command)
        if command == "reset halt":
            self.state = self.reset_state
            return ""
        if command == "[target current] curstate":
            if self.state == "running" and self.halts and self.resumed:
                self.current = self.halts.pop(0)
                self.state = "halted"
                return "halted"
            return self.state
        if command.startswith("bp "):
            self.bps.add(int(command.split()[1], 16))
            return self.bp_answer
        if command.startswith("rbp "):
            self.bps.discard(int(command.split()[1], 16))
            return ""
        if command == "resume":
            self.resumed = True
            self.state = "running" if self.run_after_resume else "reset"
            return ""
        if command == "reg pc":
            return f"pc (/32): 0x{self.current[0]:08x}"
        if command == "reg ra":
            return f"ra (/32): 0x{self.current[1]:08x}"
        raise AssertionError(command)


def run(fake, pairs=(("body_a", "body_a"),)):
    log = io.StringIO()
    rc = ocd_mod.run(fake, ocd_mod.targets(TABLE, list(pairs)), list(pairs), log, seconds=0.5, poll=0)
    return rc, log.getvalue()


class JtagOcdTest(unittest.TestCase):
    def parse(self, text):
        path = Path(self.tmp) / "log"
        path.write_text(text)
        return reach.hits(path)

    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()

    def test_hit_after_armed(self):
        fake = FakeOcd([(0x40380010, 0x0), (0x4205d7c8, 0x40380012)])
        rc, text = run(fake)
        self.assertEqual(rc, 0)
        self.assertLess(text.index("C3JTAG armed"), text.index("C3HIT sym=body_a"))
        self.assertIn("C3JTAG other-halt pc=0x40380010", text)
        hits, armed, pairs = self.parse(text)
        self.assertTrue(armed)
        self.assertEqual(hits, {"body_a": (0x4205d7c8, 0x40380012)})
        self.assertEqual(pairs, {"body_a": "body_a"})
        self.assertNotIn(0x4205d7c8, fake.bps)  # removed on its first hit

    def test_unhit_target_reported(self):
        rc, text = run(FakeOcd([]), pairs=(("body_a", "body_a"), ("body_b", "body_b")))
        self.assertEqual(rc, 0)
        self.assertIn("C3JTAG done unhit=2", text)
        self.assertEqual(self.parse(text)[0], {})

    def test_not_halted_after_reset_is_not_armed(self):
        rc, text = run(FakeOcd([(0x4205d7c8, 0)], reset_state="running"))
        self.assertEqual(rc, 1)
        self.assertFalse(self.parse(text)[1])

    def test_refused_bp_is_not_armed(self):
        rc, text = run(FakeOcd([(0x4205d7c8, 0)], bp_answer="Error: no free hw breakpoint"))
        self.assertEqual(rc, 1)
        self.assertFalse(self.parse(text)[1])

    def test_not_running_after_resume_is_not_armed(self):
        rc, text = run(FakeOcd([], run_after_resume=False))
        self.assertEqual(rc, 1)
        self.assertFalse(self.parse(text)[1])

    def test_reg_value(self):
        self.assertEqual(ocd_mod.reg_value("pc (/32): 0x4205d7c8"), 0x4205d7c8)
        with self.assertRaises(ValueError):
            ocd_mod.reg_value("pc (/32): <unavailable>")


if __name__ == "__main__":
    unittest.main()
