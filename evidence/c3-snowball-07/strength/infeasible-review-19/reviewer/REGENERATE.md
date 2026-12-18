<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings and databases (not shipped)

No retail disassembly or retail objects are tracked. The reviewer's `*.dis` listings, the extracted
`libpp.a` members (`libpp-x/`, `x/`), `rcg.json` (11 MB) and `controls/rcg-planted.json` are left out.

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf` (`. $IDF_PATH/export.sh`). Archive: `libpp.a`, sha256
`cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`
(`$IDF_PATH/components/esp_wifi/lib/esp32c3/`).

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p x && (cd x && riscv32-esp-elf-ar x $L/libpp.a pm.o)
    for f in pm_tbtt_process pm_save_tbtt_info pm_enable_beacon_monitor_timer pm_get_tbtt_count \
             hal_get_sta_tsf pm_beacon_add_total_counter pm_beacon_miss_exceeded_wakeup_disabled \
             pm_beacon_monitor_tbtt_allowed pm_beacon_monitor_tbtt_start; do
      riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f x/pm.o > $f.dis
    done
    riscv32-esp-elf-objdump -dr --no-show-raw-insn x/pm.o > pm-all.dis

ROM listings (`rom-rev{0,3,101}.dis`): `riscv32-esp-elf-objdump -d` of the C3 ROM ELFs shipped with
ESP-IDF's `esp-rom-elfs` tool (`esp32c3_rev0_rom.elf`, `esp32c3_rev3_rom.elf`, `esp32c3_rev101_rom.elf`).

Reference database: extract each C3 radio archive pinned in `sdk/c3-radio-archives.sha256` into its
own directory under the script's `ROOT` (review 10's `reviewer/ar/<archive>/`), then run
`tools/rcg.py build` (it reads `readelf -SW/-sW/-rW` per member and writes `DB`; both paths are set at
the top of the script). `window-fwd.txt` is `tools/fwd.py
pm_save_tbtt_info,pm_enable_beacon_monitor_timer --find pm_stop,pm_attach,memset,pm_dream,esp_phy_enable`
over that database. The planted database adds the edge `pm_get_tbtt_count -> pm_stop` to a copy;
`controls/plant.o` is `riscv32-esp-elf-as -march=rv32imc controls/plant.S`.
