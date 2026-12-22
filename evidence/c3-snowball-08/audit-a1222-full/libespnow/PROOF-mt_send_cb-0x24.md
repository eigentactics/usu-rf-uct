<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_send_cb 0x24 (and 0x62): the NULL-buffer arms

Status: for independent review; census section updated 2026-12-22 by espnow-res (census narrowed, not closed: 0x24 stays one-way). Author: a1222-wifi-small (Claude); txcbflow2 section: espnow-res (Claude). Audit A-1222-full WRONG
(mt_send_cb; fork-espnow_mt WRONG 6).

Sites (retail libespnow.a `manatick.o`, `.text.mt_send_cb`):
- 0x24 `bnez s0, 0x60`: arm 0x24 -> 0x26 is `eb == NULL` (only witness: case 12);
- 0x62 `bnez a5, 0x8e` after 0x60 `lw a5, 44(s0)`: arm 0x62 -> 0x64 is `eb->desc (+44) == NULL`
  (only witness: case 13).

## 1. How the body is entered

mt_send_cb is address-taken: its only references in the 17 pinned archives are HI20/LO12 at
`mt_init` +0x38/+0x40, passed to `pp_register_tx_cb(mt_send_cb, 7, 0)` (tail call to
`ppRegisterTxCallback`), which stores it at `pTxRx`+12+4·(212+7) = `pTxRx`+888 (+0x2e..+0x36).

Readers of that slot. Syntactic census of `addi ..,212` index forms and constant `888(`
offsets: flash libpp has `addi ..,212` only in `ppRegisterTxCallback`,
`ppUnregisterTxCallback` and `ppProcTxCallback`; the ROM (`esp32c3_rev3_rom.elf`) has it only in
ROM `ppProcTxCallback` (0x40041646). The constant-888 loads found (ROM
`r_llc_*_con_upd_proc_continue`, libbtdm_app) use BLE function-table bases (`r_ip_funcs_p`,
`r_modules_funcs_p`), not `pTxRx`. This census is syntactic, not CFG-based; a CFG tracer run
(review 56 tools) is still owed for the ROM.

Which copy runs: the default `ESP32C3_REV_MIN` is 3, so `esp32c3.rom.eco3.ld` is linked and
binds `ppProcTxCallback` to ROM 0x40001b30 (jump to 0x40041610). Flash callers
(`ppProcTxDone` +0x86, `lmacTxDone` +0x14, and the `pp_wdev_funcs` slot +732 stored by
`wdev_funcs_init` +0x434) then reach the ROM copy. The flash copy has the same entry sequence.

## 2. The invoker dereferences eb and eb->desc first

Both copies of `ppProcTxCallback` begin `lw a5, 44(a0)` then `lw ..., 20(a5)` (ROM 0x40041610,
0x40041616; flash +0x0, +0x6), before any callback call (ROM 0x40041656 `jalr a5` with
`mv a0, s3`, s3 = the entry a0).

- eb == NULL: the first load is from 0x2c.
- eb->desc == NULL: the second load is from 0x14.

Both addresses are below 0x20000000, so by [P-abort-PMP] (`PROOF-P-abort-pmp-null.md`, approved
in review 70) the execution ends there, before mt_send_cb runs.

Independently of [P-abort-PMP], the flash `ppProcTxDone` tests the dequeued eb (`bnez a0` at
+0x4c) before its call at +0x86. `lmacTxDone` loads `44(a0)` at entry.

## Claim

- 0x24: mt_send_cb is never entered with eb == NULL in domain. This needs both [P-abort-PMP]
  and a flow-sensitive census of the readers of the pTxRx callback slot (+888) that feed a
  `jalr`, over flash libpp/libnet80211 and ROM rev3 and rev101, with ppProcTxCallback (every
  copy) as the positive control (review 72). [P-abort-PMP] covers only invokers known to
  dereference eb first; the census must show ppProcTxCallback is the only invoker. The caller
  census of ppProcTxDone is then not needed. Status: census run (below); escape rows still to class.
- 0x62: closes only with [P-abort-PMP] and a stability premise. That premise is that eb+44 is
  not cleared between `ppProcTxCallback`'s load and mt_send_cb's reload at 0x60. Both run
  synchronously on the TX-done task, but eb is a heap object, so a points-to lemma for eb+44 is
  owed. Until then 0x62 stays debt; a case built from a real TX-done eb cannot witness its
  NULL arm.

Cases 12 and 13 are labelled. 0x24 goes to `tools/infeasible_sites.json` after approval.
0x62 stays one-way and the body stays partial until the premise is shown.

## Slot-reader census (review 72 condition; `txcbflow.py`, results in `txcbflow-results.txt`)

`txcbflow.py` is a forward may-analysis over each function's CFG (romflow style), with these
inputs:
- flash: all 12 pinned C3 Wi-Fi/PHY/BT archives (`objdump -dr`);
- ROM: esp-rom-elfs rev0, rev3 and rev101 (`objdump -d`).

