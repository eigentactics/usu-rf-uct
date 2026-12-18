<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 23: Lemma W (ROM readers of five `pp_wdev_funcs` slots)

Reviewer: independent Claude subagent, 2026-12-18. Read-only on everything outside this directory.
Proof reviewed: `proofs/evidence/c3-snowball-07/strength/wdevslots/LEMMA-wdev-slots.md` with its tools/ and out/.

**Verdict: Lemma W is approved.** The reader set, the per-site addresses and the "used only as call
target" claim all reproduce independently. The evidence has two defects: the slot map is wrong at
+0..+12 and +768..+780, and `firstuse.py` has unsound path handling. Neither changes the conclusion,
because I re-checked the affected pairs. Fix them before another proof uses `slotmap.txt` or `firstuse.py`.

## Inputs

| Input | Identity |
|---|---|
| ROM rev0 / rev3 / rev101 | `esp-rom-elfs/20260528/esp32c3_rev{0,3,101}_rom.elf`, sha256 11d56592… / 19ac22e0… / 9495e145… |
| libpp.a | sha256 cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333 |
| Flash archives | all 19 `esp32c3` `.a` under `~/esp/esp-idf/components` (`reviewer/out/c3-archives.txt`) |
| ROM ld scripts | `components/esp_rom/esp32c3/ld/` |

## Independent method (done before reading the proofs; verdicts frozen in `reviewer/verdicts-before-proofs.txt`)

1. **Slot map** (`reviewer/tools/wfi_table.py` → `reviewer/out/wdev-table.txt`).
   - `wdev_funcs_init` is straight-line after the calloc(1,784) check. It fills the slots through `a5`
     and through `a4`/`a3` = `a5`+128/256/384/512/640, then advances `a5` by 768.
   - The five slots in scope are filled unconditionally: +196 `ppCalTxAMPDULength`, +200
     `ppResortTxAMPDU`, +216 `ppProcTxSecFrame`, +224 `ppEnqueueTxDone`, +344 `ppAssembleAMPDU`.
   - Slots +480 and +712 are stored as zero. Slots +720/+724/+736 are conditional (FTM).
2. **Whole-ROM interprocedural dataflow** (`reviewer/tools/slotflow.py`; outputs in `reviewer/out/flow-rev*.tsv`).
   - It is a forward may-analysis of every instruction of every ROM, with entries at symbol starts,
     direct jump/call targets and every unreached run.
   - It tracks values in registers and stack words: constants (lui/addi/li/auipc, ROM-resident words
     folded), sp-relative addresses, and taint tags. The tags are slot address+k, table+k (k may be
     unknown) and the word loaded from slot s.
   - Interprocedural propagation: tainted a0–a7 seed the callee entry at calls, tail jumps, branch-outs
     and fall-through past the region end. Tainted a0/a1 at `ret` taint callers after the call.
     Tainted stores to a constant address taint later loads of it.
   - An unresolved `jr` is treated as a tail call and also as a jump to every ELF word that points
     into the region (jump tables).
   - Flagged for review: escapes to memory or non-ROM targets, partial or indexed accesses,
     displacement −1704 with an unknown base, constants near the slot, and others.
   - Results are identical in shape for all three revisions:

| | rev0 | rev3 | rev101 |
|---|---|---|---|
| table-pointer loads (all `lw rd,-1704(lui 0x3fce0)`) | 333 | 326 | 317 |
| other `-1704(` loads | 0 | 0 | 2 (`r_lld_cca_chan_sel_1/2`: base `r_ip_funcs_p`+0x1000) |
| reads of +196/200/216/224/344 | 7 | 7 | 7 |
| spills, memory escapes, returns, ROM→ROM arg escapes, derived/indexed, store to slot/table | 0 | 0 | 0 |
| arg-register escapes (all into calls/tail calls through a slot) | 91 | 88 | 65 (88/85/58 sites) |

3. **Data references.** No 4-byte word anywhere in the three ROM images equals 0x3fcdf958, its
   neighbours, or its IBUS alias 0x403df958, and no `lui 0x403df/0x403e0` appears.
   - In the 19 flash archives, only `libpp.a:wdev.o` relocates `pp_wdev_funcs`:
     - `wdev_funcs_init`: stores the calloc result.
     - `wdev_funcs_deinit`: reads the slot, passes the pointer to osi `_free` (+176), and zeroes the slot.
   - No IDF C, header or ld file other than `*.rom.ld` names it.
   - `wdev_funcs_init` keeps the table in registers and returns 0.
