<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Re-check of conclusions drawn from `ptsto.py --rom-elf` after the load_rom addend fix (pt-recheck)

Lane: claude/pt-recheck, on claude/pt-ppbases (8f71ada7), 2026-12-21/22. Ruling: COORDINATOR-NOTES "2026-12-21 rulings:
points-to libpp bases", third item. Nothing here changes the ledger or `tools/infeasible_sites.json`.

## The bug, measured

`load_rom` synthesised `NAME + (k - imm)` for a ROM `lw/sw rX, imm(rB)` with `rB` from `lui`, and the main loop drops
the displayed immediate, so the access went to `NAME + k - imm` (`../CHANGES.md`, pt-ppbases). Fixed in 1643343c.
[`addend_diff.py`](addend_diff.py) lists every ROM instruction whose synthesised relocation the fix changes, over the
143 ROM-bound Wi-Fi names (`rom_bound_wifi.txt`) and their direct-call closure:

| ROM | closure | changed sites printed | of them stores | held (count only) |
|---|---|---|---|---|
| rev0 | 154 functions | 152 | 1 | 2 (loads) |
| rev3 | 156 | 150 | 1 | 2 (loads) |
| rev101 | 158 | 154 | 1 | 3 (loads) |

([`addend-rev0.tsv`](addend-rev0.tsv), [`addend-rev3.tsv`](addend-rev3.tsv), [`addend-rev101.tsv`](addend-rev101.tsv).)
Every ROM access to a named DRAM global in the closure was of this form (none had immediate 0), so every one was
affected. The only direct store is ROM `ppTask`'s `pp_task_hdl = 0`. The rest are loads of the ROM interface cells
(`pp_wdev_funcs` 152, `pTxRx` 47, `g_osi_funcs_p` 30, `g_ic_ptr` 26, `coexist_funcs` 21, `wDevCtrl_ptr` 19, `g_pm_ptr`
18, ...). Each such load read a never-stored word, i.e. X (not ESC): every ROM store through a pointer loaded from a
cell lost its object, and a `--gfield`/`--field` census of that object missed it.

## Scope: which tracked conclusions rest on a `--rom-elf` run

Searches (main at 8281d6e2 and this branch): `git grep -i -e ptsto -e pointsto -e points-to` outside
`pointsto/` (26 files; every hit says a points-to lemma is *needed* or *not closed*, none cites a run output);
`git grep -e GWRITE -e writes-out -e gfield -e contexts-out -e slots-out -e ESCSITE` outside `pointsto/` (no hits
but unrelated `gfields` variables in `oracle/rv32/targets.py` and `bench/app-ab/sc_round.py`); every
`tools/infeasible_sites.json` entry (1,847) for `ptsto`/`pointsto`/`points-to`: 0. Inside `pointsto/`, the runs
with `--rom-elf` are those of `types/`, `index/`, `ppbases/` and `eb/` (no result); `node/` used `--rom` (romview);
DEBT-pointsto's vap measurements, pt-arity's runs A-D and pt-channels' runs A-C are flash-only. The in-flight
n80-proofs2 and pt-channels run D jobs on the build hosts run without `--rom-elf` or `--rom`.

## Re-runs

[`run.sh`](run.sh) (`prep` here, `go` on a build host, nice 19, `ulimit -v` 16 GB, `oom_score_adj` 1000). One global pass
each, the cited configurations, rev3 ROM (sha 19ac22e0...), the pt-types inputs. Three tool variants:
`hist` = ptsto.py at 8cc7400c (the tool of the cited types/index runs), `new` = the fixed tool, `mut` = the fixed tool
with only the old addend restored (all else equal). Each variant also dumps its global writes; nothing else changes.
[`counts.md`](counts.md) (from [`summarize.py`](summarize.py) `counts`), candidate writers (unknown offset):

| run | vap+312 | vap+324 | node+0 | ebd+4 | ebd+64 | ebd+76 | g_ic+16 | ESC atoms |
|---|---|---|---|---|---|---|---|---|
| types, hist = mut | 786 (718) | 784 (718) | 723 (718) | 1,152 | 1,150 | 1,149 | 767 | 58 |
| types, new | 759 (691) | 757 (691) | 696 (691) | 1,128 | 1,126 | 1,125 | 747 | 55 |
| index (A-TIDX none), hist = mut | 711 (642) | 709 (642) | 647 (642) | 898 | 897 | 895 | 523 | 50 |
| index, new | 684 (615) | 682 (615) | 620 (615) | 873 | 872 | 870 | 500 | 47 |
| ppbases options, mut | 709 | 707 | 645 | 58 | 58 | 55 | 522 | 50 |
| ppbases options, new (also `PYTHONHASHSEED=0`) | 680 | 678 | 616 | 24 | 23 | 20 | 496 | 47 |

`hist` reproduces the cited types and index columns exactly, and `mut` equals `hist`, so every difference in `new` is
the addend fix. First escapes (vap, node, `ebd.eb`, `G-ESC g_ic`) are identical in hist/mut/new for types and index.

