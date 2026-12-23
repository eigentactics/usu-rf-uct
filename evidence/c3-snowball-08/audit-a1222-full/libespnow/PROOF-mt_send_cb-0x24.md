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

> **Status (review 85, 2026-12-22): this section's results were computed on an incomplete CFG.** Review 85 found
> that the tool's CFG treated every indirect `jr` other than `ret` as an exit, so jump-table case blocks (36 rev3
> ROM functions, including ROM `ppTask`, and 19 flash functions) were never analysed. The R2b never-run list below
> is withdrawn. The fixed tool and its results are in the next section ("Review-85 fixes"), which supersedes the
> results here; class (a) is closed there (review 93).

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

Results: [txcbflow2-ranges-results-pre-r85.txt](txcbflow2-ranges-results-pre-r85.txt) (superseded; see the next
section). Reproduction: the espnow-ranges versions of `run-ranges.sh` and `rangeopen.py` (git history).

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

## Review-85 fixes (espnow-ranges2, 2026-12-22)

Author: espnow-ranges2 (Claude). Reviewed by review 93 (2026-12-22): rules (1), (3), (4) and the IPA-RA residue
accepted; rule (2) accepted with the stride fix below, which this section now includes. Review 85 found that `txcbflow2.py`'s CFG gave an
indirect `jr` that is not a return no successor, so jump-table case blocks were never analysed, and asked for the
changes below. **0x24 stays one-way. No entry is added to `tools/infeasible_sites.json`.**

### Tool changes

