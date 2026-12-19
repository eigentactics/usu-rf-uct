<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ppCalTxAMPDULength: 0x46 taken arm infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `pp.o` `ppCalTxAMPDULength(void *eb)`. Ledger: 18/20, partial.

**Site.** 0x46 is `beqz s5,…`, where s5 = `eb`+36 (the trc pointer, loaded at 0x34). The taken arm
(to 0x54) needs `eb`+36 == NULL. The fixture reaches only the fall-through.

This follows snowball 07's `strength/audit-D.md` (ppCalTxAMPDULength, 0x46), checked again here
against the review-23 slot lemma (`evidence/c3-snowball-07/strength/wdevslots/`).

The other open site, 0x210 (the `ppCalSubFrameLength` mismatch assert), is not covered here.

## Every caller tests eb+36 first

- **Flash.** The only call relocation is in `ppProcessTxQ` (+0xae), and its own ROM binding is
  commented out in `esp32c3.rom.ld`.
  - The call block `.L880` (+0x90) is entered only from +0x48. That `bnez a0` tests a0 =
    `lw 36(s0)` (+0x40), where s0 is the frame `ppSearchTxframe` returned, and s0 is the argument.
  - Between +0x40 and the call, `ppProcessTxQ` only calls `trc_isTxAmpduOperational` and
    `trc_tid_isTxAmpduOperational`. Both take the trc pointer, not the frame, and nothing on the
    path stores to `36(s0)`.
- **Address taken.** `out/slotmap.txt` gives `pp_wdev_funcs` **+196** = `ppCalTxAMPDULength`.
  `out/scan3x-*.tsv` lists one reader per ROM revision: ROM `ppProcessTxQ`. `out/escapes-*.tsv` has
  no slot-196 entry. ROM `ppProcessTxQ` is dead in the linked image:
  - `esp32c3.rom.ld` comments out its binding (`/*ppProcessTxQ = 0x400016e4;*/`), so flash code
    calls the flash copy.
  - In rev0, rev3 and rev101, the only reference to its body is its own jump stub
    `__call_ppProcessTxQ` (0x400016e4).
  - No ROM jump or branch targets the stub or the body.
  - No word in any PROGBITS section holds either address.
  - (Review 34 notes that the rev0 and rev3 copies would reach the slot without testing eb+36: the
    `bltz` at +0x6c goes to the slot-20 call. So the dead-code fact, not a test, closes the ROM side.)
- **Flash table calls.** No flash function that references `pp_wdev_funcs` loads `…,196(reg)` from a
  non-stack base.

**Conclusion.** `eb`+36 is non-NULL on entry, and the body does not write it before 0x46. So 0x46
always falls through to 0x4a. Review 34 approved this on the static argument. It left one residual
for the coordinator to close: whether another task can clear `eb`+36 between `ppProcessTxQ`'s test
and the call.

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`).

    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ppProcessTxQ \
      $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a
    grep -E "slot=196" evidence/c3-snowball-07/strength/wdevslots/out/scan3x-*.tsv
    for r in rev0 rev3 rev101; do riscv32-esp-elf-objdump -d --no-show-raw-insn \
      --disassemble=ppProcessTxQ ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf; done
