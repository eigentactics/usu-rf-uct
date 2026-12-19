<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These are not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`ex/*.o`);
- the per-function listings (`dis_*.txt`, `stop_local.dis`);
- the mutated control object (`controls/mut_broadcast.o`) and the assembled `controls/plant.o`.

`reviewer/static_index_scan.txt` was empty when the review closed (the scan was stopped; see
REVIEW.md, "Static-index scan"), so it is not shipped either.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ex && (cd ex && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    # listings, e.g. (one per function named in sites_funcs.txt):
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_smartconfig_stop_local ex/sc_sniffer.o > stop_local.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_recv_callback_broadcast ex/sc_broadcast.o > dis_sc_recv_callback_broadcast.txt
    # flow_all.txt: tools/flow.py over every function that references SnifGlob (sites_funcs.txt);
    # in sc_sniffer.o the object is also reached as .LANCHOR1:
    python3 tools/flow.py ex/sc_sniffer.o SnifGlob,.LANCHOR1 esp_smartconfig_stop_local
    python3 tools/flow.py ex/sc_broadcast.o SnifGlob sc_recv_callback_broadcast
    # controls:
    cp ex/sc_broadcast.o controls/mut_broadcast.o
    # patch the 16-bit c.li at .text.sc_recv_callback_broadcast+0xb4 from 0x468d (li a3,3) to
    # 0x4689 (li a3,2); expect `0x00b6 STORE sw off=20 ... value={2} <== WINDOW`
    riscv32-esp-elf-as -march=rv32imc controls/plant.S -o controls/plant.o
    python3 tools/flow.py controls/plant.o SnifGlob <function names in plant.S>

Archive hashes are pinned in `sdk/c3-radio-archives.sha256`.
