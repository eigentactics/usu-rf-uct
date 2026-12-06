# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's high-word second pass, hiword (evidence/verifier-audit-01, class H;
section-hiword.md).

hiword.py imports pyelftools only inside stubs(), so it is loaded by path here without touching
sys.path; the trampoline runs on a real Unicorn RV32 CPU in a child process (uv), and stubs()
reads a toolchain-linked ELF there. verify.py's wiring is checked by the committed mutant
evidence.

- divmod64 is the true signed/unsigned 64-bit quotient and remainder (C truncation toward zero,
  INT64_MIN / -1 wraps), and None for a zero divisor.
- The varied high words are nonzero, positive as int32, and change with the case and the call;
  r_rwip_time_get's hus stays in 1..624.
- On Unicorn: a getter stub's low word is kept and its high word replaced; a __divdi3 stub
  that divides the low words returns the true 64-bit quotient; a main-pass (inactive) tracker
  only counts; a call another hook redirects is a Skip; a mapped trampoline page is refused.
- stubs() takes zero-size definitions as stubs and lists sized ones as real.
- HIWORD_EXEMPT starts empty; an entry needs a written reason (checked in verify.py's copy).
- H1..H4 survive on main (results/hiword/*-main.json) and fail in both modes on this verifier
  with the pass's call list in the diagnostic; the unmutated copies are accepted.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
UV = ["uv", "run", "-q", "--no-project", "--with", "unicorn==2.1.4", "--with", "pyelftools==0.33"]
EVIDENCE = ROOT / "evidence/verifier-audit-01/results/hiword"
MUTANTS = ("H1-ieee80211_hostap_send_beacon_process-tsf-high-word",
           "H2-wDev_record_ftm_data_local-t3-truncated",
           "H3-pm_beacon_monitor_tbtt_start-umoddi3-truncated",
           "H4-ieee80211_hostap_send_beacon_process-quotient-truncated")


def load():
    spec = importlib.util.spec_from_file_location("hiword_under_test", RV / "hiword.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def split(value):
    value &= (1 << 64) - 1
    return value & 0xFFFFFFFF, value >> 32


class Model(unittest.TestCase):
    def setUp(self):
        self.h = load()

    def call(self, name, u, v):
        return self.h.divmod64(name, *split(u), *split(v))

    def test_unsigned(self):
        u, v = 0x0000_0037_0003_2000, 102400
        self.assertEqual(self.call("__udivdi3", u, v), split(u // v))
        self.assertEqual(self.call("__umoddi3", u, v), split(u % v))
        big = 0xFFFF_FFFF_FFFF_FFFF
        self.assertEqual(self.call("__udivdi3", big, 3), split(big // 3))

    def test_signed_truncates_toward_zero(self):
        self.assertEqual(self.call("__divdi3", -7, 2), split(-3))
        self.assertEqual(self.call("__moddi3", -7, 2), split(-1))
        self.assertEqual(self.call("__divdi3", 7, -2), split(-3))
        self.assertEqual(self.call("__moddi3", 7, -2), split(1))
        self.assertEqual(self.call("__divdi3", -(1 << 40) - 5, 1000), split(-(((1 << 40) + 5) // 1000)))
        int64_min = 1 << 63
        self.assertEqual(self.call("__divdi3", int64_min, -1), split(int64_min))
        self.assertEqual(self.call("__moddi3", int64_min, -1), (0, 0))

    def test_high_word_differs_from_a_low_word_division(self):
        # wave21's __divdi3 stub: `div a0, a0, a2; li a1, 0`. A TSF above 2^32 gives a
        # different quotient on both words.
        u = (0x1234 << 32) | 0x32000
        self.assertNotEqual(self.call("__divdi3", u, 102400), (0x32000 // 102400, 0))

    def test_zero_divisor_keeps_the_stub(self):
        for name in self.h.DIVMOD:
            self.assertIsNone(self.call(name, 5, 0))

    def test_varied_words(self):
        seen = set()
        for index in range(20):
            for n in range(4):
                hi = self.h.high_word(index, n)
                self.assertTrue(0 < hi < 0x80000000, hi)
                seen.add(hi)
                self.assertTrue(1 <= self.h.rwip_hus(index, n) <= 624)
        self.assertEqual(seen, set(self.h.HI_WORDS))
        self.assertNotEqual(self.h.high_word(0, 0), self.h.high_word(0, 1))
        self.assertNotEqual(self.h.high_word(0, 0), self.h.high_word(1, 0))

    def test_scope(self):
        self.assertEqual(self.h.SKIP_FAMILIES, ("wave50", "wave51"))
        for name in ("hal_get_tsf_time", "tsf_hal_get_time", "hal_tsf_get_tbttstart",
                     "hal_get_time_to_sta_next_tbtt", "hal_mac_ftm_get_t3", "rwip_time_get_us",
                     "r_rwip_time_get", "__divdi3", "__moddi3", "__udivdi3", "__umoddi3"):
            self.assertIn(name, self.h.CALLEES)
        self.assertNotIn("__extendsfdf2", self.h.CALLEES)


class Exemptions(unittest.TestCase):
    def test_table_is_empty(self):
        text = (RV / "verify.py").read_text()
        self.assertRegex(text, r"\nHIWORD_EXEMPT = \{\}\n")
        body = re.search(r"def hiword_exempt\(name\):\n(.*?)\n\n", text, re.S).group(1)
        self.assertIn("needs a written reason", body)
        self.assertIn("is not a verify.py target", body)


CHILD = r"""
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("hiword_child", Path(sys.argv[1]) / "hiword.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
import unicorn as uc
from unicorn import riscv_const as rv
words = lambda *ws: b"".join(w.to_bytes(4, "little") for w in ws)
CALLER = words(0x100000ef,   # jal ra, +0x100   (getter stub at 0x10100)
               0x00a42023,   # sw a0, 0(s0)
               0x00b42223)   # sw a1, 4(s0)
CALLER2 = words(0x1c0000ef,  # at 0x10040: jal ra, +0x1c0 (div stub at 0x10200)
                0x00a42023, 0x00b42223)
GETTER = words(0x00500513, 0x00000593, 0x00008067)   # li a0, 5; li a1, 0; ret
DIV = words(0x02c54533, 0x00000593, 0x00008067)      # div a0, a0, a2; li a1, 0; ret

def machine(active, redirect=False, premap=False):
    cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
    cpu.mem_map(0x10000, 0x1000, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    cpu.mem_map(0x400000, 0x1000)
    if premap:
        cpu.mem_map(h.TRAMPOLINE, 0x1000)
    cpu.mem_write(0x10000, CALLER)
    cpu.mem_write(0x10040, CALLER2)
    cpu.mem_write(0x10100, GETTER)
    cpu.mem_write(0x10200, DIV)
    if redirect:   # a family hook that models the call and returns at once
        cpu.hook_add(uc.UC_HOOK_CODE, lambda c, a, s, _: c.reg_write(rv.UC_RISCV_REG_PC, c.reg_read(rv.UC_RISCV_REG_RA)),
                     begin=0x10100, end=0x10100)
    t = h.Tracker(cpu, uc, rv, {0x10100: "hal_get_tsf_time", 0x10200: "__divdi3"}, active)
    return cpu, t

def run(cpu, t, start, index, a=(0, 0, 0, 0)):
    t.reset(index)
    cpu.reg_write(rv.UC_RISCV_REG_S0, 0x400000)
    for k, v in enumerate(a):
        cpu.reg_write(rv.UC_RISCV_REG_A0 + k, v)
    cpu.emu_start(start, start + 12, count=100)
    lo, hi = (int.from_bytes(cpu.mem_read(0x400000 + 4 * k, 4), "little") for k in (0, 1))
    try:
        t.finish()
        verdict = "ok"
    except h.Skip as exc:
        verdict = "skip: " + str(exc)
    return [lo, hi, t.calls, verdict, hex(cpu.reg_read(rv.UC_RISCV_REG_RA))]

out = {}
cpu, t = machine(True)
out["getter"] = run(cpu, t, 0x10000, 4)
out["getter_hi"] = h.high_word(4, 0)
out["div"] = run(cpu, t, 0x10040, 2, (0, 7, 2, 0))          # 0x7_00000000 / 2
cpu, t = machine(False)
out["count_getter"] = run(cpu, t, 0x10000, 4)
out["count_div"] = run(cpu, t, 0x10040, 2, (0, 7, 2, 0))
cpu, t = machine(True, redirect=True)
out["redirect"] = run(cpu, t, 0x10000, 4)
try:
    machine(True, premap=True)
    out["premap"] = "accepted"
except ValueError as exc:
    out["premap"] = str(exc)
print(json.dumps(out))
"""

STUBS = r"""
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("hiword_child", Path(sys.argv[1]) / "hiword.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
found, real = h.stubs(sys.argv[2])
print(json.dumps([sorted(found.values()), real]))
"""

ASM = """
    .text
    .globl hal_get_tsf_time, __divdi3, __umoddi3, _start
_start:
    call hal_get_tsf_time
    call __divdi3
    call __umoddi3
    ret
hal_get_tsf_time:
    li a1, 0
    ret
__divdi3:
    ret
    .type __umoddi3, @function
__umoddi3:
    remu a0, a0, a2
    ret
    .size __umoddi3, . - __umoddi3
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class UnicornTrampoline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run([*UV, "python", "-B", "-c", CHILD, str(RV)], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise AssertionError(p.stderr[-2000:])
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    def test_getter_keeps_low_word_and_varies_high_word(self):
        lo, hi, calls, verdict, ra = self.out["getter"]
        self.assertEqual((lo, hi, calls, verdict), (5, self.out["getter_hi"], 1, "ok"))
        self.assertEqual(ra, "0x10004")  # ra restored as a plain return leaves it

    def test_div_returns_the_true_quotient(self):
        self.assertEqual(self.out["div"][:4], [0x80000000, 3, 1, "ok"])
        self.assertEqual(self.out["count_div"][:4], [0, 0, 1, "ok"])  # the stub's own low-word answer

    def test_main_pass_tracker_only_counts(self):
        self.assertEqual(self.out["count_getter"][:4], [5, 0, 1, "ok"])

    def test_redirected_call_is_skipped(self):
        self.assertTrue(self.out["redirect"][3].startswith("skip: hal_get_tsf_time call 0 redirected"),
                        self.out["redirect"])

    def test_mapped_trampoline_is_refused(self):
        self.assertIn("already mapped", self.out["premap"])


GCC = "riscv32-esp-elf-gcc"


@unittest.skipUnless(shutil.which("uv") and shutil.which(GCC), "needs uv and the ESP-IDF toolchain")
class StubSymbols(unittest.TestCase):
    def test_zero_size_definitions_are_stubs(self):
        with tempfile.TemporaryDirectory() as work:
            src, elf = Path(work) / "s.S", Path(work) / "s.elf"
            src.write_text(ASM)
            subprocess.run([GCC, "-march=rv32imc", "-mabi=ilp32", "-nostdlib", "-Wl,-Ttext=0x10000",
                            str(src), "-o", str(elf)], check=True, capture_output=True)
            p = subprocess.run([*UV, "python", "-B", "-c", STUBS, str(RV), str(elf)],
                               capture_output=True, text=True, cwd=ROOT)
            if p.returncode:
                raise AssertionError(p.stderr[-2000:])
        self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]),
                         [["__divdi3", "hal_get_tsf_time"], ["__umoddi3"]])


class ClassHEvidence(unittest.TestCase):
    def test_mutants_survive_main_and_fail_here(self):
        for name in MUTANTS:
            main = json.loads((EVIDENCE / f"{name}-main.json").read_text())
            here = json.loads((EVIDENCE / f"{name}.json").read_text())
            self.assertTrue(main["survivor"], name)
            for mode in ("normal", "strict"):
                self.assertEqual(main[mode]["outcome"], "accepted", (name, mode, "main"))
                self.assertEqual(here[mode]["outcome"], "behavior_failure", (name, mode))
                self.assertIn("hiword_retail_calls", here[mode]["diagnostic"], (name, mode))
            self.assertEqual(here["baseline"]["outcome"], "accepted", name)

    def test_h1_differs_after_the_tsf_high_word(self):
        d = json.loads((EVIDENCE / f"{MUTANTS[0]}.json").read_text())["normal"]["diagnostic"]
        retail, candidate = d["hiword_retail_calls"], d["hiword_candidate_calls"]
        self.assertEqual(retail[0], candidate[0])  # the same TSF, high word included
        self.assertEqual(retail[0][0], "hal_get_tsf_time")
        self.assertNotEqual(retail[1], candidate[1])  # __divdi3: the candidate passed a1 = 0


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