**Known-offset writes the fix adds** ([`newwriters-types.tsv`](newwriters-types.tsv), [`-index`](newwriters-index.tsv),
[`-ppb`](newwriters-ppb.tsv); `summarize.py diff`): 37 / 40 / 43 ROM rows, 0 flash, 0 held. Their union is 33 ROM
instructions. (The writes the fix removes, 2,523-2,800 ROM rows, are spurious: stores through an X-derived base that
the old run joined with every global the parameter summaries carried.) Classified by reading the rev3 instruction:

| New writer (rev3) | Object, offsets | Real? | Tracked claim on that field | Effect |
|---|---|---|---|---|
| `ppTask` 0x40040872 | `pp_task_hdl` +0 (= 0) | real (direct store) | PROOF-wcp-menuconfig97 lists "`ppTask` +0xfc" (flash copy) among the three writers | none: the same store; the citation could add the ROM body's offset (+0x11a) |
| `wifi_rf_phy_disable` 0x4004584a | `g_ic` +582 | real (via `g_ic_ptr`) | DEBT-gic-state-masks, globals/README item 1 (debt, held sites); globals' pending "ROM positive" names exactly this store | none (already debt and already counted) |
| `pm_local_tsf_process` 0x4003e3d2..ea | `g_pm` +18 (byte 1), +104, +108 | real (via `g_pm_ptr`) | none: tracked g_pm claims are +3, +11, +12, +14, +15, +112..119, +364, +392, +468 | none |
| `wDev_DiscardFrame` 0x4004302c | `wDevCtrl` +0 | real (via `wDevCtrl_ptr`) | PROOF-sc_is_sync_frame-channel relies on +41..45 | none |
| `wDev_DiscardFrame` 0x40043030 | `g_pm` +8..+11 (`sw zero,8(a0)`) | **model imprecision**: a0 is the RX descriptor `wDev_IndicateFrame` passes; its parameter summary carries `G g_pm` (TRACE, `--trace-args`) | approved `pm_handle_tbtt_interval` 0x24 (review 43): every writer of g_pm+11 other than the clamped parse stores 1 | none: that proof rests on review 43's own scan, not on ptsto; a ptsto-based census of g_pm+11 would have to discharge this candidate |
| `coex_schm_interval_set` 0x40045f1e | `coex_schm_env` +12 | real | PROOF-0xae (strength/forceflag) relies on +0, +6, +8, +10, +16, +56, +60 | none |
| `ppEnqueueRxq`, `ppDequeue*`, `ppEnqueueTxDone`, `ppSearchTxQueue`, `ppDisableQueue`, `ppDequeueTxQ` | `TxRxCxt` +0, +12..+23, +31, +836..+851, +876 | real (via `pTxRx`, or a queue pointer into it) | none (strength/audit-D mentions TxRxCxt state only as case-domain notes) | none |
| `wdev_mac_special_reg_store` 0x4004320a..22 | `wDevMacSleep` +16..+99 | real (via `wDevMacSleep_ptr`) | none | none |
| `lmacRequestTxopQueue` 0x4003c866 | `g_txop_queue_status` +0..+2 | real | none | none |
| `coex_core_pti_get` 0x40045c9c | a coexistence `.text` section +0 | imprecision (store through a1, parameter summary) | none | none |
| `ieee80211_recycle_cache_eb`, `ppCalFrameTimes`, `ppEnqueueRxq` (T rows) | `ebd` +4, +40, +70, +74 | real heap writers (eb+4 is the known `recycle_cache_eb` store) | L-EB4 etc.: not claimed, eb in ESC | none |

## Verdict table

| Conclusion | Cited run | Before | After (fixed tool) | Verdict |
|---|---|---|---|---|
| types/README: no lemma closes; ESC holds vap, node and all eb sub-objects after one pass; types cut candidates 60-70 % | pt-types config, 1 pass, rev3 `--rom-elf` | 786/784/723/767/1,152/1,150/1,149; ESC 58 | 759/757/696/747/1,128/1,126/1,125; ESC 55; same ESC types | **unchanged** (numbers superseded, lower bounds) |
| types/README: first escapes (`ieee80211_recycle_cache_eb`+0x14 and `ieee80211_empty_txq`+0x42 no longer roots; vap at `wifi_create_softap`+0x4c; `G-ESC g_ic` at `ieee80211_crypto_decap`+0x9e) | same | as cited | identical | **unchanged** |
| types/README baseline and `--diag-no-cascade` / A-SUB columns | same, other options | as cited | not re-run (diagnostic; same verdict path) | unchanged (not re-measured) |
| index/README: element precision works; `G-ESC g_ic` at `hostap_input`+0x64; no lemma closes | index config, A-TIDX none, 1 pass | 711/709/647/523/898/897/895 | 684/682/620/500/873/872/870; first escapes identical | **unchanged** (numbers superseded) |
| ppbases/README: libpp store-through-untracked roots gone; eb still in ESC via TxRxCxt; ebd+4 896 -> 23 | ppbases config (already the fixed tool) | its own raw runs (R3e/R4e/R6n1) give 24/23/20 | 24/23/20, deterministic | **unchanged**; its numbers were wrong (ebd+4 24 not 23; vap/node/g_ic 680/616/496 not 613/612/470; the "pt-index config" column 896/895/893, 644, 497 matched no run) and are corrected in ppbases/README.md with the pre-fix, fixed-tool and ppbases runs named |
| eb/README: L-EB4, L-TXD16, L-TXD4 statements; no lemma claimed; hand writer lists | `--rom-elf` runs did not converge; nothing cited | - | - | **unchanged** (no run result cited; hand lists read from disassembly) |
| node/README runs E/F/G (with ROM rev3/rev101: 8,616/8,622 node+0 writers) | `--rom` (node/romview.py) | - | romview turns `lui` into an absolute `@abs` constant and the main loop adds the displacement: not this bug (code read) | **unchanged** |
| DEBT-pointsto vap/node/eb measurements; pt-arity runs A-D; pt-channels runs A-C and the ROM dispatch-global census (displacements -1836/-1840/-1844) | flash-only (no `--rom-elf`); census by real displacement | - | `addend_diff` confirms those displacements are ppTask's real loads | **unchanged** |
| ext/check.out (ext_check.py `--rom-elf`) | its own loader | - | `lui` constant plus displayed immediate; labels never name globals (code read) | **unchanged** |
| Downstream citations: rom-equiv-debt (L-EB4 open), globals PROOF-update-channel-local D1-D3, strength-out/-ht/-cnx/-ioctl and triage debt rows, libphy/libpp desk A-EXT rows | "no points-to lemma" | debt | debt | **unchanged** |
| `tools/infeasible_sites.json` entries; ledger strength | none cites a ptsto run (0 of 1,847) | - | - | **unchanged**; no ledger entry would drop |

