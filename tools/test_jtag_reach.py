# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/rom-override/jtag_reach.py and jtag_breakpoints.py, hermetic (canned symbol table and gdb log).

- A pair counts as reached only when the log is armed and both the trampoline and its C body hit at
  their ELF addresses; the caller is the function containing ra - 2.
- Negatives: a log missing the trampoline hit, or the body hit, or the "armed" line, or with a hit at
  the wrong pc, produces no entry for that pair.
- The generated gdb script sets one hardware breakpoint per name, makes each temporary (deleted by gdb on its first hit),
  and prints the target and armed lines."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools/rom-override" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


reach = load("jtag_reach")
bps = load("jtag_breakpoints")

# (start, size, name), as coverage_report.symbols returns
TABLE = [(0x40380000, 0x40, "caller_fn"), (0x40381000, 0x10, "rom_x"), (0x40381010, 0x80, "rom_x_impl"),
         (0x40382000, 0x10, "rom_y"), (0x40382010, 0x80, "rom_y_impl")]
PAIRS = {"rom_x": "rom_x_impl", "rom_y": "rom_y_impl"}
HEAD = "C3JTAG target sym=rom_x impl=rom_x_impl\nC3JTAG target sym=rom_y impl=rom_y_impl\n"


def run(text, pairs=PAIRS):
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "gdb.log"
        log.write_text(text)
        return reach.reached_in_run(TABLE, log, pairs)


class Reach(unittest.TestCase):
    def test_both_hits_count_with_caller(self):
        text = (HEAD + "C3JTAG armed\n"
                "C3HIT sym=rom_x pc=0x40381000 ra=0x40380012\nC3HIT sym=rom_x_impl pc=0x40381010 ra=0x40380012\n"
                "C3HIT sym=rom_y pc=0x40382000 ra=0x40380022\nC3HIT sym=rom_y_impl pc=0x40382010 ra=0x40380022\n")
        found, detail = run(text)
        self.assertEqual(found, {"rom_x": "caller_fn", "rom_y": "caller_fn"})
        self.assertTrue(detail["armed"])

    def test_missing_trampoline_hit_is_not_counted(self):
        text = HEAD + "C3JTAG armed\nC3HIT sym=rom_x_impl pc=0x40381010 ra=0x40380012\n"
        found, detail = run(text)
        self.assertNotIn("rom_x", found)
        self.assertEqual(detail["not_counted"]["rom_x"], "missing trampoline hit")
        self.assertEqual(detail["not_counted"]["rom_y"], "no hit")

    def test_missing_body_hit_is_not_counted(self):
        text = HEAD + "C3JTAG armed\nC3HIT sym=rom_x pc=0x40381000 ra=0x40380012\n"
        found, _ = run(text)
        self.assertEqual(found, {})

    def test_unarmed_log_counts_nothing(self):
        text = ("C3HIT sym=rom_x pc=0x40381000 ra=0x40380012\nC3HIT sym=rom_x_impl pc=0x40381010 ra=0x40380012\n")
        found, detail = run(text)
        self.assertEqual(found, {})
        self.assertFalse(detail["armed"])

    def test_wrong_pc_is_not_counted(self):
        text = (HEAD + "C3JTAG armed\n"
                "C3HIT sym=rom_x pc=0x40381004 ra=0x40380012\nC3HIT sym=rom_x_impl pc=0x40381010 ra=0x40380012\n")
        found, detail = run(text)
        self.assertEqual(found, {})
        self.assertIn("does not match", detail["not_counted"]["rom_x"])

    def test_armed_pairs_parsed_from_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "gdb.log"
            log.write_text(HEAD + "C3JTAG armed\n")
            _, armed, pairs = reach.hits(log)
        self.assertTrue(armed)
        self.assertEqual(pairs, PAIRS)


class Script(unittest.TestCase):
    def test_breakpoints_are_temporary(self):
        text = bps.script(TABLE, list(PAIRS.items()))
        self.assertEqual(text.count("thbreak *0x"), 4)
        self.assertIn("thbreak *0x40381010", text)
        self.assertNotIn("\nhbreak ", text)
        self.assertIn("C3JTAG target sym=rom_y impl=rom_y_impl", text)
        self.assertTrue(text.rstrip().endswith("continue"))
        self.assertIn('printf "C3JTAG armed\\n"', text)

    def test_unknown_symbol_refused(self):
        with self.assertRaises(SystemExit):
            bps.script(TABLE, [("rom_z", "rom_z_impl")])


class Plain(unittest.TestCase):
    """--plain: an ordinary linked body breakpointed at its own entry (SYMBOL=SYMBOL)."""
    TABLE = [(0x42000000, 0x40, "caller_fn"), (0x42001000, 0x40, "pm_sleep")]

    def test_single_hit_counts_with_caller(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "gdb.log"
            log.write_text("C3JTAG target sym=pm_sleep impl=pm_sleep\nC3JTAG armed\n"
                           "C3HIT sym=pm_sleep pc=0x42001000 ra=0x42000012\n")
            found, detail = reach.reached_in_run(self.TABLE, log, {"pm_sleep": "pm_sleep"})
        self.assertEqual(found, {"pm_sleep": "caller_fn"})

    def test_wrong_pc_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "gdb.log"
            log.write_text("C3JTAG target sym=pm_sleep impl=pm_sleep\nC3JTAG armed\n"
                           "C3HIT sym=pm_sleep pc=0x42001004 ra=0x42000012\n")
            found, _ = reach.reached_in_run(self.TABLE, log, {"pm_sleep": "pm_sleep"})
        self.assertEqual(found, {})

    def test_attach_halts_without_reset(self):
        text = bps.script(self.TABLE, [("pm_sleep", "pm_sleep")], attach=True)
        self.assertIn("monitor halt", text)
        self.assertNotIn("monitor reset halt", text)
        self.assertIn("monitor reset halt", bps.script(self.TABLE, [("pm_sleep", "pm_sleep")]))

    def test_script_sets_one_breakpoint_for_a_plain_pair(self):
        text = bps.script(self.TABLE, [("pm_sleep", "pm_sleep")])
        self.assertEqual(text.count("thbreak *0x42001000"), 1)
        self.assertIn("C3JTAG target sym=pm_sleep impl=pm_sleep", text)


if __name__ == "__main__":
    unittest.main()
