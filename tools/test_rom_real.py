# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The opt-in ROM-real verifier pass (evidence/rom-real-01/README.md).

Static parts (always): the checked-in ROM classification is fresh, its verdicts
on known functions, and rom_real.py's table and guard. Emulator parts (uv, the
RISC-V toolchain and the pinned SDK): ROM libgcc/libc/crc run standalone and
agree with Python references, the DRAM window matches ROM _init, and a
deliberate sms4_decap bug passes the stubbed pass but fails the ROM-real one.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
SURVEY = ROOT / "tools/rom-survey"
ROM_ELF = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf"
SDK = Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3/libnet80211.a"
sys.path.insert(0, str(ROOT / "tools"))  # tools/ is already on sys.path under discover
import syspath_guard  # noqa: E402

with syspath_guard.rv32_capacity():
    import rom_real

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave


def _objdump():
    if shutil.which("riscv32-esp-elf-objdump"):
        return True
    return bool(list((Path.home() / ".espressif/tools/riscv32-esp-elf").glob("*/riscv32-esp-elf/bin/riscv32-esp-elf-objdump")))


def _emulator():
    return shutil.which("uv") and ROM_ELF.is_file() and _objdump()


class Classification(unittest.TestCase):
    table = json.loads((SURVEY / "rom_exec.json").read_text())["functions"]

    def test_known_verdicts(self):
        for name in ("__udivdi3", "__umoddi3", "__divsf3", "__adddf3", "memcpy", "memset", "memcmp",
                     "strlen", "crc32_le", "rom_txbbgain_to_index", "ieee80211_gettid", "trc_calc_duration"):
            self.assertTrue(self.table[name]["executable"], name)
        for name in ("ets_delay_us", "rom_i2c_writeReg", "esp_rom_spiflash_read", "Cache_Invalidate_ICache_All",
                     "ets_intr_lock", "malloc", "__assert_func", "rom_phy_bbpll_cal"):
            self.assertFalse(self.table[name]["executable"], name)
            self.assertTrue(self.table[name]["reasons"], name)

    def test_executable_closure(self):
        # Every direct callee of an executable function is executable.
        for name, entry in self.table.items():
            if entry["executable"]:
                for callee in entry["direct_callees"]:
                    self.assertTrue(self.table[callee]["executable"], f"{name} -> {callee}")

    @unittest.skipUnless(ROM_ELF.is_file() and _objdump(), "needs the ROM ELF and riscv32-esp-elf-objdump")
    def test_table_is_fresh(self):
        p = subprocess.run([sys.executable, "-B", str(SURVEY / "classify_rom_exec.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)


class Table(unittest.TestCase):
    def test_every_opt_in_is_executable(self):
        ok = rom_real.executable()
        for name, callees in list(rom_real.ROM_REAL.items()) + list(rom_real.ROM_REAL_FAMILIES.items()):
            self.assertFalse(set(callees) - ok, name)

    def test_guard_rejects_hardware_callee(self):
        saved = dict(rom_real.ROM_REAL)
        try:
            rom_real.ROM_REAL["sms4_decap"] = {"ets_delay_us"}
            with self.assertRaises(ValueError):
                rom_real.spec("sms4_decap", "wave6")
        finally:
            rom_real.ROM_REAL.clear()
            rom_real.ROM_REAL.update(saved)

    def test_disabled_and_unlisted(self):
        self.assertIsNone(rom_real.spec("chm_get_current_channel", "manager"))
        old = os.environ.get("C3_ROM_REAL")
        os.environ["C3_ROM_REAL"] = "0"
        try:
            self.assertIsNone(rom_real.spec("sms4_decap", "wave6"))
        finally:
            if old is None:
                del os.environ["C3_ROM_REAL"]
            else:
                os.environ["C3_ROM_REAL"] = old


EMULATOR_CHECK = r"""
import random, struct, sys, zlib
sys.path.insert(0, sys.argv[1])
import rom_image as r
from elftools.elf.elffile import ELFFile
rnd = random.Random(7)
for _ in range(200):
    n, d = rnd.getrandbits(64), rnd.getrandbits(rnd.choice((8, 33, 64))) or 1
    q = r.call("__udivdi3", (n & 0xffffffff, n >> 32, d & 0xffffffff, d >> 32))
    m = r.call("__umoddi3", (n & 0xffffffff, n >> 32, d & 0xffffffff, d >> 32))
    assert q[0] | q[1] << 32 == n // d and m[0] | m[1] << 32 == n % d, (n, d)
f = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
g = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
for a, b in ((1.5, 0.25), (-3.0, 7.0), (1e30, 1e-3), (1.0, 3.0)):
    a, b = g(a), g(b)
    assert r.call("__divsf3", (f(a), f(b)))[0] == f(struct.unpack("<f", struct.pack("<f", a / b))[0])
assert r.call("__divsf3", (f(-1.0), 0))[0] == 0xff800000          # -1/0 = -inf
assert r.call("__divsf3", (0, 0))[0] & 0x7fc00000 == 0x7fc00000   # 0/0 = NaN
buf = bytes(rnd.getrandbits(8) for _ in range(300))
assert r.call("crc32_le", (0, 0x3fc90000, len(buf)), buf)[0] == zlib.crc32(buf)
assert r.call("strlen", (0x3fc90000,), b"radio\0xx")[0] == 5
assert r.call("memcmp", (0x3fc90000, 0x3fc90004, 4), b"abcdabce")[0] == 0xffffffff
out = r.call("memset", (0x3fc90001, 0x5a, 37), bytes(64))[2]
assert out == b"\0" + b"Z" * 37 + bytes(26)
# The DRAM window equals the ELF's initialised sections inside it (zero elsewhere).
window = bytearray(r.RESERVED[1] - r.RESERVED[0])
with r.ROM_ELF.open("rb") as s:
    for sec in ELFFile(s).iter_sections():
        a = sec["sh_addr"]
        if sec["sh_type"] == "SHT_PROGBITS" and sec.data_size and r.RESERVED[0] <= a < r.RESERVED[1] \
                and not sec.name.startswith(".bss") and sec.name != ".data_btdm":
            # .data_btdm is not in _init's unpack table (0x40059200 is _data_end_btdm_rom):
            # the BT controller's own ROM init fills it, so _init leaves it zero.
            window[a - r.RESERVED[0]:a - r.RESERVED[0] + sec.data_size] = sec.data()
assert bytes(window) == r.rom()[2]
# ...and _init's descriptor tables copy every .data byte of the window.
text = r.rom()[0]
copied = set()
for d in range(r.UNPACK[0], r.UNPACK[1], 16):
    copied.update(range(r._word(text, d), r._word(text, d + 4)))
assert all(r.RESERVED[0] + i in copied for i, b in enumerate(window) if b), "data outside the unpack table"
assert r.rom()[2][0x3fcdf0d4 - r.RESERVED[0]:][:4] != bytes(4)    # net80211_rom_version
print("ok")
"""


# The wave31/wave42 libgcc models at a zero divisor equal ROM (rom-real-01 finding 1):
# signed infinities and NaN from __divsf3, ROM's quotient and remainder from
# __udivdi3/__umoddi3, and ordinary division unchanged.
DIV0_CHECK = r"""
import struct, sys
sys.path.insert(0, sys.argv[1])
from unicorn import riscv_const as rv
import rom_image as r, wave31_callbacks as w31, wave42_callbacks as w42

class Cpu:
    def __init__(self, regs): self.r = dict(regs)
    def reg_read(self, k): return self.r.get(k, 0)
    def reg_write(self, k, v): self.r[k] = v & 0xFFFFFFFF
    def mem_read(self, a, n): return bytes(n)
    def mem_write(self, a, b): pass

class M:
    name = "div0_check"
    def __init__(self): self.band_calls = []; self.calls = []
    def __getattr__(self, k): return []

A = [rv.UC_RISCV_REG_A0 + i for i in range(4)]
def run(mod, name, args):
    cpu = Cpu(zip(A, args))
    if mod is w31: w31.observe(M(), name, 0x400000, cpu, rv)
    else: w42.handle(M(), name, cpu, 0x400000)
    return cpu.r[A[0]], cpu.r.get(A[1], 0)
f = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
for n in (0, 1, 10, 0xffffffff, 1 << 40, (1 << 64) - 1, 12345678901234):
    args = (n & 0xffffffff, n >> 32, 0, 0)
    want_q, want_m = r.call("__udivdi3", args)[:2], r.call("__umoddi3", args)[:2]
    assert run(w42, "__udivdi3", args) == want_q, n
    assert run(w42, "__umoddi3", args) == want_m, n
    assert run(w31, "__umoddi3", args) == want_m, n
for a in (1.0, -1.0, 0.0, -0.0, 3.4e38, float("inf")):
    for b in (0.0, -0.0):
        want = r.call("__divsf3", (f(a), f(b)))[0]
        assert run(w31, "__divsf3", (f(a), f(b)))[0] == want, (a, b)
        assert run(w42, "__divsf3", (f(a), f(b)))[0] == want, (a, b)
assert r.call("__divsf3", (f(-1.0), 0))[0] == 0xff800000 and r.call("__divsf3", (0, 0))[0] == 0x7fc00000
assert run(w42, "__udivdi3", (100, 0, 7, 0)) == (14, 0) and run(w42, "__umoddi3", (100, 0, 7, 0)) == (2, 0)
print("ok")
"""


@unittest.skipUnless(_emulator(), "needs uv, the ROM ELF and the RISC-V toolchain")
class Emulator(unittest.TestCase):
    def test_rom_functions_standalone(self):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", EMULATOR_CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("ok", p.stdout)

    def test_division_models_match_rom_at_zero(self):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", DIV0_CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("ok", p.stdout)

    @unittest.skipUnless(SDK.is_file(), "needs the pinned ESP-IDF SDK")
    def test_deliberate_bug_caught_only_by_rom_real(self):
        """sms4_decap masks ieee80211_gettid's result to 4 bits. The stub returns a
        fixture TID (0..15), so the stubbed pass accepts; the ROM returns 16 for a
        non-QoS data frame, so the key record index differs in the ROM-real pass."""
        source = (RV / "candidates/sms4_decap.c").read_text()
        line = "uint8_t tid = ieee80211_gettid(load_ptr32(desc + 4));"
        self.assertIn(line, source)
        with tempfile.TemporaryDirectory() as d:
            bug = Path(d) / "sms4_decap.c"
            bug.write_text(source.replace(line, line[:-1] + " & 0xf;"))
            outcomes = {}
            for mode in ("0", "1"):
                receipt = Path(d) / f"r{mode}.json"
                env = dict(os.environ, C3_ROM_REAL=mode)
                subprocess.run(["uv", "run", "-q", "--script", str(RV / "verify.py"), "sms4_decap", str(bug),
                                "--receipt", str(receipt)], cwd=ROOT, env=env, capture_output=True)
                outcomes[mode] = json.loads(receipt.read_text())
            self.assertEqual(outcomes["0"]["outcome"], "accepted")
            self.assertEqual(outcomes["1"]["outcome"], "behavior_failure")
            self.assertTrue(outcomes["1"].get("rom_real_failure"))


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
