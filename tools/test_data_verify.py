# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""data_verify: C definitions of retail data objects must match retail exactly."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import data_verify as dv

R32 = dv.R_RISCV_32


def retail_table():
    data = bytes(range(16)) + b"\0" * 8
    return dv.Obj("table", 24, 4, ".data.table", data, {16: (R32, ("sym", "encap", 0)),
                                                         20: (R32, ("sym", "decap", 0))})


class CompareTest(unittest.TestCase):
    def test_identical_is_whole(self):
        self.assertEqual(dv.compare(retail_table(), retail_table()), [])

    def test_small_data_counts_as_data(self):
        ours = retail_table()
        ours.section = ".sdata.table"
        self.assertEqual(dv.compare(retail_table(), ours), [])

    def test_negative_control_one_wrong_byte(self):
        ours = retail_table()
        ours.data = ours.data[:5] + b"\xff" + ours.data[6:]
        problems = dv.compare(retail_table(), ours)
        self.assertEqual(len(problems), 1)
        self.assertIn("1 byte(s) differ, first at +5", problems[0])

    def test_negative_control_pointer_to_wrong_symbol(self):
        ours = retail_table()
        ours.relocs[20] = (R32, ("sym", "encap", 0))
        problems = dv.compare(retail_table(), ours)
        self.assertEqual(problems, ["reloc +20: encap != retail decap"])

    def test_pointer_addend_matters(self):
        ours = retail_table()
        ours.relocs[16] = (R32, ("sym", "encap", 4))
        self.assertIn("reloc +16: encap+4 != retail encap", dv.compare(retail_table(), ours))

    def test_missing_and_extra_relocations(self):
        ours = retail_table()
        del ours.relocs[16]
        ours.relocs[8] = (R32, ("sym", "encap", 0))
        problems = dv.compare(retail_table(), ours)
        self.assertIn("reloc +16: none != retail encap", problems)
        self.assertIn("reloc +8: encap != retail none", problems)

    def test_reloc_slot_bytes_are_not_compared(self):
        ours = retail_table()
        ours.data = ours.data[:16] + b"\x01\x02\x03\x04" + ours.data[20:]
        self.assertEqual(dv.compare(retail_table(), ours), [])

    def test_layout(self):
        ours = retail_table()
        ours.size, ours.align, ours.section = 28, 8, ".rodata.table"
        problems = " ".join(dv.compare(retail_table(), ours))
        for word in ("size 28 != retail 24", "alignment 8 != retail 4", "section kind rodata"):
            self.assertIn(word, problems)

    def test_write_flag(self):
        # Bug #73: retail keeps cs_bt_pwr_tbl_idx2dbm_fpga in a read-only `.dram1.1`; the C
        # had it writable. The kind (dram) and the bytes agree, so only the flag tells them apart.
        retail = dv.Obj("t", 8, 4, ".dram1.1", b"\xf4" * 8, {}, False)
        ours = dv.Obj("t", 8, 4, ".dram1.1", b"\xf4" * 8, {}, True)
        self.assertEqual(dv.compare(retail, ours), ["writable .dram1.1 where retail's .dram1.1 is read-only"])
        ours.writable = False
        self.assertEqual(dv.compare(retail, ours), [])
        ours.writable = None  # unknown on one side: not compared
        self.assertEqual(dv.compare(retail, dv.Obj("t", 8, 4, ".dram1.1", b"\xf4" * 8)), [])

    def test_bss_against_data(self):
        retail = dv.Obj("x", 4, 4, ".bss.x", None)
        ours = dv.Obj("x", 4, 4, ".data.x", b"\0" * 4)
        self.assertTrue(any("PROGBITS where retail is not" in p for p in dv.compare(retail, ours)))
        self.assertEqual(dv.compare(retail, dv.Obj("x", 4, 4, ".sbss.x", None)), [])

    def test_strings_compare_by_content(self):
        retail = dv.Obj("v", 4, 4, ".data.v", b"\0" * 4, {0: (R32, ("str", b"eec362d"))})
        ours = dv.Obj("v", 4, 4, ".data.v", b"\0" * 4, {0: (R32, ("str", b"eec362d"))})
        self.assertEqual(dv.compare(retail, ours), [])
        ours.relocs[0] = (R32, ("str", b"eec362e"))
        self.assertEqual(len(dv.compare(retail, ours)), 1)

    def test_kinds(self):
        self.assertEqual([dv.kind(s) for s in (".rodata.a", ".srodata", ".dram1.2", ".data.a", ".sdata.b",
                                                ".bss.c", ".sbss", "COMMON", ".iram1.3", ".text.f")],
                         ["rodata", "rodata", "dram", "data", "data", "bss", "bss", "bss", "iram", "other"])


