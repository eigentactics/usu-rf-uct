<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review 10: lemma Q (`g_pm+468`) and esf buffer types (libpp, ESP32-C3)

Reviewer: Claude subagent, 2026-12-18. I worked from the binaries first under `reviewer/`. My verdicts
went into `reviewer/verdicts-before-proofs.txt` before I opened `proofs/`.

Inputs:

- `libpp.a`, sha256 `cc2a0cf5…6333`.
- All 17 archives pinned in `analysis/c3-radio-archives.sha256`. I re-hashed them and they match
  (`reviewer/archive-shas.txt`). I also checked that no member name is duplicated, so `ar x` dropped
  nothing.
- The ROM ELFs `esp32c3_rev{0,3,101}_rom.elf` from esp-rom-elfs 20260528.

I disassembled with `riscv32-esp-elf-objdump -dr --disassemble=NAME`. Whole-object listings feed the
scanners.

## Verdicts

| Site | Arm claimed dead | Verdict |
|---|---|---|
| `pm_tbtt_process` 0xc6 | taken (`bnez`, g_pm+468) | APPROVE |
| `pm_tbtt_process` 0x15c | fall-through (`beqz`, g_pm+468) | APPROVE |
| `pm_tbtt_process` 0x162 | whole block 0x15e–0x174 | APPROVE |
| `pm_tbtt_process` 0x168 | whole block 0x15e–0x174 | APPROVE |
| `esf_buf_alloc_dynamic` 0xa8 | taken (type ∈ {0,5,6}) | APPROVE |
| `esf_buf_alloc_dynamic` 0x166 | fall-through (type ≥ 11). The taken arm (type 10) is feasible | APPROVE |

I reject no site. Both conclusions reproduce with my own tools. The evidence defects below should be
fixed before the lemmas are cited again.

## Lemma Q: what I did

1. **Who names the struct.** In `pm.o`, `.LANCHOR0` and `g_pm` are both section 327 offset 0. `g_pm`
   is GLOBAL and 584 bytes long.
   - I swept the relocations of every member of all 17 archives (`reviewer/all-relocs.txt`).
     Relocations naming `g_pm` occur only in six libpp objects: pm, pm_coex, pm_beacon_offset,
     hal_tsf, if_hwctrl and wdev.
   - No data relocation (`R_RISCV_32`) names `g_pm`.
   - No PCREL relocation exists anywhere in the pinned archives.
2. **Stores.** `reviewer/gpmflow.py` is my own relocation-aware may-dataflow. It tracks HI20/LO12 tags,
   `addi`/`mv` offsets, derived bases, stack spills and per-path call-target provenance. It follows
   jump-table labels taken from `.rela.rodata` and widens offsets inside loops.
   - It found 294 stores into `g_pm` (`reviewer/gpm-stores-near-468.txt`).
   - Only two stores overlap byte 468: `pm_attach`+0x94 `sb zero` and `pm_tbtt_quick_wake_configure`+0x4.
   - Field 468 is a lone byte between a `sw` at 464 and a `sb` at 469.
   - There are two bulk writes: `memset(&g_pm,0,584)` and `memcpy(&g_pm+3,…,6)`.
3. **Escapes, interprocedural.** `reviewer/ipa.py` analysed 38 callee contexts. Callee stores land
   only on offsets 19, 21, 22, 385, 388, 470 and 471. I resolved every indirect escape:
   - **OS-adapter timer slots 228/232/236/240.** I compiled the offsets against the real header
     (`reviewer/osi-offsets.txt`). They go to `esp_coex` wrappers and then to `ets_timer_legacy.c`,
     which writes only inside the 20-byte `ETSTimer`. The timers sit at 180…364 and 492/512.
   - **`esp_mesh_quick_funcs`+120/+136/+140.** These are `esp_mesh_pm_tbtt_timeout_process` and
     `esp_mesh_pm_go_to_sleep`/`_wake`. They store only through `a1`/`a2` = +22/+21.
   - **`ptr_beacon_offset_funcs`+16/+40.** These are `pm_beacon_offset_is_enabled` and
     `pm_beacon_offset_add_loss_counter`, or their `empty_func` substitutes. None reads `a0`.
   - **Both timer callbacks that get `&g_pm` as their argument:**
     - `pm_attach` 0x178 → `pm_beacon_monitor_timeout`;
     - `pm_beacon_monitor_init` 0x66 (a `jr a5` tail call into `_timer_setfn`) → `pm_beacon_monitor_tbtt_timeout`.

     Both go through `pp_timer_process`, the post callback and `g_pp_timer_info` ids 9/10, to
     `pm_beacon_monitor_{,tbtt_}timeout_process`. Neither stores to 468.
   - **`pp_wdev_funcs` slots reached from ROM with `g_pm` in an argument register:** 564, 572, 580,
     612, 640, 684, 748, 752 and 756. I rebuilt the table independently in
     `reviewer/wdev_table.txt`. It matches review 09's table, and slot 672 is never written.
