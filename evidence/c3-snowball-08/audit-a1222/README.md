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

## Lowering table

All ledger changes are listed in `lowering.json` (111 entries). No coverage (`whole`/`candidate`) changed.

| Change | Count |
|---|---:|
| strong → partial | 11 |
| strong, fewer both-ways, still strong (each new one-way site already has an approved proof) | 10 |
| partial, fewer both-ways | 91 |

Strong → partial:

| Key | Archive | Before | After | Back to strong when |
|---|---|---|---|---|
| `set_rx_sense` | libphy | 18/20 | 10/20 | `PROOF-set_rx_sense-domain.md` approved |
| `esp_smartconfig_start_local` | libsmartconfig | 12/24 | 10/24 | the 0x222 and 0xee proofs approved |
| `sc_PackCallback` | libsmartconfig | 12/12 | 11/12 | `PROOF-sc_PackCallback-0x82.md` approved |
| `mt_set_peer_rate_config` | libespnow | 36/52 | 34/52 | `PROOF-mt_set_peer_rate_config-null-args.md` approved (0xe, 0x2a) |
| `mesh_get_subnet_nodes_num` | libmesh | 8/10 | 4/10 | the non-NULL proof approved and its premise P-39 closed; the remaining arms need twins |
| `mesh_nwk_process_scan_done` | libmesh | 18/22 | 6/22 | twins from a census of the ids real senders post, plus an out-parameter model of `esp_mesh_scan_done_get_channel` (debt) |
| `mesh_nwk_process_nvs_settings` | libmesh | 20/22 | 14/22 | in-domain twins (debt) |
| `mesh_get_subnet_nodes_list` | libmesh | 12/14 | 9/14 | in-domain twins (debt) |
| `print_txupQ_pending` | libmesh | 12/16 | 6/16 | in-domain twins (debt) |
| `mesh_nwk_process_ie_change` | libmesh | 36/37 | 34/37 | in-domain twins (debt) |
| `esp_mesh_ps_duty_cycle_get_process` | libmesh | 12/13 | 10/13 | in-domain twins (debt) |

Still strong with corrected both-ways counts. These are the counts the audit's DOUBT B found overstated; `mesh_wifi_event_init` is its 3/6 → 2/6.

| Key | Before | After |
|---|---|---|
| `mesh_wifi_event_init` | 3/6 | 2/6 |
| `esp_mesh_lookup_route` | 12/16 | 11/16 |
| `esp_mesh_nvs_operate` | 16/29 | 15/29 |
| `mesh_get_tx_pending` | 18/24 | 12/24 |
| `mesh_nwk_process_no_parent` | 8/9 | 7/9 |
| `mesh_parse_conflict_roots_ie` | 20/26 | 16/26 |
| `mesh_print_txQ_waiting` | 9/10 | 8/10 |
| `mesh_ps_control_get_min_duty` | 18/19 | 17/19 |
| `mesh_send_process_flag` | 14/16 | 12/16 |

The tenth is `TOUCH_Deal_with`, which was partial: it goes from 175/245 to 174/245 (its 0x2ae arm needed a `g_pwd_max_len` that no writer stores).

## The audit's findings, one by one

