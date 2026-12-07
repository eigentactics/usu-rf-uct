#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The scan-queue bodies the RV32 oracle grades are the bodies the firmware links.

The oracle compiles a C body with no include path, so scan_queue_abi.h falls back to a local
layout of the three OSI slots these bodies call; firmware builds include ESP-IDF's
wifi_os_adapter.h. The C3_REPLACE_* pilot builds compile scan_check_hidden.c and
check_bss_queue.c with -D<name>=<name>_body under a counting wrapper. For every body, each of
those builds must give the same function bytes and the same relocations (by offset, type and
target symbol) as the oracle's build: the shim and the rename change nothing the oracle graded.
Tier 2 (tools/_needs.py: ESP-IDF and its RV32 compiler).
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import _needs
_needs.guard_module(__name__)

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "targets/esp32c3/baseline/main"
# oracle/rv32/candidate_input.py c_compile_command, without the tool lookup
FLAGS = ["-march=rv32imc", "-mabi=ilp32", "-Os", "-msmall-data-limit=0", "-ffreestanding", "-fno-common",
         "-ffunction-sections", "-fdata-sections"]
BODIES = ("scan_check_hidden", "check_bss_queue", "free_bss_info", "clear_bss_queue")
PILOT_RENAMED = ("scan_check_hidden", "check_bss_queue")


def build(source, out, extra=()):
    subprocess.run(["riscv32-esp-elf-gcc", *FLAGS, *extra, "-c", str(source), "-o", str(out)], check=True,
                   capture_output=True, text=True)


def function(obj, name, work):
    """(.text bytes, [(offset, type, symbol)]) of NAME's section, with NAME itself normalized."""
    section = f".text.{name}"
    blob = Path(work, "section.bin")
    subprocess.run(["riscv32-esp-elf-objcopy", "-O", "binary", f"--only-section={section}", str(obj), str(blob)],
                   check=True)
    relocs = subprocess.run(["riscv32-esp-elf-readelf", "-rW", str(obj)], check=True, capture_output=True,
                            text=True).stdout
    rows, inside = [], False
    for line in relocs.splitlines():
        if line.startswith("Relocation section"):
            inside = f"'.rela{section}'" in line
            continue
        fields = line.split()
        if inside and len(fields) >= 5 and re.fullmatch(r"[0-9a-f]{8}", fields[0]):
            rows.append((fields[0], fields[2], fields[4].replace(name, "<self>")))
    return blob.read_bytes(), rows


class SameCodeEveryBuild(unittest.TestCase):
    def test_shim_idf_header_and_pilot_rename_give_the_graded_code(self):
        idf = Path(os.environ["IDF_PATH"])
        with tempfile.TemporaryDirectory() as work:
            Path(work, "sdkconfig.h").write_text("#define CONFIG_IDF_TARGET_ESP32C3 1\n")
            idf_include = [f"-I{idf / 'components/esp_wifi/include'}", f"-I{work}"]
            for name in BODIES:
                source = MAIN / f"{name}.c"
                with self.subTest(body=name):
                    oracle = Path(work, f"{name}.oracle.o")
                    build(source, oracle)
                    graded = function(oracle, name, work)
                    self.assertTrue(graded[0], f"{name}: no .text.{name} in the oracle build")
                    firmware = Path(work, f"{name}.idf.o")
                    build(source, firmware, idf_include)
                    self.assertEqual(function(firmware, name, work), graded, f"{name}: IDF-header build differs")
                    if name in PILOT_RENAMED:
                        pilot = Path(work, f"{name}.pilot.o")
                        build(source, pilot, [*idf_include, f"-D{name}={name}_body"])
                        self.assertEqual(function(pilot, f"{name}_body", work), graded,
                                         f"{name}: pilot (renamed) build differs")


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
