<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Regenerating the reviewer's inputs (not shipped)

These aren't shipped, because no retail disassembly or objects are tracked:
- the listings (`*.dis`) and the extracted members, including the libpp members the reviewer used for
  the task-context check;
- the scan outputs that quote instructions: `scan-airkiss.txt`, `scan-g-params.txt`, `scan-sniffer.txt`
  and `anchorrefs-retail.txt`;
- control C1, which is a retail function copied with a planted store (`control/planted.S`, its object,
  listing and scan output).

Shipped: `REVIEW.md`, the site lists, `verdicts-before-proofs.txt` and `objscan.py`.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    mkdir -p members && (cd members && riscv32-esp-elf-ar x $L/libsmartconfig.a)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn members/sc_airkiss.o > airkiss.dis
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=NAME members/sc_airkiss.o > NAME.dis
    python3 -I objscan.py airkiss.dis .LANCHOR0=pAKGuideGlob .LANCHOR1=pAkTrans .LANCHOR2=pAkDiret \
        pAKGuideGlob=pAKGuideGlob pAkTrans=pAkTrans pAkDiret=pAkDiret > scan-airkiss.txt
    # a1 = g in the bodies that receive it (seed:SECTION:reg:global):
    python3 -I objscan.py airkiss.dis seed:.text.KISS_Deal_with_ht20:a1:pAkTrans \
        seed:.text.KISS_Get_sequ_data:a1:pAkTrans > scan-g-params.txt
    python3 <repo>/evidence/c3-snowball-07/anchor-audit/anchorrefs.py pAkTrans pAkDiret pAKGuideGlob \
        --archives <the 17 pinned archives (sdk/c3-radio-archives.sha256)> > anchorrefs-retail.txt

Control C1: copy `KISS_Free_guide_glob` from `NAME.dis` into an assembly file. Add an address load
of `.LANCHOR1`, a word load through it, and a store to +24 through two `mv`/`addi` copies. Assemble
it, disassemble the object and run `objscan.py` on the listing with the same map. It must report `STORE ... pAkTrans [24,24]`.
