<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-mesh-cases (libmesh): the excluded arm of nine sites whose other arm now has an in-domain witness

Author: mesh-cases (claude/mesh-cases), 2026-12-22. **Approved by review 97** ([REVIEW-97.md](REVIEW-97.md)); in
`tools/infeasible_sites.json`.

The small-sweep census listed nine case-debt sites where the missing arm is excluded (a NULL argument no
caller passes, or a constant no caller passes) but no in-domain case reached the site at all, so the
other arm had no in-domain witness either ([PROOF-guarded-args.md](PROOF-guarded-args.md), "Not covered").
The mesh-cases hand cases (`oracle/rv32/mesh_ret_cases/<body>.json`, generic base, no searched pool)
now reach the other arm of each, unlabelled by the libmesh screens, with and without the searched pools
([hand-cases.json](hand-cases.json), regrade at 49a53809). This addendum claims the excluded arm with
the methods already used for the same kind of site. `libmesh.a` sha256
`5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`; offsets are from each body's
first byte.

## 1. Guarded arguments (8 sites in 7 bodies)

Method, claim and argument as in [PROOF-guarded-args.md](PROOF-guarded-args.md) (reviews 52, 66, 78;
[P-abort-PMP], review 70; review 94 approved that proof's 14 sites). Each site is a zero test of a
register whose only origin on every path from entry is the named argument ([argtests.out](argtests.out),
`arg-zero`). Every caller row is a `CALL` with verdict NN in [guard-rows.txt](guard-rows.txt)
(`guardnn_pmp.py --callers` over the 17 pinned archives; every block exits 0; no `REF`, no `MID`). None
of the seven bodies is in a public ESP-IDF header, in ESP-IDF v6.1.1 source outside the archive folders,
or in the C3 ROM linker scripts (the same checks as the main proof).

| Body | Member | Site | Tested (origin) | Zero arm | In-domain arm (hand case) | Call sites | Needs [P-abort-PMP] |
|---|---|---|---|---|---|---|---|
| `esp_mesh_best_effort_tx` | mesh_schedule.o | 0x122 | a1 | 0x124 | 0x158 (case 0) | `mesh_tx_task_main` +0x3de, `mesh_xon_task_main` +0x9e4 | no |
| `esp_mesh_delivery_toDS` | mesh_main.o | 0x6a | a0 | 0x6c | 0xc0 (case 0) | `esp_mesh_process_ucast` +0x94c, `mesh_xon_deliver_packet` +0x16a | yes, the first |
| `esp_mesh_forward_packet` | mesh_main.o | 0x8e | a0 | 0x90 | 0xe4 (case 0) | `esp_mesh_send_mgmt` +0x280, `esp_mesh_send` +0x434, `mesh_rx_task_main` +0x286 | yes, the third |
| `esp_mesh_recv_xon` | mesh_schedule.o | 0x68 | a0 | 0x6a | 0xbe (case 0) | `mesh_rx_task_main` +0x1c0 | yes |
| `esp_mesh_send_mgmt` | mesh.o | 0x90 | a2 | 0x92 | 0x98 (case 0) | `mesh_waive_root` +0x56, +0x6a, `esp_mesh_send_root_switch` +0x66, `esp_mesh_send_rmv_announcement` +0x10e, `esp_mesh_send_add_announcement` +0x88, `esp_mesh_send_rtable_request` +0x7e, `esp_mesh_send_rtable_ack` +0x174 | no |
| `esp_mesh_send_xon` | mesh_schedule.o | 0x90 | a0 | 0x92 | 0xe6 (cases 0, 1) | `esp_mesh_recv_xon` +0x126, `mesh_xon_task_main` +0x5f6 | no |
| `mesh_process_mgmt_routing_table` | mesh_main.o | 0x88 | a0 | 0x8a | 0xd4 (case 0) | `esp_mesh_process_options` +0x1ca | yes |
| `mesh_process_mgmt_routing_table` | mesh_main.o | 0x264 | s3 (a1) | 0x2f4 | 0x268 (case 0) | `esp_mesh_process_options` +0x1ca | yes |

"Needs [P-abort-PMP]": the plain `callers.py` (strength-ht, unmodified) gives NOT-NN for that call site
and argument, and `guardnn_pmp.py --callers` gives NN, so the verdict rests on the rule. For four of the five verdicts
the argument is a copy of a register that is dereferenced at a small non-negative offset on every path
after its last definition (`esp_mesh_process_ucast` +0x94c a0, offset 18; `mesh_rx_task_main` +0x286 a0
and +0x1c0 a0, offset 0; `esp_mesh_process_options` +0x1ca a0, offset 0). The fifth,
`esp_mesh_process_options` +0x1ca a1, is not a copy: it is s0 + 3, where s0 (the same pointer as a0) is
NN by [P-abort-PMP] (a byte load at offset 0 on every path) and the +3 follows from the
guarded-value-plus-constant rule (review 16). Review 97 checked each offset (all below 2048, non-sp base). The rule's obligations are those of the main proof:
ordinary loads in libmesh flash functions on the application CPU, in the mesh tasks (after
`system_early_init`); no graded case needs a fault outcome. `esp_mesh_best_effort_tx`'s a1 is a stack
slot address at both call sites.

If approved, none of the seven bodies becomes strong: each keeps analysis-debt sites
([census.json](census.json)), and all but one depend on the searched pools (README, "Hand cases").

## 2. Path lemma (1 site)

`esp_mesh_send_xon` (mesh_schedule.o) 0xf0 compares the argument a2 (unsigned) with a value the body
computes; the missing arm is 0x6e, the in-domain arm 0xf4 (hand cases 0 and 1). Both call sites pass a2 as
a constant: `esp_mesh_recv_xon` +0x126 passes 1 and `mesh_xon_task_main` +0x5f6 passes 0
([callconst.out](callconst.out)). Under each constant, [pathconst.py](pathconst.py)'s walk reaches the
site only on the 0xf4 arm ([pathconst.out](pathconst.out)). This is the class-P lemma of
[PROOF-constant-args.md](PROOF-constant-args.md), accepted by review 94 with a pathconst.py fix (32-bit
masking of `li` values and the entry constant, unsigned equality) required before reuse. Re-check with
the fixed tool (review 94 applied, merged from claude/small-sweep fb3ca5c2; its controls and mutants
pass, `controls/controls.py`): `pathconst.py` on this site with a2 = 0 and a2 = 1 gives the 0xf4 arm only
for both constants, the same rows as pathconst.out.

## Domain points

As in the main proofs: the claims are about register contents at a call and caller constants, never
about frame bytes; no RSN IE or ADDBA/BA path is involved. The hand cases themselves are witnesses, not
part of the argument; their in-domain reasons are in each case's `domain` field.