4. **ROM.** I ran review 09's `romflow.py` myself on `g_pm_ptr`. `wdev_data_init` is its only setter.
   - It reports 45/45/43 stores, all at offsets 1–156. My JSON is identical to the author's for rev0
     (188/188 findings).
   - Every ESCAPE_ARG, INDIRECT_JUMP and ESCAPE_RET site is resolved in step 3 or is a leftover
     register at a coex adapter call whose header arity rules it out.
   - The flash→ROM call that passes a tagged register to a ROM-bound function is
     `pm_disable_dream_timer` (`a5`). Re-running romflow with `a5` tainted at entry shows it is unused.
5. **Reachability of the only non-zero writer.** The call chain is:
   `esp_wifi_tbtt_quick_wake_configure` → `ieee80211_ioctl(wifi_tbtt_quick_wake_configure_process)`
   → `pm_tbtt_quick_wake_configure`.
   - The top function has zero references in all 17 archives.
   - "tbtt_quick" appears nowhere in the ESP-IDF tree or in the ROM ELFs. It is not in
     `pp_wdev_funcs`.
   - With no header declaration, the function is out of domain.
6. **Sites.** `s0` is `&g_pm` from 0x6c (`mv s0,s1` + LO12_I `.LANCHOR0`). No label lies in
   0x15e–0x174, so 0x162 and 0x168 are reachable only through 0x15c's fall-through.

Controls:

- **`reviewer/controls/mut.c`.** It plants four writes: a derived-base store, a store in a callee
  through an argument, a `memset` covering the range, and an aligned `sw` at 468. All four are caught
  (`mut-flow.txt`, `mut-ipa.txt`). My first draft wrote a `sw` at 464; the tool correctly called it a
  non-hit (464–467).
- **ROM mutation.** Changing `pm_dream` from `sb a4,1(a5)` to `468(a5)` is reported as `off=468`
  (`rom-mutation.txt`).
- **Known positives.** Both real writers are found, and so is the ROM `pm_dream` store at `off=1`.

## Esf types: what I did

1. **The type tested.** It is `lbu s1,8(a0)`, the descriptor byte, not an argument.
   - `g_eb_list_desc` is 11 entries of 20 bytes, and entry i has type byte i.
   - 0xa8's taken arm needs type ∈ {0,5,6}. 0x166's fall-through needs type ≥ 11.
2. **Jump table.** `reviewer/jt_decode.py` reads `.rela.rodata` (`jt-decode.txt`):
   - types 2, 3, 4 and 7 go to dynamic;
   - types 1 and 8 go through a menuconfig test to dynamic or static;
   - types 5, 6, 9 and 10 go to static;
   - types 0 and above 10 go to `esf_buf_alloc_default_handler`. It is GLOBAL and strong, and its
     `li a0,0` result always gives NULL.
3. **Callers.** `esf_buf_setup_static` is called only from `esf_buf_setup`, with constant `a0` ∈
   {8,1,9,10}. Its address is taken only at `pp_wdev_funcs`+396, and no flash code reads
   `pp_wdev_funcs`.
4. **ROM.** I checked every `lw …,396(…)` in all three ROMs. Only ROM `esf_buf_alloc` loads slot 396.
   - romflow over 0x3fcdf958 agrees. Its 27 UNRESOLVED_LO bases (ppTask, TRC_*) use offsets 56–740,
     never 396.
   - The ROM `esf_buf_alloc` body is referenced only by its vector 0x400015bc. No code references the
     body or the vector, and no PROGBITS word in any ROM section equals either address.
   - Only `esp32c3.rom.eco7.ld` binds the vector, and it also binds `esf_buf_alloc_dynamic` to ROM.
     So in an ECO7 build nothing reaches the flash body.
5. **The type bytes are never rewritten.**
   - In flash, `esf_buf.o` writes `+16` halfwords at fixed entries. Through k·20-indexed pointers it
     writes only `sw` +0, `sh` +14 and `sh` +10. No other object names the table except
     `wdev_data_init`, which publishes it to ROM.
   - In ROM, through `g_eb_list_desc_ptr`, the only writes are `sw` +0 and `sh` +14, with the index
     ×20 confirmed by hand.

Controls:

- **Jump table.** Changing type 5's relocation from `.L45` to `.L48` flips the result to
  [1,2,3,4,5,7,8] (`controls/jt-mutation.txt`).
- **Descriptor writes.** I compiled a C function that writes the type byte. The indexed write is
  reported as STORE_UNK `sb` +8 and the fixed write as STORE_HIT 108 (`controls/mut-desc-flow.txt`).

## Comparison with the proofs (read after the verdicts)

Both conclusions agree with mine. Weaknesses found, most important first:

