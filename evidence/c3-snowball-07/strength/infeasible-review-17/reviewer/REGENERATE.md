<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's listings (not shipped: no retail disassembly in tracked files)

Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf` (`. $IDF_PATH/export.sh`). Archive:
`$IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a`, sha256
`cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333` (`sdk/c3-radio-archives.sha256`).

    mkdir -p ex/pp && (cd ex/pp && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a esf_buf.o lmac.o)
    riscv32-esp-elf-objdump -dr ex/pp/esf_buf.o > esf_buf.dis   # esf_buf_alloc_dynamic, esf_buf_setup, esf_buf_free_static, ...
    riscv32-esp-elf-objdump -dr ex/pp/lmac.o    > lmac.dis      # lmacProcessShortRetryFail, lmacProcessLongRetryFail, ...

ROM listings, `rom_rev{0,3,101}.dis`: `riscv32-esp-elf-objdump -d` of
`esp32c3_rev{0,3,101}_rom.elf` from esp-rom-elfs 20260528.
