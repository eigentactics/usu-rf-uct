<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

Not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`ex/`, `ex_pp/`);
- the listings (`*.dis`, `dumps/*.dis`, the three ROM listings);
- the `syms`/`secs` symbol and section dumps;
- the planted control objects (`controls/planted.o`, `controls/libplanted.a`; the source
  `controls/planted.s` is shipped).

Also not shipped: the reviewer's call-graph dumps (`graph.json`, `controls/graph_planted.json`) and
the reachability and timer-registration listings (`reach1.txt`, `controls/reach_planted.txt`,
`setfn.txt`). They name functions this project keeps out of tracked text. Regenerate them with the
shipped tools (`tools/graph.py`, `tools/reach.py`, `tools/setfn.py`) from the listings below.

One reviewer note is held locally; see the coordinator.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ex ex_pp dumps
    (cd ex && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    (cd ex_pp && riscv32-esp-elf-ar x $L/libpp.a pm.o pp_timer.o)
    # one listing per pinned archive (sdk/c3-radio-archives.sha256), as dumps/<path with / -> _>.dis:
    awk '{print $2}' sdk/c3-radio-archives.sha256 | while read p; do
      riscv32-esp-elf-objdump -dr "$IDF_PATH/$p" > "dumps/$(echo "$p" | tr / _).dis"; done
    # ROM listings: riscv32-esp-elf-objdump -d esp32c3_rev{0,3,101}_rom.elf (esp-rom-elfs 20260528)
    riscv32-esp-elf-as -march=rv32imc controls/planted.s -o controls/planted.o && riscv32-esp-elf-ar rcs controls/libplanted.a controls/planted.o

REVIEW.md describes each tool's use and each control's result.
