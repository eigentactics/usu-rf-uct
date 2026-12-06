# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ptrarity.py: function-pointer calls whose pointer type passes fewer registers than the routine
in the slot reads (#1384/#1386; verifier-audit-02/ptrarity/README.md).

C4-3 (r_emi_free_em_mapping_by_offset / emi_reset_em_mapping_by_offset, #1340) and C4-4
(r_ke_msg_free, #1385) called a table slot through a `void(void)` pointer type although the
routine there reads a0. The compiled C left a0 alone, so no differential run could see it.

- Parser: the source-side call finder on hand-written statements (no toolchain).
- FailFirst: the pre-fix C4-3 sources (20f31304^) and r_ke_msg_free as it stood at ebf01030 are
  SHORT; the fixed C4-3 sources are not.
The full `ptrarity.py --check` over every ledger source (about 90 s) is not here: it runs in
verify_tip's static lane (verify_tip.py PLAN, ("ptrarity", jobs)) next to the regress lanes.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
RV = HERE / "rv32-capacity"
ROOT = HERE.parent
# rv32-capacity has its own queue.py: import with it on sys.path, then restore sys.path and the
# stdlib queue so later tests in the run are unaffected (test_no_syspath_leak).
import queue as _stdlib_queue  # noqa: E402
_saved_path = list(sys.path)
sys.path[:0] = [str(HERE), str(RV)]
try:
    import ptrarity as pa  # noqa: E402
finally:
    sys.path[:] = _saved_path
    sys.modules["queue"] = _stdlib_queue

TOOLCHAIN = shutil.which("riscv32-esp-elf-gcc") is not None


def calls(stmt):
    return pa.indirect_calls(pa.strip(stmt), 0)


class Parser(unittest.TestCase):
    def test_typedef_cast_call(self):
        (callee, args), = calls("return ((get_index_fn)r_plf_funcs_p[46])();")
        self.assertEqual((callee, args), ("((get_index_fn)r_plf_funcs_p[46])", []))
        self.assertEqual(pa.index_bytes(callee), 184)

    def test_function_pointer_cast_is_not_a_call(self):
        got = calls("x = ((uint32_t (*)(uint32_t, const char *))r_plf_funcs_p[2])(0, \"emi.c\");")
        self.assertEqual([(c, len(a)) for c, a in got], [("((uint32_t (*)(uint32_t, const char *))r_plf_funcs_p[2])", 2)])

    def test_plain_casts_and_conditions_are_not_calls(self):
        self.assertEqual(calls("if (x) (void)foo(y);"), [])
        self.assertEqual(calls("v = (uint32_t)(a + b) + (void *volatile *)(t);"), [])

    def test_inline_asm(self):
        self.assertEqual(calls('__asm__ volatile ("jalr ra, 0(%[t])" : "+r"(a0) : [t] "r"(t));'), [("__asm__", None)])

    def test_nested_calls_in_completion_order(self):
        got = calls("log(1, ((ts_fn)osi[85])(), 3);")
        self.assertEqual([c for c, _a in got], ["((ts_fn)osi[85])"])  # `log` is a plain name: a direct call
        got = pa.indirect_calls(pa.strip("log(1, ((ts_fn)osi[85])(), 3);"), 0, {"log"})
        self.assertEqual([c for c, _a in got], ["((ts_fn)osi[85])", "log"])

    def test_byte_offset_accessors(self):
        self.assertEqual(pa.index_bytes("((t)(r_ip_funcs_p)[(1872) / 4u])"), 1872)
        self.assertEqual(pa.index_bytes("((f)slot(ip_table(), 1096))"), 1096)
        self.assertEqual(pa.index_bytes("((f)r_ip_funcs_p[1872 / sizeof(void *)])"), 1872)


@unittest.skipUnless(TOOLCHAIN, "needs the IDF toolchain")
class FailFirst(unittest.TestCase):
    """The class's known instances, before and after their fixes."""

    @classmethod
    def setUpClass(cls):
        def show(rev, path):
            try:
                return subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True, text=True,
                                      check=True).stdout
            except (OSError, subprocess.CalledProcessError):
                raise unittest.SkipTest("no Git history here (a testq slot copy)")
        rh = "targets/esp32c3/baseline/main/rate_helpers"
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.files = {}
        for name, rev, path in (
                ("old_free", "20f31304^", f"{rh}/r_emi_free_em_mapping_by_offset.c"),
                ("old_reset", "20f31304^", f"{rh}/emi_reset_em_mapping_by_offset.c"),
                ("fixed_free", "20f31304", f"{rh}/r_emi_free_em_mapping_by_offset.c"),
                ("fixed_reset", "20f31304", f"{rh}/emi_reset_em_mapping_by_offset.c"),
                ("ke_msg_free", "ebf01030", f"{rh}/r_ke_msg_free.c")):
            (d / f"{name}.c").write_text(show(rev, path))
            cls.files[name] = str(d / f"{name}.c")
        saved = list(sys.path)
        sys.path[:0] = [str(HERE), str(RV)]
        try:
            world, idf, regs_of, _t = pa.build_world()
            pa._W.update(world=world, idf=idf, regs_of=regs_of)
            cls.result = {k: pa.analyse(v) for k, v in cls.files.items()}
        finally:
            sys.path[:] = saved
            sys.modules["queue"] = _stdlib_queue

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def short(self, name):
        return [(c["function"], c["callees"] and sorted(c["callees"]), c["passed"], c["callee_regs"])
                for c in self.result[name]["calls"] if c.get("finding") == "SHORT"]

    def test_c43_old_sources_are_short(self):
        self.assertEqual(self.short("old_free"),
                         [("r_emi_free_em_mapping_by_offset", ["r_emi_get_em_mapping_idx_by_offset"], 0, [0])])
        self.assertEqual(self.short("old_reset"),
                         [("emi_reset_em_mapping_by_offset", ["r_emi_get_em_mapping_idx_by_offset"], 0, [0])])

    def test_c43_fixed_sources_are_not(self):
        self.assertEqual(self.short("fixed_free"), [])
        self.assertEqual(self.short("fixed_reset"), [])

    def test_c44_r_ke_msg_free_is_short(self):
        self.assertEqual(self.short("ke_msg_free"), [("r_ke_msg_free", ["r_ke_free"], 0, [0])])


if __name__ == "__main__":
    unittest.main()
