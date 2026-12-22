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


## Integer ranges, pp_wdev_funcs slots and ROM reachability (espnow-ranges, 2026-12-22)

Author: espnow-ranges (Claude). For independent review. **0x24 stays one-way. No entry is added to
`tools/infeasible_sites.json`.** This section narrows residue classes (a) and (d). Classes (b) and (c) stay open;
what each still needs is listed below.

> **Status (review 85, 2026-12-22): class (a) is provisional, not closed.** Review 85 found that the tool's CFG
> treats every indirect `jr` other than `ret` as an exit, so jump-table case blocks (36 rev3 ROM functions,
> including ROM `ppTask`, and 19 flash functions) were never analysed. The results below were computed on that
> incomplete CFG. Class (a) stands only once a CFG that follows jump tables reproduces it; the R2b never-run list
> is withdrawn until then.

### What was added to `txcbflow2.py`

All of it is opt-in. Without the new options the output is the espnow-res output: on libpp plus ROM rev3 it was
compared row by row (the same rows; only rows of one address could come out in a different order, and those are
now sorted).

1. **`--ranges`: integer intervals.** Class `Ranges` is a per-function interval analysis of the integer
   registers. Values are 32-bit sets `{x mod 2^32 : lo <= x <= hi}`. It handles:
   - constants, add/sub/mul, shifts, and masks (`and`/`andi` bound by the unsigned view);
   - byte and halfword loads, and frame slots (strong update, dropped at calls if the frame address is formed);
   - `zext.b`, the set-on-compare forms, `divu`/`remu`;
   - refinement of both branch operands on each edge (signed or unsigned view; `beq`/`bne` against a
     singleton in the operand's own window);
   - the conditional-zero idiom `t = x - c; t = (t != 0); t = -t; x & t` (a tag tracks it);
   - loops, by delayed widening: after 48 growths at one instruction a growing register becomes "any".

   Entry intervals of a0..a7 are the join over every known call site, analysed the same way up to 10 callers up.
   A function is **open** (entry "any") if:
   - its name is address-taken in the listings, or is in `rangeopen.py`'s list (see below);
   - its ROM address is a word of the ROM image, is formed in ROM code, or is written as a literal in ESP-IDF
     sources;
   - or it has no known call site.

   Cycles and the depth cap give "any". Return values (a0 after a direct call) come from a separate analysis of
   the callee with "any" at entry. In the main analysis a P atom now carries offset bounds: adding an integer
   register adds that register's interval. A load is a slot reader (`load888`) only if +888 is in both the
   congruence and the bounds. Bounds outside [-1088, 1088] are dropped (TxRxCxt is 960 bytes; this also bounds
   growth). With `--ranges`, rows come from the fixpoint states only.

   Two liveness fixes come with it:
   - an indirect call's target register counts as read;
   - an indirect tail call passes the caller's returned a1 on (resolved targets, else every address-taken
     function).

   Before, both were missed.
2. **`rangeopen.py`: the open-entry census.** It lists:
   - relocation symbols outside executable sections of the 12 archives;
   - non-call relocations and undefined symbols of every other ESP-IDF archive with an `esp32c3` path component;
   - every identifier in ESP-IDF sources and build files, except the ROM ld scripts;
   - ROM function starts that are a word of a ROM image, or that are formed by lui/auipc+addi in ROM code;
   - every `0x4000_0000..0x4005_ffff` literal in ESP-IDF sources (e.g. the `uart_tx_switch` addresses in
     `esp_rom_serial_output.c`).

   It found no outside reference to any function whose rows are discussed below.
