<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These are not shipped, because no retail disassembly or objects are tracked:
- the extracted members (`ex/`, `net/`, `netall/`, `pp/`);
- the listings (`*.dis`, `mut/*.dis`);
- the mutant objects (`mut/*.o`, byte-patched retail copies).

The fuzz and mutant result files (`mut/*.txt`) are shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p ex net netall pp mut
    (cd ex && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    (cd netall && riscv32-esp-elf-ar x $L/libnet80211.a) && cp netall/ieee80211_api.o netall/ieee80211_ioctl.o net/
    (cd pp && riscv32-esp-elf-ar x $L/libpp.a)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn ex/sc_broadcast.o > bc.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn ex/sc_esptouch_v2.o > v2.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_try_to_sync_pos ex/sc_broadcast.o > sync_pos.dis

    # sc_try_to_sync_pos baseline (seeds 11..14) and mutants A / B:
    python3 tools/fuzz_sync_pos.py sync_pos.dis 3000 11 > mut/base.11.fuzz.txt
    # A: 0x56 `li s7,9` -> `li s7,10`;  B: 0xb2 `addi s3,t5,-1` -> `mv s3,t5`;  B': 0x1b8 `li s3,8` -> `li s3,9`.
    # tools/patch.py IN OUT SECTION_FILE_OFFSET INSN_ADDR OLD NEW, with the section's file offset from
    # `readelf -SW ex/sc_broadcast.o` (.text.sc_try_to_sync_pos) and the words as objdump prints them;
    # then re-disassemble the mutant and run fuzz_sync_pos.py on it.

    # sc_recv_callback_broadcast 0x696/0x69a: HOOKMODE none | stopstart | stoponly
    python3 tools/fuzz_rcb.py bc.dis v2.dis 60000 1 stoponly > mut/rcb.base.stoponly.txt
    # C1: 0x3f4 `sb a0,7(a6)` -> `sb a0,8(a6)`; C2: sc_try_to_replace_same_pos 0x68 `sh s2,8(a3)` ->
    # `sh s2,-32(a3)`; C3: 0x478 `sb a4,3(a5)` -> `sb a4,20(s3)`; patched with tools/patch.py as above.

`tools/emu.py` is the RV32 interpreter that both fuzzers use, over objdump text including callee bodies.
REVIEW.md gives each control's result. Archive hashes are pinned in `sdk/c3-radio-archives.sha256`.
