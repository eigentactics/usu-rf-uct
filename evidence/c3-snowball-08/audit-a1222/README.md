<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222 fixes: domain screens, per-body labels, regrade (2026-12-22)

The independent audit A-1222 sampled 30 of the 150 bodies promoted to `strong` since 2026-12-17. It
found 6 WRONG and 6 DOUBT (two DOUBT classes). Every WRONG had the same cause: a counted arm was
witnessed only by a fixture value that no screen labelled, such as a fill pattern, an out-of-range
stub result, or a NULL the caller excludes. This change fixes the screens, labels the out-of-domain
cases, adds in-domain twins where retail can produce the value, writes proofs for review where an
arm is infeasible, and regrades the four affected archives. It follows the coordinator's rulings of
2026-12-22 ("audit A-1222").

The work was done per archive:
- [libphy/](libphy/README.md)
- [libsmartconfig/](libsmartconfig/README.md)
- [libmesh/](libmesh/README.md)
- [libespnow/](libespnow/README.md)

Each directory has its own README, a `lowering.json` and the proofs.

## Screen fixes (each with a control in tier 1)

| Gap the audit found | Fix | Control |
|---|---|---|
| `phy_stub_callers.json` lacked `set_rx_sense` (its stub's result set was "open") | `phy_stub_returns.STUB_RANGES`: result ranges for 21 callees, taken mechanically from the retail result markers. `read_hw_noisefloor` is exactly [-1024, -1]. `ARG_DOMAIN`: `set_rx_sense` a0 is in [-99, -65] in a default build. The callers table is regenerated from the per-site result use: 37 bodies, up from 10. The `set_rx_sense` pool is now pinned with an iteration bound. | `tools/test_phy_stub_domain.py` |
| wave49 never checked globals that hold the fill pattern | `targets._w49_stub_domain` now requires each loaded global field to hold a value that an in-domain writer stores. The values come from the census `w49_global_writers.json` (`tools/mesh_global_writers.py --data`, which is anchor- and addend-aware) plus `w49_global_facts.json`. Labelled cases get twins at the smallest and largest admitted values. | `tools/test_wave49_globals.py`, `tools/test_wave49_domain.py` |
| `mesh_filter.py` admits a NULL `g_osi_funcs_p` for bodies reached only after init | `targets._w5x_stub_domain` labels the case when a non-public body reads `g_osi_funcs_p` = NULL. Public bodies keep the NULL adapter in domain (12-18 pre-init ruling). Pools are unchanged; `mesh_filter.py` gets a docstring note. | `tools/test_w5x_stub_domain.py` `A1222Screens` |
| The mesh screen (iii) skipped `g_log_level`, `g_mesh_self_organized` and message fields | Value sets: `g_log_level` 0..7, `g_mesh_self_organized` {0,1}, `g_mesh_ext_cfg`+189 0..10 (`w5x_global_overrides.json`). Message fields of `mesh_nwk_process_scan_done` (`w5x_msg_fields.json`). | same |

Other screen and model changes:
- **Documented precondition (12-22 ruling).** Calling `esp_smartconfig_start` while a run is active is out of domain. Such cases are labelled in wave49.
- **`mt_set_peer_rate_config`.** The 20 cases its only caller cannot pass are labelled by index and case digest in `domain_overrides.json`; `label_rate_config.py --check` re-derives them. 11 cases a real caller could pass were added to `wave48.py`.

## Regrade (integrated tree, this branch)

**Method.** The run covered every body of libmesh, libphy, libsmartconfig and libespnow, 1,006 in all. It ran `tools/regress.py --keys ... --case-edges` on a build host (nice 15, `ulimit -v` 12 GB), on `git archive` trees of this branch and of origin/main. Both trees used the same pools: the libmesh pools the audit used, the 15 regenerated libphy pools, 10 `sc_cases` pools and 23 `espnow_cases` pools. The generated tables were the audit's (`generated-tables.sha256` there).

**Results.**
- Both trees: 963 passed, 43 failed. The 43 failures are the same set in both trees. All are libmesh, with infrastructure failures on pools that are already `unreproduced` or uncovered on main; none is a behaviour failure.
- 114 bodies changed between the two trees. For every body that passed, the branch-tree grade equals this branch's ledger. The one exception, `mesh_nwk_task_main`, also differs on origin/main by the same amount (pool provenance; unchanged here).
- On the integrated report, `ledger_sync` would also raise 29 libmesh entries from partial to strong. That is not applied here:
  - 23 are partials that are already held on main for another reason: unproven verify.py exemption sites (tier-1 strength audit) or the 12-06 exemption-table audit;
  - 6 are entries whose newly one-way sites already have approved class A/B proofs (`mesh_add_option`, `esp_mesh_get_root_addr`, `esp_mesh_ap_list_clear_invalid`, `esp_mesh_check_multi_redundant_ack`, `esp_mesh_free_context`, `mesh_add_invalid_rc`).

  Whether to raise them is the coordinator's call.

## Lowering table (net, after review 70)

`lowering.json` lists every ledger change against origin/main `d1a592b2`: 112 entries; the per-archive
`lib*/lowering.json` files are the first pass. No `whole`/`candidate` coverage changed.

| Change | Count |
|---|---:|
| strong → partial | 8 |
| strong, fewer both-ways, still strong (each new one-way site has an approved proof) | 13 |
| partial, fewer both-ways | 91 |

Strong → partial:

| Key | Archive | Before | After | Back to strong when |
|---|---|---|---|---|
| `mt_get_key_idx.constprop.0` | libespnow | 3/5 | 2/5 | done: construction v2 approved (review 70 re-review); back to strong at 3/5 |
| `mesh_get_subnet_nodes_num` | libmesh | 8/10 | 4/10 | P-39 closed (three items in the proof) and in-domain twins |
| `mesh_nwk_process_scan_done` | libmesh | 18/22 | 6/22 | sender-id census, out-parameter model, twins |
| `mesh_nwk_process_nvs_settings` | libmesh | 20/22 | 14/22 | in-domain twins |
| `mesh_get_subnet_nodes_list` | libmesh | 12/14 | 9/14 | in-domain twins |
| `print_txupQ_pending` | libmesh | 12/16 | 6/16 | in-domain twins |
| `mesh_nwk_process_ie_change` | libmesh | 36/37 | 34/37 | in-domain twins |
| `esp_mesh_ps_duty_cycle_get_process` | libmesh | 12/13 | 10/13 | in-domain twins |

`lowering.json` records this batch as it merged. Since then `mt_get_key_idx.constprop.0` is strong again at 3/5
(review 70's re-review of construction v2, 2026-12-22), so the net strong → partial count is 7.

Still strong with fewer both-ways sites: `set_rx_sense` 18/20 → 10/20, `mt_set_peer_rate_config`
36/52 → 34/52 and `sc_PackCallback` 12/12 → 11/12 (new one-way sites approved by review 70),
`esp_smartconfig_start_local` 12/24 → 11/24 (0x222 approved by review 70; 0xee witnessed, review 75), and nine
libmesh entries whose new one-way sites are approved class A/B sites (`mesh_wifi_event_init` 3/6 → 2/6
among them; see `libmesh/lowering.json`).

The g_log_level value set of the review-70 ruling ({3} for non-public libmesh bodies) is applied in a
separate branch (a1222-scmesh), not here; the libmesh figures above still use the 0..7 set.

## After the a1222-hold merge (origin/main 939e6847)

main put strength holds ("audit A-1222: counted arms without in-domain witness") on the audited bodies.
On rebase the ledger was merged field-wise: main's holds stay, except on the approved raises
`set_rx_sense` (10/20), `mt_set_peer_rate_config` (34/52) and `esp_smartconfig_start_local` (11/24), which
are strong with approved proofs and in-domain witnesses (`sc_PackCallback` had no hold; strong at 11/12).
The libmesh bodies that grade strong under the 0..7 g_log_level set keep their holds (review 70 narrowed
that set; a1222-scmesh applies it). `lowering-vs-hold.json` lists the 112 changes against 939e6847.

## Review 70 (2026-12-22, `REVIEW-70.md`)

- Approved and in `tools/infeasible_sites.json`: items 3 (`mt_set_peer_rate_config` 0xe, 0x2a), 5 after the
  single-task premise S was added (`set_rx_sense`, 8 sites), 7 (`esp_smartconfig_start_local` 0x222) and 9
  (`sc_PackCallback` 0x82), resting on item 6 (the `g_SC_Select`/`g_ET_TimeOut` facts). Items 1 (the
  [P-abort-PMP] note, with its two scope sentences folded in) and 2 (the pre-init lemma) are approved; the
  16 class A/B sites of the six DOUBT A bodies carry a pre-init note.
- Item 4 rejected: the construction reaches at most 23 adds. The six witnesses were labelled
  (`libespnow/label_key_idx.py`), and `mt_get_key_idx.constprop.0` went partial. Re-review (item 4 v2):
  `libespnow/CONSTRUCTION-mt_get_key_idx-0x3a-v2.md` (mask-bit leak through an aborted `esp_now_del_peer`,
  checker `keyidx_leak_sim.py`) approved under the 2026-12-22 (keyidx) timing ruling; the labels are removed
  and the body is strong again at 3/5.
- Item 8: re-based on the coordinator's reading ("active" until `esp_smartconfig_stop_local` runs, so a
  start after a failed stop is out of domain); pending re-review.
- Item 10: debt; the three P-39 closure items are recorded in the proof.
- Regrade: all 446 libespnow, libphy and libsmartconfig bodies pass; only the four entries above changed.

## The audit's findings, one by one

| # | Finding | Now |
|---|---|---|
| WRONG 1 | `esp_smartconfig_start_local` 0x222, plus the 0xee DOUBT | Fill-pattern cases are labelled. The start-while-active case is labelled under the precondition ruling. Two proofs are written for review. Partial. After review 70: 0x222 approved. Review 75 rejected the 0xee proof (the library's own restart reaches it); a status-1 twin now witnesses it; strong at 11/24. |
| WRONG 2 | `set_rx_sense` | The screen now covers it. All 43 old cases are labelled, and 43 twins and 12 in-domain cases are added. A domain proof is written for review (`srx_domain.py` is an exhaustive machine check). Partial. After review 70: approved; strong at 10/20. |
| WRONG 3 | `mt_set_peer_rate_config` | 20 cases are labelled and 11 cases a real caller could pass are added. The 5 "legal input" arms are witnessed again. The NULL-argument proof is for review. Partial. After review 70: approved; strong at 34/52. |
| WRONG 4 | `mt_get_key_idx.constprop.0` 0x3a | The ≤20-bit invariant fails in domain. Review 70 rejected the first construction (at most 23 adds); its re-review approved v2 (mask-bit leak). Cases 1, 5, 9, 15, 16, 17 witness again; strong at 3/5. |
| WRONG 5 | `mesh_get_subnet_nodes_num` | NULL `child_mac` is labelled, with a non-NULL proof (open premise P-39). There are twins for `g_log_level` and max_connection. Partial. |
| WRONG 6 | `mesh_nwk_process_scan_done` | The NULL adapter and the message fields are screened. Twins for the event-id arms and the out-parameter arm are debt. Partial. |
| DOUBT A | libespnow class A sites and pre-init entry | `PROOF-P-abort-pmp-null.md` gives the hardware citation (see below). `PROOF-pre-init-espnow.md` shows that every pre-init public entry loads through the NULL adapter (0x4c or 0x54) before any guard. `esp_now_add_peer` and `esp_now_unregister_send_cb` get graded pre-init fault cases (`verify.FAULT_TARGETS`). No ledger change. Both notes approved by review 70. |
| DOUBT B | libmesh NULL-adapter cases inflate counts | Labelled for non-public bodies. 106 libmesh entries are recounted. |

### Pre-init libespnow (item 3): does a C3 load from 0x4c trap?

Yes, deterministically, per `libespnow/PROOF-P-abort-pmp-null.md`:
- **What the hardware does.** The ESP32-C3 TRM v1.4, §1.8.2–1.8.3, says a locked PMP entry applies in M-mode and a load without read permission raises a load access fault, with mcause 5 (Register 1.10).
- **How ESP-IDF v6.1.1 sets it up.** `cpu_region_protect.c` programs entry 0 as `PMP_L|PMP_TOR` with no permissions over [0, 0x20000000). It does so unconditionally on the C3, from `bootloader_init_mem()` ← `system_early_init()` ← `call_start_cpu0`. TEE cannot be enabled on the C3, and nothing reprograms the entry.
- **The outcome is terminal.** The default `CONFIG_ESP_SYSTEM_PANIC` is print-and-reboot.

**Board test.** The author judges the citations sufficient. If the reviewer wants silicon evidence, the note gives a one-line board test; this lane ran none.

## Review 75 (2026-12-22, item 1)

- `PROOF-esp_smartconfig_start_local-0xee.md` is rejected and withdrawn. `sc_smartconfig_restart_local`
  (Wi-Fi task) calls `esp_smartconfig_internal_stop`, ignores its result, then calls
  `esp_smartconfig_internal_start`. A failed stop IPC `malloc(24)` (in domain) leaves the run active, and
  `smartconfig_get_status` returns 1 at start_local's entry. The documented precondition binds the app,
  not this restart.
- The wave49 entry-state check (`targets._W49_PRECONDITIONS`) now admits {0, 1}. Results not shown
  reachable at entry (2, 3) stay labelled, and their twin takes 1. Wave49 case 16 (status 3) stays labelled;
  its status-1 twin is the in-domain witness for 0xee → 0xf0. Controls: `tools/test_wave49_globals.py`
  (1 unlabelled, 3 labelled, twin 1), `tools/test_wave49_domain.py`.
- 0x222 (review 70) still holds on the restart route: it depends only on `g_SC_Select` loaded at 0x206, whose
  census is route-independent, and `sc_smartconfig_restart_local` stores nothing but its own stack frame
  (its config: enable_log from SnifGlob+24, crypt 0, key NULL).
- Regrade: all 102 libsmartconfig bodies pass; only `esp_smartconfig_start_local` changed (10/24 partial →
  11/24 strong).

## Proofs and notes: status

Approved by review 70: `libespnow/PROOF-P-abort-pmp-null.md`, `libespnow/PROOF-pre-init-espnow.md`,
`libespnow/PROOF-mt_set_peer_rate_config-null-args.md`, `libphy/PROOF-set_rx_sense-domain.md`,
`libsmartconfig/PROOF-w49-global-facts.md`, `libsmartconfig/PROOF-esp_smartconfig_start_local-0x222.md`,
`libsmartconfig/PROOF-sc_PackCallback-0x82.md`; on re-review, `libespnow/CONSTRUCTION-mt_get_key_idx-0x3a-v2.md`.
Rejected (superseded by v2): `libespnow/CONSTRUCTION-mt_get_key_idx-0x3a.md` (review 70). Rejected: `libsmartconfig/PROOF-esp_smartconfig_start_local-0xee.md` (review 75). Debt: `libmesh/PROOF-mesh_get_subnet_nodes_num-nonnull.md`.

## Not done here

- **A libphy argument screen.** libphy has no counterpart to libmesh's screen (ii). `libphy/arg-screen-candidates.json` lists 47 bodies whose default-build callers pass only constants, and 26 strong bodies whose both-ways count could drop. Those counts are an upper bound, by catalog arity.
- **The full-population re-audit** of every strong promotion since 12-17 that rests on searched or hand-written cases. That is a separate assignment under the 12-22 ruling.
