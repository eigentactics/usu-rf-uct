<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These are not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`x/sc_broadcast.o`, `x/sc_esptouch_v2.o`);
- the listing (`dis.txt`);
- the six control listings (`controls/M1..M6-*.txt`). Each is `dis.txt` with one line edited.

`controls/results.txt` (shipped) gives each control's edited line and result.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p x && (cd x && riscv32-esp-elf-ar x $L/libsmartconfig.a sc_broadcast.o sc_esptouch_v2.o)
    riscv32-esp-elf-objdump -d --no-show-raw-insn --disassemble=sc_try_to_sync_pos x/sc_broadcast.o > dis.txt
    python3 tools/absint.py dis.txt <site specs, as in REVIEW.md>
    # controls: copy dis.txt and replace the one line shown in results.txt, e.g. M1 sets
    # `1aa: li s4,1`, M4 `1a4: li s0,-1`, M5 (neutral) `1aa: li a5,11`; then run absint.py on the copy.
    # cfgq-output.txt: the author's evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py with the
    # tracked review-05 rd.py, on x/sc_broadcast.o sc_try_to_sync_pos.

Archive hashes are pinned in `sdk/c3-radio-archives.sha256`.