class LinkedTest(unittest.TestCase):
    """The linked slot must hold the address our image gives the retail target's name."""
    SYMBOLS = {"encap": {0x40380000}, "decap": {0x40380100}}

    def check(self, words):
        return dv.check_linked(retail_table(), 0x3fc90000, lambda a: words[a - 0x3fc90000],
                               lambda n: self.SYMBOLS.get(n, set()), lambda a: b"", lambda a, n: b"")

    def test_right_addresses(self):
        self.assertEqual(self.check({16: 0x40380000, 20: 0x40380100}), [])

    def test_negative_control_wrong_symbol(self):
        problems = self.check({16: 0x40380000, 20: 0x40380000})
        self.assertEqual(len(problems), 1)
        self.assertIn("linked +20: holds 0x40380000, decap is 0x40380100", problems[0])

    def test_trace_route_trampoline_is_the_same_target(self):
        # tools/wrap_trace.py: --wrap points the slot at __wrap_decap, which jumps straight to decap.
        symbols = dict(self.SYMBOLS, __wrap_decap={0x40390000}, __wrap_encap={0x40390010})
        check = lambda words: dv.check_linked(retail_table(), 0x3fc90000, lambda a: words[a - 0x3fc90000],
                                              lambda n: symbols.get(n, set()), lambda a: b"", lambda a, n: b"")
        self.assertEqual(check({16: 0x40380000, 20: 0x40390000}), [])
        # Another symbol's trampoline is still the wrong target.
        self.assertEqual(len(check({16: 0x40380000, 20: 0x40390010})), 1)

    def test_undefined_target(self):
        retail = dv.Obj("t", 4, 4, ".data.t", b"\0" * 4, {0: (R32, ("sym", "nowhere", 0))})
        problems = dv.check_linked(retail, 0, lambda a: 0, lambda n: set(), None, None)
        self.assertEqual(problems, ["linked +0: nowhere is not defined in the image"])


def toolchain():
    try:
        import elftools  # noqa: F401
    except ImportError:
        return None
    gcc = shutil.which(dv.tool("gcc"))
    return gcc if gcc and shutil.which(dv.tool("ld")) else None


@unittest.skipUnless(toolchain(), "needs pyelftools and the RISC-V toolchain")
class ObjectFileTest(unittest.TestCase):
    """End to end on real objects: a 'retail' object, our C, linked with a map."""
    RETAIL = r'''
        extern void encap(void); extern void decap(void);
        struct cipher { unsigned char hdr[16]; void (*e)(void); void (*d)(void); };
        __attribute__((section(".data.cipher"))) struct cipher cipher = {{3, 0, 0, 0, 8}, encap, decap};
        __attribute__((section(".data.version"))) const char *version = "eec362d";
        __attribute__((section(".bss.state"))) unsigned int state[3];
        void use(void) { }
    '''
    FUNCS = "void encap(void) {} void decap(void) {} void _start(void) {}"

    def build(self, ours):
        work = Path(self.tmp.name)
        objs = []
        for name, text in (("retail", self.RETAIL), ("ours", ours), ("funcs", self.FUNCS)):
            (work / f"{name}.c").write_text(text)
            subprocess.run([dv.tool("gcc"), "-march=rv32imc", "-mabi=ilp32", "-O2", "-msmall-data-limit=0",
                            "-fdata-sections", "-c", str(work / f"{name}.c"), "-o", str(work / f"{name}.o")],
                           check=True)
            objs.append(work / f"{name}.o")
        image = work / "image"
        image.mkdir(exist_ok=True)
        subprocess.run([dv.tool("ld"), "-o", str(image / "c3_diagnostic.elf"), "-Map", str(image / "c3_diagnostic.map"),
                        "-e", "_start", "-Ttext=0x40380000", "-Tdata=0x3fc90000", str(objs[1]), str(objs[2])],
                       check=True)
        retail = dv.ObjectFile((work / "retail.o").read_bytes(), "retail.o")
        linked = dv.Image(image)
        self.addCleanup(linked.close)
        return retail, linked

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def grade(self, ours, name):
        retail, image = self.build(ours)
        index, offset, size = retail.find(name)
        robj = retail.obj(name, index, offset, size)
        mine, address, _source, problems = dv.linked_obj(image, name)
        return problems + dv.compare(robj, mine) + dv.check_linked(robj, address, image.word, image.resolve,
                                                                  image.string, image.read)

    GOOD = r'''
        extern void encap(void); extern void decap(void);
        struct layout { unsigned char b0[16]; void *p16; void *p20; };
        __attribute__((section(".data.cipher"), aligned(4)))
        struct layout cipher = {{3, 0, 0, 0, 8}, (void *)encap, (void *)decap};
        __attribute__((section(".data.version"), aligned(4))) void *version[1] = {(void *)"eec362d"};
        __attribute__((section(".bss.state"), aligned(4))) unsigned char state[12];
    '''

    def test_transcription_is_whole(self):
        for name in ("cipher", "version", "state"):
            self.assertEqual(self.grade(self.GOOD, name), [], name)

    def test_negative_control_one_wrong_byte(self):
        problems = self.grade(self.GOOD.replace("{3, 0, 0, 0, 8}", "{3, 0, 0, 0, 9}"), "cipher")
        self.assertEqual(problems, ["1 byte(s) differ, first at +4: 0x09 != retail 0x08"])

    def test_negative_control_pointer_to_wrong_symbol(self):
        problems = self.grade(self.GOOD.replace("(void *)decap}", "(void *)encap}"), "cipher")
        self.assertIn("reloc +20: encap != retail decap", problems)
        self.assertTrue(any(p.startswith("linked +20: holds") for p in problems), problems)

    def test_wrong_string_and_alignment(self):
        self.assertTrue(self.grade(self.GOOD.replace('"eec362d"', '"eec362e"'), "version"))
        self.assertIn("alignment 1 != retail 4",
                      self.grade(self.GOOD.replace("aligned(4))) unsigned char state", "aligned(1))) unsigned char state"),
                                 "state"))


