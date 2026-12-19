<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

Not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`ext/` from `libsmartconfig.a`, `net/ieee80211_api.o` from
  `libnet80211.a`);
- their listings (`*.o.dis`, `src.dis`).

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ext net && (cd ext && riscv32-esp-elf-ar x $L/libsmartconfig.a) && (cd net && riscv32-esp-elf-ar x $L/libnet80211.a ieee80211_api.o)
    for o in ext/*.o; do riscv32-esp-elf-objdump -dr "$o" > "$(basename "$o").dis"; done
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_recv_completed ext/sc_esptouch_v2.o > src.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=TOUCH_Deal_with ext/sc_esptouch.o > tdw.dis
    python3 tools/claim1.py > claim1.out    # and claim2..claim4, claim3c: the shipped *.out files

`tools/drive.py` reads its inputs from `R = ~/scratch/infeasible-review-30/reviewer/` (the reviewer's
working directory, shipped unchanged). Run these commands there, or edit `R`.

`tools/rvmini.py` parses the objdump text. `drive.py` and `claim*.py` simulate each claimed site
under its premise and under the controls (REVIEW.md). Archive hashes are pinned in
`sdk/c3-radio-archives.sha256`.
