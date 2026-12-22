<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp bases the model could not track (pt-ppbases)

Lane: claude/pt-ppbases, branched from claude/pt-index (8cc7400c), 2026-12-21. Sibling: claude/pt-stack (the stack
rule), which owns `stack-escape`/`spill-to-escaped-stack`; nothing here changes that path. Option list and
soundness notes: `../CHANGES.md`, "claude/pt-ppbases". For independent review. Nothing here is in
`tools/infeasible_sites.json`, and no PROOF file is claimed: see "Verdict".

Embargo handling: the TX queues, the BA/BAR state and the TX pending list are typed like every other static or
heap structure. This document gives counts for them, not their contents, writers or cases.

## Task

pt-index left eb (`ebd` and its sub-objects `eb`, `lld`, `txd`, `buf`) in ESC from global pass 1, first at
`pp_attach+0xe6` (`store-through-untracked`). The task: list every libpp store whose base the model cannot track,
classify the bases, make them tracked, and re-measure the eb+4 writers and the escape set.

## The libpp store-through-untracked sites, and why their bases were X

Run: the pt-index configuration (`../index/README.md`, "Reproduction": rev3 ROM bodies, `--ext-table`,
`--merge-writes`, the pt-types options, `--index --gtable g_ic:320:4:25`, A-TIDX nowhere), one global pass,
`PTSTO_DEBUG=escsites`. 273 sites escape `ebd` through `store-through-untracked`; 86 of them are in libpp bodies
(14 flash, 67 ROM-bound, 5 in a ROM helper the libpp ROM bodies call). The base of each, followed back through
its definitions:

| Base | Sites | Why it was X | Now |
|---|---|---|---|
| a parameter, or a field loaded from one | 27 | the caller passed X, or the field belongs to an object already in ESC | 6 remain (all cascade: eb or TxRxCxt already escaped, see below) |
| a ROM-interface pointer cell read by a ROM body (`lui 0x3fce0` + negative immediate: `pTxRx`, `wDevCtrl_ptr`, `wDevMacSleep_ptr`, `pp_wdev_funcs`, ...) | 19 | the `load_rom` addend bug: the ROM body read `NAME + k - imm` (e.g. `pTxRx+0x698`), a word nothing stores | fixed (shared-path fix); 1 remains (cascade) |
| a stack slot or a register restored from one | 15 | holds one of the other kinds | 0 |
| a hardware register block (`lui 0x600xx`) | 14 | the value stored was already in ESC (cascade); hardware registers are not modelled | 0 (the value no longer carries eb) |
| a flash load of a ROM-interface cell (`pTxRx`) or of a libpp static (`wDevCtrl`) | 7 | a never-stored word of a ROM data name read X in the pass that ran before `wdev_data_init` stored it; and `pp_attach`'s loop index widened past the four slots | `--rom-init` (the cell is zero at application start) and `--count-loops` |
| a call result | 4 | X from the callee | 0 |

So no libpp base needs a new heap type: the libpp allocators are already allocation-site types under
`--auto-alloc`, the statics (`TxRxCxt`, `lmacConfMib`, `wDevCtrl`, `g_eb_list_desc`, `eb_space`/`eb_txdesc_space`)
are already G atoms or `--static-obj` types, and the lmac instances are the ROM's own `our_instances` (reached
through the read-only `our_instances_ptr`, now `G our_instances` under `--rom-init`). The bases were X for four
reasons, each fixed here:

1. **`load_rom` addend (shared-path fix).** Every ROM access to a named DRAM global through `lui` + immediate went to
   the wrong offset. This is a soundness fix as well as a precision one: ROM stores to those globals were
   recorded at the wrong field.
2. **ROM data at application start (`--rom-init`, assumption A-ROMBSS).** The libpp interface cells
   (0x3fcdf870..0x3fcdf96c) are zeroed by the ROM reset code's clear table and set by `wdev_data_init`; before, the
   word read X until the store was seen, and the escapes of that pass stayed. ROM read-only names hold their ROM
   words.
3. **Initialised data (`--data-zero`).** `TxRxCxt`'s queue words are zero, unrelocated `.data` words until `pp_attach`
   links them; pt-channels' `zero_word` now applies without `--channels`.
4. **Loop and table indices (`--count-loops`, `--ctz-range`).** `pp_attach`'s `bne`-terminated four-iteration loop and
   `ppProcTxCallback`'s `__ctzsi2` index were unbounded, so a NULL or table base plus the index was untracked.

## Results

Same configuration, plus `--rom-init --data-zero --count-loops --ctz-range` ("ppbases"). One global pass (every
count is a lower bound, as in the earlier lanes):

