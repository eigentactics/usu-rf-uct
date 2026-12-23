<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-constant-args (libmesh): branch sites fixed by constant arguments

Author: small-sweep (claude/small-sweep), 2026-12-22. **Approved by independent review 94** (2026-12-22, all sites; [REVIEW-94.md](REVIEW-94.md)). The entries are in
`tools/infeasible_sites.json`.

Archive: `libmesh.a` sha256 `5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`
(`tools/c3-radio-archives.sha256`). Offsets are from each body's first byte. Successors are those the
regrade receipts at f3b588a7 record ([census.json](census.json)).

This extends review 84's approved class F (libphy `PROOF-constant-args.md`: the site tests a register
that holds a constant argument) to libmesh, and adds one short lemma, **class P** (path): the site is
reached only under the caller constants that select the in-domain arm.

## Sites (13 in 10 bodies)

| Body | Site | Class | Tested (origin) | Argument: constants at the call sites | Arms reached per constant (pathconst) | In-domain arm | Missing arm |
|---|---|---|---|---|---|---|---|
| `scan_result_print` | 0xd8 | F | s0 (a0) | a0: 0 at `esp_mesh_scan_done` +0x396, +0x4b6 | 0: 0xdc | 0xdc | 0x250 |
| `scan_result_print` | 0x196 | F | s0 (a0) | as above | 0: 0x1a4 | 0x1a4 | 0x198 |
| `_mesh_check_window_close_expire` | 0x2 | F | a0 | a0: 0 and 1 (`esp_mesh_get_vnd_roots_len` +0x34, +0x40) | 0, 1: 0x6 | 0x6 | 0x1a6 |
| `esp_mesh_operation_rxseqno` | 0x2c | F | a0 | a0: 0 and 1 (`esp_mesh_wifi_recv_cb` +0x482, +0x53e) | 0, 1: 0x30 | 0x30 | 0x440 |
| `mesh_nwk_check_conflict_roots` | 0x10a | F | s3 (a0) | a0: 28, 29, 30 (`mesh_nwk_task_main` +0x2c32, +0x2ca8, +0x2dcc) | 28, 29: 0x160; 30: unreached | 0x160 | 0x10e |
| `mesh_nwk_check_conflict_roots` | 0x114 | P | s3 (a0) | as above | 30: 0x118; 28, 29: unreached | 0x118 | 0x10e |
| `mesh_update_route_table` | 0xac | P | a1 | a1: 0, 1 or 2 at six call sites (`esp_mesh_delete_sub_children` +0x14 joins 1 and 2) | 0: 0x276; 1, 2: unreached | 0x276 | 0xb0 |
| `_mesh_roots_process_conflict_table` | 0x6a | P | a0 | a0: 2 or 3 (`ieee80211_vnd_mesh_roots_set` +0x480, `mesh_process_roots_ie_ttl` +0x60; each a join) | 3: 0x6e; 2: unreached | 0x6e | 0x72 |
| `esp_mesh_ap_list_find_invalid` | 0x78 | P | s2 (a0) | a0: 1, 2 or 3 at six call sites | 1: 0x7c; 2, 3: unreached | 0x7c | 0x46 |
| `esp_mesh_send_root_switch` | 0x7c | P | s0 (a1) | a1: 1 (`mesh_process_mgmt_root_switch` +0x168), 0 (`mesh_vote_root_candidate` +0x51c) | 1: 0x80; 0: unreached | 0x80 | 0x6e |
| `mesh_nwk_process_child_event` | 0x1a | P | s0 (a0) | a0: 3, 15, 16 at four call sites | 3: 0x1e; 15, 16: unreached | 0x1e | 0xb4 |
| `scan_result_print` | 0x1a0 | P (site unreachable: both arms) | (not an argument test) | a0: 0 at both call sites | 0: site unreached | none | both (0x1a4 and 0x64, reached only by cases with a0 = 1, labelled) |
| `mesh_tx_tid_stop` | 0x15e | P | s0 (a0) | a0: 0 (three sites in `mesh_tx_task_main`), 1 (three in `mesh_xon_task_main`) | 1: 0x162; 0: unreached | 0x162 | 0x1fa |

Call sites and constants: [callconst.out](callconst.out); arms: [pathconst.out](pathconst.out) and, for
`scan_result_print` 0x1a0, [broadconst.out](broadconst.out); origins: [argtests.out](argtests.out). Every missing arm was reached before only by cases the domain screen
labels (most: "arguments ... no real call site passes them").

If approved, `esp_mesh_ap_list_find_invalid` and `esp_mesh_send_root_switch` have no other unapproved
one-way site and become `strong` through `tools/ledger_sync.py`.

## Claim

On every in-domain execution, each site is either not reached or takes the in-domain arm.

## Premises

