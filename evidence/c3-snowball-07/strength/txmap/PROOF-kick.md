<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `ppTxPkt` kick argument is always 1: 0x130 → 0x132 infeasible (libpp `pp.o`)

Approved by independent review 14 (`../infeasible-review-14/REVIEW.md`); this version folds in its
corrections. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. No lemma
dependency, and no task or priority assumption.

## Site

`ppTxPkt(eb, kick)`:
- 0x14 `mv s1,a1` saves the kick.
- 0x130 `bnez s1,.L806`. The not-taken arm falls through to `.L818` (0x132, `li a0,0`), and that
  needs kick = 0. Infeasible.

## `s1` at 0x130 is the caller's `a1`

- `s1` is written only at 0x14 (kick) and 0x42 (`lbu s1,26(s0)`). 0x42 is on `.L801`, which always
  leaves through `.L799` (0x50 `bne` → 0x134, or 0x60 `j` 0x134) and never reaches 0x130.
- 0x130 has no label. It is reached only by falling through from 0xf2 (`bnez a0,.L805` not taken),
  on the straight path 0xf4–0x12e.
- The calls between 0x14 and 0x130 must preserve `s1`, which is callee-saved:
  - `ic_interface_enabled`, `ppTxProtoProc` (`rom.ld` 0x40001728; the retail ELF shows
    `A 40001728`) and `ppCalFrameTimes` are bound to ROM in `rom.ld`. `ppProcTxSecFrame` is bound to
    ROM in eco7 only. That makes four ROM-bound callees before 0x130.
    - In rev0, rev3 and rev101 none of the four ROM bodies writes `s1`, except rev101
      `ppCalFrameTimes`, which saves it once and restores it once (review 14:
      `reviewer/romf_rev*_*.dis`, `s1viol_rev*.tsv`).
    - They contain no direct calls; anything they call through a table is compiled code that follows
      the psABI.
  - `rcGetSched`, `ppMapTxQueue` and the libpp `ppProcTxSecFrame` are GCC-compiled libpp code.

## Every caller passes 1

`ppTxPkt` is not ROM-bound: `rom.ld` has only `//ppTxPkt = 0x40001724` (review 12, step 6).

**Direct callers in flash** (relocations over all 17 pinned C3 archives):

| Caller | `a1` |
|---|---|
| `ieee80211_output_pending_eb` 0x3e | `li a1,1`. In retail the symbol resolves to ROM 0x40001864 (retail `c3_diagnostic.map` line 44914; the flash `.text.ieee80211_output_pending_eb` is listed under "Discarded input sections", line 9162). Either way it passes 1. |
| `ieee80211_output_process` 0x26c | `li a1,1` |
| `ieee80211_output_raw_process` 0x15c | `li a1,1` |
| `ieee80211_pm_tx_null_process` 0x84 | `li a1,1` |
| `ic_tx_pkt` (libpp, `if_hwctrl.o`) 0x0 | `li a1,1`, then a tail call. It sets `a1` itself, so the `a1` its own callers pass does not matter (it is sometimes 0 or 8, e.g. `scan_flush_all_tx_buf` passes 8). |

**Callers through the ROM table.** `wdev_funcs_init` takes `ppTxPkt`'s address and stores it at
`pp_wdev_funcs`+172. Readers of slot 172 in rev0, rev3 and rev101:
- **ROM `ieee80211_output_process`** (`lw a5,172(a5)`): `li a1,1` just before the `jalr`
  (rev0 0x400439e2, rev3 0x40044180, rev101 0x40046374).
- **ROM `ieee80211_output_pending_eb`**, which is the retail binding
  (`ieee80211_output_pending_eb = 0x40001864`):
  - rev101 sets `li a1,1` at 0x40045e6e.
  - In rev0 and rev3 the call (`jalr a4` at 0x400434d8 / 0x40043c80) sits in a loop.
    - The loop is entered and re-entered only from 0x400434e0 / 0x40043c88 (`li a1,1`), by way of
      the branches back to `…+0x28` (rev0 0x400434f8 `bnez` and 0x40043502 `j`; rev3 0x40043ca0 `bnez` and 0x40043caa `j`).
    - No instruction between there and the `jalr` writes `a1`.

**Evidence.** The ROM callers and the slot-172 search come from review 14's own CFG scan
(`../infeasible-review-14/reviewer/scan*_rev*.tsv`, `all172_rev*.txt`, `peb_rev*.dis`,
`iop_rev*.dis`, `wdev_funcs_init.dis`). `listing.txt` in this folder belongs to `PROOF-txmap.md` and
does not cover this proof. Review 14's mutation control (`li a1,1` → `li a1,0` at three real sites)
is caught.

**Completeness of the ROM search (my own check, which agrees).** Review 09's `romflow` over `pp_wdev_funcs`
(`../infeasible-review-10/reviewer/romflow-wdev-rev*.json`) finds `off=172` only in those two
functions. Its `UNRESOLVED_LO` sites are untracked pointer loads (`-1704(...)`), so after them I
listed every ROM function that both loads the table pointer and does a `lw …,172(…)`. Besides the two
above there are:
- `ppResortTxAMPDU`: `lw s11,172(sp)` (rev0/rev3) or `lw s7,172(sp)` (rev101), stack restores;
- `wDev_ProcessRxSucData`: `lw …,172(…)` with a `g_lmac_cnt_ptr` base, a counter.

Neither is a slot 172 call.

So `ppTxPkt` is always entered with `a1` = 1, and 0x132 is never reached through 0x130. 0x132 stays
reachable through 0x14e (`lmacIsIdle` = 0).

## Scope

Retail code only. Assumes ROM and library code follow the RISC-V psABI for callee-saved registers;
this was checked directly for the three ROM-bound callees.