| | pt-index config, pre-fix tool (8cc7400c) | pt-index config, fixed tool | ppbases (fixed tool) |
|---|---|---|---|
| `ebd` store-through-untracked sites (all archives) | 273 | not re-measured | 18 |
| of them in libpp bodies | 86 | not re-measured | 7 |
| `ebd` root escape (reason, site) pairs (diag, `--diag-no-cascade`) | 913 (124 store-through-untracked) | not re-measured | 10 (1 store-through-untracked) |
| candidate writers ebd+4 / +64 / +76, roots only (diag) | 408 / 408 / 401 | not re-measured | 5 / 3 / 0 |
| candidate writers ebd+4 (eb+4) | 898 | 873 | 24 |
| candidate writers ebd+64 | 897 | 872 | 23 |
| candidate writers ebd+76 | 895 | 870 | 20 |
| candidate writers vap+312 / node+0 | 711 / 647 | 684 / 620 | 680 / 616 |
| g_ic+16 (GFIELD) | 523 | 500 | 496 |
| `CLOOP` back edges clamped | n/a | n/a | 26 |
| first escape of `ebd.eb` | `pp_attach+0xe6` store-through-untracked | `pp_attach+0xe6` store-through-untracked | `ppEnqueueRxq` (ROM) global-content-escaped |

Sources (corrected by pt-recheck, 2026-12-22; an earlier version of this table gave 896/895/893, 644/643 and 497 for the
pt-index column, 407/407/400 for its diag row, and 23, 613/612 and 470 for ppbases, which no run reproduces). Pre-fix
column: `../index/README.md`'s one-pass table, reproduced exactly by `../recheck/` run `index-hist` (and its diag row
and escape-site counts by this lane's own pre-fix runs). Fixed-tool column: `../recheck/` run `index-new` (the same
configuration with the load_rom addend fix; `../recheck/counts.md`). ppbases column: `../recheck/` run `ppb-new`
(deterministic across hash seeds), equal to this lane's own runs. The escape-pair rows were not re-measured.

The 18 remaining sites are all cascades of an escape that happened earlier in the pass: fields loaded from an eb
already in ESC (ROM `ieee80211_align_eb`, `ieee80211_recycle_cache_eb` and three libpp ROM bodies), a coexistence ROM
body whose parameter is the unresolved-call summary, and `ppEnqueueRxq` reading the RX queue tail out of `TxRxCxt`
after `TxRxCxt` escaped.


## What still keeps eb in ESC

eb is still in ESC after pass 1, so **L-EB4 does not close**. The chain is now one global and one call:

1. `G-ESC TxRxCxt` at the TX-done callback dispatch in ROM `ppProcTxCallback` (`indirect-unresolved`). The callback
   index is bounded now (`--ctz-range`), but the callback slots themselves hold X and some 300 unknown-offset
   function and section atoms. Those reach the slots through unknown-offset stores into `TxRxCxt` by three ROM
   TX-queue bodies, whose parameters include the unresolved-call summary (PARAM_IND): they are xcallable because
   their entry addresses are words of the ROM's data (the pt-types rule for ROM bodies). Every registrant of a TX
   callback passes a constant function address, so a sound fix is precision in those bodies' parameters (which ROM
   tables really hold their addresses, and who can call through them), not a new type.
2. Once `TxRxCxt` has escaped, `ppEnqueueRxq` (ROM) linking a received eb into the RX queue in `TxRxCxt` escapes it
   (`global-content-escaped`), and the rest follows by closure.

The other diag roots of `ebd` are 5 `indirect-unresolved` calls in coexistence ROM bodies and in ROM
`ppProcessRxPktHdr` (unresolved function pointers: the channel and function-pointer lanes), and their closure.

## Fixpoint

**Not reached.** Two global passes with the ppbases options (`--max-passes 2`, CPython): about 11 minutes and under
50 GB, ESC 197 atoms after pass 2 (pt-index: 199 with its options). First escapes after two passes
(`PTSTO_DEBUG=esctype`):

| | pt-index (its README) | ppbases |
|---|---|---|
| `G-ESC g_ic` | `hostap_input+0x64` spill-to-escaped-stack | the same (pt-stack's root) |
| vap / node | `wifi_create_softap+0x4c` / `+0x6c` | the same |
| `G-ESC TxRxCxt` | (not reported) | `ppProcTxCallback` (ROM) indirect-unresolved |
| `ebd.eb` | `pp_attach+0xe6` store-through-untracked | `ppEnqueueRxq` (ROM) global-content-escaped |
| `eb5` (the static `eb_space` pool) | (not reported) | `esf_buf_recycle+0x7e` store-through-untracked (pass 2) |

`esf_buf_recycle`'s eb parameter is X because some of its ten callers pass X (parameters are context-insensitive:
one caller whose own argument is X | ESC, e.g. a ROM body whose parameters are the unresolved-call summary, makes
the parameter X everywhere), so its free-list store escapes the static pool. That is the parameter-precision problem
pt-types recorded for xcallable functions, not an untracked libpp object.

