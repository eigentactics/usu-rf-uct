<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_PackCallback 0x82 never branches

Author: a1222-sc (A-1222 fix fan-out), 2026-12-22. **Approved**: independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22 (`../REVIEW-70.md`). Archive: the
pinned C3 `libsmartconfig.a`, member `sc_sniffer.o`, section `.text.sc_PackCallback`. The wave49
global screen found this site: the arm was reached only through a fill-pattern g_SC_Select.

## Claim

| Site | Outcome claimed unreachable |
|---|---|
| 0x82, branch to `.L8` when a5 ≠ 0 | taken (to 0xc2) |

## Argument

- 0x12/0x16 load g_SC_Select into a5 (`.LANCHOR2` = `.data.g_SC_Select`, offset 0).
  Nothing writes a5 between 0x16 and 0x82: `.L10` (0x28..0x38) and `.L12` (0x74..0x7e) write a7,
  sp, s0, a4 and no other registers.
- 0x1a sets a6 = 3; 0x1c branches to `.L10` when a5 ≠ 3. 0x82 lies in `.L12`, which is reached only through `.L10`,
  so a5 != 3 there.
- In `.L12`, 0x74/0x76 continue only when a1 = 2, so a1 = 2 at 0x7e. a2 = 1 (0xc) is not written
  before 0x7a.
- 0x7a (a branch to `.L15` when a5 = a2) leaves when a5 = 1, and 0x7e (to `.L16` when a5 = a1) leaves when a5 = 2.
- The 0x82 branch (a5 ≠ 0) is therefore taken only when a5 is not 0, 1, 2 or 3.
- `PROOF-w49-global-facts.md` §1 puts g_SC_Select in {0, 1, 2, 3} at every point (anchor-aware,
  single guarded store). The word is aligned and written by one `sw`, and 0x16 reads it with one `lw`.
- So 0x82 always falls through, to 0x84 and the tail call of `TOUCH_Find_sync_ht20`, and the taken
  arm is unreachable.

## The case that reached it

Only generic base case 14 reached the arm. Its g_SC_Select held the fixture fill pattern. It is now
labelled beyond domain, and its twins (g_SC_Select 3 and 0) take the other arms.

## Regenerating

    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_PackCallback sc_sniffer.o
