<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's objects and listings (not shipped)

Left out (no retail disassembly or objects tracked): the per-member listings and objects (`*.dis`,
`*.o`), the extracted `members/` and `libmesh/` copies, and `writers/ieee80211_api.{dis,o}`.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p members && (cd members && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    for o in members/*.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $o > $(basename $o .o).dis; done
    (mkdir -p writers && cd writers && riscv32-esp-elf-ar x $L/libnet80211.a ieee80211_api.o \
      && riscv32-esp-elf-objdump -dr --no-show-raw-insn ieee80211_api.o > ieee80211_api.dis)
    mkdir -p libmesh && (cd libmesh && riscv32-esp-elf-ar x $L/libmesh.a)

Then `python3 scan.py` and `python3 controls.py` as REVIEW.md describes. Archive hashes as pinned in
`sdk/c3-radio-archives.sha256` (`libsmartconfig.a` `ed4b637c…`, `libmesh.a` `5158635a…`).
