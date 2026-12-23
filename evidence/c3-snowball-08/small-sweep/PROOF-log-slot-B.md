<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-log-slot-B (libmesh): nine _log_write NULL tests under the approved class-B argument

Author: small-sweep (claude/small-sweep), 2026-12-22. **Approved by independent review 94** (2026-12-22, all sites; [REVIEW-94.md](REVIEW-94.md)). The entries are in
`tools/infeasible_sites.json`.

Archive: `libmesh.a` sha256 `5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`.

## Sites

| Body | Site | Tested register | NULL arm | In-domain arm |
|---|---|---|---|---|
| `esp_mesh_best_effort_tx` | 0x48 | s2 | taken | 0x4c |
| `esp_mesh_best_effort_tx` | 0x10e | s2 | taken | 0x112 |
| `esp_mesh_push_to_tcpip_queue` | 0xc2 | s2 | taken | 0xc6 |
| `esp_mesh_push_to_tcpip_queue` | 0xfe | s2 | taken | 0x102 |
| `esp_mesh_push_to_tcpip_queue` | 0x15c | s5 | taken | 0x160 |
| `esp_mesh_push_to_tcpip_queue` | 0x24a | s4 | taken | 0x24e |
| `esp_mesh_push_to_tcpip_queue` | 0x2ca | s7 | taken | 0x2ce |
| `mesh_select_parent` | 0x16c | s0 | taken | 0x170 |
| `scan_result_print` | 0xa2 | s2 | taken | 0xa6 |

`tools/partial_classes.py` puts all nine in class c (a NULL test of the OS adapter's `_log_write`
slot). They are the only class-c sites of the graded libmesh bodies that `tools/infeasible_sites.json`
does not already hold; the other 224 are approved class A/B entries (reviews 02 and 05). In every
receipt the NULL arm is not reached by any case, labelled or not.

## Claim

At each site the tested register is non-NULL on every in-domain execution that reaches it.

## Argument

This is the approved class-B argument (infeasible review 02, domain as amended by review 05; the
`tools/infeasible_sites.json` policy text), applied to nine more sites.

1. **Reaching definitions.** Review 05's `rd.py` (unmodified; [logslot-rd.tsv](logslot-rd.tsv)) puts
   every site in class B: every reaching definition of the tested register is a word load at offset
   +332 (`_log_write`) whose base's every reaching definition is a load of `g_osi_funcs_p`
   (`lui`/`lw` with `R_RISCV_HI20`/`LO12_I` of the symbol). The tested registers are callee-saved, kept
   across the calls in between (RV32 psABI, rd.py's default).
2. **Before esp_wifi_init.** Each +332 load is reached only after the body's explicit non-NULL test of
   the `g_osi_funcs_p` value (the class-A site before it), so with a NULL adapter the site is not
   reached. (Text fixed after review 94: the first version argued a fault on the load; [P-abort-PMP] is
   not needed.)
3. **After esp_wifi_init.** In the domain, every `esp_wifi_init()` since reset passed ESP-IDF's default,
   unmodified `g_wifi_osi_funcs` (the amended domain of review 05), whose `_log_write` is
   `esp_log_write_wrapper`, and nothing writes the table. `g_osi_funcs_p`'s only writer,
   `wifi_osi_funcs_register`, is write-once and stores only a validated non-NULL table (review 02).
   So the loaded `_log_write` is non-NULL.
4. **Concurrency.** The value tested is a register loaded once; no task or callback changes it.

## Why these were not in the approved set

They are not in the lists reviews 02 and 05 approved, and this pass did not establish why (the bodies'
cases have changed since 2026-12-17). Their NULL arm is reached by no case in today's receipts, labelled
or not, so nothing in the grade depends on the arm.

## Reproduce

`bash run.sh RECEIPTS_DIR OUT` (README, Commands) writes logslot-rd.tsv.