1. **`fieldflow.py` drops indirect tail calls without a trace.** A `jr rX` without a preceding
   `auipc` CALL relocation ends the path without recording ESCAPE_ARG (`fieldflow.py` lines 170 and 191–192). Three
   `&g_pm` escapes are missing from `fieldflow-final.json` and from LEMMA-Q.md as a result:
   - `pm_beacon_monitor_init` 0x66 tail-calls `_timer_setfn(&beacon_monitor_data,
     pm_beacon_monitor_tbtt_timeout, &g_pm)`. This is a second timer callback that receives `&g_pm`,
     and the lemma never analyses its chain (`pm_beacon_monitor_tbtt_timeout` → `pp_timer_process` →
     id 10 → `pp_timer_beacon_monitor_tbtt` → `pm_beacon_monitor_tbtt_timeout_process`). I analysed
     it and it makes no stores, so the conclusion holds.
   - `pm_go_to_sleep` 0x6a tail-calls `esp_mesh_quick_funcs`+0x88 (`esp_mesh_pm_go_to_sleep`) with
     +22/+21. The text cites only `pm_go_to_wake` 0x9c. The callee stores only to 21 and 22.
   - `pp_timer_process` 0x10 is a tail call into the post callback with `a2` = `&g_pm`, and
     `pm_beacon_add_loss_counter` 0x1e is a tail call into `ptr_beacon_offset_funcs`+40. The author
     covered these by manual `--entry` runs or by tagging a0–a2 conservatively, not by the tool.
2. **The same tool never visits jump-table case bodies.** It analyses from function entry only, and
   `jr` to a switch has no successors. This costs nothing for lemma Q, because none of the six
   `g_pm` objects has a jump table (I checked `R_RISCV_32` → `.L*`).
   - It does matter for the descriptor scan the esf proof cites. `esf_buf.o` has two jump tables
     (`esf_buf_alloc` `.L46` and `esf_buf_free_static` `.L70`), and blocks such as `.L49` and `.L47`
     are reachable only through them.
   - My scan propagates to the table labels and found no type-byte store. The cited output
     `esf-types-descriptor-stores.json` is not in `proofs/`, so I could not check what the author's
     run covered.
3. **The esf proof's ROM sentence is false.** It says romflow over `g_eb_list_desc_ptr` "finds no
   store through the pointer in rev0, rev3 or rev101".
   - My run of the same tool finds 3 STORE_THROUGH in each revision: `esf_buf_recycle` `sw` +0 and
     `sh` +14, and `esf_buf_alloc` `sw` +0, all through index×20.
   - The conclusion survives because none touches +8. But an empty romflow result is exactly what
     the tool prints on an objdump listing that includes raw instruction bytes: its regex takes the
     hex word as the mnemonic. I hit this myself. The author should re-run it and attach the output.
4. **LEMMA-Q fact 3 says each escape was "resolved by hand", but some are only in the JSON.**
   - `pm_enable_beacon_monitor_timer` 0x64 and `pm_beacon_monitor_tbtt_start` 0xc8 call
     `ptr_beacon_offset_funcs`+16 with `a0` = `&g_pm`, and `pp_timer_do_process` makes three
     indirect calls. These appear in the JSON, but the text never names `ptr_beacon_offset_funcs`.
     I resolved them: the slots hold `bool(void)` functions or `empty_func` substitutes.
5. **LEMMA-Q fact 4 says ROM INDIRECT_JUMP sites are all timer tail calls.** One of the five per
   revision is not. `pm_rx_data_process` tail-calls `pp_wdev_funcs`+564 (rev0/rev3) or +580 (rev101),
   which is `pm_enable_active_timer` or `pm_enable_dream_timer`, with `a5` = `g_pm`. Those callees
   ignore `a5`, and the author's JSON does analyse them with `a5` tagged, so the gap is in the text
   only.
6. **The ROM evidence is not independent.** Both of us ran review 09's `romflow.py`, and my rev0 JSON
   is byte-for-byte the same finding set as the author's. Agreement here shows the run is
   reproducible, not that the tool is right. My ROM controls (mutation, known positive, entry taint)
   are the independent part.
7. **Shared assumption, not re-verified.** Both arguments rely on GNU ld letting a linker-script
   assignment (`rom.ld`/`eco7.ld`) override a strong library definition. I did not test this with a
   link.
8. **Correction to my own pre-proof note.** The task brief's summary left out the
   `wifi_tbtt_quick_wake_configure_process`/`ieee80211_ioctl` hop, but LEMMA-Q.md includes it. My
   remark that "the author's chain omits the ioctl hop" was wrong about the author.

The author's tool has one strength mine lacks: its second pass treats `ESCAPE_RET` callees
(`RET_PASS`) as returning their incoming `a0`, which is more rigorous than my manual spot check of
void returns.

## Files

- `reviewer/verdicts-before-proofs.txt`: my pre-proof verdicts.
- `reviewer/gpmflow.py`, `reviewer/ipa.py`, `reviewer/jt_decode.py`: my tools.
- `reviewer/romflow.py`: a copy of review 09's tool, sha256 `e6fdefeb…`.
- `reviewer/flow-*.{txt,json}`, `reviewer/ipa-out.*`, `reviewer/romflow-{gpm,eb,wdev}-rev*.{txt,json}`:
  outputs.
- `reviewer/controls/`: the mutations and their outputs.
- `approved-sites.txt`, `rejected-sites.txt`.