**P1: no other entry.** As PROOF-guarded-args.md point 2, from the same callers.py rows
([guard-rows.txt](guard-rows.txt)): every row for these 10 bodies is a `CALL` from a `.text.<caller>`
section, with no `REF` and no `MID` row; no name is in a public ESP-IDF header, in ESP-IDF v6.1.1 source
outside `lib/`, or in the C3 ROM linker scripts. Every entry is one of the listed call sites.
callconst.py prints any `REF`/`MID` row as "open", and a body with one would not be here (control:
`ieee80211_mesh_quick_set` 0x22 is left out on its own jump-table `MID` rows although all its calls pass
constants).

**P2: the constants.** callconst.py runs a forward may-analysis over each caller's CFG: `li`, `mv` and
`addi` of known values propagate; any other write, a call (for `ra`, `t0`-`t6`, `a0`-`a7`) or a set
larger than 8 gives "?"; a caller's own incoming register gives `entry:aN`; joins take the union; a
caller with an indirect jump and no jump table is unanalysable. Only bodies whose every call site has
an all-integer set are listed. Controls in the same output: `esp_mesh_operation_rxseqno` a4 (a loaded
value, "?"), `mesh_check_rc_expire` a0 (`entry:a0`, a pass-through), `esp_mesh_delete_sub_children`
+0x14 (a join, `1 | 2`).

**P3, class F: the site tests the argument.** argtests.py gives the tested register the argument as its
only origin on every path, and pathconst.py, entered with the argument set to each constant, reaches
only the in-domain arm (or not the site). For these five the test is on the argument itself (or its
callee-saved copy), as in review 84 class F: `scan_result_print` 0xd8/0x196 test the copy against zero,
the others compare the argument with a register the walk knows as a constant at the site. Every caller
constant that reaches the site selects the in-domain arm (`mesh_nwk_check_conflict_roots` 0x10a: 30 does
not reach it).

**P3', class P: the site is reached only under constants that select the in-domain arm.** pathconst.py
is a forward constant propagation over the body's CFG from an entry state where only the argument
register is known (the constant) and every other register is unknown. `li`, `mv` and `addi` of known
values give known values; every other write gives unknown; calls make the caller-saved registers
unknown; a branch with two known operands follows only the selected arm, any other branch both arms;
joins keep only values that agree. This over-approximates the body's executions for that argument
value: the state at each instruction is a sound abstraction of every concrete state that reaches it
with that argument. So an arm the walk does not reach under any caller constant is reached by no
in-domain execution. At these seven sites, under each constant the walk either does not reach the site
or reaches only the in-domain arm. At `scan_result_print` 0x1a0 (found by [broadconst.py](broadconst.py),
which runs the same walk for every analysis-debt site of a body whose call sites all pass constants)
the walk never reaches the site under a0 = 0, the only value the callers pass, so neither arm is taken
in domain; no in-domain case reaches it either.

## Domain points

- **Concurrency, callbacks.** Only register contents are used (the argument from the caller, constants
  loaded in the body). No memory value is assumed; a task, ISR or app callback cannot change a register.
- **Received frames, public API.** No body is public (P1); frame bytes are never assumed. No RSN IE or
  ADDBA/BA path is involved.
- **Init window.** The argument constants are fixed in the callers' code; they do not depend on
  whether `esp_wifi_init` has run.

## Not covered (case debt in census.json)

At these sites a caller constant reaches the missing arm in the walk, so they are not claimed:
`_mesh_check_window_close_expire` 0xc2, `_mesh_reset_window_open_time` 0x76, `esp_mesh_ap_list_find`
0x26, `esp_mesh_send_xon` 0x17a, `mesh_update_route_table` 0xa2 and 0x1ea, `candidate_monitor_timer_start`
0x46, 0x4c and 0x160, `mesh_set_self_organized` 0xf8. `esp_mesh_send_xon` 0xf0 has no constant
reaching its missing arm, but no in-domain case reaches the site, so its other arm has no witness.

## Tool fix after review 94

Review 94 found that `pathconst.decide` compared `beq`/`bne`/`beqz`/`bnez` on raw values while `li` and
the entry constant stayed signed and `addi` results were masked, so equal 32-bit values could compare
unequal (controls `pc_neg`, `pc_neg2` in [controls/c94b.S](controls/c94b.S)). pathconst.py now masks
`li` values and the entry constant to 32 bits and compares equality unsigned; callconst.py masks `li` and
`addi` the same way. No verdict here changed: every decisive comparison uses small non-negative
constants, and the regenerated outputs match. [controls/controls.py](controls/controls.py) runs the reviewer's
c94.S/c94b.S controls and eight mutants (one per defect class, including this one).

## Reproduce

`bash run.sh RECEIPTS_DIR OUT` (README, Commands) writes argtests.out, guard-rows.txt, callconst.out and
pathconst.out.
