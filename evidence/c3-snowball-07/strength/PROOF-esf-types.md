<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Proof: `esf_buf_alloc_dynamic` never sees buffer types 0, 5, 6 or 11 and above (libpp `esf_buf.o`)

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Approved by independent review 10
(`infeasible-review-10/REVIEW.md`; its jump-table decoder `reviewer/jt_decode.py` agrees with the
table below). This version fixes the evidence defects that review raised: jump-table bodies in the
descriptor scan, the ROM store count, and the linker-override citation.

## Sites

- **0xa8:** `(type - 1) > 3` on the path where `type <= 6`. The taken arm needs type 0, 5 or 6.
- **0x166:** `type == 10` on the path where `type > 9`. The not-taken (fall-through) arm needs type 11
  or more. The taken arm (type 10) is feasible through `esf_buf_setup_static`.

The type is the descriptor's type byte (`desc+8`). The descriptor passed is `&g_eb_list_desc[type]`,
whose byte 8 equals its index in `.data.g_eb_list_desc`: entries 0–10 hold type bytes 0–10.

## Every caller of the libpp body

1. **Flash `esf_buf_alloc` (tail call at 0x162).**
   - 0x14 checks `type - 1 <= 9`. Types 0 and 11+ go to `.L44`, which calls
     `esf_buf_alloc_default_handler`. That function is defined `GLOBAL`, not `WEAK`, in `esf_buf.o`,
     so a second definition fails to link. It logs and always returns 0 (`li a0,0` at 0x20).
     `.L44` then reaches `.L48` (dynamic) only if the handler returns 1, and `.L45` only if it
     returns 2, so neither happens.
   - The `.rodata` jump table for types 1–10 (relocations at `.rodata` +0..+0x24) is
     `L49, L48, L48, L48, L45, L45, L48, L47, L45, L45`.
     - `.L48`, the dynamic tail call, is reached by types 2, 3 and 4 and 7, by type 1 through `.L49`,
       and by type 8 through `.L47` → `.L62`, the last two only when the config words are non-zero.
     - Types 5, 6, 9 and 10 go to `.L45`, the static list. No branch in `.L45` … `.L43` targets
       `.L48`. The only branches into `.L48` are at 0x3e (`.L62`) and from the jump table.
   - Types reaching the dynamic path: {1, 2, 3, 4, 7, 8}.
2. **`esf_buf_setup_static`**, called from `esf_buf_setup` (from `pp_attach`) with `li a0,8`,
   `li a0,1`, `li a0,9` and `li a0,10` (`esf_buf_setup` 0x96, 0x106, 0x144 and 0x178). It passes
   `desc = &g_eb_list_desc[type]` and src 0. Types: {1, 8, 9, 10}.
3. **The ROM patch table.** `wdev_funcs_init` stores `esf_buf_alloc_dynamic` at `pp_wdev_funcs`+396.
   - In every ROM revision (rev0, rev3, rev101), the only code that loads slot 396 is ROM's own
     `esf_buf_alloc` (rev0 0x40040282, rev3 0x40040d52, rev101 0x40043390).
   - That function is reached only through its exported vector `__call_esf_buf_alloc` at
     0x400015bc. No ROM instruction targets the vector, and the word appears in each ELF only in
     `.symtab`.
   - Only `esp32c3.rom.eco7.ld` binds `esf_buf_alloc` to the vector (`esp32c3.rom.ld` has it
     commented out). An ECO7 build also binds `esf_buf_alloc_dynamic` itself to ROM (0x400015c0), so
     the libpp body is not linked there at all. That rests on GNU ld letting a linker-script
     assignment override the library definition, and the ECO7 configuration has not been tested
     with a link.
   - For the default `esp32c3.rom.ld`, a retail link map of the C3 diagnostic (sha256
     `7b1bc2cc…637d4e`) shows the flash bodies are the ones linked: `esf_buf_alloc` at 0x40390c64
     (line 49914) and `esf_buf_alloc_dynamic` at 0x4207fde2 (line 61645). The same map shows a
     `rom.ld` assignment winning elsewhere: `ppTask = 0x40001720` (line 44802), with libpp
     sections such as `.text.ppAddTimCount` listed under "Discarded input sections" (lines
     1876–43692).
   - In a default build nothing calls the ROM `esf_buf_alloc`. Other ROM code (`wDev_IndicateFrame`,
     `ic_ebuf_alloc`) calls through slot 392, the flash `esf_buf_alloc` (case 1).

The union is {1, 2, 3, 4, 7, 8, 9, 10}, which contains neither 0, 5, 6 nor anything above 10. So
0xa8's taken arm and 0x166's not-taken arm are unreachable for every input.

## The type bytes are never rewritten

Each 20-byte entry's type byte is at `20k + 8`.
- **Archive side.** I ran `lemma-Q/fieldflow.py` over `esf_buf.o`'s listing, with `.LANCHOR2` (the
  `.data.g_eb_list_desc` anchor) as the struct and `esf_buf_alloc_dynamic` as an entry with its
  `desc` tagged. Output: `esf-types-descriptor-stores.json`.
  - The tool now follows both of the object's jump tables (`esf_buf_alloc` `.L46`,
    `esf_buf_free_static` `.L70`) into their case bodies.
  - Control (`esf-types-jumptable-mutation.json`): a store to entry 2's type byte planted in
    `.L47`, a block reached only through the table, is reported. The unmutated listing reports none.
  - Every store into the table is one of:
    - a fixed-offset write at 14, 36, 56, 76, 96, 156, 176 or 216, which is entry offset +14 or +16;
    - an indexed store through `&desc[type]` at entry offset 0, 10 or 14. The index is `type * 20`
      (`esf_buf_alloc` 0x5c–0x66: `li a5,20; mul a5,s1,a5; add s3,s3,a5`).
  - Review 10's own scan, which also follows the table labels, agrees (`infeasible-review-10/`,
    `reviewer/flow-esf.txt`).

  `esf_buf_alloc_dynamic`, analysed with its `desc` argument tagged, stores only at `desc + 14`. No
  other archive names the table.
- **Mask ROM.** Review 09's `romflow.py` over `g_eb_list_desc_ptr` (0x3fcdf940,
  `romflow-rev{0,3,101}-g_eb_list_desc_ptr.json`) finds 3 stores through the pointer in each
  revision: `esf_buf_recycle` `sw` +0 and `sh` +14, and `esf_buf_alloc` `sw` +0. All are indexed
  by type × 20 (romflow prints `off=?`; review 10 confirmed the index by hand). None touches +8.
  - An earlier draft said "no store". That came from my own filter, which kept only numeric
    `off=` values.

## Scope

Retail code only. The domain sentence (default OS adapter) applies. No memory corruption of
`.data.g_eb_list_desc`.
