<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ppRxFragmentProc: 0x66 taken arm infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `pp.o` `ppRxFragmentProc(void *eb)`. Ledger: 31/33, partial.

**Site.** 0x66 is `bnez s9,…`, where s9 is the frame argument (`mv s9,a0` at +0xe; s9 is not written
again before 0x66). The fall-through (to 0x6a, an early exit) needs `eb` == NULL. The fixture
reaches only the taken arm.

This follows snowball 07's `strength/audit-B.md` (ppRxFragmentProc, 0x66 taken), checked again
against the review-23 slot lemma (`evidence/c3-snowball-07/strength/wdevslots/`). This proof covers
0x66 only.

## Every caller passes a dequeued, non-NULL frame

- **Flash.** The only call relocation is in `ppRxPkt` (+0x8c). There, s0 is the result of
  `ppDequeueRxq_Locked` (+0x32/+0x3a). +0x3c branches to the call path only when it is non-NULL;
  otherwise the function returns. Every call in between preserves s0, which is callee-saved and not
  reassigned, and +0x8a passes `a0 = s0`.
- **Address taken.** `out/slotmap.txt` gives `pp_wdev_funcs` **+432** = `ppRxFragmentProc`.
  `out/scan3x-*.tsv` lists one reader per ROM revision: ROM `ppRxPkt` (its binding is commented out
  in `esp32c3.rom.ld`; it is shown here for completeness). `out/escapes-*.tsv` has no slot-432 entry.
  - In each revision, s0 is the dequeue result: the call through slot +448 at +0x28 in rev3, then
    `mv s0,a0`. A NULL result leaves the loop: rev0/rev3 `beqz a0` at +0x2c to the exit,
    rev101 `bnez a0` at +0x2c into the body.
  - The slot-432 call (rev0 +0x62, rev3 +0x62, rev101 +0x74) passes `a0 = s0`. The body
    dereferences s0 before that (`44(s0)`, `16(s0)`, `4(s0)`).
- **Flash table calls.** No flash function that references `pp_wdev_funcs` loads `…,432(reg)` from a
  non-stack base.

**Conclusion.** `eb` is never NULL on entry, so 0x66 always branches to 0x6e.

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`).

    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ppRxPkt --disassemble=ppRxFragmentProc \
      $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a
    grep -E "slot=432" evidence/c3-snowball-07/strength/wdevslots/out/scan3x-*.tsv
    for r in rev0 rev3 rev101; do riscv32-esp-elf-objdump -d --no-show-raw-insn \
      --disassemble=ppRxPkt ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf; done
