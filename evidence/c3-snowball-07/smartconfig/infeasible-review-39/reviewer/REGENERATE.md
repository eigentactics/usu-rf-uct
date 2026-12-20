<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These aren't shipped, because no retail disassembly or objects are tracked:
- the member listings (`*.o.dis`, `recv_completed.dis`, `ssidpw.dis`) and the extracted members
  (`ex*/`);
- the outputs that quote instructions: `anchorrefs*.txt` / `.json`, `users-*.txt` and `cg.json`;
- the controls (`control/`), which are a retail member and archive with a planted app-task store,
  plus the header mutations' outputs;
- one reviewer note, which is held (private; see coordinator).

Shipped: `REVIEW.md` (its private section held), the site lists, `verdicts-before-proofs.txt` and
the scripts.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ex && (cd ex && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    for o in ex/*.o; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $o > $(basename $o).dis; done
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_recv_completed ex/sc_esptouch_v2.o > recv_completed.dis
    python3 -I scripts/users.py g_config_data $L/libsmartconfig.a > users-real.txt
    python3 -I scripts/cg.py *.o.dis > cg.json
    python3 -I scripts/hdrsim.py recv_completed.dis 280 47c 472
    python3 -I scripts/hdrsim.py recv_completed.dis 880 9c6 9b8
