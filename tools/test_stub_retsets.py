# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/stub_retsets.py on objects compiled here (no SDK archives): a known-positive callee chain,
each marker kind, and a planted wrong-return mutant that --expect must reject.

Needs riscv32-esp-elf-gcc and binutils on PATH (skipped otherwise, e.g. in clean-clone CI); rd.py is
the tracked review-05 copy (stub_retsets' default RD_TOOLS)."""
import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("stub_retsets", ROOT / "tools" / "stub_retsets.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

# leaf lives in its own translation unit so the compiler cannot fold its returns into callers.
LEAF = r"""
int leaf(int x) { if (x > 5) return 0x3001; return 7; }              /* {7, 0x3001} */
"""
SRC = r"""
int leaf(int x);
/* Not path-sensitive: r's whole set reaches the return, so {7, 0x3001, RET_MID}. */
int mid(int x) { int r = leaf(x); if (r == 7) return RET_MID; return r; }
int tailf(int x) { return leaf(x + 1); }                              /* tail call: {7, 0x3001} */
extern volatile int g;
int ld(void) { return g; }                                            /* load marker */
int ident(int x) { return x; }                                        /* ENTRY */
int ind(int (*f)(void)) { return f(); }                               /* indirect tail jump */
"""
GCC = "riscv32-esp-elf-gcc"


@unittest.skipUnless(shutil.which(GCC) and shutil.which("riscv32-esp-elf-objdump"), "needs the RISC-V toolchain")
class StubRetsets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "t.c").write_text(SRC)
        (d / "leaf.c").write_text(LEAF)
        cc = [GCC, "-O2", "-ffunction-sections", "-march=rv32imc", "-mabi=ilp32", "-c"]
        subprocess.run(cc + [str(d / "leaf.c"), "-o", str(d / "leaf.o")], check=True)
        cls.objs = {}
        for tag, ret in (("good", "0x102"), ("mutant", "0x103")):
            o = d / f"{tag}.o"
            subprocess.run(cc + [f"-DRET_MID={ret}", str(d / "t.c"), "-o", str(o)], check=True)
            cls.objs[tag] = [str(o), str(d / "leaf.o")]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_tool(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = S.main(list(argv))
        return code, buf.getvalue()

    def sets(self, obj, *funcs):
        js = Path(self.tmp.name) / "out.json"
        code, out = self.run_tool(*funcs, "--json", str(js), "--objects", *obj)
        self.assertEqual(code, 0, out)
        return json.loads(js.read_text())

    def test_known_positive_callee_chain(self):
        got = self.sets(self.objs["good"], "leaf", "mid", "tailf")
        self.assertEqual(got["leaf"], ["0x3001", "0x7"])
        self.assertEqual(got["mid"], ["0x102", "0x3001", "0x7"])
        self.assertEqual(got["tailf"], ["0x3001", "0x7"])

    def test_markers(self):
        got = self.sets(self.objs["good"], "ld", "ident", "ind")
        self.assertEqual(len(got["ld"]), 1)
        self.assertTrue(got["ld"][0].startswith("lw@"), got["ld"])
        self.assertEqual(got["ident"], ["ENTRY"])
        self.assertEqual(len(got["ind"]), 1)
        self.assertTrue(got["ind"][0].startswith("INDIRECT"), got["ind"])

    def test_expect_accepts_the_true_table(self):
        code, out = self.run_tool("mid", "--expect", "mid=0x3001,0x102,7", "--objects", *self.objs["good"])
        self.assertEqual(code, 0, out)
        self.assertNotIn("MISMATCH", out)

    def test_planted_wrong_return_is_caught(self):
        code, out = self.run_tool("mid", "--expect", "mid=0x3001,0x102,7", "--objects", *self.objs["mutant"])
        self.assertEqual(code, 1, out)
        self.assertIn("MISMATCH mid", out)
        self.assertIn("0x103", out)


if __name__ == "__main__":
    unittest.main()
