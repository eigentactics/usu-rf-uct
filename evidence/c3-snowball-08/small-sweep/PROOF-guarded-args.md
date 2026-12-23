<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-guarded-args (libmesh): entry zero tests of arguments every caller passes non-NULL

Author: small-sweep (claude/small-sweep), 2026-12-22. **Approved by independent review 94** (2026-12-22, all sites; [REVIEW-94.md](REVIEW-94.md)). The entries are in
`tools/infeasible_sites.json`.

Method: the approved guarded-args method (PROOF-ht-guarded-args, review 52; PROOF-refresh-guarded-args,
review 66; PROOF-sweep2-pmp-guarded-args, review 78) with the approved [P-abort-PMP] rule (review 70),
applied to `libmesh.a` sha256 `5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`.
Callers are searched in all 17 archives of `tools/c3-radio-archives.sha256`. Offsets are from each
body's first byte.

## Sites (16 in 12 bodies)

Each site is a zero test of a register whose only origin, on every path from the body's entry, is
the named incoming argument ([argtests.out](argtests.out): a forward may-analysis of register origins;
`mv` copies keep the origin, every other write and every call (for caller-saved registers) destroys it).
The missing arm is the zero arm. The non-zero arm is reached by in-domain cases (the regrade receipts
at f3b588a7; [census.json](census.json) `outcomes_reached`). The zero arm was reached before only by
labelled cases (`beyond_domain_outcomes`), except at `esp_mesh_get_conflict_root_state` 0x1d4.

| Body | Member | Site | Tested (origin) | Zero arm | In-domain arm | Call sites | Needs [P-abort-PMP] |
|---|---|---|---|---|---|---|---|
| `esp_mesh_ap_list_update_invalid` | mesh_common.o | 0x12 | a1 | 0x22 | 0x14 | `mesh_find_root_competitor` +0xb0, +0xc0 | no |
| `esp_mesh_best_effort_tx` | mesh_schedule.o | 0x8e | a0 | 0x90 | 0xe4 | `mesh_tx_task_main` +0x3de, `mesh_xon_task_main` +0x9e4 | yes, both |
| `esp_mesh_get_conflict_root_state` | mesh_quick.o | 0x1d4 | s1 (a1) | 0x24a | 0x1d6 | `_mesh_check_roots_gone` +0x70, `mesh_root_process_roots_ie` +0xcc, +0x1f6, `esp_mesh_parse_conflict_assoc_ie` +0x3d6 | no |
| `esp_mesh_process_bcast` | mesh_main.o | 0x6e | a0 | 0x70 | 0xc2 | `esp_mesh_forward_packet` +0x1d6 | no |
| `esp_mesh_process_mcast` | mesh_main.o | 0x66 | a0 | 0x68 | 0xba | `esp_mesh_forward_packet` +0x23a | no |
| `esp_mesh_push_to_tcpip_queue` | mesh.o | 0x1c | a0 | 0x1e | 0x90 | `esp_mesh_delivery_toDS` +0x162, `mesh_send_block_main` +0x228 | no |
| `ieee80211_init_mesh_assoc_ie` | mesh_quick.o | 0xa | a0 | 0x48 | 0xc | libnet80211 `ieee80211_mesh_quick_init` +0xb4 | no (guarded value + 2) |
| `ieee80211_init_mesh_assoc_ie` | mesh_quick.o | 0xc | a1 | 0x48 | 0xe | libnet80211 `ieee80211_mesh_quick_init` +0xb4 | no |
| `mesh_coding_ie_key` | mesh_quick.o | 0x6 | a4 (a0) | 0x2e | 0x8 | `esp_mesh_encrypt_vnd_ie` +0x52, `esp_mesh_decrypt_vnd_ie` +0x52 | no |
| `mesh_coding_ie_key` | mesh_quick.o | 0x8 | a1 | 0x2e | 0xa | `esp_mesh_encrypt_vnd_ie` +0x52, `esp_mesh_decrypt_vnd_ie` +0x52 | no |
| `mesh_process_mgmt_root_switch` | mesh_main.o | 0x62 | a0 | 0x64 | 0xb6 | `esp_mesh_process_options` +0x19c (tail call) | yes |
| `mesh_process_mgmt_root_switch` | mesh_main.o | 0xb8 | a1 | 0xba | 0xec | `esp_mesh_process_options` +0x19c (tail call) | yes |
| `mesh_process_mgmt_root_waive` | mesh_main.o | 0xb8 | a1 | 0xba | 0xec | `esp_mesh_forward_packet` +0x18a | yes |
| `mesh_select_parent` | mesh_parent.o | 0x16 | a0 | 0x18 | 0x34 | `esp_mesh_parent_select` +0x24c | no |
| `mesh_select_parent` | mesh_parent.o | 0x68 | a5 (a1) | 0x6e | 0x6a | `esp_mesh_parent_select` +0x24c | no |
| `scan_result_print` | mesh_parent.o | 0xe | a1 | 0x10 | 0x76 | `esp_mesh_scan_done` +0x396, +0x4b6 | no |

