#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Entry-list controls for entries.py --target (n80-proofs2, 2026-12-22). A fake ESP-IDF tree names the
# seven functions of lib.S in different ways:
#   f_c3caller  called from C3-compiled code (components/foo/caller.c)          entry (positive control)
#   f_c2rom     assigned only in esp32c2's ROM script                           not an entry (negative control)
#   f_eco3      assigned in esp32c3.rom.eco3.ld (linked at the default REV_MIN 3) entry
#   f_eco7      assigned in esp32c3.rom.eco7.ld (linked only for REV_MIN >= 101) not an entry; entry with --rev-min 101
#   f_lf        placed by a linker fragment only                                 not an entry
#   f_comment   named only in a C comment                                        not an entry
#   f_alias     PROVIDE alias in a non-ROM linker script                         entry
#   f_rom_ov    assigned in esp32c3.rom.ld, listed as ROM-overridden            entry (also with --rom-overridden)
#   f_rom_nov   assigned in esp32c3.rom.ld, listed with no table_init           entry; not with --rom-overridden
# Without --target (the loose rule) every one is an entry, so the narrowing is what the controls test.
# Needs riscv32-esp-elf binutils on PATH.
set -uo pipefail
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
riscv32-esp-elf-as -march=rv32imc -o "$D/lib.o" lib.S && riscv32-esp-elf-ar rc "$D/libx.a" "$D/lib.o" || exit 1
I=$D/idf/components
mkdir -p $I/soc/esp32c3 $I/soc/esp32c2 $I/foo $I/esp_rom/esp32c2/ld $I/esp_rom/esp32c3/ld $I/bar $I/esp_system/ld
printf 'void f_c3caller(void);\nvoid g(void) { f_c3caller(); }\n/* f_comment is described here only */\n' > $I/foo/caller.c
printf 'f_c2rom = 0x40001000;\n' > $I/esp_rom/esp32c2/ld/esp32c2.rom.ld
printf 'f_eco3 = 0x40001000;\n' > $I/esp_rom/esp32c3/ld/esp32c3.rom.eco3.ld
printf 'f_rom_ov = 0x40001008;\nf_rom_nov = 0x4000100c;\n' > $I/esp_rom/esp32c3/ld/esp32c3.rom.ld
printf '{"bodies": [{"symbol": "f_rom_ov", "table_init": ["t"]}, {"symbol": "f_rom_nov", "table_init": []}, {"symbol": "f_eco3"}]}\n' > $D/bodies.json
printf 'f_eco7 = 0x40001004;\n' > $I/esp_rom/esp32c3/ld/esp32c3.rom.eco7.ld
printf '[mapping:bar]\narchive: libx.a\nentries:\n    lib:f_lf (noflash)\n' > $I/bar/linker.lf
printf 'PROVIDE ( f_alias = 0x40002000 );\n' > $I/esp_system/ld/extra.ld
E=$(cd .. && pwd)/entries.py
ents() { python3 "$E" "$D/idf" "$@" "$D/libx.a" | grep -v '^#' | cut -f1 | sort | tr '\n' ' '; }
fail=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1: $2"; else echo "FAIL $1: got '$2' want '$3'"; fail=1; fi; }
check "loose rule (no --target)" "$(ents)" "f_alias f_c2rom f_c3caller f_comment f_eco3 f_eco7 f_lf f_rom_nov f_rom_ov "
check "--target esp32c3" "$(ents --target esp32c3)" "f_alias f_c3caller f_eco3 f_rom_nov f_rom_ov "
check "--target esp32c3 --rev-min 101" "$(ents --target esp32c3 --rev-min 101)" "f_alias f_c3caller f_eco3 f_eco7 f_rom_nov f_rom_ov "
check "--target esp32c3 --rom-overridden" "$(ents --target esp32c3 --rom-overridden $D/bodies.json)" "f_alias f_c3caller f_eco3 f_rom_ov "
exit $fail