4. **Flash side of each escape** (`reviewer/tools/flashubd.py` → `reviewer/out/flash-ubd.txt`).
   - This is a transitive use-before-def check of the escaped register in the flash body bound to the
     slot. It follows direct calls and tail calls. It continues past switch `jr` at every local label
     and reports indirect calls that still have the register live.
   - 82 pairs are never read.
   - All indirect calls with a live escaped register go to osi functions with at most one argument
     (`_mutex_lock/unlock`, `_free`, `_timer_disarm`, `_esp_timer_get_time`, `_wifi_malloc`,
     `_coex_status_get`, `_wifi_pm_sleep_lock_acquire`; offsets were checked against the C3 layout of
     `wifi_os_adapter.h`, anchored by +352 calloc and +176 free). The rest go to the mesh hook
     `esp_mesh_pm_tx_data_process` (→ `pm_check_state`, which does not read the register) or to the
     user gpio-debug callback.
   - The register is live into these helpers but none reads it: memcpy, `__ctzsi2`, ROM `roundup2`, and
     ROM `ets_backup_dma_copy` (it writes the register first).
   - Two pairs are read:
     - `wifi_assert` a7: only the va_start spill in `wifi_log`.
     - `pm_on_data_tx` a1, in rev0/rev3: flash `pm_tx_data_process(a0, a1)` keeps it in s1 and only
       tests it with `beqz`. It is never used as a base.
5. **Control** (`reviewer/controls/planted.dis`, `reviewer/controls/flow-planted.tsv`). Ten ROM-style
   readers were appended to the rev3 listing. All 10 were reported as HIT reads at the correct slot:
   - pointer loaded through a base register set before two calls, spilled, reloaded and moved to an
     s-register across a call, then reading +224;
   - pointer advanced by 200, then `lw 24(.)`;
   - table passed as an argument to a callee that reads +344;
   - getter returning the table, with the caller reading +196;
   - pointer stored to a global and reloaded in another function that reads +216;
   - slot address passed as an argument and dereferenced in the callee, which reads +200;
   - partial `lhu 226(.)` overlapping +224.

   The real known positive, `ppCalTxAMPDULength`'s +344 read, is found in all three revisions.

## Readers found (agree with the lemma, address for address)

The address is the slot load. The call follows it, and the loaded word is used only as a `jalr` target.

| Slot | Reader | rev0 | rev3 | rev101 |
|---|---|---|---|---|
| +196 | ppProcessTxQ | 4003f29e | 4003fd60 | 4004238e |
| +200 | lmacEndFrameExchangeSequence | 4003cfec, 4003d05c | 4003daba, 4003db2a | 400402ce, 400403e2 |
| +200 | ppTask | 4003fe2e | 400408f0 | 40042e60 (call at 40042e26, a join with the +176 path) |
| +216 | ppTxPkt | 4003e8ae | 4003f36a | 40041a9c |
| +224 | lmacTxDone | 4003bf44 | 4003c9fc | 4003f3e4 |
| +344 | ppCalTxAMPDULength | 4003f712 | 400401d4 | 40042784 |

No missing readers. My table-load counts (333/326/317) and escape call sites (88/85/58 unique) equal
the author's (`tableloads-*.tsv`; `escapes-*.tsv`: 90/87/62 rows over the same sites).

Two facts for proof authors:
- `ppCalTxAMPDULength` also calls +340 (`ppCheckTxAMPDUlength`, twice), +188 and +124. Do not confuse
  them with the +344 site.
- In rev101 `ppTask`, the +200 `jalr` at 0x40042e26 is shared with a +176 (`ppProcessTxQ`) path.

## Disagreements and defects in the proof's evidence

