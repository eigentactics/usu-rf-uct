# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import runpy
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tool = runpy.run_path(str(ROOT / "tools/rom-override/rom_equiv.py"), run_name="test_rom_equiv")
IDF_LD = Path(os.environ.get("IDF_PATH", "/nonexistent")) / "components/esp_rom/esp32c3/ld"
ROM_ELF = next(iter(sorted(Path.home().glob(".espressif/tools/esp-rom-elfs/*/esp32c3_rev3_rom.elf"))[-1:]), None)
LIVE = IDF_LD.is_dir() and ROM_ELF is not None and shutil.which(tool["OBJDUMP"]) is not None
PAIRS = ROOT / "evidence/rom-equiv-01/pairs.json"


class World:
    """A stand-in archive member: every symbol is an undefined global."""

    def describe(self, symbol, addend):
        return symbol["name"] + (f"+{addend}" if addend else ""), dict(defined="extern", name=symbol["name"])

    def is_address(self, _n):
        return False


def sym(name):
    return dict(name=name, value=0, size=0, type=0, bind=1, shndx=0)


def function(lines, relocs=None):
    size = sum(line[1] for line in lines)
    return tool["Function"]("f", lines, 0, size, World(), relocs or {})


# addi sp; sw ra; lui a5,%hi(tab); lw a5,%lo(tab)(a5); lw a5,8(a5); jalr a5; lw ra; addi sp; ret
BODY = [(0, 2, "addi", "sp,sp,-16"), (2, 2, "sw", "ra,12(sp)"), (4, 4, "lui", "a5,0x0"), (8, 4, "lw", "a5,0(a5)"),
        (12, 2, "lw", "a5,8(a5)"), (14, 2, "li", "a0,7"), (16, 2, "jalr", "a5"), (18, 2, "lw", "ra,12(sp)"),
        (20, 2, "addi", "sp,sp,16"), (22, 2, "ret", "")]
RELOCS = {4: [(tool["R_HI20"], sym("tab"), 0)], 8: [(tool["R_LO12_I"], sym("tab"), 0)]}

# A table slot above the signed 12-bit immediate range.  GCC materialises 4096 in a temporary,
# adds it to the loaded table pointer, then uses a negative load offset: 4096 - 1976 = 2120.
HIGH_SLOT_BODY = BODY[:4] + [(14, 4, "lui", "a4,0x1"), (18, 2, "add", "a5,a5,a4"),
                             (20, 4, "lw", "a5,-1976(a5)"), (24, 2, "jalr", "a5")] + BODY[7:]


