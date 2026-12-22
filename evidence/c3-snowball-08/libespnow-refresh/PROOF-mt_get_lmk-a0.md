<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-mt_get_lmk-a0: mt_get_lmk is never entered with a0 == NULL (espnow-refresh, 2026-12-21)

**Approved** by independent review 69 (2026-12-22, [REVIEW-69.md](REVIEW-69.md)) and registered in
`tools/infeasible_sites.json`. This text includes the review's two corrections: mt_get_lmk is local, and
the census is the review's section-symbol and addend aware one.

**Site.** libespnow.a (sha256 `5e122758…c226`), member `manatick.o`, `.text.mt_get_lmk`, offset 0.
At +0x8 `mv s0,a0`, at +0xa `bnez a0,48`. The fall-through arm (+0xc, a0 == NULL) is claimed
infeasible in domain.

**Domain.** After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last
chip reset passed ESP-IDF's default, unmodified OS adapter, and the call containing the site was
entered after that return (2026-12-18 wording). The argument below does not use the OS adapter at all,
so it holds before esp_wifi_init() too.

**Why it matters.** Until this branch, the arm was credited by one searched case
(`oracle/rv32/espnow_cases/mt_get_lmk.json`, case 15 of the fixture: a0 = 0). That case is now labelled
beyond domain in `oracle/rv32/domain_overrides.json` (index and `targets.case_digest`, fail closed), so
mt_get_lmk grades 2/5 and is `partial` until this proof is approved.

## Claim

Every execution that enters mt_get_lmk does so through `get_iav_key` (libnet80211.a,
`ieee80211_action_vendor.o`) with a0 ≠ 0.

## Argument

1. **No direct caller; one address use.** mt_get_lmk is `STB_LOCAL` (`t mt_get_lmk` in `nm`;
   LOCAL FUNC in `readelf`), so no other member, archive or application object can name it.
   `lmk_census.py` (output `lmk-census.txt`, the review-69 census) lists every relocation in every
   member of the 17 pinned C3 archives, in text, data and debug sections alike, whose symbol
   resolves into `.text.mt_get_lmk`, whether by name, section symbol, local label or with an
   addend. Apart from the body's own branch labels there are exactly two:
   `manatick.o` `.text.mt_init` +0xa2 `R_RISCV_HI20` and +0xa6 `R_RISCV_LO12_I`, both addend 0. They
   materialise the address in a0 for the call at +0xaa, `register_ieee80211_action_vendor_get_key_cb`.
   The call clobbers a0 and nothing stores it. There is no call relocation against the body and no
   data relocation (no function-pointer table holds it). ESP-IDF v6.1.1 names it in no source
   (`lmk-census.txt`, last section).

2. **Where the address goes.** `register_ieee80211_action_vendor_get_key_cb` (+0x0 `beqz a0`, +0x6
   `sw a0,0(a5)` against `.LANCHOR0`) stores a non-NULL a0 into `get_key_cb`, and does nothing else
   with it. `get_key_cb` is a 4-byte local static, section `.bss.get_key_cb` (index 34), and
   `.LANCHOR0` is that section's anchor at offset 0.

3. **Every access to the slot (anchor- and addend-aware).** The census lists every relocation whose
   symbol resolves into `.bss.get_key_cb`, by `.LANCHOR0`, by the section symbol or by any other
   label, with any addend. There are six, all in `ieee80211_action_vendor.o`, all with addend 0:
   - `get_iav_key` +0x2 `lui` / +0x6 `lw a5,0(a5)`: the only load.
   - `register_ieee80211_action_vendor_get_key_cb` +0x2 `lui` / +0x6 `sw a0,0(a5)`.
   - `unregister_ieee80211_action_vendor_get_key_cb` +0x0 `lui` / +0x4 `sw zero,0(a5)`.

   None forms the slot's address in a register that is then stored or passed on (each `lui` feeds
   only its own `lw`/`sw`), so the address does not escape. The symbol is local, so no other member
   or archive can name it.

4. **The only load guards a0.** `get_iav_key`:
   - +0x0 `beqz a0,e` returns 0 without the call when a0 == 0;
   - +0x6 loads the slot; +0xa `beqz a5,e` returns 0 when no callback is registered;
   - +0xc `jr a5`, a tail call that leaves a0 unchanged since the test at +0x0.

   So whenever the slot holds mt_get_lmk and control reaches it, a0 ≠ 0. Nothing runs between the
   test and the jump: no call, no store, no application callback, so no other task or callback can
   change a0 (a register of this task).

5. **ROM.** No ROM linker script for the C3 names `get_iav_key`, the register/unregister functions,
   `get_key_cb` or `mt_get_lmk`, and the rev0, rev3 and rev101 ROM ELFs define none of them
   (`lmk-census.txt`). ROM code could reach mt_get_lmk only through a pointer stored in RAM. By (1)
   to (3), the only RAM location that ever holds the address is `get_key_cb`, and ROM cannot name a
   flash-linked local static. The 2026-12-18 ROM-caller rule (bodies in the ROM patch table) does not
   apply: mt_get_lmk is in no ROM slot.

6. **Which callers reach get_iav_key does not matter.** Its six call sites in libnet80211
   (`R_RISCV_CALL get_iav_key` in `ieee80211_decrypt_espnow_pkt`, `hostap_recv_mgmt`,
   `ieee80211_construct_action_vendor_spec`, `ieee80211_recv_action_vendor_spec` and twice in
   `sta_recv_mgmt`) may pass any a0, NULL included. The guard is inside `get_iav_key`, so
   the claim holds for every caller.

## What the proof does not use

- No faults-first reasoning: nothing argues from what would happen after the arm.
- No task-priority, scheduling or Kconfig assumption.
- No assumption about heap objects or the received frame: the argument is about the register a0 at
  the jump.
- No points-to premise beyond the relocation census of one local static (A-EXT, A-SUB and A-TIDX are
  not used).

## Regenerate

    . $IDF_PATH/export.sh
    uv run --script evidence/c3-snowball-08/libespnow-refresh/lmk_census.py $IDF_PATH ROM_ELF_DIR > lmk-census.txt
    riscv32-esp-elf-objdump -dr --disassemble=get_iav_key $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
    riscv32-esp-elf-objdump -dr --disassemble=mt_get_lmk  $IDF_PATH/components/esp_wifi/lib/esp32c3/libespnow.a

Registered under `mt_get_lmk` in `tools/infeasible_sites.json`. ledger_sync returns mt_get_lmk to
`strong` (2/5, with 0xa, 0x14 and 0x1a approved).

**Dependency (refactoring policy).** The proof rests on two facts:
- `get_iav_key` tests a0 before the tail call. In the C reconstruction this is the `addr == NULL`
  guard in `targets/esp32c3/baseline/main/rate_helpers/get_iav_key.c`.
- The `get_key_cb` slot has a single reader, `get_iav_key.c`. The slot is defined in
  `ieee80211_action_vendor_data.c`.

An edit to that guard, a new reader of `get_key_cb`, or another reference to mt_get_lmk (today only
`mt_init.c` names it) invalidates this site.
