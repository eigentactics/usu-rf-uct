#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Audit that no S3 ROM linker-script assignment shadows our pure-C Wi-Fi MAC.

Two checks:
  1. script: symbols defined in our libnet80211.a/libpp.a/libcore.a that are still
     assigned (not commented out) in esp32s3.rom.noromwifi.ld;
  2. elf (per ELF given): of those defined symbols, any that the final ELF resolves to
     a ROM address (0x40000000..0x40060000, or the ROM data range 0x3fceb000..0x3fd00000
     used by sta_rxcb and friends) instead of our code.
Exit status 1 if either count is non-zero.

  audit_rom_shadow.py --libs-dir local/s3-build [ELF ...]
"""
import argparse, pathlib, re, subprocess, sys

PORT = pathlib.Path(__file__).resolve().parent
LIBS = ("libnet80211.a", "libpp.a", "libcore.a")
ASSIGN = re.compile(r"^\s*(?:PROVIDE\s*\(\s*)?([A-Za-z_][\w.]*)\s*=\s*(0x[0-9a-fA-F]+)")
ROM_RANGES = ((0x40000000, 0x40060000), (0x3FCEB000, 0x3FD00000))


def defined(lib):
    out = subprocess.check_output(["xtensa-esp32s3-elf-nm", "--defined-only", str(lib)], text=True)
    return {l.split()[2] for l in out.splitlines() if len(l.split()) == 3 and l.split()[1] in "TtDdBbRr"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--libs-dir", required=True)
    ap.add_argument("--rom-ld", default=str(PORT / "esp32s3.rom.noromwifi.ld"))
    ap.add_argument("elfs", nargs="*")
    a = ap.parse_args()
    ours = set().union(*(defined(pathlib.Path(a.libs_dir) / l) for l in LIBS))
    active = {}
    for line in pathlib.Path(a.rom_ld).read_text().splitlines():
        if line.lstrip().startswith(("/*", "*", "//")):
            continue
        m = ASSIGN.match(line)
        if m:
            active[m.group(1)] = int(m.group(2), 16)
    shadow = sorted(set(active) & ours)
    print(f"script: {len(ours)} symbols defined by our libs, {len(active)} active ROM assignments, "
          f"{len(shadow)} shadowed {shadow[:10]}")
    bad = len(shadow)
    for elf in a.elfs:
        out = subprocess.check_output(["xtensa-esp32s3-elf-nm", elf], text=True)
        in_rom = []
        for l in out.splitlines():
            p = l.split()
            if len(p) == 3 and p[2] in ours:
                addr = int(p[0], 16)
                if any(lo <= addr < hi for lo, hi in ROM_RANGES):
                    in_rom.append(p[2])
        print(f"elf {pathlib.Path(elf).name}: {len(in_rom)} of our symbols resolved to ROM {in_rom[:10]}")
        bad += len(in_rom)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
