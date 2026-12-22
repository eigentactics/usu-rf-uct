<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222, libmesh part: screen fixes and regrade (2026-12-22)

Author: a1222-mesh (claude/a1222-mesh). Implements the libmesh items of the 2026-12-22 rulings
("audit A-1222"): the mesh screen gaps (NULL `g_osi_funcs_p` after init, `g_log_level`,
`g_mesh_self_organized`, message fields) and the per-body findings for `mesh_get_subnet_nodes_num`,
`mesh_nwk_process_scan_done` and `mesh_wifi_event_init`.

## Screen changes (`oracle/rv32/targets.py` `_w5x_stub_domain`)

All new checks are path-sensitive conditions like screen (iii) (review 45 R1): a case is labelled
only when its retail run reads the field with an out-of-set value and uses it.

1. **Value sets the writer census left open** (`oracle/rv32/w5x_global_overrides.json`). Hand census
   over the 17 pinned archives (relocations by symbol, section symbol and `.LANCHOR` alias; ESP-IDF
   source; C3 ROM linker scripts name neither symbol):
   - `g_log_level` (libcore `misc_nvs.o`, `.bss`): one store relocation, `esp_wifi_internal_set_log_level`
     +0xa, after an unsigned 7 < a0 rejection → **0..7**. The other 500 `%lo` references (libmesh, libnet80211) are `lw`. `misc_nvs.o` itself has no
     relocation against `.bss.g_log_level`.
   - `g_mesh_self_organized` (libnet80211 `ieee80211_mesh_quick.o`, `.data`, initial **1**): two `sb`
     stores, `esp_mesh_init` +0x1b4 (the constant 1) and `mesh_set_self_organized` +0x8 (its a0: a C `bool`
     from the public `esp_mesh_set_self_organized(bool, bool)`, directly at +0x24 or through its io
     message, byte +16 of the record) → **{0, 1}**. No anchor reaches its section.
   - `g_mesh_ext_cfg`+189 (max_connection): `esp_mesh_set_ap_connections` stores 1..10 (it rejects values ≤ 0 and
     values above 10 - nonmesh); `esp_mesh_set_config` compares the configured value with 10 (near +0x158; not fully traced); `esp_mesh_init`/`esp_mesh_stop` memset
     → **0..10**. The object escapes (memcpy), so this set rests on the API checks, not a full store
     census; an over-tight set can only remove credit.
   - Twins: a case whose only out-of-set fields are these gets an in-domain twin with the value
     clamped (above the set → its maximum, else its minimum).
2. **NULL OS adapter after init.** `g_osi_funcs_p` is NULL only before `esp_wifi_init`, and
   `esp_mesh_init` fails until then (review 40, item 5). For every libmesh body that is not public
   (`w5x_caller_args.json` without "public": internal functions, timer/event callbacks, bodies with
   no direct caller), a read of `g_osi_funcs_p` = NULL labels the case. Public bodies keep the NULL
   adapter in domain (pre-init calls, 12-18 ruling). No twin: installing the adapter opens log paths
   the case's other state was not built for (it faulted `esp_mesh_is_switch_parent`'s retail run), and
   a case that never reads the adapter keeps its credit anyway. `mesh_filter.py` changes only in its docstring (integration), so the
   pools stay stable.