class RomEquivTest(unittest.TestCase):
    def test_aliases_are_removed(self):
        canon = tool["canon"]
        self.assertEqual({k: canon("ret", "")[k] for k in ("op", "rd", "rs1")}, dict(op="jalr", rd="zero", rs1="ra"))
        self.assertEqual({k: canon("li", "a0,-3")[k] for k in ("op", "rd", "rs1", "imm")},
                         dict(op="addi", rd="a0", rs1="zero", imm=-3))
        self.assertEqual({k: canon("blez", "a1,28")[k] for k in ("op", "rs1", "rs2", "target")},
                         dict(op="bge", rs1="zero", rs2="a1", target=0x28))
        self.assertEqual({k: canon("jalr", "a5")[k] for k in ("op", "rd", "rs1", "imm")},
                         dict(op="jalr", rd="ra", rs1="a5", imm=0))

    def test_slots_and_pointer_slots_fold(self):
        folds = tool["Folds"]({"g_pm_ptr": "g_pm"}, {("tab", 8): "target"})
        self.assertEqual(folds.key("[g_pm_ptr]+180"), "g_pm+180")
        self.assertEqual(folds.key("[[g_pm_ptr]+4]+8"), "[g_pm+4]+8")
        self.assertEqual(folds.callee("icall", "[[tab]+8]"), ("target", "tab+8"))
        self.assertEqual(folds.callee("icall", "[[tab]+12]"), ("[[tab]+12]", None))
        self.assertEqual(folds.callee("call", "__call_ppTask"), ("ppTask", None))

    def test_dataflow_names_the_slot_and_its_argument(self):
        fn = function(BODY, RELOCS)
        calls = [e for e in fn.events if e[1] == "icall"]
        self.assertEqual([(e[2], e[3][0]) for e in calls], [("[[tab]+8]", 7)])

    def test_dataflow_keeps_exact_high_table_slot(self):
        fn = function(HIGH_SLOT_BODY, RELOCS)
        calls = [e for e in fn.events if e[1] == "icall"]
        self.assertEqual([e[2] for e in calls], ["[[tab]+2120]"])

    def test_classes(self):
        folds = tool["Folds"]({}, {("tab", 8): "target"})
        compare = tool["compare"]
        same = compare(function(BODY, RELOCS), function(BODY, RELOCS), folds)
        self.assertEqual(same["class"], "identical")
        # the same instructions with the epilogue load scheduled earlier (GCC 8 against GCC 11)
        moved = BODY[:5] + [(14, 2, "lw", "s0,8(sp)"), (16, 2, "li", "a0,7"), (18, 2, "jalr", "a5")] + BODY[7:]
        base = BODY[:6] + [(16, 2, "jalr", "a5"), (18, 2, "lw", "s0,8(sp)")] + BODY[7:]
        self.assertEqual(compare(function(base, RELOCS), function(moved, RELOCS), folds)["class"], "equivalent")
        # a different constant argument: the callee and data sets still agree
        other = [(o, s, m, "a0,9" if m == "li" else ops) for o, s, m, ops in BODY]
        result = compare(function(BODY, RELOCS), function(other, RELOCS), folds)
        self.assertEqual(result["class"], "similar")
        self.assertEqual(result["diff"]["consts"], {"archive_only": ["9"], "rom_only": ["7"]})
        # another slot: a callee only one copy has
        slot = [(o, s, m, "a5,12(a5)" if (m, ops) == ("lw", "a5,8(a5)") else ops) for o, s, m, ops in BODY]
        result = compare(function(BODY, RELOCS), function(slot, RELOCS), folds)
        self.assertEqual(result["class"], "differs")
        self.assertEqual(result["sets"]["calls"], {"archive_only": ["[[tab]+12]"], "rom_only": ["target"]})
        # C1-1's shape: a bare ret in the archive for a body that does work in ROM
        stub = compare(function(BODY, RELOCS), function([(0, 2, "ret", "")]), folds)
        self.assertEqual(stub["class"], "placeholder")

    def test_fixture_matches_the_bodies(self):
        pairs = json.loads(PAIRS.read_text())
        rows = tool["load_rows"]()
        self.assertEqual([p["symbol"] for p in pairs["pairs"]], [r["symbol"] for r in rows])
        self.assertEqual(sum(pairs["summary"]["all"].values()), len(rows))
        by_name = {p["symbol"]: p for p in pairs["pairs"]}
        self.assertEqual(by_name["btdm_controller_rom_data_init"]["class"], "placeholder")
        self.assertEqual(by_name["r_unloaded_area_init"]["class"], "placeholder")

    @unittest.skipUnless(LIVE, "needs ESP-IDF, its toolchain and the rev3 ROM ELF")
    def test_c1_1_body_is_a_placeholder(self):
        import argparse
        import tempfile
        args = argparse.Namespace(rom_elf=ROM_ELF, ld_dir=IDF_LD, image=None)
        _scripts, rom, _images, folds = tool["setup"](args)
        rows = {r["symbol"]: r for r in tool["load_rows"]()}
        with tempfile.TemporaryDirectory() as tmp:
            archives = tool["Archives"](tmp)
            found = {}
            for name in ("btdm_controller_rom_data_init", "r_co_list_push_back", "r_llcp_pdu_handler_tab_p_get"):
                rom_fn = tool["rom_function"](rom, name, int(rows[name]["rom_address"], 16))
                found[name] = tool["compare"](rom_fn, tool["archive_function"](archives, rows[name]), folds)
        self.assertEqual(found["btdm_controller_rom_data_init"]["class"], "placeholder")
        self.assertEqual((found["btdm_controller_rom_data_init"]["rom_size"],
                          found["btdm_controller_rom_data_init"]["archive_size"]), (160, 2))
        self.assertEqual(found["r_co_list_push_back"]["class"], "equivalent")
        # Bug #57's shape: the same code, but the archive's getter returns a table of its own member
        getter = found["r_llcp_pdu_handler_tab_p_get"]
        self.assertEqual(getter["class"], "similar")
        self.assertEqual(getter["diff"], {"refs": {"archive_only": ["addr static:llcp_pdu_handler"],
                                                   "rom_only": ["addr llcp_pdu_handler"]}})

    @unittest.skipUnless(LIVE, "needs ESP-IDF, its toolchain and the rev3 ROM ELF")
    def test_exact_high_slot_exposes_archive_only_hook(self):
        import argparse
        import tempfile
        args = argparse.Namespace(rom_elf=ROM_ELF, ld_dir=IDF_LD, image=None)
        _scripts, rom, _images, folds = tool["setup"](args)
        row = {r["symbol"]: r for r in tool["load_rows"]()}["r_lld_per_adv_frm_isr"]
        with tempfile.TemporaryDirectory() as tmp:
            archives = tool["Archives"](tmp)
            rom_fn = tool["rom_function"](rom, row["symbol"], int(row["rom_address"], 16))
            result = tool["compare"](rom_fn, tool["archive_function"](archives, row), folds)
        self.assertEqual(result["class"], "differs")
        self.assertEqual(result["sets"]["calls"], {
            "archive_only": ["r_lld_per_adv_frm_isr_hook"], "rom_only": []})


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