Candidate writers after two passes, ppbases options (lower bounds, eb in ESC): ebd+4 1,604, ebd+64 1,602,
ebd+76 1,601, vap+312 1,898, node+0 1,910, g_ic+16 1,538. pt-index's two-pass writer counts were not recorded
(its runs were stopped in the output stage), so there is no two-pass baseline to compare with; the one-pass table
above is the like-for-like comparison. Since eb is in ESC after pass 1 in every configuration, more passes only
add writers.

## Assumptions that need a ruling

- **A-ROMBSS** (`--rom-init`): nothing writes the ROM's cleared ranges between the ROM reset code and the first
  application store. Evidence in `../CHANGES.md`: the bootloader's and the application's static DRAM end below the
  ranges, the heap excludes the ROM-reserved region from `dram0_rtos_reserved_start` (rev3: 0x3fcdf060), and every
  reset runs the ROM's clear loop again. ROM read-only words are facts of the mask ROM.
- `--ctz-range` reads one ROM body by hand (`__ctzsi2`: the stub 0x400007a8 jumps to the rev3 body at 0x40053020;
  no stores; one read of ROM `__clz_tab`). Review 67 approved the reading; the `f_ctzlo` control checks the -1 case is
  kept.
- `--count-loops` and `--data-zero` add no assumption: the first is a structural check (CHANGES.md lists its five
  conditions), the second applies pt-channels' already-ruled `zero_word` in the `--fnptr` model.

## Verdict

The libpp store-through-untracked roots are gone: the 86 libpp sites fall to 7, and all 7 are cascades of eb or
`TxRxCxt` having escaped first. eb's candidate writer lists shrink by about 97 % after one pass. eb is still in ESC,
now through `TxRxCxt`'s escape at the TX-done callback dispatch, so L-EB4 (and the `ieee80211_search_node` ROM
override that waits on it) stays analysis debt. No PROOF file is written. Next step: the parameters of the
xcallable ROM TX-queue bodies (which ROM tables hold their addresses), so the callback slots hold only the
registered function addresses.

## Controls

`controls-ppbases.sh` (`c_pp.S`, `rom_mini.S` linked at ROM addresses, `rom_mini.ld`), 37 checks, each option off
and on:

- `--count-loops`: `f_cl4` resolves; `f_cl5` (K one past the table), `f_clstart` (starts above K-1), `f_cldef` (a
  second write of the counter), `f_clstep` (step 3) and `f_clinner` (inner cycle) stay unresolved; the `CLOOP` line
  names `f_cl4` and not `f_cldef`.
- `--data-zero`: `f_dz` (zero word) no longer escapes; `f_dnz` (non-zero word) and `f_dzst` (a zero word that code
  stores an unknown value into) still do.
- `--rom-init`: `f_rz` (cleared range) and `f_rro` (read-only word pointing at `rom_obj`, now a GWRITE of
  `rom_obj+0`) no longer escape; `f_rnz` (outside every cleared range) still does; the clear table yields exactly
  one range and one read-only name.
- addend fix: `rom_set`'s `sw a0,-1688(a5)` is a writer of `p_set+0` and not of `p_set+0x698`.
- `--ctz-range`: `f_ctz` (33-entry table, index -1..31 plus 1) resolves; `f_ctzn` (32 entries) does not, which
  catches a model that returns 32 for 0 (index 33). `f_ctzlo` (review 67: 32 entries at `g_ctzlo+4`, a non-function
  word at `g_ctzlo+0`) stays unresolved because -1 reads `g_ctzlo+0`; it is what catches a model that drops the -1
  result (that mutant passes every other check).
- option guards: `--rom-init` without `--rom-elf`/`--zero-init` and `--count-loops` without `--index` are refused.
- `MUTANTS=1`: mutant 1 (the old addend) fails the two addend checks; mutant 2 (every loop accepted) fails four
  `--count-loops` checks; mutant 3 (review 67: `__ctzsi2` never returns -1) fails `ctz-on-lo`.

## Reproduction

Inputs and the base command as in `../types/README.md` and `../index/README.md`, plus:

    --index --gtable g_ic:320:4:25 --rom-init --data-zero --count-loops --ctz-range
    # escape sites: PTSTO_DEBUG=escsites (ESCSITE lines on stderr); first escapes: PTSTO_DEBUG=esctype;
    # roots only: --diag-no-cascade (diagnostic); one pass: --max-passes 1
    ppbases/controls-ppbases.sh            # MUTANTS=1 for the mutants

A one-pass run takes under a minute under CPython (about 3 GB); the pt-index configuration took about the same for
one pass.
