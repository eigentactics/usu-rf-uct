<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 14: `ppTxPkt` 0x130 -> 0x132 (kick = 0) infeasible

Reviewer: independent Claude subagent, 2026-12-18. Worked first under `reviewer/`; wrote
`reviewer/verdicts-before-proofs.txt` before opening `proofs/`.

Target: `libpp.a` (sha256 `cc2a0cf5…`), `pp.o`, `.wifi0iram.11`, `ppTxPkt` @0x0. The claim is that
`bnez s1,.L806` at 0x130 is always taken.

**Verdict: APPROVED.** I found one factual error in the supporting argument (below). It does not
change the result.

## Independent method

All tools are in `reviewer/tools/`, and their outputs are in `reviewer/`.

- **Direct callers.** I ran `objdump -r` over all 19 archive paths containing `esp32c3` (the 17
  pinned C3 archives, plus 2 esp32s3 BT copies). I also ran a raw `grep -a ppTxPkt` over all 183
  archives in components. The C3 hits are in only `libpp.a` and `libnet80211.a`:
  - `ic_tx_pkt` (`R_RISCV_CALL` from `if_hwctrl.o`);
  - `ieee80211_output_pending_eb` +0x44;
  - `ieee80211_output_raw_process` +0x160;
  - `.wifi0iram.8` (`ieee80211_output_process`) +0x26e;
  - `ieee80211_pm_tx_null_process` +0x8e;
  - `wdev_funcs_init` (`HI20`/`LO12` address-take).

  No relocation names `ppTxPkt`'s section from elsewhere. The ESP-IDF C, H and S sources do not
  reference `ppTxPkt`, and the only hits in the ld files are the C3 `//ppTxPkt` comment line and
  the other chips' scripts. In the retail `c3_diagnostic.elf`, the 4-byte address of `ppTxPkt`
  appears only in `.symtab`, never in a loadable section.
- **Table slot.** `wdev_funcs_init` allocates 784 bytes, stores the pointer in `pp_wdev_funcs`, and
  then stores `&ppTxPkt` at `(a5+128)+44` = slot 172. `a5` holds the table on every path, through
  both stores. In flash, only `wdev_funcs_init` and `wdev_funcs_deinit` touch `pp_wdev_funcs`; the
  deinit only frees the table.
- **ROM readers.**
  - `tools/scan3.py` starts from every `lw rX,-1704(lui 0x3fce0)` load of `pp_wdev_funcs`
    (333, 326 and 298 sites in rev0, rev3 and rev101). From each load it does a forward CFG walk,
    following branches and loops. It tracks register copies, `addi` offsets and stack spills, and
    reports every slot use and every escape.
  - As a cross-check, I listed every `172(` operand in each ROM image.
  - Result: exactly two slot-172 call sites per revision, in `ieee80211_output_process` and
    `ieee80211_output_pending_eb`. The other `172(` hits are:
    - `ppResortTxAMPDU`, which uses `sp`;
    - `wDev_ProcessRxSucData`, which increments a `g_lmac_cnt_ptr` counter.
  - The rev0 and rev3 `pending_eb` sites need the CFG walk, because the table load comes after
    the `lw a4,172(a2)` in address order. My first linear scanner missed these sites, and also
    missed the rev101 `output_process` site after an epilogue reload of `s7`. The CFG walk finds
    all of them.
- **`a1` at each call.** `tools/a1check.py` walks back over CFG predecessors from each call. A call
  on the way clobbers `a1`, and reaching function entry counts as an unknown `a1`.
  - All 11 sites pass with a single reaching definition, `li a1,1`. They are the 5 flash sites
    and the 6 ROM sites.
  - A separate scan of every ROM branch and jump target confirms that the only loop entries are
    the ones the author names.
- **`s1` inside `ppTxPkt`.** A reaching-definition pass treats calls as preserving `s1`. Only
  0x14 `mv s1,a1` reaches 0x130; the write at 0x42 is on `.L801` → `.L799`, which returns.
- **Callee-saved check.** `tools/s1check.py` is a path-sensitive check of save and restore around
  `ret` and tail exits.
  - **ROM callees.** These are `ic_interface_enabled`, `ppTxProtoProc`, `ppCalFrameTimes` and
    `ppProcTxSecFrame` (eco7), in all three revisions. Only rev101 `ppCalFrameTimes` writes `s1`,
    and it saves and restores it. None of them makes a direct call. The one indirect call, in
    `ppCalFrameTimes`, goes to slot 300, which is the flash `RC_GetBlockAckTime`.
  - **Flash.** Over all of `libpp`, `libnet80211` and `libcore`, the only flags are switch
    jump-table `jr a5` dispatches, which are false positives.
  - **Flash callees.** `ppProcTxSecFrame` → `wifi_log`. `rcGetSched` → `rcUpdateRate` and
    `wl_is_ap_no_lr`. `ppMapTxQueue` → `pm_on_data_tx`, `ppProcessWaitingQueue` and
    `ppSearchTxQueue`.

## Control

The planted callers are in `reviewer/control/ctl.S`, linked at 0x40050000 with
`pp_wdev_funcs=0x3fcdf958`. These cases were all FLAGGED:
- a direct call with `a1=0`;
- a join where one arm sets `a1=0`;
- `li a1,1` followed by a clobbering call;
- a ROM-style loop with a late table load and an entry path that sets `a1=0`;
- a table pointer advanced by 128, spilled and reloaded, then called through `44()` with `a1=0`.

`scan3` found both planted slot-172 sites, including the derived one. A correct
`li a1,1; tail ppTxPkt` PASSES.

I also mutated `li a1,1` to `li a1,0` in three real disassemblies: rev0 `pending_eb` at
`400434e0`, rev101 `pending_eb` at `40045e6e`, and flash `output_process` at 0x26c. All three are
FLAGGED. A planted callee that clobbers `s1` without saving it is flagged by `s1check`.

## Comparison with PROOF-kick.md

I agree with the site, the `s1` argument, all 5 flash callers, the slot-172 store, all 6 ROM
call sites and their `li a1,1` addresses, the loop-entry branches in rev0 and rev3, and the
classification of the other `172(` hits.

Disagreements and defects:
1. **Factual error.** The proof says `ppTxProtoProc` is GCC-compiled libpp code. It is ROM-bound in
   `esp32c3.rom.ld` (`ppTxProtoProc = 0x40001728`) for every revision, and the retail ELF shows
   `A 40001728`. So there are four ROM-bound pre-0x130 callees, not three. The ROM bodies in rev0,
   rev3 and rev101 have no calls and no writes to `s1`, so the conclusion holds.
2. **Evidence gap.** `listing.txt` in the proofs folder is a listing of `ppMapTxQueue`, `pm_on_data_tx`
   and `pm_tx_data_process`. It contains no `ppTxPkt`, ROM caller or `wdev_funcs_init` text, so it
   does not support this proof. The proof's completeness argument cites review 09/10 `romflow` JSON,
   which I did not use. My own CFG scan stands in for it.
3. **Minor.** The proof says that because `ieee80211_output_pending_eb` is ROM-bound, the flash copy
   "is not linked". The symbol resolves to ROM (`A 40001864`), but the flash section might still be
   present. Either way that copy passes 1.

## Residual assumptions

- ROM and library code follow the psABI for `s1`. I checked this for the direct callees and found
  no real violation in the C3 Wi-Fi libraries.
- Execution enters functions only at their entry points.
- The domain is a default build (`REV_MIN_FULL=3`, `rom.ld` + `eco3.ld`), running on rev3 or
  rev101 silicon. I also checked rev0 and the eco7 bindings.
