<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 91: libbtdm_app guarded-argument proof (14 sites in 10 bodies; claude/bt-sweep-sq cbeb5d1b)

- **Reviewer:** independent Claude reviewer (coordinator-run), infeasible-review-91, 2026-12-22. Read-only on
  the repo; its own scratch directory; heavy runs on a build host (nice 15, `ulimit -v`).
- **Under review:** [PROOF-guarded-args-bt.md](PROOF-guarded-args-bt.md), with `addr_args.py` and
  `site_regs_bt.py`.
- **Rules applied:** review 78's guarded-argument rule; the 2026-12-18 non-NULL rulings (defined object
  symbols, review 16); the override-image caller domain (reviews 79 and 87).
- **Here:** a summary of the verdict. Retail instructions are paraphrased, not quoted. One caller of
  `r_co_list_extract_after` is held (private; see coordinator): the reviewer checked it, and it is not named here.

Inputs: all 17 archives checked against `sdk/c3-radio-archives.sha256` (libbtdm_app.a `2c503e2f…08e7`, no
duplicate member names); ROM ELFs esp-rom-elfs 20260528, rev3 `19ac22e0…`, rev101 `9495e145…`; binutils
esp-15.2.0_20251204. The reviewer derived caller sets and argument values with its own tools (review 87's
forward engine re-targeted, plus new direct-call, site-check and cross-check tools), and compared with the
author's output only afterwards.

## Verdict

All 14 sites **APPROVE**: `lld_peer_rpa_to_id` 0x1a, 0x1e; `lld_priv_rpa_res` 0x1c; `lld_wl_rpa_res` 0x12,
0x16; `r_bt_rf_coex_cfg_set` 0x10; `r_bt_rtp_apply_rule_cs_idx` 0x2a; `r_co_list_extract_after` 0x10;
`r_co_list_extract_sublist` 0x10; `r_co_util_read_array_size` 0x8; `r_lld_con_evt_sd_evt_time_get` 0x40,
0x4a; `rw_crypto_aes_encrypt_sync` 0x26, 0x28. The notes at the end are non-blocking.

## P1: caller sets, re-derived

- **Relocations, all 17 archives** (by name, and by section or local anchor resolving into a body at any
  addend): in libbtdm_app.a, 13 references, all at addend 0, none into a body's interior, no aliases.
  - 7 direct calls to the four flash-only bodies: four HCI white-list and create-connection handlers call
    `lld_peer_rpa_to_id`; one white-list handler calls `lld_wl_rpa_res`; one advertising-report handler calls
    `lld_priv_rpa_res`; one RPA resolver calls `rw_crypto_aes_encrypt_sync`.
  - 6 funcs-table words for the six ROM-bound bodies (five in `r_modules_funcs_ro`, one in `r_ip_funcs_ro`);
    no direct call to them and no formation of their addresses.
  - The flash-only archive (RUN_IN_FLASH_ONLY, out of domain) has its own references; the other 15 archives
    reference none of the bodies or tables.
- **ESP-IDF:** the flash-only names appear nowhere; the ROM-bound names appear only in the ROM bt_funcs
  script, which the override image does not link; eco3/eco7 bind none. Only `esp32c3.rom.ld` assigns the
  table pointer variables.
- **Slot calls** (full-CFG forward engine, flash + rev3 + rev101): 6, 6, 3, 1 (flash only), 3 and 9 for the
  six ROM-bound bodies. No installer writes a target slot (the nearest installs are at neighbouring
  offsets; the memcpy installers write elsewhere). No table base or slot value is stored, no arithmetic is
  done on a base, and the only functions returning a base are the known ones (void in bt.c, or a ROM eco
  init). Leftover bases in scratch registers at calls were followed into resolved callees: no new read of a
  target slot.
- **Cross-check:** an independent syntactic scan of every load of either table pointer, followed to a load
  at a target offset, gives the engine's counts per image; the folded-offset scan hits only unrelated code.

Result: 50 (call site, register) pairs, exactly the proof's, matching screen (ii)'s site counts.

## P2: reaching definitions, re-derived

- **41 stack pairs:** each in the caller's own frame (non-NULL: sp lies in DRAM). The objects fit what the
  bodies do with them: a 6-byte address buffer and a type byte, half-word and byte out-parameters, an
  80-byte coexistence configuration, a cursor.
- **3 flash symbol pairs:** the held caller passes `&ecc_env` (upper part formed at entry, not rewritten on
  any path, including the loop back-edge); `r_sch_arb_insert` passes `&sch_arb_env` and
  `r_sch_arb_elt_cancel` passes `&sch_arb_env`+12, each with the upper part formed on a straight line before
  the call. Both names are undefined in libbtdm_app.a and assigned only by `esp32c3.rom.ld` (0x3fcdff0c,
  0x3fcdfbac), which is always linked for the C3.
- **6 ROM constant pairs:** 0x3fcdff0c (the held caller, rev3 and rev101), 0x3fcdfbb8 and 0x3fcdfbac, all
  in internal DRAM inside the objects rom.ld names; hand-checked in the rev3 listings.
- None open. The author's `addr_args.py`, fed the reviewer's own site list, exits 0 with the same rows as
  the committed output.

## Body side, re-derived

The reviewer's forward analysis requires the tested register to hold exactly the incoming argument at the
site, the site to be a zero test, and the non-zero successor to be the claimed one: all 14 pass. Twelve
sites test the unmodified argument register before any call; the two `r_lld_con_evt_sd_evt_time_get` sites
test callee-saved copies across one OS-adapter call (compiled code, P3). The author's `site_regs_bt.py`
output is reproduced byte for byte.

## Mutation control

m1: a patched archive in which the white-list add handler loads the address-type byte from its stack slot
instead of passing the slot's address (the realistic value-for-address bug: that byte can be 0). The
reviewer's tool reports the register as not an address; the author's `addr_args.py` fails with an open load
result (exit 1). `site_regs_bt.py` does not see caller mutants by design (its O check reads screen (ii)).

## Non-blocking notes (applied)

1. The closure of review 87's note 1 (nothing outside libbtdm_app references the tables, nothing stores a
   base, every exact or folded target-offset load attributed): now named in P1.
2. Claim-table wording: the `r_co_list_extract_sublist` 0x10 and `r_co_util_read_array_size` 0x8 rows said
   "a0 zero", but both are non-zero tests; corrected (the successors were right).
3. Reproduction gap: the site list was not shipped, and the shipped controls k1–k5 test only the
   classifier. Now `guarded-sites.json` is shipped (the held caller's 3 sites omitted and counted), and
   `addr_args.py` runs two caller-side mutants (m1 as above, m2 a NULL constant base) through the whole
   definition collection.
4. Two display gaps in the reviewer's own engine; all three flash-symbol sites were checked by hand.
5. Not re-verified by the reviewer: that every excluded arm was reached only by screen-(ii)-labelled cases,
   and the `ledger_sync` consequences.
