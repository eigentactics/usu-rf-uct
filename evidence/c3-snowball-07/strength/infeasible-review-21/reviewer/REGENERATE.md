<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings and objects (not shipped)

Left out (no retail disassembly or objects tracked): the ROM listings `rom_rev{0,3,101}.dis` and
`rom_coex.dis`, `coexist_scheme.dis`, `status_change.dis`, the extracted members in `x/`, `off.o`,
and the control objects `control/bad.o`, `control/libbad.a` and `control/status_change_null.dis`.

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf`. Archives (pins in `sdk/c3-radio-archives.sha256`):
`libcoexist.a` sha256 `f0d97c7cd5bbad8d242c0c2decbd63414e968d6c24225b474de3d324fdab1ed5`,
`libpp.a` `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`,
`libnet80211.a` `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`.

    mkdir -p x && (cd x && riscv32-esp-elf-ar x $IDF_PATH/components/esp_coex/lib/esp32c3/libcoexist.a \
      && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a pm_coex.o \
      && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a ieee80211_scan.o)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn x/coexist_scheme.o > coexist_scheme.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=coex_schm_status_change x/coexist_scheme.o > status_change.dis
    for r in 0 3 101; do riscv32-esp-elf-objdump -d esp32c3_rev${r}_rom.elf > rom_rev${r}.dis; done   # esp-rom-elfs

`rom_coex.dis` is the `coex_schm_lock`/`unlock` part of those listings. `off.o` is `off.c` compiled
with the ESP-IDF include paths. Control: compile `control/bad.c`, archive it as `libbad.a`, and run
`tools/check.py tables` on the result. It flags the table with count 0.
