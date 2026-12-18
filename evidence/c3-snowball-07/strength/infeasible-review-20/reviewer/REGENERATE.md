<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's objects, listings and controls (not shipped)

Left out: the extracted retail members (`x/pm_coex.o`, `x/ieee80211_scan.o`), the `scan_op_end`
listing, `off.s`, the control objects and the planted archive (`control/libnet80211-planted.a`, a
copy of the retail archive with `planted.o` added). No retail disassembly or objects are tracked.

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf` (`. $IDF_PATH/export.sh`). Archives under
`$IDF_PATH/components/esp_wifi/lib/esp32c3/`: `libpp.a` sha256
`cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`, `libnet80211.a` sha256
`ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290` (all pins: `pins.sha256`).

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p x && (cd x && riscv32-esp-elf-ar x $L/libpp.a pm_coex.o && riscv32-esp-elf-ar x $L/libnet80211.a ieee80211_scan.o)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=scan_op_end x/ieee80211_scan.o > x/scan_op_end.dis
    riscv32-esp-elf-gcc -S off.c -o off.s  # with inc/ and the ESP-IDF component include paths

Reference scans over every esp32c3 archive (`allc3.txt`): `tools/scan_refs.sh $(cat allc3.txt)` gives
`refs-all.txt`; `tools/secrefs.py` (see its header) flags every relocation whose symbol lies in either
function's section, local labels and section symbols included.

Control: assemble `control/planted.S` and `control/planted2.S` (`riscv32-esp-elf-as -march=rv32imc`),
add both objects to a copy of `libnet80211.a` (`riscv32-esp-elf-ar r`), and rerun both scans on the
copy (`control/control-scan.txt`). The name scan misses `planted2.o`'s `.word local_body+0x36`
reference; `secrefs.py` flags it.
