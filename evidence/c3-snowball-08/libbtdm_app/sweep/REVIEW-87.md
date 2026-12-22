<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 87: libbtdm_app constant-argument proof, class F (claude/bt-sweep b80b0e23)

- **Reviewer:** independent Claude reviewer (coordinator-run), infeasible-review-87, 2026-12-22. Read-only on
  the repo; it worked in its own scratch directory, with heavy runs on a build host (nice 15, `ulimit -v`).
- **Under review:** [PROOF-constant-args-bt.md](PROOF-constant-args-bt.md), 16 sites in 13 bodies.
- **Here:** a summary of the reviewer's verdict. Retail instructions are paraphrased, not quoted.

## Verdict

All 16 sites **APPROVE**: `r_ke_event_callback_set` 0xe, 0x4c; `r_ke_event_clear` 0xc, 0x38;
`r_ke_event_set` 0xc, 0x38; `r_llc_proc_err_ind` 0x2a; `r_llc_proc_get` 0x1c; `r_llc_proc_reg` 0x46;
`r_llc_proc_timer_pause_set` 0x2e; `r_llc_proc_unreg` 0x42; `r_lld_con_activity_offset_compute` 0x54;
`r_rw_crypto_aes_encrypt` 0x24; `r_rw_crypto_aes_result_handler` 0x36; `r_rwip_wlcoex_set` 0x12;
`r_sch_slice_fg_remove` 0x24.

Scope: the BT domain of 2026-12-21, with the override-image caller domain of review 79. The notes at the end
are non-blocking.

Inputs: ESP-IDF v6.1.1 (all 17 pinned archives checked against `sdk/c3-radio-archives.sha256`;
libbtdm_app.a `2c503e2f…08e7`); ROM ELFs esp-rom-elfs 20260528, rev3 `19ac22e0…` and rev101 `9495e145…`;
binutils esp-15.2.0_20251204.

The reviewer re-derived the caller set and the constants with its own tools. It used neither screen (ii)'s
table nor bt-slots for any conclusion, and compared with them only after its own figures were in.

## P1: the caller set, re-derived

- **Relocations, all 17 archives** (symbol and section matching, anchor plus addend resolved into each body):
  in libbtdm_app.a the only references to the 13 bodies are 13 data words in `r_ip_funcs_ro` and
  `r_modules_funcs_ro`. There is no direct call and no address formation. The flash-only archive also has
  direct calls, but it is the RUN_IN_FLASH_ONLY build, out of domain. No other archive references the bodies
  or the two table pointers.
- **ESP-IDF:** the only C3 hits are the ROM linker scripts that bind the names (to their ROM trampolines) and
  the two pointer variables. The eco3/eco7 scripts bind none of the names. The two table pointers are written
  only by the controller init (allocation and copy of the `_ro` tables) and by the table-destroy function.
- **ROM rev3 and rev101:** each trampoline is a single jump to its ROM body; no direct call or jump targets
  any of the 26 addresses (13 bodies, 13 trampolines); no ROM word at 2-byte stride equals one; no
  upper/lower immediate pair forms one. A rev3 ROM init copy into the ip table writes only above every target
  slot (it is empty in rev101). No ROM code stores into the tables.
- **Slot readers:** a forward abstract interpretation over the full control-flow graph of every function that
  loads either table pointer (889 flash, 1,091 rev3 and 1,142 rev101 functions). Jump-table successors come
  from data-relocation targets or ROM data words pointing into the function, otherwise every instruction
  (fails closed). No installer writes a target slot. The slot-call counts per body (flash + rev3 + rev101)
  equal the proof's P1 table for all 13 bodies. For `r_ke_event_set`, three slot reads in one caller join one
  shared tail call; the joined argument set matches screen (ii)'s vector.
- **Completeness cross-checks:** every load at a target slot offset in flash and both ROMs, exact or folded,
  is attributed either to a table base or to a different base (other funcs tables, env objects, MMIO, Wi-Fi
  and flash-driver structures). No table base or slot value is stored to memory or returned as a slot; the
  three functions that return a table base are void in bt.c or have the result overwritten. A register-leftover
  follow-up into resolved callees found no new slot read or store.

Result: the caller set is exactly the slot calls. This agrees with P1.

## P2: the constants, re-derived

The tested register at every slot call, from the same full-CFG fixpoint with joins over all paths, is a
constant at every site (none open, none an address, no pass-through). The value sets are identical to screen
(ii)'s and to the proof's: event index 1..11, 13, 14; procedure type 0, 1; and the single constants 0, 1, 0, 1
and 2 for the other five bodies.

## Body-side check

The reviewer's own forward analysis (the site's excluded arm removed, as review 84's induction) requires the
tested register to hold exactly the incoming argument and the other operand exactly the bound at every visit,
and evaluates the branch for every constant from its own census. All 16 pass. A hand reading of each body
agrees with the proof's successors. Rerunning the lane's `site_regs_bt.py` reproduces the committed output
byte for byte, with controls c1–c6 failing as designed.

## Mutation controls

- **M1, caller side:** a caller patched to pass event 15 to `r_ke_event_set` (in the shared tail-call
  caller). The reviewer's census reports the new value and its check fails both `r_ke_event_set` sites. The
  lane's tool reads screen (ii)'s table, so it does not see a caller-side mutant; that is by design (P2 rests
  on screen (ii) plus this review).
- **M2, body side:** `r_ke_event_set` patched to copy the wrong argument register. The lane's tool fails
  (D and K) and so does the reviewer's.

## Non-blocking notes (applied)

1. The census does not reach ESP-IDF or app code; the gap is closed by "no reference elsewhere" plus full
   load attribution. Now stated as a named closure in P1.
2. Claim-table wording for `r_ke_event_callback_set`: the rows described the excluded condition; they now
   state the tested in-domain condition (event index at most 14), and note that 0x4c is also reached from
   0x12 when the callback is NULL (the constant-argument argument covers that path).
3. `r_rwip_wlcoex_set` has only flash slot callers (the rwip init and reset functions); no ROM code calls it.
4. A display-only gap in the reviewer's own engine (an address-forming copy carrying a lower relocation) did
   not affect any conclusion: every table-pointer load in flash carries its relocation on the load itself.
