# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""wave49's esp_crc8 return models agree with the real C3 ROM esp_crc8.

wave49_callbacks.TARGET_RETURN_MODEL computes esp_crc8 for TOUCH_Deal_with (opt-in
per case through CRC8_MODEL) and sc_cmp_bssid_crc. Retail and C both call the same
stub, so a wrong model would leave the two runs identical and hide behind them.
This runs the rev3 mask ROM body (esp_crc8 = 0x4004a3ee, executable in
tools/rom-survey/rom_exec.json) through rom_image.call() on random buffers,
lengths 0 to 300 (0 and 1 included), with random values in the other argument
registers, and checks both models' return values against it.

esp_crc8(p, len) has no initial-value argument: the ROM body starts with
`li a5,0` (0x4004a3f0) and reads only a0 and a1, so "a non-zero initial value"
is covered by filling a2..a7 with random words and by buffers whose first bytes
are non-zero.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"
ROM_ELF = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32c3_rev3_rom.elf"

CHECK = r"""
import random, sys
sys.path.insert(0, sys.argv[1])
import rom_image as r
import wave49_callbacks as w
import unicorn as uc

rnd = random.Random(0xC8C8)
BUF = 0x3fc90000
cpu = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
cpu.mem_map(0x400000, 0x4000)                       # arena: esp_crc8's RET slot
cpu.mem_map(BUF, 0x1000)
cpu.mem_write(w.RET_MAP["esp_crc8"], w.CRC8_MODEL.to_bytes(4, "little"))
touch = w.TARGET_RETURN_MODEL["TOUCH_Deal_with"]["esp_crc8"]
bssid = w.TARGET_RETURN_MODEL["sc_cmp_bssid_crc"]["esp_crc8"]
lengths = [0, 1, 2, 6, 7, 32, 255, 256, 300] + [rnd.randrange(0, 301) for _ in range(300)]
for n in lengths:
    data = bytes([rnd.randrange(1, 256)]) + bytes(rnd.getrandbits(8) for _ in range(299))
    junk = [rnd.getrandbits(32) for _ in range(6)]
    rom = r.call("esp_crc8", (BUF, n, *junk), data)[0]
    assert rom == w._crc8_maxim(data[:n]), ("_crc8_maxim", n, rom)
    cpu.mem_write(BUF, data)
    assert touch(cpu, BUF, n) == rom, ("TOUCH_Deal_with", n)
    assert bssid(cpu, BUF, n) == rom, ("sc_cmp_bssid_crc", n)
# Without the opt-in marker the TOUCH_Deal_with model returns the RET slot unchanged.
cpu.mem_write(w.RET_MAP["esp_crc8"], (0x5a).to_bytes(4, "little"))
assert touch(cpu, BUF, 6) == 0x5a
print("ok", len(lengths))
"""


@unittest.skipUnless(shutil.which("uv") and ROM_ELF.is_file(), "needs uv and the ROM ELF")
class Crc8Model(unittest.TestCase):
    def test_rom_esp_crc8_is_executable(self):
        table = json.loads((ROOT / "tools/rom-survey/rom_exec.json").read_text())["functions"]
        self.assertTrue(table["esp_crc8"]["executable"])
        self.assertEqual(table["esp_crc8"]["address"], "0x4004a3ee")

    def test_models_match_rom(self):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("ok", p.stdout)


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
