#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Emit one blind reconstruction packet from a pinned ESP32-C3 retail archive."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

DIGEST = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"
CATEGORY = "rate and channel helpers"
# Prototype and external storage declarations describe the RV32 ABI.
TARGETS = {
    "ieee80211_is_support_rate": ("ieee80211_input.o", "int", "const uint8_t *, const uint8_t *, uint8_t", ""),
    "ieee80211_setup_lr_rates": ("ieee80211_input.o", "int", "uint8_t *, const uint8_t *", ""),
    "ieee80211_is_lr_only": ("ieee80211_input.o", "int", "const uint8_t *", ""),
    "ieee80211_add_dsparams": ("ieee80211_output.o", "uint8_t *", "uint8_t *, const uint8_t *", ""),
    "ieee80211_add_rates": ("ieee80211_output.o", "uint8_t *", "uint8_t *, const uint8_t *", ""),
    "ieee80211_add_xrates": ("ieee80211_output.o", "uint8_t *", "uint8_t *, const uint8_t *",
                             "extern uint8_t *g_wifi_nvs;"),
    "ieee80211_add_csa": ("ieee80211_output.o", "uint8_t *", "uint8_t *", "extern uint8_t g_ic[];"),
    "ieee80211_regdomain_is_active_scan": ("ieee80211_regdomain.o", "int", "uint32_t",
                                          "extern uint8_t *g_wifi_nvs;"),
    "ieee80211_add_supportedchannels": ("ieee80211_output.o", "uint8_t *", "uint8_t *",
                                       "extern uint8_t *g_wifi_nvs; extern int chm_get_current_band(void);"),
    "chm_mhz2num": ("wl_chm.o", "int", "uint32_t, uint32_t", ""),
}


def sdk_archive():
    idf = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf"))
    archive = idf / "components/esp_wifi/lib/esp32c3/libnet80211.a"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"wrong retail digest for {archive}")
    return archive


def tool(name):
    executable = "riscv32-esp-elf-" + name
    location = shutil.which(executable)
    if location:
        return location
    matches = list((Path.home() / ".espressif/tools/riscv32-esp-elf").glob(f"*/riscv32-esp-elf/bin/{executable}"))
    if len(matches) != 1:
        raise ValueError(f"source the pinned ESP-IDF export.sh to select {executable}")
    return str(matches[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", choices=TARGETS)
    parser.add_argument("--list", action="store_true", help="print function, member, section and category as TSV")
    args = parser.parse_args()
    if args.list:
        for name, (member, *_) in TARGETS.items():
            print(name, member, ".text." + name, CATEGORY, sep="\t")
        return
    if not args.target:
        parser.error("specify a target or --list")
    name = args.target
    member, result, params, declarations = TARGETS[name]
    archive = sdk_archive()
    with tempfile.TemporaryDirectory() as directory:
        obj = Path(directory) / member
        obj.write_bytes(subprocess.check_output(["ar", "p", archive, member]))
        dump = subprocess.check_output([tool("objdump"), "-dr", "-j", ".text." + name, obj], text=True)
    print(f"""Reimplement one named function for ESP32-C3 RV32IMC, little endian, ILP32.
Output one standalone, readable C translation unit with the exact external function symbol.
Use ISO C and standard headers as needed. The firmware supplies the external storage and libc.
Reproduce the retail ABI's return value and observable memory effects. Assume valid buffers.
Avoid inline assembly and calls back into the original body.

Archive SHA-256: {DIGEST}
Member: {member}
Prototype: {result} {name}({params});
{declarations}

{dump[dump.index('Disassembly of section'):].rstrip()}""")


if __name__ == "__main__":
    main()
