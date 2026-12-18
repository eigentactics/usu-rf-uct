<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `ppEnqueueTxDone` 0x0 not-taken (`eb` = NULL): infeasible

For independent review. It uses lemma W (`LEMMA-wdev-slots.md`, approved by review 23). Author: C3 snowball 07
lane (claude/c3-coex), 2026-12-18. No task-priority or sdkconfig assumption beyond the image
definition below.

## Site

`ppEnqueueTxDone` (libpp `pp.o`, section `.wifiextrairam.47`, sha256 `cc2a0cf5…6333`):

    0: bnez a0,.L462            # fall-through 0x2: wifi_log + assert hang (eb == NULL)

The fall-through needs `a0` = 0 at entry.

## Domain

`ppEnqueueTxDone` is ROM-bound in retail (`esp32c3.rom.ld` 0x400016cc), so the retail image runs the
mask-ROM copy. Per the coordinator ruling (2026-12-18), the caller set is the `C3_ROM_OVERRIDE`
image: the flash callers that resolve to this body, plus ROM code that reaches it through
`pp_wdev_funcs`. `tools/rom-override` selects `ppEnqueueTxDone`.

The override image links `esp32c3.rom.c3override.ld` and `esp32c3.rom.eco3.c3override.ld`, for
revisions below 101; `eco7.ld` is not linked. `lmacTxDone` and `ppDiscardMPDU` have no active
binding in `rom.ld` or `eco3.ld` (`lmacTxDone` is commented out in `eco3.ld`), so both resolve to
their flash bodies.

## Every caller passes a non-NULL `eb`

**References.** In all 19 esp32c3 archives the only relocations naming `ppEnqueueTxDone` are:
- `libpp.a` `lmac.o` `.wifi0iram.25`+0x1e `R_RISCV_CALL` (this is `lmacTxDone`);
- `pp.o` `.text.ppDiscardMPDU`+0x10 `R_RISCV_CALL`;
- `wdev.o` `wdev_funcs_init`+0x2c6/+0x2ca, the address stored at `pp_wdev_funcs`+224.

Inside `pp.o`, no relocation outside `.wifiextrairam.47` names that section, its labels (`.L462`–`.L464`)
or the function, apart from the `ppDiscardMPDU` call above.

1. **Flash `lmacTxDone`.**
   - 0x0 is `lw a5,44(a0)`: it loads through `eb` on entry.
   - 0x12 `mv s1,a0`; `s1` is callee-saved across `ppProcTxCallback` (0x14).
   - 0x1c `mv a0,s1`, then the call at 0x1e.

   So the `a0` passed is the `eb` that was dereferenced at 0x0. A NULL `eb` would fault at 0x0 and
   never reach the call.
2. **Flash `ppDiscardMPDU`.**
   - 0x0 `lw a5,44(a0)`; 0x8/0xc store through `a5`.
   - `a0` is not written before the call at 0x10.

   The same argument applies.
3. **ROM, through `pp_wdev_funcs`+224 (lemma W).** In each ROM the only reader is ROM `lmacTxDone`
   (rev0 0x4003bf44, rev3 0x4003c9fc, rev101 0x4003f3e4). ROM `lmacTxDone` does not run in the
   override image:
   - Its only entry point besides direct calls is the vector `__call_lmacTxDone` (0x4000162c).
   - No ROM instruction calls or jumps to the function or the vector, in rev0, rev3 or rev101.
   - Neither address appears as a 4-byte word in any `PROGBITS` section of any of the three ROM
     ELFs.
   - Flash references to `lmacTxDone` resolve to the flash body (no active binding; see Domain).

   For completeness, in a build that links `eco7.ld` (`lmacTxDone = 0x4000162c`, rev101) the ROM
   body begins with `lw a5,44(a0)` (0x4003f3b8). It too dereferences `eb` before its slot-224 call.

So `a0` ≠ 0 at every entry, and 0x0 always branches.

## Scope

Retail code; no memory corruption. A load from a NULL `eb` (address 0x2c) faults on the ESP32-C3,
so a path that dereferences `eb` cannot continue to the call with `eb` = NULL. This is the argument
review-approved for `ieee80211_encap_amsdu` 0xde.

## Regenerate

    (mkdir -p x && cd x && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a pp.o lmac.o)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ppEnqueueTxDone x/pp.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ppDiscardMPDU x/pp.o
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=lmacTxDone x/lmac.o
    for r in 0 3 101; do riscv32-esp-elf-objdump -d esp32c3_rev${r}_rom.elf | grep -E '<(lmacTxDone|__call_lmacTxDone)>'; done
    # reference scan: riscv32-esp-elf-readelf -rW over every member of the 19 esp32c3 archives
