<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's objects and listings (not shipped)

Left out (no retail disassembly or objects tracked): the extracted members `ar/` (every `libpp.a`
member) and `ar-net/ieee80211_api.o`, the listings `dis/*.s`, and `control/planted.o`.

    mkdir -p ar ar-net && (cd ar && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a) \
      && (cd ar-net && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a ieee80211_api.o)
    for f in lmacEndFrameExchangeSequence lmacProcessTxopQComplete lmacRetryTxFrame lmacTxFrame; do
      riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f ar/lmac.o > dis/$f.s; done
    for f in ppDequeueTxQ ppRecycleAmpdu ppResortTxAMPDU; do
      riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f ar/pp.o > dis/$f.s; done
    riscv32-esp-elf-objdump -d esp32c3_rev3_rom.elf --disassemble=ppResortTxAMPDU > dis/rom3-ppResortTxAMPDU.s
    riscv32-esp-elf-gcc -march=rv32imc -c control/planted.c -o control/planted.o

`libpp.a` sha256 `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`. Tools: `tools/ebslice.py`,
`tools/slotscan.py` and `tools/slotscan2.py` (usage in REVIEW.md).
