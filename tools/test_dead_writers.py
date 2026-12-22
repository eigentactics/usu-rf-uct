# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Controls for tools/dead_writers.py (the dead-writer reference scan, coordinator ruling 2026-12-22).

Synthetic archives (assembled with the ESP-IDF toolchain):
- a function whose section only branches inside itself is accepted;
- a call by name from another section is refused;
- a reference to a local label inside the function's section, from another section, is refused
  (no symbol names the function, so a name-only scan would miss it);
- an ESP-IDF header that declares the function is refused (public declaration).
Pinned archives (needs IDF_PATH):
- esp_smartconfig_internal_set_encrypt is accepted (the libsmartconfig dead writer);
- sc_set_key (called by esp_smartconfig_start_local) and esp_smartconfig_get_version (declared in
  esp_smartconfig.h) are refused.
Needs ESP-IDF v6.1.1 and its toolchain (tier 2)."""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SRC = """
    .section .text.f,"ax",@progbits
    .globl f
f:
    beqz a0, .Lin_f
    li a0, 1
.Lin_f:
    ret
    .section .text.h,"ax",@progbits
    .globl h
h:
{h_body}
    ret
"""


class Synthetic(unittest.TestCase):
    def setUp(self):
        import dead_writers
        self.dw = dead_writers
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "idf/components/x").mkdir(parents=True)
        self.addCleanup(shutil.rmtree, self.tmp)

    def archive(self, h_body):
        s = self.tmp / "a.s"
        s.write_text(SRC.format(h_body=h_body))
        o = self.tmp / "a.o"
        subprocess.run(["riscv32-esp-elf-as", "-march=rv32imc", "-o", str(o), str(s)], check=True)
        a = self.tmp / "liba.a"
        a.unlink(missing_ok=True)
        subprocess.run(["riscv32-esp-elf-ar", "rc", str(a), str(o)], check=True)
        return a

    def test_self_branch_only_is_accepted(self):
        ev = self.dw.check(["f"], self.tmp / "idf", [self.archive("    nop")])
        self.assertEqual(ev["names"], ["f"])

    def test_named_call_is_refused(self):
        with self.assertRaisesRegex(self.dw.DeadWriterRefused, r"f is referenced: liba\.a:a\.o \.rela\.text\.h"):
            self.dw.check(["f"], self.tmp / "idf", [self.archive("    call f")])

    def test_local_label_reference_is_refused(self):
        with self.assertRaisesRegex(self.dw.DeadWriterRefused, r"f is referenced: liba\.a:a\.o \.rela\.text\.h"):
            self.dw.check(["f"], self.tmp / "idf", [self.archive("    lui a0, %hi(.Lin_f)\n    addi a0, a0, %lo(.Lin_f)")])

    def test_idf_declaration_is_refused(self):
        (self.tmp / "idf/components/x/x.h").write_text("int f(int);\n")
        with self.assertRaisesRegex(self.dw.DeadWriterRefused, r"f is named in ESP-IDF components/x/x\.h"):
            self.dw.check(["f"], self.tmp / "idf", [self.archive("    nop")])


class Pinned(unittest.TestCase):
    def setUp(self):
        import dead_writers
        self.dw = dead_writers
        self.idf = os.environ["IDF_PATH"]

    def test_set_encrypt_is_dead(self):
        ev = self.dw.check(["esp_smartconfig_internal_set_encrypt"], self.idf)
        self.assertEqual(ev["archives"], 17)
        self.assertEqual(ev["defined_in"]["esp_smartconfig_internal_set_encrypt"],
                         ["libsmartconfig.a:sc_sniffer.o(.text.esp_smartconfig_internal_set_encrypt)"])

    def test_live_functions_are_refused(self):
        with self.assertRaisesRegex(self.dw.DeadWriterRefused, r"esp_smartconfig_start_local"):
            self.dw.check(["sc_set_key"], self.idf)
        with self.assertRaisesRegex(self.dw.DeadWriterRefused, r"esp_smartconfig_get_version is named in ESP-IDF "):
            self.dw.check(["esp_smartconfig_get_version"], self.idf)


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