1. **CFG (blocking finding).** `World._cfg` is the only CFG; `analyse`, `Ranges`, liveness, the OS-adapter and
   `pp_wdev_funcs` trackers all use it. An indirect `jr` (not `ra`, no relocation or known target) gets:
   - **a jump table's targets** when romjr's positive-evidence rule reads the table (ROM only, from the image
     given with `--rom-elf`): `jr R` ← `lw R,K(B)` ← `add B,X,Y` with X or Y a constant C, and the targets are
     the consecutive words at C+K that lie inside the function. The tool imports the approved rule from
     `libnet80211/globals/romjr.py`. Such a `jr` is not a call: no tail-call rows, and liveness reads only the
     target;
   - **no successor** when the target is a `pp_wdev_funcs` slot value (with `--wdev-slots`) or a
     `g_osi_funcs_p` slot value on every path. That is a tail call to a function start. The classification is a
     forward analysis whose successors depend on its own state (a `jr` that is not shown to be a slot call gets
     every instruction), so it is a fixpoint of the same CFG. The run refuses (exits) if any slot used this way
     has contents other than `wdev_funcs_init`'s function values, or if the table was written outside init;
   - in flash, with `--flash-labels`, **the relocation-formed labels of its function** (premise P-LABEL, below);
   - a ROM `jr` whose target interval lies inside its function: **the instructions in that interval** (kind
     `computed`, below);
   - **every instruction of the function** otherwise (globflow's ROM `jr` rule). It also keeps its tail-call
     reading (rows, liveness, return values).

   Counts are in the results header (`# indirect jr`). With this CFG no flash function and no rev3 ROM function
   has code unreachable from its entry, except the `_vector_table` entries (rooted separately) and two words
   after `__errno` (a local check after review 85's `unreach_blocks.py`).
2. **R4 guard, checked.** A `jalr` through a slot that only ever holds NULL calls nothing only if, on every path,
   the value was tested against zero (`beqz`/`bnez`, or `beq`/`bne` with `zero`) and the call is on the non-zero
   side, with no write in between. Otherwise the site is unresolved (it reads every argument register, and the
   slot can go bad).
3. **`divu`** by an interval that contains 0 gives "any" (RISC-V gives 0xffffffff). **`canon()`** guards
   `I(0)` (the constant 0) instead of taking `x % 0`.
4. **`--global-ranges`** lines are `ADDR LO HI WIDTH`. Only a load of that width from the exact address is
   bounded, so a `lw`/`lh` from the PWQ byte is not. The run refuses to compute rows (exit 2) unless every bound
   is shown: its address is inside a reset clear range of each `--rom-elf-clear` ELF (and 0 is in the bound), and
   every exact-address store that overlaps it is shown within the bound. Giving no ELF is not shown.
5. **`--rom-reach`** follows fall-through into the next function (a body whose last instruction is not a
   terminator) and prints every cross-function transfer it followed (mid-function targets and fall-through).
6. **`rangeopen.py`** reads aligned words from every PROGBITS section of each ROM image, allocated or not, and
   writes one file per (ROM image, linked scripts). It also opens every address that a linked ROM script (or
   `rom.regi2c.ld`) assigns to an open name, so a ROM `__call_X` stub is open when `X` is.
7. **R5 checks in the header** (with `--wdev-slots`): reads of a caller-saved register after a call before a write
   (premise 2) and pointer-word accesses through a formed base (premise 3); see R5 below.
8. **R2a/R2b cross-check** (`--elf-text`, `nm -n` of a linked default-configuration application): the header
   reports how many flash bodies of `--rom-ld`-bound names are linked as text, and gives each never-run body as a
   key (unit, name, address) with its callers, the slots that hold it, and whether the ELF links it as text.

### Controls (`--self-test`, all pass)

The earlier controls are unchanged. The review-85 controls (`self_test_r85`):
- **jump table**: ROM `jt_sw` dispatches through a jump table to two case blocks. One stores slot 8's value to
  memory, the other calls slot 4 with a0 = 221. Slot 4's function indexes P by a0, so 221 reaches +888. A second
  caller passes a0 = 3 outside any switch. With the table read: bad slots `[8]` and the callee's load888 row.
  With no ELF (every-instruction rule): the same row and bad slots. With the old rule (mutant `jr_exit_mutant`):
  bad slots `[]` and no row, as review 85's C1 showed;
- **slot tail call**: `jt_tail` ends in `jr` through slot 8's value and is classified as a slot tail call;
- **R4**: a NULL-only slot site behind `beqz` resolves to no callee; the mutant without the test stays
  unresolved (every argument register read);
- **divu** 5 / [0, 3] gives any; **canon** of `{I(0), K(0)}` gives `{I(0)}`;
- **global width**: a byte lemma bounds `lbu` to [0, 1] and leaves `lw` unbounded;
- **global stores**: an in-range `sb`, an out-of-range `sb` (NOT-SHOWN), a covering `sw zero` (shown), an
  overlapping misaligned `sh` (NOT-SHOWN); with no clear-table ELF the bound is NOT-SHOWN;
- **rom-reach**: a body without a terminator keeps the next function;
- **computed jump** `cj` (guarded: kind `computed`, 3 targets; guard removed: every instruction) and the
  memset-like `ms` (the `jr` computed, the `jalr` intracall);
- **tail-merged slot call** `tm` (per-edge entry state: no row; mutant with one slot on both paths: row);
- **flash labels** `fl_sw` (the case block's row appears; mutant with an empty label set: no row; no labels
  file: every instruction, row).

### R5: why the optimistic (least) census fixpoint is sound

Review 85's argument, written here as the proof's. The census (`wdev_census`, `wdev_filter`, alternating with
liveness) starts from the bad slots that no register filter can drop and grows the set until it is stable. Call
the result B. The claim: in every execution in the domain, a `jalr`/`jr` site whose target is a good slot's value
(k not in B) on every path calls only the functions `wdev_funcs_init` stored in slot k.

By first violation. Take an execution and the first event E at which the table pointer or a good slot's value is
used other than as a load base (pointer), a `jalr`/`jr` target (slot value), a copy or a compare, or the table or
the pointer word is written outside `wdev_funcs_init`/`wdev_funcs_deinit`.
- Before E the table and the pointer word hold only `wdev_funcs_init`'s values, so every slot call before E goes to
  the functions init stored. That is exactly how the analysis resolved good slots, so up to E the analysed CFG,
  call graph and liveness over-approximate the execution.
- The value reached E along a path made only of steps before E: moves, argument passing, returns, all of which
  the census follows. On that path, liveness computed with those resolutions over-approximates which registers are
  read.
- So the census would have kept the register row (or the use row) that carried the value at E, and its slot would
  be in B, or the row would be a table/pointer-word row (`all`). Either contradicts k being good.

Premises, each now checked by the tool or stated:
1. **A complete CFG.** The jump-table fix above. A `jr` classified as a slot tail call has no intra-function
   successor; by the argument itself, before E that `jr` goes to an init-stored function start, and the run
   refuses if a slot so used holds anything else or if the table is written outside init.
2. **Calls kill a0..a7 and t0..t6** (no reliance on GCC's IPA-RA). `ipa-ra check` in the header: reads of a
   caller-saved register after a call before a write, over every analysed flash and ROM function with the fixed
   CFG. The only reads are after calls to noreturn functions (`abort`, `__assert_func`) or listed in the header.
3. **The pointer word is reached only as `lui 0x3fce0` plus its exact offset** (flash: its relocation).
   `pointer-word check` in the header: no ROM function forms an address within 2 KiB below `pp_wdev_funcs` or
   `g_osi_funcs_p` (lui/auipc + addi) and then uses it as a base with an offset that reaches the word.
4. **Lifecycle and heap UB windows** as already ruled: a slot call racing `wdev_funcs_deinit` (the table freed and
   the word zeroed) is the deinit-race window (review 71), outside the domain only as named there.

### Flash indirect `jr`: relocation-formed labels (premise P-LABEL; for review)

With every instruction as successor, flash functions with an indirect tail call or a switch lost all precision
(the first runs below): the state at the `jr` (P values, a loop index) flowed back into every loop head. Flash
code is relocatable object code, so the possible intra-function targets can be listed instead:

**P-LABEL.** In the 12 archives, an interior address of a function (any code address other than its start) can
become a register value only through (i) a relocation that forms or stores it: a jump-table word (`R_RISCV_32`
in `.rodata` against a `.L` label), a `%hi`/`%lo` pair against a label, or a function symbol plus a non-zero
addend; or (ii) a call's link value in `ra`, which compiled code reads only to return (`ret`/`jr ra`) or to
spill and restore it. Nothing outside the archives can name a `.L` label of their objects, and compiled C has no
other way to form a code address (no arithmetic on code addresses outside a jump table, no `&&label` across
functions).

`rangeopen.py --labels-out` lists every such relocation target (member, section, offset), from `readelf -r` of
the 12 archives: any relocation in an allocated section other than `.eh_frame` whose symbol is in an executable
section, except direct branches, jumps and calls (the targets of those are direct CFG edges already) and function
starts. 528 labels. `txcbflow2.py --flash-labels` gives a flash indirect `jr` that is not a slot tail call the
labels of its own function as intra-function successors (kind `labels`), and keeps its tail-call reading. Of the
132 such `jr`s, 52 (in 48 functions) have labels; 80 (in 79 functions) have none and are pure tail calls. With this
rule every flash function's code is reachable from its entry, all case blocks included. The rule over-approximates:
a function with two switches gives each `jr` both tables' labels.

Both steps fail closed (review 93): `rangeopen.py` counts every relocation line it cannot read or whose symbol it
cannot find (symbols undefined in the member are not labels) and exits if there is any (0 today); `txcbflow2.py`
refuses a label inside a function that is not an instruction start, instead of dropping it (none today; control
`flash label not at an instruction start`). Review 93's independent census (pyelftools, every relocation section)
found the same 528 targets.

The ROM keeps the mandated rule (romjr tables, slot tail calls, computed jumps, else every instruction): ROM code
is not relocatable, so no label census is available there. 470 rev3 ROM `jr`s stay `any`, nearly all tail calls
through BT/PHY tables; of the functions the P tracker follows, only `pp_process_hmac_waiting_txq` has one.

### ROM computed jumps and calls (memset)

The ROM `memset` (newlib's assembly) jumps into its own unrolled byte stores with `jr K(R)`, R = `auipc` base plus a
scaled remainder, and also calls into them with `jalr K(R)` (the stores end in `ret`, which returns to the
`jalr`'s link; `ra` is kept in `t0` meanwhile). Under the every-instruction rule the state at the `jr` flowed
into memset's word loop, and the `jalr`, read as an unknown call, killed `t1` (the remainder bound). The result
was P+any in memset's return and in `memcpy`'s argument, and load888 rows in ROM `memcpy`, all spurious.

Rule (kinds `computed` and `intracall`): a ROM `jr`, or a `jalr` in a function that uses `auipc`, whose target
interval lies inside its own function gets the instructions in that interval as successors. A `jalr` so classified
is not a call (registers survive), keeps its fall-through, and every `ret` of the function also gets that
fall-through as successor (the return to the link). The interval is computed by `Ranges` (entry any, calls return
any; `auipc` is exact in ROM) by iteration: start such jumps with no successor, read their target intervals, give
each the instructions its interval can reach, repeat until stable; a jump whose interval is unbounded or leaves the
function falls back (to every instruction, or to an ordinary call). Soundness by induction over the executions of
these jumps: up to the n-th one, execution follows CFG edges, so the state at it is inside the fixpoint state,
so its target is inside its interval.

**Stride (review 93).** An interval carries no stride, and a `jr`/`jalr` target can be any even address, so "the
instructions in the interval" can miss a target that is not an instruction start. The set is accepted only if every
even address in the interval is an instruction start. Otherwise the jump falls back, except at the two ROM memset
sites, which are pinned (`COMPUTED_PINS`) with review 93's hand check: `jr 10(a3)` at memset+0x36 reaches
memset+0x3a+4k, k = 0..15 (the 15 byte stores and the `ret`; a2 is in 0..15 on all three paths), and `jalr -88(a3)`
at memset+0x96 reaches memset+0x3a+4k, k = 0..14 (a5 = a4 & 15 in 1..15). For a pinned site the interval `Ranges`
computes must equal the hand-checked one and every stride point must be an instruction start; the bodies are the
same in rev3 and rev101 apart from addresses. In rev3 and rev101 exactly these two jumps are so classified.
Controls: `cj` (2-byte instructions, every even address a start: computed; guard removed: every instruction;
review 93's stride mutant, the same shift into 4-byte stores: every instruction) and `ms` (memset-like 4-byte
stores: pinned, the `jr` computed and the `jalr` intracall; not pinned, or pinned with another interval: both fall
back).

### Slot value in the call's own target register

A census row "slot k value in register r at a call" where r is the call's own target is now filtered against the
functions stored in slot k only (on every path where r holds that value the call goes to one of them, by R5's
first-violation argument), not against every target of the site. In rev101 `ppTask` one `jalr` has two paths
(slot 356 and the `g_timer_func` word), so the site is not exact; the old filter took every argument register as
read, which made slot 356 bad. The same filter clears rev3's slot 688 (a tail `jr` through `g_net80211_tx_func`
in ROM `pp_process_hmac_waiting_txq` gives its slot-688 site a second, unknown path), and slot 404 in rev101. It
changes no row (review 93's run with it off: rows identical; bad slots rev3 [688], v11 [108, 356, 688], rev101
[108, 356, 404, 688]); it only shrinks the bad-slot set.

ABI premise (the same as R5 premise 2): a callee reads no caller-saved register other than a0..a7 at entry
(liveness tracks only a0..a7, so a target in a t-register is filtered out). A target in an s-register is saved
and restored by the callee, a copy, not a use.

### Tail-merged slot calls: per-edge entry states

rev101 `ppTask` jumps from several case blocks to one shared `jalr`, each block having loaded a different
`pp_wdev_funcs` slot and set a0 differently (one passes a byte from its message, 0..255, to slot 200's function;
the slot-176 paths pass the dispatch value, 0..29, or 4). Joined at the `jalr`, slot 176's function
(`ppProcessTxQ`) got a0 in 0..255, and its queue index reached +888 in `ppSearchTxframe`, `ppSelectNextQueue`
and `ppDisableQueue` (8 load888 rows, flash and ROM). Now, when every predecessor edge of such a site carries
exactly one slot value in the target register, `Ranges` takes each slot's callee entry state from the edges that
carry that slot only (`_wpreds`, `Ranges.edge_state`, recomputed on every census pass). The edge state is the
caller's state after the predecessor, so this is the join over exactly the paths on which that callee is called.

### R1, R2a, R2b and R4 with the fixes

- **R1.** Roots are per ROM image and per configuration: the ROM scripts the configuration links plus
  `rom.regi2c.ld`, and `rangeopen.py`'s words of that image (every PROGBITS section), formed addresses, source
  literals and ld-open addresses. rev3: 3,653 of 3,854 ROM functions reachable (3,640 before: the 13 functions
  rooted by non-ALLOC words, as review 85's `r1min`). The cross-function transfers followed are listed in the
  results header: libgcc's `__divsi3` into `__udivsi3`/`__umodsi3`, the reset code's `_init` into its unpack and
  clear loops, `_rom_chip_id`/`_rom_eco_version`, and data disassembled as code around `_data_end`/`__errno`.
- **v1.1 silicon.** A default build (`ESP32C3_REV_MIN_FULL` 3) also runs on v1.1 chips, whose ROM is rev101 with
  the same rev3 scripts. That run (`v11`) is now part of the default configuration, beside rev3. The rev-min-101
  run (`rev101`) also binds names with eco7, as owed.
- **R2a control** (`--elf-text`, the retail diagnostic ELF, rev-min 3, ESP-IDF v6.1.1): the 172 names that
  `rom.ld`/`rom.eco3.ld` bind and that have a flash body are all `A` symbols at ROM addresses; none is linked as
  text.
- **R2b redone.** The never-run list is now per unit (flash or ROM key), with each unit's callers, the slots that
  hold it and its ELF status. rev3: 22 units (the 8 review 85 found wrong are gone: their callers are ROM
  `ppTask` case blocks, now in the CFG). Two are linked as text, `pm_on_tsf_timer` and `wDev_SnifferRxAmpdu`:
  `wdev_funcs_init` stores them in slots 740 and 484, and no reachable flash or ROM body has a `pp_wdev_funcs`
  slot-740 or slot-484 site (a site would have made them callees). The flash `pm_allow_tx` body is never run; the
  ROM `pm_allow_tx` is a separate unit and runs. v11 lists 21 units (`pm_on_tsf_timer` is not among them, so it is
  analysed with its callers' entry states), rev101 42 (more flash bodies are bound to ROM by eco7).
- **R4.** The only NULL-only slot site is ROM `wDev_ProcessFiq`'s slot 712 call, and the tool finds it guarded. In
  rev3 and v1.1 that ROM body is not reachable (the flash build replaced it); with the eco7 scripts it is, and the
  header shows the site as guarded.

### Results (default configuration and rev-min 101)

Results: [txcbflow2-ranges-results.txt](txcbflow2-ranges-results.txt) (three sections; the espnow-ranges results
are kept as [txcbflow2-ranges-results-pre-r85.txt](txcbflow2-ranges-results-pre-r85.txt)). Reproduction:
[run-ranges.sh](run-ranges.sh). Each run takes 1.5 to 2.5 minutes and about 260 MB. Two unseeded runs per
configuration gave the same rows (only the `Ranges` cut count, a memo-order statistic, differed); the script now
fixes `PYTHONHASHSEED`.

| | rev3 (default, v0.3/v0.4) | v11 (default, v1.1) | rev101 (rev-min 101) |
|---|---|---|---|
| ROM functions reachable | 3,653 of 3,854 | 3,729 of 4,041 | 3,926 of 4,041 |
| bad `pp_wdev_funcs` slots | none | 108 | 108 |
| load888 | `ppProcTxCallback` flash and ROM, 1 held | `ppProcTxCallback` flash and ROM | `ppProcTxCallback` flash and ROM |
| (b) `cell-store` (flash + ROM) | 16 + 5 | 16 + 4 | 16 + 5 |
| (c) stale-a1 rows: `ret-ent`, `esc-ind`, `esc-ext` (flash; ROM) | 227, 57, 16; 120, 7 | 232, 57, 16; 125, 6 | 232, 57, 16; 136, 7 |
| (d) other `esc-ind` | `ppProcTxCallback`'s dispatch (flash and ROM) | the same | the same |
| `frame-esc` (flash `ppCalTxAMPDULength`) | 8 (+6 held, ROM) | 8 | 8 |
| `esc-ext` (`lmacDiscardMSDU` a3 to `lmacDebugTxDrop`) | 1 | 1 | 1 |
| `ret-ent` listed (not stale-a1 only; flash; ROM) | 6; 8 | 0; 6 | 0; 6 |

**Class (a) is closed (review 93)** in all three configurations, i.e. in the default configuration on v0.3/v0.4
and v1.1 silicon and in rev-min 101: the only `load888` rows are the invoker `ppProcTxCallback` itself, flash and
ROM (the positive control), plus one held row in rev3 (counted only). It rests on P-LABEL (flash `jr`
successors), the computed-jump rule with the stride check (memset) and the per-edge entry states, all accepted by
review 93. The 8 v1.1/rev101 rows (the `ppTask` tail-merged call above) depend on the per-edge entry states
alone; the target-register filter changes no row. Without P-LABEL or the computed-jump rule the runs do not get
that far (next paragraph). 0x24 stays one-way: (b) to (d) remain open.

**The mandated rule alone.** With every instruction as the successor of every unclassified `jr` (flash too) the
rev3, v1.1 and rev101 runs did not reach a fixpoint in 65 minutes (stopped). A profile showed flash functions
with switches (e.g. `lmacProcessTxComplete`) returning P+any. With P-LABEL but without the computed-jump rule,
ROM memset's return became P+any and ROM `memcpy` had 10 spurious load888 rows (rev3). These intermediate runs
are not committed.

**(b)-(d) and the rest.** Unchanged in kind from the espnow-ranges section; the counts are in the table. (b) is the
queue tails (the follow-cells mode still does not converge); (c) the stale a1 at non-OS-adapter indirect call
sites; (d) `ppProcTxCallback`'s dispatch passing stale a4/a1 to the TX callbacks (needs the registered-callback
census); the flash `ppCalTxAMPDULength` frame rows; `lmacDiscardMSDU`'s a3; the a0 `ret-ent` rows. **0x24 stays
debt.**

**Mutation controls** (rev3, final tool): review 85's `mranges` (`pp_deattach +0x20 load888 {P+0+4k[800..888]}`),
`mwdev` (with its leaking function rooted: bad slots `[708]`, `ppMapWaitTxq +0x104 load888`), `mreach` (ROM
`ppMapWaitTxq` rooted: `400419be load888`) are each caught; `mglobst` and `mglob` (bound 0..8) exit 2 with
NOT-SHOWN before any row.

**R5 premise checks** (headers): pointer-word accesses through a formed base: 0 in all three. Reads of a
caller-saved register after a call: in rev3 672, of which 647 only through every-instruction edges of
unclassified ROM `jr`s, 19 after noreturn calls (`abort`, `__assert_func`, and inside `__assert_func`), 4 libgcc
(`__umodsi3`/`__modsi3` calling `__udivsi3` with the return address in t0), and 2 others: data disassembled as
code after `_data_end`, and flash `cnx_auth_done`, whose path goes from one switch's `jr` to the other switch's
case label (P-LABEL gives each `jr` both tables' labels); the case block is only reached from its own switch,
whose path sets the register first. v1.1 and rev101: the same classes, `cnx_auth_done` only. Review 93 checked
both by hand. The bulk read through every-instruction edges assumes those ROM `jr`s are tail calls: of rev3's ROM
non-`ra` `jr`s, 364 follow a frame teardown and 176 are in frameless functions; of the 40 with a live frame the
tool reads most as tables, and the remaining `any` ones are BT and boot code (`r_ecc_init`, `r_llc_*`, `r_lld_*`,
`r_sch_slice_*`, `r_rwip_lpcycles_2_hus`, `UartDwnLdProc`, `esp_rom_spiflash_*`, `spi_slave_download`), none on
the Wi-Fi P path (review 93's `romjr_scan.py`).

### Review status

Review 93 (2026-12-22) accepted P-LABEL, the target-register filter, the per-edge entry states and the IPA-RA
residue, and the computed-jump rule's induction; its requested changes (the stride check and the memset pins, the
P-LABEL fail-closed checks, the per-pass reset of `_wpreds`, and this section's wording) are in. With them it
rules class (a) closed. The results file was re-run with these changes: the same rows in all three configurations.
