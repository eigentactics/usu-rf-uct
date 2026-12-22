# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""BT domain screens (ii) caller arguments and (iii) global writers (bt-screen2): the condition builders in
oracle/rv32/targets.py, the census join (evidence/c3-snowball-08/libbtdm_app/screen-2) on synthetic scans,
and the controls the ruling asks for: a planted out-of-set argument or global value must give a condition
that label_realize realizes, and a mutated writer must widen the value set."""
import sys
import unittest
from pathlib import Path

import syspath_guard  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCREEN2 = ROOT / "evidence/c3-snowball-08/libbtdm_app/screen-2"
SLOTS = ROOT / "evidence/c3-snowball-08/libbtdm_app/slots"
with syspath_guard.rv32_capacity(str(SCREEN2), str(SLOTS)):
    import targets  # noqa: E402
    import label_realize  # noqa: E402
    import btscreen2_build as BB  # noqa: E402

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

ARENA = 0x400000


class ArgScreen(unittest.TestCase):
    SITES = [[None, {0, 1}, None, None, None, None, None, None],
             [{"addr"}, {2}, None, None, None, None, None, None]]

    def test_matching_site_admits(self):
        self.assertIsNone(targets._btdm_arg_condition(self.SITES, (0x12345, 1), ARENA, 0x4000))
        self.assertIsNone(targets._btdm_arg_condition(self.SITES, (ARENA + 8, 2), ARENA, 0x4000))

    def test_planted_out_of_set_argument_is_a_condition(self):
        # control: a1 = 7 is passed by no site; a1 is the register that differs at both sites
        c = targets._btdm_arg_condition(self.SITES, (ARENA + 8, 7), ARENA, 0x4000)
        self.assertEqual(c["wrong"], [[11], [11]])
        self.assertEqual(label_realize.arg_realized(c, {11}), True)
        self.assertEqual(label_realize.arg_realized(c, {10}), False)   # a1 never used: not realized

    def test_addr_needs_an_address(self):
        # "addr" admits the arena, the image and the stack, never a small integer
        c = targets._btdm_arg_condition([[{"addr"}] + [None] * 7], (0x24,), ARENA, 0x4000)
        self.assertEqual(c["wrong"], [[10]])
        self.assertIsNone(targets._btdm_arg_condition([[{"addr"}] + [None] * 7], (0x800010,), ARENA, 0x4000))

    def test_twin_takes_closest_site(self):
        self.assertEqual(targets._btdm_arg_fix(self.SITES, (0x0, 7), ARENA, 0x4000), (0x0, 0))
        # a site whose differing register only takes an address cannot be twinned
        self.assertIsNone(targets._btdm_arg_fix([[{"addr"}] + [None] * 7], (0x24,), ARENA, 0x4000))


class GlobalCensus(unittest.TestCase):
    """global_writers() on a synthetic ROM/flash pair."""

    def world(self, extra_store=None, escape=False):
        sec = {".bss.interface.bluetooth": ["0x3fcdfa28", 0x100, "PROGBITS", "00" * 0x100]}
        rom = dict(functions={"r_setter": dict(calls=[], esc=[], gw=[["W", 1, [["abs", 0x3fcdfa30]], [0, 3], False, [], "0x1"]])},
                   data_symbols=[], sections=sec, func_addr={}, code_words={}, data_words={}, formed={})
        if extra_store:
            rom["functions"]["r_other"] = dict(calls=[], esc=[], gw=[["W", 1, [["abs", 0x3fcdfa30]], [extra_store], False, [], "0x2"]])
        if escape:
            rom["functions"]["r_leak"] = dict(calls=[["JAL", "0x40000000", False, {"a0": ["C:0x3fcdfa30"]}, "0x3"]], esc=[], gw=[])
        flash = dict(functions={"m.o|body": dict(calls=[], esc=[], gw=[["R", 1, [["sym", "obj_a", 0]], None, False, [], "0x0"]])},
                     relocs=[])
        roms = {r: rom for r in BB.ROM_REVS}
        binds = {"obj_a": (0x3fcdfa30, "x.ld"), "obj_b": (0x3fcdfa34, "x.ld")}
        return BB.global_writers(roms, flash, binds)

    def test_constant_writer_set(self):
        g = self.world()
        self.assertEqual(g["objects"]["0x3fcdfa30"]["fields"]["0:1"]["values"], [0, 3])
        self.assertEqual(g["loads"]["body"], [["0x3fcdfa30", 0, 1]])

    def test_mutated_writer_widens_the_set(self):
        # control: one more ROM store of 9 must add 9
        g = self.world(extra_store=9)
        self.assertEqual(g["objects"]["0x3fcdfa30"]["fields"]["0:1"]["values"], [0, 3, 9])

    def test_escape_makes_unconstrained(self):
        g = self.world(escape=True)
        self.assertIn("unconstrained", g["objects"]["0x3fcdfa30"]["fields"]["0:1"])

    def test_planted_global_value_is_realized(self):
        # control: a case holding 5 in a field whose writers store only {0, 3} realizes the condition
        cond = {"kind": "global", "name": "obj_a", "off": 0, "at": 0x100, "width": 1, "values": [0, 3]}
        self.assertTrue(label_realize.global_realized(cond, 5))
        self.assertFalse(label_realize.global_realized(cond, 3))


def _btifinit_ready():
    import os
    import shutil
    rom = os.environ.get("ROMDIR") or os.path.expanduser("~/.espressif/tools/esp-rom-elfs/20260528")
    return bool(os.environ.get("IDF_PATH")) and shutil.which("riscv32-esp-elf-objdump") is not None \
        and os.path.isfile(os.path.join(rom, "esp32c3_rev3_rom.elf"))


@unittest.skipUnless(_btifinit_ready(), "needs ESP-IDF sourced and the esp-rom-elfs ROM ELFs (tier 2)")
class BtIfInit(unittest.TestCase):
    """Premise A-BTIFINIT (coordinator ruling 2026-12-22): the mechanical check passes and each negative
    control fails it (screen-2/btifinit.py)."""

    def test_check_and_controls(self):
        import os
        with syspath_guard.rv32_capacity(str(SCREEN2)):
            import btifinit
        idf = os.environ["IDF_PATH"]
        self.assertEqual(btifinit.run(idf), [])
        self.assertTrue(btifinit.controls(idf))


class ArgValues(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(BB.arg_value(["C:0x5", "C:0x3fcdff98"]), [5, "addr"])
        self.assertIsNone(BB.arg_value(["C:0x1", "E:a0"]))
        self.assertEqual(BB.arg_value(["FO:p_llm_env:0"]), ["addr"])


if __name__ == "__main__":
    unittest.main()