**What it tracks.** The address of `pTxRx` comes from relocations (flash) or from lui/addi to
0x3fcdf968 (ROM); `TxRxCxt` is tracked too. From there it follows the object pointer P = `*pTxRx`
plus constants, widening to "unknown" after add/sub/or or past ±4096. It records every load from
P+[860, 960) or P+unknown, and whether the loaded word reaches a `jalr`/`jr` target.

**Controls.**
- `--self-test` passes: a load of +888 through `pTxRx` is caught, and the same load through a
  register reloaded from another global is rejected.
- The positive control holds: ppProcTxCallback has a `jalr` row in flash libpp, in ROM rev3
  (0x40041656) and in ROM rev101 (0x40043bc0).

**Result.** In every listing, the only functions whose `jalr` target comes from the callback array
are:

| Function | Load | `jalr` target |
|---|---|---|
| ppProcTxCallback (flash, rev3, rev101) | P+956, the bitmap | P+unknown, indexed by the set bit |
| ppRxPkt | P+936 and P+940 (slots 19 and 20) | fixed offsets, not +888 |
| ppProcessRxPktHdr | P+944 (slot 21) | a fixed offset, not +888 |
| ppProcTxDone, rev0 only | — | — |

The rev0 ppProcTxDone row does not apply to a default build (minimum revision 3).

No other archive derives P at all.

**Residual: escape rows.** P-derived values are stored to memory or passed to calls: 157 rows in
flash libpp, 33 in rev3 and 28 in rev101. These are the transmit/receive queue manipulations
(ppDequeueTxQ, ppSearchTxQueue, ppCalTxAMPDULength, …). An interior pointer that escapes this
way and is later used to load slot +888 and call through it would not be seen. These rows still
have to be classed; until then 0x24 stays one-way.

## Escape rows followed: txcbflow2.py (espnow-res, 2026-12-22)

**Outcome.** The census is narrowed, but not closed. Every route the new tool follows ends at the same
invoker set: `ppProcTxCallback` (flash, and ROM rev3/rev101). The residue it cannot follow is listed
and partly classed below, and two kinds of rows stay open. **0x24 stays one-way. No entry is added to
`tools/infeasible_sites.json`.**

**Tool.** [txcbflow2.py](txcbflow2.py) follows what txcbflow.py could only list:
- the frame: sp-relative slots with strong update; a frame address passed on while a slot holds a
  tracked value is a `frame-esc` row;
- direct calls: arguments go into callee entry states and a0/a1 return summaries come back. Flash
  names bound to ROM by `esp32c3.rom.ld`/`rom.eco3.ld` are analysed on both bodies;
- register liveness per call site: an argument is passed only if it is live-in at the callee, and a
  returned register is applied only if it is read after the call. `ret` reads a1 only in functions
  whose a1 some call site reads (least fixpoint, rooted at real reads; any non-OS-adapter indirect
  call site that reads a1 marks every address-taken function). This is the 12-21 ruling's
  per-call-site check, not A-RET32;
- OS-adapter calls: a `jalr`/`jr` whose target holds exactly `g_osi_funcs_p`->slot k on every path
  (flash relocation or ROM 0x3fcdf954) reads only that slot's arguments (`proofs2/osi_arity.txt`);
- offsets as congruences: TxRxCxt + c + m·k, with m = 0 exact. Strides come from `li`/`slli`/`mul`.
  A load is a slot reader (`load888`) iff its address set contains +888. More than six offsets merge
  by gcd, which is also what makes loops converge.

Controls (`--self-test`, all pass):
- the txcbflow positive and negative;
- interprocedural argument and return (both lost with `--no-interproc`);
- spill and reload;
- an in-object cell;
- a dead argument (the callee overwrites it);
- stride 48 at +32 and +40 (never +888) against +24 (888 = 24 + 48·18: caught);
- an unknown index (caught);
- a jump through an `R_RISCV_JAL` to a local label, which must keep its CFG edge. An earlier draft
  treated it as a tail call and lost paths.

On the real listings, the positive control holds: `ppProcTxCallback`'s `jalr` is found in flash and
in both ROMs.

**Run** (results: [txcbflow2-results.txt](txcbflow2-results.txt)). The 12 flash listings plus ROM
rev3, and again plus ROM rev101, with `--no-cells --osi-arity`. In-object stores are reported as
`cell-store` rows instead of being followed. The mode that follows cells (no `--no-cells`) does not
give a usable answer: the congruence cells P+4k/P+8k absorb loaded words, every load from the
object then yields them, and the `jalr` rows grow to 16 spurious invokers. Bounding that needs
integer ranges (below).

**Invokers** (`jalr`/`jr` through a word whose address set contains +888): `ppProcTxCallback` only, in
flash and in each ROM. No other function in the 12 archives or either ROM calls through such a word.

**Residue** (rev3 run; rev101 is similar):

