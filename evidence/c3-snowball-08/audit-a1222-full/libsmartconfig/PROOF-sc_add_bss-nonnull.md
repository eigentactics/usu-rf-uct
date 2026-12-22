<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_add_bss 0x0: the scan-node argument is never NULL

Author: a1222-scmesh (fork SC-A), 2026-12-22. **Pending independent review.** Archive: the pinned C3
`libsmartconfig.a`, member `sc_sniffer.o` (`.text.sc_add_bss`). Audit A-1222-full WRONG finding: the NULL arm
(0x0 → 0x134, return -1) was witnessed only by fixture case 0 (a0 = 0).

## Claim

| Site | Outcome claimed unreachable |
|---|---|
| 0x0 a branch when a0 is zero | taken (to 0x134) |

## Argument

1. **Callers.** Over the 17 pinned archives the only relocations naming `sc_add_bss` are the two
   `R_RISCV_CALL`s at `sc_wifi_scan_done+0xb8: an instruction of kind and; no ESP-IDF source names it.
2. **The loop.** Insc_wifi_scan_done`, `.L173` (+0xa4) is the body of the scan-list walk. Its only
   predecessor is +0x104 a branch to .L173 when s0 is non-zero (the one branch relocation naming `.L173`; +0xa2 is an unconditional
   jump away, so there is no fall-through into +0xa4). +0xfe the word load of s0+0 into s0 loads the next node just before.
   So s0 != 0 at +0xa4, and +0xa4 the byte load of s0+43 into a5 dereferences it.
3. **Up to the calls.** Path to +0xb8: +0xa4..+0xb6, which writes a5, a4 and a0 (+0xb6 a0 copied from s0) and not s0.
   Path to +0xf2: +0xb2 a branch to .L168 when a4 != s8 to +0xdc .. +0xf0 a0 copied from s0; nothing there writes s0 (+0xe0 reads
   it). So a0 = s0 != 0 at both calls.
4. Hence 0x0 never takes its NULL arm.

## Cases

Fixture case 0 (a0 = 0) is labelled by `targets._W49_ARG_RULES["sc_add_bss"]`; no twin.

## Regenerating

    riscv32-esp-elf-objdump -dr --disassemble=sc_wifi_scan_done libsmartconfig.a