**Added under coordinator ruling F2 (review 94):** `mesh_coding_ie_key` 0x6 and
`ieee80211_init_mesh_assoc_ie` 0xa test **a0**, which no real caller passes NULL (both callers of
`mesh_coding_ie_key` pass their a3 after testing it non-zero; `ieee80211_mesh_quick_init` passes its
allocation result + 2, the result tested non-NULL and used first). Their NULL arms had been counted
two-way through `mesh_null_args.py` cases with a0 = NULL, which screen (ii) admitted because
`w5x_caller_args.json` gives a0 as non-constant. A `nonnull` rule for a0 of both bodies in
`oracle/rv32/w5x_msg_fields.json` now labels those cases beyond domain, so the sites are one-way in
domain (the bodies' literal in-domain coverage is 1/3 and 3/5) and approved here.

With these, `ieee80211_init_mesh_assoc_ie` and `mesh_coding_ie_key` have no unapproved one-way site and
become `strong` through `tools/ledger_sync.py`; the other bodies keep the sites census.json lists.

## Claim

On every in-domain execution that reaches one of these sites, the tested register is non-zero, so the
zero arm is never taken.

## Argument

1. **The tested value is the incoming argument.** argtests.py gives the tested register exactly one
   origin, the named argument register at entry, on every path (copies through `mv` only; no other
   write, no call that clobbers it in between for caller-saved registers; `s1` in
   `esp_mesh_get_conflict_root_state` is callee-saved). So the site's zero arm needs the caller to pass 0.
2. **Every entry.** `callers.py` (strength-ht, unmodified, through `guardnn_pmp.py --callers`) lists every
   relocation in the 17 archives that names the body or its section symbol, and every reference to a
   non-zero offset of it ([guard-rows.txt](guard-rows.txt)). For all 12 bodies every row is a `CALL`
   (`R_RISCV_CALL`/`_PLT` on an `auipc`) from a `.text.<caller>` section; there is no `REF` (address taken)
   and no `MID` row. None of the 12 names is in a public ESP-IDF header, in ESP-IDF v6.1.1 source
   (`grep -rlw` over `components/` outside the `lib/` archive folders: no hit), or in the C3 ROM linker
   scripts (`components/esp_rom/esp32c3/ld/*.ld`: no hit), so the flash bodies are linked and only these
   call sites enter them. ROM code reaches flash code only through stored addresses, and no address of
   these bodies is formed.
3. **At every call, the argument is non-NULL on every path** (guardnn's edge-sensitive must-analysis,
   approved by review 52, plus [P-abort-PMP], approved by review 70 and used by review 78). Every block in
   guard-rows.txt exits 0. Nine bodies' call sites are NN by guards alone (plain `callers.py`, the same
   verdicts). The five verdicts (at four call sites) that need the rule:
   - `mesh_tx_task_main` +0x3de and `mesh_xon_task_main` +0x9e4 → `esp_mesh_best_effort_tx` a0: `a0` is a
     copy of the callee-saved `s0` just before the call; `s0` is dereferenced at a non-negative offset
     below 2048 on every path after its last definition.
   - `esp_mesh_process_options` +0x19c → `mesh_process_mgmt_root_switch` a0 and a1: a tail call with
     `a0` a copy of `s0`, which is byte-loaded at offset 0 (and 1, 2) on the path to it, and `a1` = `s0`
     + 3 (the approved guarded-value-plus-constant rule, ruling 2026-12-18; `s0` is a dereferenced pointer).
   - `esp_mesh_forward_packet` +0x18a → `mesh_process_mgmt_root_waive` a1: `a1` = `a0` + 3 where `a0` is
     byte-loaded at offsets 0, 1 and 2 just before, with no redefinition in between.

   [P-abort-PMP] obligations as in PROOF-sweep2-pmp-guarded-args: the addresses are `0 + c` with
   `0 <= c < 2048`; the accesses are ordinary loads in libmesh flash functions on the application CPU,
   in the mesh tasks (after `system_early_init`); no graded case needs a fault outcome (an execution in
   which the caller's dereference faults never enters the body).

## Domain points

- **Concurrency, callbacks, log hooks.** The property is about register contents at the call. No task,
  ISR or app callback can change a register; across calls the analysis keeps only `s0`-`s11` (RV32
  psABI). No memory value is assumed stable.
- **Received frames.** Frame bytes enter only through pointers; the claim is that the pointer is not
  NULL, never anything about the bytes it points to. No RSN IE or ADDBA/BA path is involved.
- **Public API.** None of the bodies is public (point 2). Public bodies whose zero tests the screen
  found (`esp_mesh_send`, `esp_mesh_recv_toDS`, `esp_mesh_get_rx_pending`, `esp_mesh_get_ie_crypto_key`,
  `esp_mesh_available_txupQ_num`) are left out: an app may pass NULL, and those arms are case debt or
  analysis debt in census.json.

## Not covered

Eight more zero tests of arguments whose callers all pass non-NULL are **not** claimed, because no
in-domain case reaches the site at all, so the non-NULL arm has no in-domain witness either:
`esp_mesh_best_effort_tx` 0x122, `esp_mesh_delivery_toDS` 0x6a, `esp_mesh_forward_packet` 0x8e,
`esp_mesh_recv_xon` 0x68, `esp_mesh_send_mgmt` 0x90, `esp_mesh_send_xon` 0x90 and
`mesh_process_mgmt_routing_table` 0x88 and 0x264. They are case debt in census.json.

## Reproduce

`bash run.sh RECEIPTS_DIR OUT` (README, Commands) writes argtests.out and guard-rows.txt; the plain
verdicts come from the same loop with `callers.py` in place of `guardnn_pmp.py --callers`.