| Kind | Rows | Class / status |
|---|---|---|
| spills, frame reloads, direct-call arguments and returns | (followed) | **closed.** These were most of txcbflow's 157/33/28 escape rows: queue code passing P+k to its own helpers, and `__ctzsi2`/`memcpy` in ROM. |
| `cell-store` exact (`pp_attach`, `pp_stop_sw_txq`, `ppDequeueTxDone_Locked`, `ppDequeueRxq_Locked`) | 7 flash, plus ROM copies | **TQ (queue tail).** P+820/828/836/844 is stored at +824/832/840/848: the empty-queue tail pointer of the four 8-byte queue heads. Open until the readers of those four words are shown to use the loaded tail only as a store base at offset 0 (the follow-cells mode cannot show it yet). |
| `cell-store` P+32+48k → P+36+48k (`ppInitTxq` loop, `ppDequeueTxQ`, `ppFetchTxQFirstAvail`, `ppGetTxframe`, `ppCalTxopDur`, `ppCalTxAMPDULength`) | 22 (ppInitTxq) + 6 flash, plus ROM copies | **TQ** for the 48-byte TX-queue array, the same open point. 888 − 32 = 856 is not a multiple of 48, so loads at offset 0 or 4 from these tails can never be the slot. Offsets the tail users apply are not yet checked. |
| `cell-store` of C values at P+4k (`ppEnableQueue`, `ppDisableQueue`), P+0+8k (`ppMapWaitTxq`, `ppClearAlldataTxq_ifx`) | 4 | **open (ranges).** These are read-modify-writes of indexed word arrays whose stride (4 or 8) admits +888. They need the index range: e.g. a queue index below 16 keeps 32+48q or 4q well away from 888. |
| `load888` at P+4k / P+8k (other than ppProcTxCallback) | 10 flash, 8 ROM, 1 held | **open (ranges).** Indexed loads such as the queue-enable and bitmap words. The congruence admits +888, but the actual index is bounded (byte/ctz/queue-id). Needs integer ranges (globflow's range machinery or ptsto `--index`). |
| stale-a1 (`ret-ent`/`esc-ind`/`esc-ext` whose only tracked value is a1 = P+0+48k) | 207 + 332 ret-ent, 55 + 67 esc-ind, 27 esc-ext | **open (one cause).** A 48-stride TX-queue pointer is left in a1 by `lmacSetTxFrame`/`ppCalTxAMPDULength`-family helpers and returned. It reaches outside or indirect callers only if they read a1 after the call. The roots that read a1 are non-OS-adapter indirect call sites, e.g. `pm_*` 64-bit time reads through other tables. They mark every address-taken function. Closing this needs those call sites' slot targets resolved (a CFG slot tracer, per the 12-21 note), not a bare A-RET32. |
| other `esc-ind` (ROM `lmac*`, `ppCalTxAMPDULength`, `ppGetTxframe`, `ppDisableQueue`, ...) | 22 ROM, 4 flash | **open.** P-derived values in a3..a7 at ROM table calls (`pp_wdev_funcs`-style slots into flash). They need slot resolution and callee liveness. `ppProcTxCallback` +0x5e passes stale a4 (P+4k) and a1 to the TX callbacks. Every registered callback takes one argument (`mt_send_cb`, …), but that needs the registered-callback census. |
| `ret-ent` with a0 (`esf_buf_recycle` C@20 and its wrappers, `ppSelectNextQueue`) | 35 flash, 10 ROM | **open.** A congruence load (C) returned to outside or indirect callers. Same range question as `load888`. |
| `frame-esc` (`ppCalTxAMPDULength` ×8 flash, ROM ×6 held) | 8 + 6 | **open.** The frame is passed to analysed helpers while it holds P. Stack summaries (ptsto `--stack-summaries`) would follow these. |
| `esc-osi` (`esf_buf_recycle` +176 with C@20, `pm_coex_pwr_update` +464 with a1) | 2 | **open**, same as `ret-ent` a0 / stale-a1. |
| `store-to-pTxRx+0` (`wdev_data_init`) | 1 | **closed:** stores &TxRxCxt into `pTxRx`, the object's own definition. |
| held (private) | 12 (rev3 run), 7 (rev101 run) | counted only (see coordinator) |

**What would close it.** Two capabilities, both already in the project tools in some form:
1. integer ranges on the index registers, so the congruence rows (`load888`, `cell-store` of C,
   `ret-ent` a0) are bounded away from +888 and cells can be followed;
2. resolution of the non-OS-adapter indirect call sites that read a1, plus a registered-callback
   census for `ppProcTxCallback`'s other callbacks.

With both, the remaining TQ rows reduce to "tail users store at offset 0", which the follow-cells mode
checks mechanically. Until then 0x24 stays debt. 0x62 stays debt as before.

Tried and dropped:
- **Following stale a1 through indirect calls.** Giving every non-OS-adapter indirect call site the
  union of the address-taken functions' return summaries did not reach a fixpoint within the step
  budget (rev3 and rev101, more than 650k function analyses, dirty set steady near 1,000). A debug
  run counts 4,032 such call sites that read a1 after the call (flash + rev3), most of them in the BT
  controller ROM. That is why the slot targets have to be resolved rather than unioned.
- **Following in-object cells without ranges** (the default mode): 16 spurious invokers, as above.