3. **`--wdev-slots`: `pp_wdev_funcs` slots.** The table is heap memory. Flash `wdev_funcs_init` allocates it,
   stores its address in the ROM-data word `pp_wdev_funcs` (0x3fcdf958) and fills it. `wdev_funcs_deinit`
   frees it and zeroes the word.
   - `wdev_map()` reads `wdev_funcs_init`'s slot stores: 195 slots, every value a function address (a few
     conditional on its argument) or NULL. Slot 712 is only ever NULL.
   - `wdev_census()` follows the table pointer and slot values through every function, flash and ROM. It reports:
     - any use other than a load base (table pointer), a `jalr`/`jr` target (slot value), a copy or a
       compare;
     - any store into the table or to the pointer word outside init/deinit;
     - a table pointer or slot value in an argument register at a call, kept only if the call's targets read
       that register;
     - the same in a0/a1 at a return, kept only if they are read.
   - The census starts optimistic and alternates with liveness until the set of bad slots stops growing.
   - A `jalr`/`jr` whose target is a slot value on every path then calls exactly the functions stored in that
     slot. A slot that only holds NULL calls nothing: the only such site is guarded by a NULL test, and a call to
     0 would end at [P-abort-PMP].
   - For `Ranges`, every site that may load a slot is a call site of the slot's functions. A name whose only
     address references are `wdev_funcs_init`'s stores into good slots is not open on that account.
   - Result: rev3, 0 census rows, 115 resolved sites, 191 names closed; rev101 (non-default), see below.
4. **`--rom-reach`: ROM reachability.** Only ROM bodies reachable from these roots are analysed:
   - every address assigned in the ROM linker scripts the configuration links (rev3: every `esp32c3.rom*.ld`
     except the two eco7 scripts, which `esp_rom/CMakeLists.txt` links only for `ESP32C3_REV_MIN_FULL >= 101`);
   - `rangeopen.py`'s ROM words, formed addresses and source literals.

   The closure follows direct `jal`/`j`/branch targets, including targets inside another function (the
   containing function is added). Result: 3,640 of 3,854 rev3 ROM functions. The 214 others are entered by no
   linked name, no data word, no formed or literal address, and no reachable ROM code. They include the ROM
   copies of the TX path that the flash build replaced (e.g. ROM `ppMapTxQueue`, `ppTxPkt`, `lmacTxFrame`,
   `lmacDiscardMSDU`, `ppAssembleAMPDU`, `ppMapWaitTxq`).
5. **`--wifi-log-fixed`**: `wifi_log` reads a0..a3 only. This is `proofs2/livein.py`'s rule: its variadic
   registers are only formatted, and no pinned archive string has `%n`. Without it, every stale register that
   reaches a `wifi_log` call counted as read.
6. **`--global-ranges`**: ROM data words with a proved range (lemma PWQ below). A load from the exact address is
   bounded. `--rom-elf-clear` checks that the address is in the ROM reset clear table.
7. **ROM-bound flash bodies.** A flash body whose name the default linker scripts bind to ROM does not run (the
   ROM-bound class of `dispositions.json`). Its call sites are not used for entry intervals. A function called
   only from such bodies (and not otherwise open) never runs, so any entry state is sound for it: the run lists
   these functions in its `# ranges:` header.

Controls (`--self-test`, all pass):
- the espnow-res controls, unchanged;
- ranges: `r_mask` (index masked to 0..15: no row) against mutant `r_mask_mut` (mask 255: index 221 reaches
  +888, row);
- ranges: `r_loop` (counter 0..3 from 200: +800..+812, no row) against mutant `r_loop_mut` (bound 23: +888,
  row);
- ranges: `r_guard` (unsigned guard < 16: no row) against mutant `r_guard_mut` (guard inverted: row);
- ranges: `r_callee` (only caller passes `a1 & 7`: no row) against `r_callee_taken` (same body, address taken:
  open, row);
- ranges: `r_tail_r`, followed cell: P+820 stored at P+824. Offset 4 from the loaded tail is not +888;
  offset 68 is, and is caught;
- wdev: slot 4 resolves and its function's index row closes; slot 8 is spilled to memory by another function,
  so it is bad and its function keeps its row;
- rom-reach: a root, its callee, a function entered mid-body and a data-word function are kept; an
  unreferenced one is dropped.

Without `--ranges`, every one of the range controls is a row.

### Results (default configuration: rev3 ROM, rev-min 3 scripts)

Results: [txcbflow2-ranges-results.txt](txcbflow2-ranges-results.txt). Reproduction:
[run-ranges.sh](run-ranges.sh), plus [rangeopen.py](rangeopen.py).

