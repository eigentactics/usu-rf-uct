<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These aren't shipped, because no retail disassembly, ROM image or retail object is tracked:
- the listings: `rom*.dis`, `fn_*.dis`, `ps.dis`;
- the ROM images: `rom0.bin`, `rom3.bin`, `rom101.bin`;
- the extracted members: `mesh/`, `net/`, `all/`, `ex/`;
- the binary-patched mutants: `controls/mut/`;
- the assembled controls: `controls/*.o`, `controls/ar/`;
- the outputs that quote instructions: `rd-out*.tsv`, `my-out.tsv`, `chains.txt`, `writers.txt`,
  `calls.txt`, `argcallees.txt` and `anchor-osi.*`.

Shipped: `REVIEW.md`, the site lists, `verdicts-before-proofs.txt`, the tools (`osiflow.py`,
`chain.py`, `romconst.py`, `win.py`, and the patched copy of review 05's `rd.py`), the hand-written
controls (`controls/plant_anchor.S`, `plant_extern.S`, `plant_anchor.c`) and `off/o.c`.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p mesh && (cd mesh && riscv32-esp-elf-ar x $L/libmesh.a)
    python3 -I tools/osiflow.py sites $L/libmesh.a ../../logguards-2/blind/sites-neutral.json my-out.tsv
    # writers: objdump -dr --no-show-raw-insn of every member of the 17 pinned archives, then
    python3 -I tools/osiflow.py writers *.dis > writers.txt
    python3 -I tools/rd.py mesh ../../logguards-2/blind/sites-neutral.json rd-out.tsv
    RD_NO_PSABI=1 python3 -I tools/rd.py mesh ../../logguards-2/blind/sites-neutral.json rd-out-nopsabi.tsv
    # ROM: the esp-rom-elfs C3 rev0, rev3 and rev101 images (ESP-IDF's esp-rom-elfs package)
    riscv32-esp-elf-objdump -d --no-show-raw-insn <rom elf> > romN.dis
    python3 -I tools/romconst.py romN.dis 3fcdf954 4
    # controls
    riscv32-esp-elf-as -march=rv32imc controls/plant_anchor.S -o controls/plant_anchor.o
    riscv32-esp-elf-as -march=rv32imc controls/plant_extern.S -o controls/plant_extern.o
