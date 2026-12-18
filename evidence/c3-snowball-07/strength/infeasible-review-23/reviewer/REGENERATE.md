<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings (not shipped)

Left out (no retail disassembly tracked): `dis/` (`rom-rev{0,3,101}.dis`, `libpp.dis`,
`libnet80211.dis`, `libmesh.dis`, `wfi.dis`, `emqfi.dis`), `controls/rom-rev3-planted.dis` and
`controls/planted.dis`, and the `proofs/` copy of the author's package.

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf`. ROM ELFs from ESP-IDF's `esp-rom-elfs`; archives as
pinned in `sdk/c3-radio-archives.sha256`.

    for r in 0 3 101; do riscv32-esp-elf-objdump -d --no-show-raw-insn esp32c3_rev${r}_rom.elf > dis/rom-rev${r}.dis; done
    for a in libpp libnet80211 libmesh; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $IDF_PATH/components/esp_wifi/lib/esp32c3/$a.a > dis/$a.dis; done
    (mkdir -p x && cd x && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a wdev.o)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=wdev_funcs_init x/wdev.o > dis/wfi.dis

`controls/rom-rev3-planted.dis` is `dis/rom-rev3.dis` with the ten planted readers that
`controls/flow-planted.tsv` lists, appended as ROM-style functions. Then follow the REVIEW.md
"Regenerate" block (`tools/slotflow.py`, `tools/flashubd.py`).
