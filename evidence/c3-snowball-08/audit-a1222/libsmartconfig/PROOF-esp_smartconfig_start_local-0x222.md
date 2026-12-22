<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_smartconfig_start_local 0x222 never falls through

Author: a1222-sc (A-1222 fix fan-out), 2026-12-22. **Approved**: independent Claude reviewer (coordinator-run), infeasible-review-70, 2026-12-22 (`../REVIEW-70.md`). Archive: the
pinned C3 `libsmartconfig.a`, member `sc_sniffer.o`, section `.text.esp_smartconfig_start_local`.
Audit A-1222 WRONG finding 1.

## Claim

| Site | Outcome claimed unreachable |
|---|---|
| 0x222, branch to `.L316` when a5 = a4 (a4 = 3) | the fall-through to 0x226 (taken when g_SC_Select is 4 or more) |

## Argument

- 0x202/0x206 load g_SC_Select (through `.LANCHOR2`) into a5. `.LANCHOR2` is
  `.data.g_SC_Select`, at offset 0.
- 0x20a sets a4 = 2; 0x20c branches to `.L312` when a5 = 2; 0x210 branches to `.L313` when 2 < a5 (unsigned).
- `.L313` (0x220) is reached only from 0x210's taken arm, so there a5 > 2 (unsigned). No instruction
  between 0x206 and 0x222 writes a5.
- 0x220 sets a4 = 3; 0x222 branches to `.L316` when a5 = 3. The fall-through needs a5 > 2 and a5 != 3, that is a5 >= 4.
- `PROOF-w49-global-facts.md` §1 shows g_SC_Select is in {0, 1, 2, 3} at every point: the linked
  value is 2, and the only store, `esp_smartconfig_set_type_local` 0x1c, is guarded by
  an unsigned 3 < s0 branch. Every reference was found anchor-aware.
- So at 0x222, a5 = 3. The branch is always taken, and 0x226 is reached only through 0x21e and 0x246.

The other arms of the dispatch stay reachable with the values 0, 1, 2 and 3: 0x20c taken and not
taken, 0x210 taken (3) and not taken (0, 1), and 0x214 both ways (0 and 1).

## The cases that reached the arm

The witnesses were the generic wave49 cases 2, 4, 6, 8, 10, 11, 12 and 14. Each held the fixture's fill
pattern in g_SC_Select (arena+0x20c4), for example 0x25242322, 0x47464544 and 0x020100ff.
- The wave49 screen now labels them beyond domain: "global g_SC_Select+0 = 0x…: no in-domain writer
  stores it".
- Each one gets a twin with the nearest admitted value, 3.

The site is now one-way. It counts toward `strong` only once this proof is reviewed and listed in
`tools/infeasible_sites.json`.

## Regenerating

    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_smartconfig_start_local sc_sniffer.o