1. **`out/slotmap.txt` is wrong at offsets 0–12 and omits 768–780.**
   - Cause: `tools/slotmap.py` treats `addi a5,a5,768` (rd == rs, three operands) as a `%lo`
     symbol materialisation instead of a base advance. The final four stores `sw a4,0..12(a5)` are
     therefore recorded at +0..+12.
   - The map says +0 `ppCheckTxIdle`, +4 `pm_enable_disconnected_sleep_delay_timer`, +8
     `pm_scale_listen_interval`, +12 `ppProcessLifeTime`.
   - Correct: +0 `wDev_ProcessFiq`, +4 `pp_post`, +8 `rcUpdateTxDone`, +12 `rcUpdateTxDoneAmpdu2`,
     +768..+780 = `ppCheckTxIdle`, `pm_enable_disconnected_sleep_delay_timer`,
     `pm_scale_listen_interval`, `ppProcessLifeTime`.
   - The "191 slots" count reflects this. The real count is 195 stored slots: 193 non-null, +480 and
     +712 zero, +672 never stored.
   - Consequence: the six (rev0) slot-4 tail-call escapes in `escapes-*.tsv` were checked against
     `pm_enable_disconnected_sleep_delay_timer` instead of `pp_post`. I checked `pp_post:a5` myself and
     the register is not read, so the conclusion holds. The five in-scope slots are unaffected.
2. **`tools/firstuse.py` path handling is unsound, though its verdicts survive.**
   - Every `jr` ends the path, so switch tables (`esf_buf_alloc` .L46, `esf_buf_recycle` .L70) are
     not followed.
   - An indirect `jalr`/`jr` with the register live is neither flagged nor followed. This covers the
     osi calls, the mesh-quick hook at `pm_tx_data_process`+0x42 and the `wifi_gpio_debug` hook.
   - The first READ returns early.
   - Several of its "DEAD" rows are really "not read in the explored part". Examples:
     `esf_buf_recycle a2`, `pm_enable_active_timer a4`, `pm_process_tim a4`, `wDev_SnifferRxAmpdu a2`,
     `pm_dream a2`.
   - My checker follows those paths. Every one ends in a callee whose prototype cannot read the
     register (list in step 4), so the conclusion holds. The lemma text should say that indirect
     callees were cleared by prototype.
3. **Wording.**
   - "No flash code reads the table" is true of the table contents. `wdev_funcs_deinit` does read
     the slot itself, and in rev0/rev3 flash `pm_tx_data_process` does consume the escaped pointer
     value as a boolean parameter. The lemma's step 5 already reports the second point.
   - Side remark "ROM `ppMapTxQueue` is itself unreachable, since ROM `ppTxPkt` has no caller": the
     stated reason is off. ROM `ppTxPkt` calls `ppMapTxQueue` through slot +212, which is flash. ROM
     `ppMapTxQueue` is unreferenced except by its trampoline `__call_ppMapTxQueue` (0x400016d8), which
     no ROM code calls and no C3 ld script binds (commented out in eco3/eco7).
   - The lemma does not depend on this remark either way.
4. **Residual assumptions** (stated, not defects):
   - ABI compliance of ROM and flash callees (callee-saved registers preserved; a C function does not
     read argument registers beyond its prototype).
   - No memory corruption.
   - The osi and gpio-debug implementations live in IDF C or the application and are cleared by their
     declared prototypes.
   - Small constants near the slot (for example `&g_ic_ptr` 0x3fcdf860) are passed to unrelated
     callees. These are distinct 4-byte objects and were not chased further.

## Files

- `reviewer/verdicts-before-proofs.txt`: verdicts frozen before step 3.
- `reviewer/tools/`: `slotflow.py`, `flashubd.py`, `wfi_table.py`, `wordscan.py`, `site.py`.
- `reviewer/out/`:
  - `flow-rev{0,3,101}.tsv` and `readers.tsv`;
  - `wdev-table.txt`, `escape-pairs-*.txt`, `escape-slot-defs.txt`, `flash-ubd.txt`, `osi-offsets-c3.txt`.
- `reviewer/controls/`: `planted.dis`, `rom-rev3-planted.dis`, `flow-planted.tsv`.
- `reviewer/cmp/`: escape-site comparison with the author's files.

Regenerate (after `source ~/esp/esp-idf/export.sh`; listings in `reviewer/dis/` from
`riscv32-esp-elf-objdump -d --no-show-raw-insn` (ROM) and `-dr --no-show-raw-insn` (archives)):

    python3 tools/slotflow.py $E/esp32c3_rev$R_rom.elf dis/rom-rev$R.dis 0x3fcdf958 out/flow-rev$R.tsv
    python3 tools/flashubd.py dis/libpp.dis $(grep -v NULL out/escape-pairs-fn.txt)
