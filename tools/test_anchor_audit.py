# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""evidence/c3-snowball-07/anchor-audit: anchorrefs.py and anchordiff.py find a store made through a
section anchor, which a symbol-name scan misses. This is the g_offchan_packet_lifetime pattern
(libnet80211 wl_offchan.o stores through .LANCHOR18) rebuilt in a small assembled object, so the test
needs no retail archive. Skipped without the RISC-V toolchain."""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUD = ROOT / "evidence/c3-snowball-07/anchor-audit"
NVSSCAN = ROOT / "evidence/c3-snowball-07/smartconfig/infeasible-review-29/reviewer/tools/nvsscan.py"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, AUD / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# writer: stores through the anchor only (what GCC emits inside the defining member).
# reader: loads the object by name. other: a second member that names it (a by-name load).
DEFINING = """
    .option norvc
    .section .bss.lifetime,"aw",@nobits
    .p2align 2
.LANCHOR9:
    .globl lifetime
    .type lifetime,@object
    .size lifetime,4
lifetime:
    .zero 4
    .section .text.writer,"ax",@progbits
    .globl writer
    .type writer,@function
writer:
    lui  a5,%hi(.LANCHOR9)
    li   a4,7
    sw   a4,%lo(.LANCHOR9)(a5)
    ret
    .size writer,.-writer
    .section .text.reader,"ax",@progbits
    .globl reader
    .type reader,@function
reader:
    lui  a5,%hi(lifetime)
    lw   a0,%lo(lifetime)(a5)
    ret
    .size reader,.-reader
"""
OTHER = """
    .option norvc
    .section .text.other,"ax",@progbits
    .globl other
    .type other,@function
other:
    lui  a5,%hi(lifetime)
    lw   a0,%lo(lifetime)(a5)
    ret
    .size other,.-other
"""


@unittest.skipUnless(shutil.which("riscv32-esp-elf-as") and shutil.which("riscv32-esp-elf-ar"),
                     "needs the RISC-V toolchain")
class AnchorAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        for name, src in (("def", DEFINING), ("oth", OTHER)):
            (d / f"{name}.S").write_text(src)
            subprocess.run(["riscv32-esp-elf-as", "-march=rv32imc", str(d / f"{name}.S"), "-o", str(d / f"{name}.o")],
                           check=True)
        cls.archive = str(d / "libt.a")
        subprocess.run(["riscv32-esp-elf-ar", "rcs", cls.archive, str(d / "def.o"), str(d / "oth.o")], check=True)
        cls.AR = _load("anchorrefs")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_anchorrefs_finds_the_anchor_store(self):
        r = self.AR.scan([self.archive], {"lifetime"})["lifetime"]
        self.assertEqual([(d["member"], d["section"]) for d in r["definitions"]], [("def.o", ".bss.lifetime")])
        stores = [x for x in r["refs"] if x["kind"] == "store"]
        self.assertEqual(len(stores), 1)
        self.assertEqual(stores[0]["section"], ".text.writer")
        self.assertNotEqual(stores[0]["via"], "lifetime")  # reached only through a local alias
        by_name = {(x["member"], x["kind"]) for x in r["refs"] if x["via"] == "lifetime"}
        self.assertIn(("oth.o", "load"), by_name)
        self.assertNotIn("store", {k for _, k in by_name})  # the symbol-name view sees no store

    @unittest.skipUnless(NVSSCAN.is_file(), "needs review 29's nvsscan.py")
    def test_anchordiff_reports_the_store_as_hidden(self):
        AD = _load("anchordiff")
        out = io.StringIO()
        argv = sys.argv
        sys.argv = ["anchordiff.py", "lifetime", "--nvsscan", str(NVSSCAN), "--archives", self.archive]
        try:
            with contextlib.redirect_stdout(out):
                AD.main()
        finally:
            sys.argv = argv
        text = out.getvalue()
        hidden = [l for l in text.splitlines() if l.strip().startswith("HIDDEN ")]
        self.assertEqual(len(hidden), 1, text)
        self.assertIn("writer", hidden[0])
        self.assertIn("HIT", hidden[0])


if __name__ == "__main__":
    unittest.main()
