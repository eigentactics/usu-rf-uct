<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's objects and listings (not shipped)

Left out (no retail disassembly or objects tracked):
- the whole-member listings and objects of the pinned archives (`ex/`, `ppnet/`, `net/`,
  `controls/A/`, `controls/B/`);
- the ROM listings (`rom_rev0.dis`, `rom_rev3.dis`, `rom_rev101.dis`);
- the controls' assembled objects and listings (`mutA.o`/`.dis`, `mutB.o`/`.dis`);
- the replay copy of the tree (`replay/`).

    P=$IDF_PATH/components; L=$P/esp_wifi/lib/esp32c3
    mkdir -p ex && (cd ex && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    mkdir -p ppnet && (cd ppnet && riscv32-esp-elf-ar x $L/libpp.a && riscv32-esp-elf-ar x $L/libnet80211.a)
    for o in ex/*.o ppnet/*.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $o > ${o%.o}.dis; done
    # ROM listings: the rev3 and rev101 ROM ELFs ESP-IDF's tools install (esp-rom-elfs)
    for r in 3 101; do riscv32-esp-elf-objdump -d --no-show-raw-insn ~/.espressif/tools/esp-rom-elfs/*/esp32c3_rev${r}_rom.elf > rom_rev$r.dis; done
    # controls
    (cd controls && for m in mutA mutB; do riscv32-esp-elf-gcc -march=rv32imc -mabi=ilp32 -c $m.s -o $m.o \
        && riscv32-esp-elf-objdump -dr --no-show-raw-insn $m.o > $m.dis; done)

Then `python3 tools/storescan.py`, `tools/changuard.py` and `tools/ctxcheck.py`, as REVIEW.md
describes. The `.c.mutant` controls are graded with `oracle/rv32/verify.py BODY FILE.c.mutant`
(rejected on case 12) and the `.c.orig` copies with the same command (accepted). Archive hashes are
pinned in `sdk/c3-radio-archives.sha256`.