**(a) index-range rows: closed on the incomplete CFG (provisional; see the review-85 status above).** The espnow-res run had 10 flash and 7 ROM `load888` rows other than the
invoker, plus 1 held. The `--no-cells` run with all the options above leaves only the invoker,
`ppProcTxCallback`, in flash (+0x58, `jalr` +0x5e) and in ROM (0x40041650, `jalr` 0x40041656), plus the one held
row (counted only). Its index is not bounded, which is correct: it is the dispatcher, and it is the positive
control. The `cell-store` rows of C values (`ppEnableQueue`, `ppDisableQueue`, ROM `ppSearchTxQueue`) are gone
with their loads.

How each row closed:

| Row(s) | Index | Closed by |
|---|---|---|
| `pp_deattach` +0x20, `ppSetBarRate` +0x22 | loop counter 0..3 | ranges: +800..+812 |
| `ppTxPkt` +0x194 (flash) | one bit of a descriptor word | ranges: +824..+832, a queue tail (b) |
| `ppSearchTxQueue` +0x14, `ppEnableQueue` +0x30, `ppDisableQueue` +0x12, `ppSearchTxframe` +0x4c, `ppSelectNextQueue` +0x24/+0x5e (flash) | an interface index passed down from masked descriptor fields | ranges with slot-resolved callers. `ppEnableQueue`'s only caller is the ROM-bound flash `ppSearchTxQueue`, so it never runs (item 7). |
| ROM `ppSearchTxQueue`, `ppSearchTxframe`, `ppSelectNextQueue` ×2, `ppDisableQueue` | the same | ranges through their `__call_*` stubs, whose callers are now known |
| ROM `ppTxPkt`, ROM `ppMapWaitTxq` | — | unreachable in rev3 (rom-reach) |
| `ppMapWaitTxq` +0x104 (flash; `cell-store` +0x50) | the queue argument (`current_ifidx`) | lemma PWQ |

Two rows now show exact queue-tail offsets:
- `ppMapWaitTxq` +0x50 stores P+[820..828] at P+[824..832];
- its load at +0x104 is P+[824..832], not +888.

These are queue tails, class (b).

**Lemma PWQ (the round-robin byte).** Flash `ppMapWaitTxq` runs only through slot 708, called by ROM
`ppProcessWaitingQueue`; the flash `ppProcessWaitingQueue` is ROM-bound. Its argument is a loop value that
starts at a byte of ROM `.bss_pp_rom` (rev3 0x3fcdf2fc, rev101 0x3fcdf348). The claim is that the byte is
always 0 or 1:
- **Initial value.** The byte lies in the ROM reset clear table (rev3 [0x3fcdf234, 0x3fcdf300), rev101
  [0x3fcdf280, 0x3fcdf35c)), so it is 0 at application start under **A-ROMBSS**. That premise was accepted
  (12-21 ruling) with the ppbases mechanical check; this proof cites it by name.
- **Writers.** `globflow.py` (the fixed 12-22 tool) over the 17 archives, the three ROMs and every ROM ld script
  finds exactly two stores, both in ROM `ppProcessWaitingQueue`. It reports no escape and no limit row
  ([pwq-census.txt](pwq-census.txt)).
- **Inductive step.** Assume the byte is in {0, 1}. Then the loop value is in {0, 1}: it increments, and 2
  becomes 0 through the conditional-zero idiom (rev3) or a compare-and-reset (rev101). The two stores write
  exactly 1 and exactly 0. `Ranges.global_stores` checks this mechanically for rev3 and rev101 (results
  header). This holds under any interleaving, because each store's value depends only on that call's own loop
  value.

So the argument is 0 or 1, the queue head is P+820 or P+828, and the tail word read at +0x104 is P+824..P+832.
`global-ranges-rev3.txt`/`-rev101.txt` feed the lemma to the run.

**(d) ROM table calls: narrowed.** With slots resolved and dead ROM bodies dropped, the rev3 `esc-ind` rows fall
from 153 to 70 (one of them held, counted only):
- 66 rows carry only the stale a1, which is class (c);
- one is `ppProcTxCallback`'s dispatch itself (flash and ROM). It passes a stale a4 (P+4k) to the TX
  callbacks. That needs the registered-callback census: every `pp_register_tx_cb` caller's function and its
  live-in;
