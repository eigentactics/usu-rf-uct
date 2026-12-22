<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
<!-- Copy of the coordinator-run review verdict (~/scratch/review-69/VERDICT.md, 2026-12-22). The reviewer's census is adopted as lmk_census.py; its mutation tree is not published. -->
# Review 69: PROOF-mt_get_lmk-a0 (libespnow mt_get_lmk site 0xa, a0 == NULL arm)

Branch claude/espnow-refresh @ 1449b338. Reviewer worked read-only from ESP-IDF v6.1.1
(~/esp/esp-idf, all 17 archives match sdk/c3-radio-archives.sha256) and esp-rom-elfs 20260528.

## Verdict: APPROVE

The 0xc arm of `bnez a0,48` at mt_get_lmk+0xa is infeasible. Re-derived independently; the
conclusion does not depend on the author's census script. Two text/script fixes are listed below.
They don't block approval, but they should be made when the site is registered.

## What I checked

1. **Every reference to mt_get_lmk.** I wrote my own census (tools/census.py, pyelftools). It reads
   every member of all 17 pinned archives and every relocation section, including data and debug.
   It resolves each relocation's symbol to (section index, value) plus addend, so it catches a
   reference by name, by section symbol, by local label or with an addend. It also lists any symbol
   or section whose name contains the names involved. Output: census.txt. Result:
   - The only references into `.text.mt_get_lmk` from outside the body itself are manatick.o
     `.text.mt_init` +0xa2 R_RISCV_HI20 and +0xa6 R_RISCV_LO12_I, both with addend 0. The remaining
     entries are the body's own branch labels .L28 to .L32.
   - In mt_init (+0xa2..+0xae), the address goes into a0 only, as the argument to
     `register_ieee80211_action_vendor_get_key_cb`. The call clobbers a0, and nothing stores it.
   - Only one manatick.o and one ieee80211_action_vendor.o exist across the 17 archives.
   - ROM: no matches for get_iav_key, action_vendor_get_key_cb, get_key_cb, mt_get_lmk or lmk in
     components/esp_rom/esp32c3/ld/ or components/esp_rom/include. The rev0, rev3 and rev101 ROM
     ELFs have no such symbols or strings. Known positives confirm the search works: ld hits for
     ieee80211, ppTask and ets_printf, and 44 nm hits in the rev3 ROM ELF.
   - ESP-IDF tree (all files except .a and .git): no file names mt_get_lmk, get_iav_key or
     *_action_vendor_get_key_cb. Known positive: esp_now_set_pmk is found in esp_now.h.
2. **Readers of the slot.** In ieee80211_action_vendor.o, `.bss.get_key_cb` (index 34, 4 bytes) has
   no symbol of its own, only `.LANCHOR0` at value 0. Six relocations target section 34, all with
   addend 0:
   - get_iav_key +2/+6 (lui, lw): the only load;
   - register_ieee80211_action_vendor_get_key_cb +2/+6 (sw a0, behind `beqz a0`);
   - unregister_ieee80211_action_vendor_get_key_cb +0/+4 (sw zero).

   Each lui feeds only its own lw or sw. No addi forms the address, so the address never escapes.
   The section is local, so no other member can name it.
3. **The guard is on the same register.** get_iav_key is `beqz a0,e; lui a5; lw a5,0(a5);
   beqz a5,e; jr a5`. Between the test and the tail call, only a5 is written, so a0 at entry to
   mt_get_lmk is the tested, non-zero a0. In mt_get_lmk, +0..+8 do not write a0 (addi sp, three sw,
   `mv s0,a0`), so +0xa tests the entry a0.
4. **Sites 0x14 and 0x1a are unaffected.** Both sit inside the a0 == NULL region (+0xc..+0x3a).
   Their approved arguments (g_osi_funcs_p non-NULL, _log_write non-NULL) do not involve a0 and still
   hold. With 0xa infeasible the whole region is dead in domain, which is why census.json shows
   outcome_reached null for both.
   - regress.py counts any site with fewer than two outcomes as one-way, and the receipt keeps
     total = 5. After 0xa is approved: both_ways 2, one_way {0xa, 0x14, 0x1a}, all proven. ledger_sync
     then gives `strong`, as the proof says.
5. **Mutation control.** In mutant/, a copy of libnet80211.a and libespnow.a has the two members
   replaced by assembled stand-ins with three plants:
   - (a) `evil_reader`, a second reader of the slot with no a0 test that uses the section symbol and
     `addi`, so the address escapes;
   - (b) a `.data` word `.text.mt_get_lmk+0`, a function-pointer table entry by section symbol;
   - (c) a `.data` word `mt_get_lmk+4`, an addend reference.

   My census flags all three. The author's lmk-census.sh flags (a), but **misses (b) and (c)**.

## Required corrections (non-blocking; fix when registering)

- **Proof step 1 calls mt_get_lmk "a global function".** It is STB_LOCAL: `nm` shows `t mt_get_lmk`,
  and readelf shows LOCAL FUNC. The correction only strengthens the proof. No other member can name
  it, and the 2026-12-18 "exported but undeclared" ruling isn't needed. The argument text should
  say local.
- **lmk-census.sh is not section-symbol- or addend-aware.**
  - For mt_get_lmk it matches only `$3=="mt_get_lmk"`, so it cannot support the proof's claim of
    "no data relocation (no function-pointer table holds it)" (mutation b and c).
  - The slot filter's `$` anchor would also miss `.LANCHOR0+0x…` or `.bss.get_key_cb+0x…`.
  - The retail archives contain no such references (verified above), so the conclusion holds.
  - The script should match any relocation whose symbol is mt_get_lmk, `.text.mt_get_lmk` or a
    label in that section, with any addend. Alternatively, cite an independent census such as this
    one.

## Observation (not about the retail site)

In the C reconstruction, `get_key_cb` is a global defined in ieee80211_action_vendor_data.c, and
mt_get_lmk is global. Within targets/, only get_iav_key.c reads the slot, and get_iav_key.c keeps the
`addr == NULL` guard. Only mt_init.c names mt_get_lmk. This is fine today. Under the refactoring
policy, a later edit to get_iav_key.c, or a new reader of get_key_cb, invalidates this site's proof.
The registry entry should name get_iav_key's guard as a dependency.
