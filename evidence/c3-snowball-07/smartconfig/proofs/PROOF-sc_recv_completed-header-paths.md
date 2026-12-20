<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_recv_completed: the band switch's third test (0x472, 0x9b8)

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Approved in independent review 39
(`../infeasible-review-39/`); revision 2 corrects the a6 window. Archive:
the pinned C3 `libsmartconfig.a` (`sdk/c3-radio-archives.sha256`), member `sc_esptouch_v2.o`.
Offsets are from the named function. Neither claim uses a domain premise: each follows from the
instructions between a test and the earlier tests of the same register.

## Claims

| Site | Branch | Claim |
|---|---|---|
| 0x472 | `bgeu a6,a4,.L118` (to 0x2c6) | never taken |
| 0x9b8 | `bgeu a6,a4,.L138` (to 0x8c6) | never taken |

## 1. The band switch

0x2aa..0x2b6 compute a5 = (b44 >> 1) & 3 (`srai a5,a5,1`; `andi a5,a5,3`), so a5 ∈ {0, 1, 2, 3},
and a6 = 1 (0x280). Then:

- 0x2ba `bne a5,a6,.L117`: a5 = 1 falls through to 0x2be; 0x45e is reached only with a5 ∈ {0, 2, 3}.
- 0x460 `bne a5,a7,.L119` with a7 = 2 (0x45e): a5 = 2 goes to 0x464; 0x46a is reached only with
  a5 ∈ {0, 3}.
- 0x46a/0x46e: a4 = (a5 − 1) & 0xff ∈ {255, 2}. 0x472 `bgeu a6,a4` (1 ≥ a4, unsigned) is false for
  both, so the branch to 0x2c6 is never taken.

No instruction between 0x2b6 and 0x472 writes a5, and none between 0x280 (where a6 is set) and 0x472
writes a6, on these paths (likewise 0x880..0x9b8 on path B), and .L117/.L119 have no
other predecessors (the CFG check below). The path-B copy is the same code: 0x8aa..0x8b6 compute
a5 the same way and set a6 = 1 (0x880); 0x8ba, 0x9a6 (a7 = 2 at 0x9a4) and 0x9b0/0x9b4 match
0x2ba, 0x460 and 0x46a/0x46e, so 0x9b8 never branches to 0x8c6.

`tools/pinned_cfg.py sc_esptouch_v2.o sc_recv_completed 472:fall 9b8:fall` (with
`RD_TOOLS` as in `PROOF-g_change_ap.md`) lists the sites whose outcomes these pins remove.

## 2. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set:

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o