- ROM `memset`'s computed jump into its own body (a5 = P+844) is listed as an indirect tail call. Its target
  is inside `memset`.

The other espnow-res (d) rows are gone:
- the `lmac*`, `ppCalTxAMPDULength`, `ppGetTxframe` and `ppDisableQueue` ROM rows were in unreachable ROM
  bodies, or at slot calls whose targets do not read the register;
- the `frame-esc` rows of ROM `ppCalTxAMPDULength` were in an unreachable body.

The 8 flash `ppCalTxAMPDULength` `frame-esc` rows remain (stack summaries).

**rev101 (non-default, `ESP32C3_REV_MIN_FULL >= 101`).** The census finds 4 rows. Two sites merge a slot value
with another target per path: an OS-adapter slot at `esf_buf_alloc_dynamic`, and a second value at
`ppGetTxframe`. Slots 108 and 404 stay unresolved. ROM `ppMapWaitTxq` is reachable through the eco7
binding and keeps its row, because the run binds names with `rom.ld` + `rom.eco3.ld`, as espnow-res did. A
rev101 run that also binds eco7 is owed.

**(b) queue tails: open.** The rows are now exact or bounded: the four queue heads store P+820/828/836/844 at
+824/832/840/848, and the TX-queue array tails hold values in P+32..P+752 at P+36+48k with k in 0..15 (cells up to +756).
A load from a tail value reaches +888 only at offset 68 (heads) or at an offset of at least 136 (array: the stored values are P+32..P+752), so what is
left is "every user of a loaded tail uses it only at small offsets". The follow-cells mode with every option on is
the mechanical check, and **it did not reach a fixpoint**:
- rev3: more than 60 cell rounds with 71 cells, and some cell changed every round. A trial with cell
  widening from round 5 on (bounds dropped, congruences kept) did not settle either; it was not committed.
- rev101: round 1 did not settle within about 120,000 function analyses.

Finding the oscillating cell is the next step. The `cell-store` rows in the results file are the input. Until
then (b) is debt.

**(c) stale a1: open, smaller.** Rows whose only tracked value is a1 = P+0+48k, now bounded to [0..720] (the
16 TX queues, so P+720 at most):

| Kind | espnow-res (rev3) | now (rev3) |
|---|---|---|
| `ret-ent` | 539 | 343 |
| `esc-ind` | 122 | 66 |
| `esc-ext` | 27 | 15 |

The bound does not close them. The value reaches indirect call sites whose targets read a1 by liveness: the
`pm_*` time reads, the PHY calibration tables, the BT controller ROM. Closing (c) still needs those call sites'
slot targets. The `pp_wdev_funcs` resolver here is the pattern for one table; `net80211_funcs`, `g_coa_funcs_p`
and the PHY/BT tables are not done.

### What this needs from review

- **Rulings requested:**
  - R1: ROM reachability (item 4). The roots are the linked scripts of the configuration plus image words,
    formed addresses and source literals.
  - R2: sites in ROM-bound flash bodies do not count, and functions called only from them never run (item 7).
  - R3: `livein.py`'s `wifi_log` rule applied to txcbflow2 (item 5).
  - R4: a NULL-only slot site calls nothing (item 3).
  - R5: the optimistic census fixpoint (item 3). The bad-slot set is the least self-consistent one: every row
    that survives liveness under it marks its slot bad.
- **Premises cited:** A-ROMBSS (accepted 12-21) and [P-abort-PMP] (review 70).
- **Still open for 0x24:**
  - (b): the queue-tail users (the follow-cells run does not converge yet);
  - (c): the stale a1, which needs the other tables resolved;
  - the `ppProcTxCallback` stale a4: the registered-callback census;
  - the flash `ppCalTxAMPDULength` frame rows;
  - `lmacDiscardMSDU`'s a3 to the external `lmacDebugTxDrop`;
  - the a0 `ret-ent` rows of `ppRecordBarRRC`/`ppTxqUpdateBitmap`/`lmacProcessTBSuccess`, whose callers have to be
    followed.

  Until all of these are closed, 0x24 stays debt.
