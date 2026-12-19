<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma M: `g_mesh_is_started` is 0 for the whole run (ESP-IDF v6.1.1, ESP32-C3)

> **Lemma M withdrawn (2026-12-19, libpp gap audit, `evidence/c3-snowball-08/README.md`).**
> `g_mesh_is_started` is written: `ieee80211_mesh_quick.o` (libnet80211) stores it through its
> section anchor `.LANCHOR4` (`.dram1.2`). `ieee80211_mesh_quick_init` +0x164 stores 1, and
> `ieee80211_mesh_quick_deinit` +0x80 stores 0; both are reached in domain from `esp_mesh_start`.
> The scans behind the lemma resolved symbols only. Every statement below that `g_mesh_is_started`
> is 0, never written, or excluded by lemma M is void. The infeasible sites resting on it are
> withdrawn from `tools/infeasible_sites.json`.

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. **Reviewed by infeasible-review-09:**
the lemma and all 10 sites are approved (`infeasible-review-09/REVIEW.md`, `approved-sites.txt`).

**Evidence of record:**
- **ROM:** the reviewer's control-flow scan, `infeasible-review-09/reviewer/romflow.py`, with its
  per-revision outputs (`romflow-rev*-g_mesh_is_started_ptr.json`, ABI mode; `romflow-rev*-keep.json`,
  conservative mode) and its controls (`reviewer/controls/`).
- **Callee check:** `reviewer/usebeforedef.py` and `reviewer/wdev_table.txt`.
- **Archives and ESP-IDF:** `mesh_started_scan.py` and `mesh-started-scan.json` (archive relocations,
  definition, ESP-IDF grep). **Its ROM part is superseded** by `romflow.py` and is not evidence: the
  scan tracked straight-line code only and identified slot loads by objdump's comment alone.

## Claim

The byte `g_mesh_is_started` holds 0 from reset onwards: no code in the pinned ESP32-C3 archives,
in mask ROM (rev0, rev3, rev101) or in ESP-IDF stores to it.

## Facts

1. **Definition and initial value.** It is defined once, in libnet80211 `ieee80211_mesh_quick.o`
   section `.dram1.2`: size 1, initial byte `00` (`definitions` in the JSON). That is initialised
   data, so the image holds 0 at reset.
2. **Archives (all 17 pinned C3 archives).** Every relocation naming the symbol, classified by the
   instruction it relocates (`relocation_kinds`):
   - 29 loads: 28 `lbu` in libpp (`if_hwctrl.o`, `lmac.o`, `pm.o`, `pp.o`, `trc.o`) and one `lbu`
     in libmesh `mesh_parent.o`;
   - 27 upper halves (`lui`);
   - **1 address formation:** libnet80211 `net80211_data_ptr_init`. The address goes only into the
     ROM pointer `g_mesh_is_started_ptr` (0x3fcdf8d8), which is that object's one store relocation.
   - **No store relocation.**
   - Control: `g_mesh_is_root` scanned the same way shows 14 stores (libmesh `mesh_set_type`,
     `mesh_set_parent`, ...). The classifier does detect stores.
3. **The ROM pointer, in archives.** `g_mesh_is_started_ptr` has exactly two relocations, the
   `lui`/store pair in `net80211_data_ptr_init`. No archive code loads the pointer, so nothing in
   the archives writes through it.
4. **The ROM pointer, in mask ROM** (the reviewer's scan). `romflow.py` runs a forward may-dataflow over
   each ROM function's control-flow graph: both arms of every branch, joins, in-function jumps, stack
   spills and reloads, and constant propagation through `lui`/`addi`/`auipc`/`mv`.

   | ROM | loads of the slot | reads through the pointer | stores through it | stores to the slot |
   |---|---:|---:|---:|---:|
   | rev0 | 15 | 15 | 0 | 0 |
   | rev3 | 15 | 15 | 0 | 0 |
   | rev101 | 15 | 15 | 0 | 0 |

   - Correction: my first table said 14/14/13. That scan missed `pm_sleep` in all three revisions and
     `pm_enable_active_timer` in rev101, where the base register was set earlier or across a join.
   - **Escapes.** The only escapes are the stale pointer left in a caller-saved register (`a2` in rev0
     and rev3, `a3` in rev101) on `ppProcTxDone`'s "flag == 0" path. There it is live at indirect calls
     through `pp_wdev_funcs`.
     - The question is not whether a call clobbers the register; my first version argued it backwards.
       It is whether those callees read the leftover register.
     - The reviewer decoded the table from `wdev_funcs_init` (`reviewer/wdev_table.txt`) and checked
       every reachable callee in the libpp, rev0, rev3 and rev101 bodies (`reviewer/usebeforedef.py`).
       None reads incoming `a2`/`a3` before defining it, except `pm_tx_data_done_process`, which reads
       `a2`; `ppProcTxDone` sets `a2` explicitly before that tail call.
     - The rev0 instance, the taken arm of `beqz s9` at 0x40040d04 followed by `j 0x40040bf2`, was
       missing from my hand trace and is covered by the scan.
   - **Controls:**
     - positive: the `pTxRx` slot (0x3fcdf968) on rev0 gives 75 stores through it;
     - mutation: stores planted on the `ppProcTxDone` paths above, in a copy of the rev0 listing, are
       both reported (`reviewer/controls/mutation-ppProcTxDone.txt`);
     - the mutated listing itself (3.5 MB of ROM disassembly) is not shipped; the control file records
       the two planted instructions and their addresses.
   - **Other routes:** the only word 0x3fcdf8d8 in any ROM ELF is in `.symtab`. No archive instruction
     forms 0x3fce0 with `lui`, and no section-symbol relocation refers to `.dram1.2`.
5. **ESP-IDF.** No `.c`, `.h`, `.S`, `.cmake`, `.lf` or `.txt` file under `components/` or
   `examples/` names the symbol. The 7 files that match are ROM linker scripts defining
   `g_mesh_is_started_ptr`, for the C3 and other chips.

So no instruction anywhere stores to the byte, and it keeps its initial value 0.

## Sites it settles (retail offsets; each "mesh started" arm is infeasible)

- `pm_allow_tx`: 0x18 `beqz g_mesh_is_started` is always taken. 0x22, 0x2c, 0x30 and 0x38 lie only
  on its fall-through and are never executed in domain. Only 0x4a remains, and it runs both ways.
- `rcReachRetryLimit`: 0x9c (`beqz g_mesh_is_started`) is always taken, so 0xa4 is never executed.
- `pm_tbtt_process`: 0x14e taken. `pm_mesh_set_next_tbtt` returns 0 when `g_mesh_is_started` is 0.
- `lmacSetTxFrame`: 0xa2 and 0xb2.
- The domain audit (`audit-*.md`, `AUDIT.md`) lists the per-site details. Cases that set the byte
  are labelled beyond-domain where the body is under batch 4 (`lmacSetTxFrame` so far).

## Scope

The lemma covers retail code only: the pinned archives, mask ROM rev0/rev3/rev101 and ESP-IDF. It
assumes:
- no memory corruption (a stray out-of-bounds store into `.dram0.data` is the only route left);
- no DMA or debugger writes;
- no code outside the pinned archives that defines or writes the byte. The archive defines it (`D`),
  so a second definition fails to link.