3. **Argument-memory fields** (`oracle/rv32/w5x_msg_fields.json`), no twins:
   - `mesh_nwk_process_scan_done` a0+8 (event id): the only caller, `mesh_nwk_task_main` (+0x9be),
     passes its sp+248 record; +8 (sp+256) is 48, or a field of the received nwk message, and the
     call is skipped for 0 and 48. Values outside the nwk event enum (`nwk_event_id2str`'s 48 names)
     are labelled: **1..47**. This is a fail-closed bound, not a sender census.
   - `mesh_nwk_process_scan_done` a1+5: the caller zeroes its 184-byte out buffer (sp+616, memset at
     +0x12a) on every receive and writes nothing at +5 before the call; only
     `esp_mesh_scan_done_get_channel` (passed out+5) writes it. Entry value must be **0**.
   - `mesh_get_subnet_nodes_num` a0 (child_mac) non-NULL: see
     [PROOF-mesh_get_subnet_nodes_num-nonnull.md](PROOF-mesh_get_subnet_nodes_num-nonnull.md)
     (for review; one premise open).
4. `label_realize.py` and the reasons: a condition may carry its rule's `why`, used in the label.

Controls: `tools/test_w5x_stub_domain.py` class `A1222Screens` (run under the pinned unicorn by
`TwinsUnderUv`): the census leaves the three fields unconstrained and `mesh_filter.reason` admits a
NULL adapter diff (what the old screen missed); each rule labels an out-of-set case, leaves an in-set
one alone, twins where its rule allows (log level clamped to 7, self_organized to 1, max_connection
to 10) and never twins the adapter or message fields; NULL adapter stays in domain for a public body;
NULL `nodes_num` stays in domain.

## Regrade

a build host, `tools/regress.py --keys` (all 560 libmesh ledger keys) `-j 6`, nice 15, `ulimit -v` 12 GB,
pools `oracle/rv32/mesh_cases` (433 files, as the audit used), generated tables from the audit tree.
Baseline: `origin/main` (`4014be75`) on the same pools and tables: 517 accepted, 513 equal to the
ledger's `branch_coverage` (4 partial entries grade higher than recorded; untouched), 43 infrastructure
failures (the ledger's `unreproduced`, pool drift; the same set fails on this branch, apart from the
flaky `ieee80211_vnd_mesh_roots_set`).

This branch: 517 accepted, 0 behaviour failures. 109 bodies' branch results changed; ledger_sync
was applied to those only (`--without-evidence`). Coverage (reach) is unchanged. Strength never
rises: ledger_sync would have set 6 partial entries strong (their newly one-way sites are approved
class A/B sites, but they were partial on main for reasons outside this change); they were kept
partial.

[lowering.json](lowering.json): 106 entries change.

| | count |
|---|---:|
| strong → partial | 7 |
| strong, both-ways count lowered, stays strong (new one-way sites all approved class A/B) | 9 |
| partial, both-ways count lowered | 90 |

Strong → partial: `mesh_nwk_process_scan_done` 18/22 → 6/22, `mesh_get_subnet_nodes_num` 8/10 → 4/10,
`mesh_get_subnet_nodes_list` 12/14 → 9/14, `mesh_nwk_process_nvs_settings` 20/22 → 14/22,
`print_txupQ_pending` 12/16 → 6/16, `mesh_nwk_process_ie_change` 36/37 → 34/37,
`esp_mesh_ps_duty_cycle_get_process` 12/13 → 10/13. Each ledger entry's notes name this audit.

The audit's overstated counts: `mesh_wifi_event_init` 3/6 → **2/6** (its 0x30 NULL arm is now a
labelled-only site; it stays strong on its approved class A entry). `mesh_get_subnet_nodes_num`'s
0x2a and 0x7a and `mesh_nwk_process_scan_done`'s NULL-adapter arms (0x48, 0x84, 0xf0 side) are
likewise labelled-only now.

## Per body: what is still debt

- `mesh_get_subnet_nodes_num` (4/10): 0x6/0x12/0x2a need the non-NULL proof (open premise P-39:
  callees given `mesh_nwk_task_main`'s sp+616 and `esp_mesh_nwk_task_init`'s sp+72 never store id
  39). 0x6e/0x7a: the log-level twins exist, but every out-of-set log case also had a NULL argument or
  NULL adapter. 0xa4→0xa8 has its max_connection twin.
- `mesh_nwk_process_scan_done` (6/22): most base cases carry fill-pattern event ids (outside 1..47)
  and are now labelled. Arms needing in-domain twins:
  - 0xc0→0x2a and the other id arms (0x16, 0x20, 0x26): need the set of ids that actually reach
    sp+256 (a field of the received nwk message, stored at +0x672/+0x792 from sp+444). Not traced
    here; a twin with an enum id would repeat the audit's complaint (value not shown producible).
  - 0x1fe→0x228: needs a model of `esp_mesh_scan_done_get_channel`'s write of out+5 (wave51 has no
    out-parameter fill; the pre-seeded 0xff case is now labelled).
  - 0xcc→0x1e4: self_organized twins (value 1) exist; whether they survive depends on the id field.
  - `.LANCHOR31` bit arms (0x126/0x134/0x140) and `g_mesh_ext_cfg`+196: log-format bits and a config
    byte; not screened (escaping object), unchanged.
- Domain question for the coordinator: under the default sdkconfig `esp_wifi_init` stores
  `g_log_level` = 3 (`CONFIG_LOG_MAXIMUM_LEVEL` = 3; PROOF-wcp-menuconfig97 M§4), so for post-init
  bodies the "level ≤ 2" arms would be infeasible. This change uses the writer's range 0..7 as the
  audit did; the Kconfig reading would lower libmesh much further.