**Future g_pm+11 censuses:** any points-to (ptsto) writer census of `g_pm`+8..+11 must rule out the imprecise
candidate `wDev_DiscardFrame` 0x40043030 (rev3, stores 0 through its RX-descriptor argument, which the model's
merged parameter summary joins with `g_pm`). The approved `pm_handle_tbtt_interval` 0x24 proof does not use ptsto.

**Broken: none. Needs re-review: none.** The ppbases/README numbers are corrected (coordinator, 2026-12-22). One note for the g_pm+11 proof's owner: under the fixed tool a points-to census reports an imprecise candidate
writer of g_pm+8..11 (`wDev_DiscardFrame` 0x40043030, stores 0); the approved proof does not use ptsto.

## The other census tools (code read plus one control each)

[`controls-othertools.sh`](controls-othertools.sh) ([`rom_ctl.S`](rom_ctl.S), [`rom_ctl.ld`](rom_ctl.ld),
[`flash_ctl.S`](flash_ctl.S); output [`controls-othertools.txt`](controls-othertools.txt), 9/9 pass):

| Tool | How it forms a ROM address | Control | Verdict |
|---|---|---|---|
| globals/globflow.py | `lui` -> constant `C`; `addr_of` adds the displayed immediate to it (`abs_atom(C + imm)`); flash uses S+A only | `rom_set`'s `sw a0,-1688(a5)` is a STORE of `p_set+0`, nothing at `p_set+1688` | not affected |
| libbtdm_app strength/tools/romcfg.py | constant sets, `{x + imm}` | store effective address 0x3fcdf968, none at 0x3fce0000 | not affected |
| infeasible-review-56/tools/taint56.py | `const[base] + imm == 0x3fcdf86c` | `lw -1940` seeds the pointer and slot 8 is read; the same load at -1936 seeds nothing | not affected |
| strength/lemma-Q/fieldflow.py | flash only: the relocation's S+A; the displayed immediate is not added for a relocated access | `sw` with R_RISCV_LO12_S `s_obj+0x8` (objdump shows `8(a5)`) writes s_obj+8, not +0 or +16 | not affected |
| romslots2*.py, desk-4/fnslots.py | literal displacement match (`-1940(`, review-23 slot map) | (covered by the taint56 control's displacement) | not affected by this pattern (their known undercount is separate) |

Also fixed here: ppbases/controls-ppbases.sh mutant 1's `sed` also rewrote the `addi` line right below the load/store
line (same text; that line was always `NAME + k`, and the mutant made it read a stale `mm`). It now changes only the
load/store line and checks that one line changed; mutant 1 still fails both addend checks.

## Reproduction

    recheck/addend_diff.py --rom-elf esp32c3_rev3_rom.elf --rom-bound rom_bound_wifi.txt \
        --rom-ld esp32c3.rom.ld --rom-ld esp32c3.rom.eco3.ld --held HELD.json > addend-rev3.tsv   # rev0, rev101 alike
    recheck/run.sh prep WORK; rsync WORK and the inputs to the build host
    recheck/run.sh go WORK INPUTS esp32c3_rev3_rom.elf
    recheck/run.sh one WORK INPUTS esp32c3_rev3_rom.elf trace-ppb new <ppbases options> --trace-args wDev_DiscardFrame
    recheck/summarize.py counts WORK/out types-hist types-mut types-new ...
    recheck/summarize.py diff WORK/out types-mut types-new --held HELD.json
    recheck/controls-othertools.sh

Raw outputs (they name every analysed symbol, about 4 GB) stay out of Git.