class LedgerTest(unittest.TestCase):
    def test_rows_are_data_rows_with_sources(self):
        root = Path(dv.ROOT)
        pinned = {line.split()[1] for line in dv.PINNED.read_text().splitlines() if line.strip()}
        entries = dv.data_entries()
        for key, entry in entries.items():
            self.assertEqual(entry["kind"], "data", key)
            self.assertIn(entry["archive"], pinned, key)
            self.assertTrue((root / entry["source"]).is_file(), key)
            self.assertIn(entry.get("coverage"), ("whole", "fail", "unlinked", "rom", "pending"), key)
        functions = json.loads(dv.LEDGER.read_text())["entries"]
        self.assertFalse(set(entries) & set(functions), "data keys must not shadow function keys")

    def test_members_list_matches_ledger(self):
        self.assertEqual(dv.MEMBERS.read_text(), dv.members_text(dv.data_entries()))

    def test_build_only_rows_are_compiled_by_their_option_block(self):
        row = {"archive": "components/x/libx.a", "member": "m.o", "source": "s.c", "coverage": "whole"}
        self.assertEqual(len(dv.members_text({"a": row, "b": {**row, "only": "C3_X"}}).splitlines()), 2)
        self.assertEqual(len(dv.members_text({"b": {**row, "only": "C3_X"}}).splitlines()), 1)
        cmake = (Path(dv.ROOT) / "targets/esp32c3/baseline/CMakeLists.txt").read_text()
        for key, entry in dv.data_entries().items():
            if entry.get("only"):
                self.assertEqual(entry["only"], "C3_ROM_OVERRIDE_BT", key)
                stem = Path(entry["source"]).stem.removeprefix("btdm_data_")
                self.assertRegex(cmake, rf"foreach\(name [^)]*\b{stem}\b", key)

    def test_members_drop_only_when_graded(self):
        row = {"archive": "components/x/libx.a", "member": "m.o", "source": "s.c"}
        text = dv.members_text({"a": {**row, "coverage": "whole"}, "b": {**row, "coverage": "unlinked"}})
        self.assertTrue(text.splitlines()[1].endswith(" drop"))
        for other in ("pending", "fail"):
            text = dv.members_text({"a": {**row, "coverage": "whole"}, "b": {**row, "coverage": other}})
            self.assertTrue(text.splitlines()[1].endswith(" keep"), other)
        text = dv.members_text({"b": {**row, "coverage": "unlinked"}})
        self.assertTrue(text.splitlines()[1].endswith(" keep"))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