| # | Finding | Now |
|---|---|---|
| WRONG 1 | `esp_smartconfig_start_local` 0x222, plus the 0xee DOUBT | Fill-pattern cases are labelled. The start-while-active case is labelled under the precondition ruling. Two proofs are written for review. Partial. |
| WRONG 2 | `set_rx_sense` | The screen now covers it. All 43 old cases are labelled, and 43 twins and 12 in-domain cases are added. A domain proof is written for review (`srx_domain.py` is an exhaustive machine check). Partial. |
| WRONG 3 | `mt_set_peer_rate_config` | 20 cases are labelled and 11 cases a real caller could pass are added. The 5 "legal input" arms are witnessed again. The NULL-argument proof is for review. Partial. |
| WRONG 4 | `mt_get_key_idx.constprop.0` 0x3a | The ≤20-bit invariant fails in domain. `CONSTRUCTION-mt_get_key_idx-0x3a.md` reaches 25 masked indices through aborted lock waits and lost increments. The body stays strong if the reviewer accepts the construction; otherwise the six cases are labelled and the body goes partial. |
| WRONG 5 | `mesh_get_subnet_nodes_num` | NULL `child_mac` is labelled, with a non-NULL proof (open premise P-39). There are twins for `g_log_level` and max_connection. Partial. |
| WRONG 6 | `mesh_nwk_process_scan_done` | The NULL adapter and the message fields are screened. Twins for the event-id arms and the out-parameter arm are debt. Partial. |
| DOUBT A | libespnow class A sites and pre-init entry | `PROOF-P-abort-pmp-null.md` gives the hardware citation (see below). `PROOF-pre-init-espnow.md` shows that every pre-init public entry loads through the NULL adapter (0x4c or 0x54) before any guard. `esp_now_add_peer` and `esp_now_unregister_send_cb` get graded pre-init fault cases (`verify.FAULT_TARGETS`). No ledger change. |
| DOUBT B | libmesh NULL-adapter cases inflate counts | Labelled for non-public bodies. 106 libmesh entries are recounted. |

### Pre-init libespnow (item 3): does a C3 load from 0x4c trap?

Yes, deterministically, per `libespnow/PROOF-P-abort-pmp-null.md`:
- **What the hardware does.** The ESP32-C3 TRM v1.4, §1.8.2–1.8.3, says a locked PMP entry applies in M-mode and a load without read permission raises a load access fault, with mcause 5 (Register 1.10).
- **How ESP-IDF v6.1.1 sets it up.** `cpu_region_protect.c` programs entry 0 as `PMP_L|PMP_TOR` with no permissions over [0, 0x20000000). It does so unconditionally on the C3, from `bootloader_init_mem()` ← `system_early_init()` ← `call_start_cpu0`. TEE cannot be enabled on the C3, and nothing reprograms the entry.
- **The outcome is terminal.** The default `CONFIG_ESP_SYSTEM_PANIC` is print-and-reboot.

**Board test.** The author judges the citations sufficient. If the reviewer wants silicon evidence, the note gives a one-line board test; this lane ran none.

## Proofs and notes for independent review

1. `libespnow/PROOF-P-abort-pmp-null.md`: the [P-abort] hardware citation.
2. `libespnow/PROOF-pre-init-espnow.md`: the pre-init lemma for the six DOUBT A bodies.
3. `libespnow/PROOF-mt_set_peer_rate_config-null-args.md`: covers 0xe and 0x2a.
4. `libespnow/CONSTRUCTION-mt_get_key_idx-0x3a.md`: an in-domain construction, not an infeasibility proof.
5. `libphy/PROOF-set_rx_sense-domain.md`: 0x3a, 0x5a, 0x78, 0xb4, 0x19e, 0x1c8, 0x202 and 0x22a are one-way in the default domain; 0x1cc and 0x206 are unreached.
6. `libsmartconfig/PROOF-w49-global-facts.md`: the `g_SC_Select` and `g_ET_TimeOut` facts the screen relies on.
7. `libsmartconfig/PROOF-esp_smartconfig_start_local-0x222.md`
8. `libsmartconfig/PROOF-esp_smartconfig_start_local-0xee.md`: the documented-precondition ruling, with one question for the reviewer inside.
9. `libsmartconfig/PROOF-sc_PackCallback-0x82.md`
10. `libmesh/PROOF-mesh_get_subnet_nodes_num-nonnull.md`: premise P-39 is still open.

None of these is in `tools/infeasible_sites.json`. Each is added only after its review.

## Not done here

- **A libphy argument screen.** libphy has no counterpart to libmesh's screen (ii). `libphy/arg-screen-candidates.json` lists 47 bodies whose default-build callers pass only constants, and 26 strong bodies whose both-ways count could drop. Those counts are an upper bound, by catalog arity.
- **The full-population re-audit** of every strong promotion since 12-17 that rests on searched or hand-written cases. That is a separate assignment under the 12-22 ruling.
