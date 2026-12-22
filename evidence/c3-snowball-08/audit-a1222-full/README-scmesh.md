<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full fixes: libsmartconfig and libmesh (a1222-scmesh, 2026-12-22)

See also [README.md](README.md) for libespnow, libwapi and libpp.

This lane fixes the libsmartconfig findings (8 WRONG, 4 DOUBT) and the libmesh findings (12 WRONG,
3 DOUBT) of audit A-1222-full. It builds on claude/a1222-fix, which already fixed the shared screens,
and on claude/a1222-hold, which put the WRONG holds in place. It follows the coordinator's rulings of
2026-12-22 ("audit A-1222", "audit A-1222-full" and "a1222-fix").

## What changed

### Screens and case machinery
Each change has a control in tier 1.

- **`domain_overrides.json` twins.**
  - `targets._override_twins` adds per-entry in-domain twins: words are set, arguments optionally
    replaced, and each twin must carry a "why".
  - `"label": false` adds twins without labelling the original case.
  - A twin that replaces arguments drops the original case's argument conditions.
  - `tools/override_digest.py` prints the digests the table needs.
  - Controls: `tools/test_domain_override_twins.py`.
- **wave49 (libsmartconfig).**
  - A reviewed fact may now constrain an escaping census field. `SnifGlob+20` is limited to
    {0, 1, 3} (review 32).
  - Argument and argument-memory rules (`_W49_ARG_RULES`):
    - sc_set_key and sc_add_bss: a0 non-NULL;
    - sc_ieee80211_data_extract: length 123..1196, frame non-NULL, AP-node cipher byte in
      {0..4, 255};
    - sc_get_ssid_passwd: slot in {0, 1} and enable_log in {0, 1};
    - sc_wifi_scan_done: status in {0, 1}.
  - sc_recv_callback_broadcast runs the retail sc_esptouch_v2 frame-kind callees instead of
    unchecked stubs.
  - Controls: `test_wave49_globals.py`, `test_wave49_arg_rules.py`, `test_wave49_domain.py` and
    `test_wave49_keep_real.py`.
- **libmesh `_w5x_stub_domain`.**
  - Result sets (`w5x_result_sets.json`):
    - `esp_mesh_get_child_idx` is {-1, 0..9};
    - `mesh_is_new_root_invalid` is {0, 1};
    - the OS-adapter NVS slots return esp_err_t codes.
  - Global value sets: `g_mesh_topology` is {0, 1} and `s_history_root_backoff` is 0..10.
  - Argument-memory rules (`w5x_msg_fields.json`) for nodes_list, parse_conflict,
    send_process_flag, nvs_operate and ie_change. The new rule kinds are "nonzero" and "mask".
  - **g_log_level (a1222-fix ruling).** No public API stores it after `esp_wifi_init`, which stores
    the default Kconfig level 3. So the value is 3 once the adapter is installed, and 0 or 3 before
    ([libmesh/G_LOG_LEVEL.md](libmesh/G_LOG_LEVEL.md)). Twins take 3. All libmesh override digests
    were regenerated (`libmesh/redigest.py`, which checks that the case bytes are unchanged).
  - Controls: `test_w5x_stub_domain.py` (`A1222FullScreens`, and the two log-level tests) and
    `test_w5x_a1222full_mc.py`.
- **Per-case labels and twins** for the audited bodies are in `oracle/rv32/domain_overrides.json`.
  Each twin's "why" names the writer, caller or callee that produces its values.

### tools/infeasible_sites.json and verify.py
- **Added: `esp_smartconfig_stop_local` 0x35c**, derived from review 32's approved SnifGlob+20 fact
  on the coordinator's instruction
  ([PROOF-esp_smartconfig_stop_local-0x35c.md](libsmartconfig/PROOF-esp_smartconfig_stop_local-0x35c.md)).
- **Withdrawn: 13 class A entries** that the esp_wifi_init window contradicts:
  - the two the ruling names, plus 11 more in public mesh getters and setters with the same
    entry-block shape ([libmesh/WITHDRAWN-init-window.md](libmesh/WITHDRAWN-init-window.md));
  - 89 other public class A entries are listed as not examined.
  - verify.py's exemption table drops the 11 withdrawn sites that are now reached both ways.
- **broadcast exemptions:** 0x2b8 and 0x464 are added to sc_recv_callback_broadcast's exemption set
  as unproven (the body is held).

## Regrade

Run on a build host (nice 15, `ulimit -v` 12 GB) over all 662 libmesh and libsmartconfig keys of
this branch's tree, with the pools and generated tables of the a1222-fix regrade.
- **Result:** 618 accepted.
- **libmesh failures:** 43 are the known infrastructure set, the same as in a1222-fix.
- **New failure: `esp_mesh_process_options`.** With g_log_level and g_is_mesh_started screened,
  every case is labelled and nothing in domain is left, so it is now `unreproduced`.

`ledger_sync` was applied only to entries whose grade differs from the a1222-fix regrade, plus the
27 audited bodies. No incidental raise was applied.

[lowering.json](lowering.json) has 152 entries:

| Change | Count |
|---|---:|
| partial, fewer both-ways | 148 |
| partial → strong (hold lifted) | 2 |
| strong → partial | 1 (`esp_mesh_lookup_route`) |
| partial → unreproduced | 1 (`esp_mesh_process_options`) |

### The 27 audited bodies

The "before" column is the merged a1222-fix and a1222-hold ledger.

| Key | Before | After | Back to strong when |
|---|---|---|---|
| sc_set_key | 2/4 partial (held) | 1/4 partial (held) | PROOF-sc_set_key-nonnull approved |
| sc_add_bss | 4/6 partial (held) | 3/6 partial (held) | PROOF-sc_add_bss-nonnull approved |
| esp_smartconfig_stop_local | 10/16 partial (held) | **9/16 strong** | (done) |
| KISS_Deal_with_ht20 | 61/84 partial (held) | 59/84 partial (held) | PROOF-KISS-state-invariants approved (0x6c, 0x13c) |
| KISS_Get_sequ_data | 47/53 partial (held) | 45/53 partial (held) | PROOF-KISS-state-invariants approved (0x21c, 0x3f8) |
| sc_get_ssid_passwd | 67/110 partial (held) | 67/110 partial (held) | every one-way site is approved; hold kept: audit DOUBT arms 0x256, 0x398, 0x3ee and 0x6d6 are unchecked |
| sc_ieee80211_data_extract | 26/28 partial (held) | 16/28 partial (held) | PROOF-sc_ieee80211_data_extract-domain approved (10 sites) |
| sc_recv_callback_broadcast | 46/55 partial (held) | 43/55 partial (held) | PROOF-sc_recv_callback_broadcast-pure-callees approved (0x27c, 0x2b8, 0x464) |
| ht40_scanning_sync_frame, sc_ht40_get_qos_auth_group_info, sc_recv_callback_ht40_ctrl | unchanged | held: no in-domain caller | no claim |
| sc_wifi_scan_done | 25/37 strong | 25/37 strong | the 0x50→0x54 DOUBT is now witnessed by status-1 twins |
| esp_mesh_flush_upstream_packets | 9/15 partial (held) | 4/15 partial (held) | public body: level-0 arms need pre-init cases; 0x144/0x156 lost their witnesses |
| esp_mesh_nvs_operate | 15/29 partial (held) | 7/29 partial (held) | PROOF-esp_mesh_nvs_operate-op plus log/result twins |
| esp_mesh_ps_duty_cycle_get_process | 10/13 partial (held) | 9/13 partial (held) | PROOF-esp_mesh_ps_duty_cycle_get_process-args approved |
| mesh_get_subnet_nodes_list | 9/14 partial (held) | 5/14 partial (held) | PROOF-mesh_get_subnet_nodes_list-args approved and P-39 closed |
| mesh_get_tx_pending | 12/24 partial (held) | 6/24 partial (held) | class-L log proof (see below) |
| mesh_nwk_process_no_parent | 7/9 partial (held) | 5/9 partial (held) | class-L log proof |
| mesh_nwk_process_nvs_settings | 14/22 partial (held) | 14/22 partial (held) | class-L log proof plus PROOF-…-backoff |
| mesh_parse_conflict_roots_ie | 16/26 partial (held) | 14/26 partial (held) | PROOF-mesh_parse_conflict_roots_ie-nonnull approved |
| mesh_print_txQ_waiting | 8/10 partial (held) | 7/10 partial (held) | class-L log proof |
| mesh_ps_control_get_min_duty | 17/19 partial (held) | 16/19 partial (held) | duty-field writer census (debt) and class-L proof |
| mesh_send_process_flag | 12/16 partial (held) | 8/16 partial (held) | PROOF-mesh_send_process_flag-args approved |
| print_txupQ_pending | 6/16 partial (held) | **8/16 strong** | (done) |
| esp_mesh_lookup_route | 11/16 strong | **10/16 partial** | a0 non-NULL chain over its 10 call sites (debt) |
| esp_mesh_set_attempts | 11/12 partial (held) | 10/12 partial (held) | public body: level-0 arm 0xc needs a pre-init case (debt); 0x26 is now counted |
| mesh_nwk_process_ie_change | 34/37 partial | 34/37 partial | class-L log proof (0x33c) |

The g_log_level ruling took more from libmesh than the per-body fixes added. Before that change the
M-forks' regrades had nvs_settings at 16/22, ie_change at 35/37, and flush_upstream, tx_pending,
no_parent and print_txQ_waiting all strong-eligible.
- **The fix.** [libmesh/PROOF-class-L-log-level.md](libmesh/PROOF-class-L-log-level.md), for review,
  covers 306 machine-checked log-guard sites in 124 non-public bodies ([libmesh/classl-sites.json](libmesh/classl-sites.json)).
  If approved, 38 bodies have every one-way site proven. The coarser list
  [libmesh/log-level-sites.json](libmesh/log-level-sites.json) has 159 candidates.
- **Public bodies** (40 sites) stay debt: level 0 occurs before init with a NULL adapter, and
  pre-init cases would witness them.

## Proofs and notes for independent review

libsmartconfig/:
- PROOF-esp_smartconfig_stop_local-0x35c.md (cites review 32; already listed)
- PROOF-sc_set_key-nonnull.md
- PROOF-sc_add_bss-nonnull.md
- PROOF-sc_ieee80211_data_extract-domain.md
- PROOF-KISS-state-invariants.md
- PROOF-sc_recv_callback_broadcast-pure-callees.md

libmesh/:
- PROOF-esp_mesh_nvs_operate-op.md
- PROOF-mesh_get_subnet_nodes_list-args.md
- PROOF-mesh_parse_conflict_roots_ie-nonnull.md
- PROOF-mesh_send_process_flag-args.md
- PROOF-esp_mesh_ps_duty_cycle_get_process-args.md
- PROOF-mesh_nwk_process_nvs_settings-backoff.md
- PROOF-mesh_nwk_process_ie_change-senders.md
- G_LOG_LEVEL.md
- PROOF-class-L-log-level.md (306 sites, classl-sites.json, classl.py)
- WITHDRAWN-init-window.md

Per-fork notes: libmesh/NOTES-mesh-a.md, README-mb.md and README-mc.md.

## Review 74 (2026-12-22): approvals applied

[REVIEW-74.md](REVIEW-74.md) approved G_LOG_LEVEL.md, all six libsmartconfig proofs, and the libmesh
proofs for nvs_operate, parse_conflict_roots_ie, send_process_flag and ps_duty_cycle_get_process. It
rejected class L as first written: premise 2 was false, because ungated public wrappers reach
mesh_set_self_organized and mesh_set_router before init. It found the other 298 sites approvable with
changes. Applied here:

- **Class L restated.** Premise 2 is now the checked frontier (`libmesh/frontier-74.json`, with the gate
  on every public→internal edge).
  - The four ungated bodies are `pre_init_bodies` in `w5x_global_overrides.json`. The screen keeps
    level 0 and the NULL adapter in domain for them.
  - classl.py now excludes them and checks the HI20/LO12 base pairing: 267 sites checked, 31 assumed and
    stated as such.
- **Sites removed from class L.**
  - mesh_set_self_organized 0x80 and mesh_set_router 0xb4/0x13a are dropped. Pre-init twins (level 0,
    NULL adapter) now witness them.
  - mesh_set_router 0x16 and the four group sites rest on argument facts (`argument-fact-sites.json`),
    pending review, and are not listed infeasible.
- **No-caller bodies.** The five that review 74 named are already counted in the README's no-c3-caller
  column.
- **nvs_settings backoff.** The bound is approved. The twin at 10 was conditional, so twins now take
  1; 0x7e loses its only witness (14/22 → 13/22, debt).
- **ie_change senders.** Used only as a fail-closed screen. No site rests on it.
- **Smartconfig and ps_duty text fixes** are folded into the proofs.
- **`tools/infeasible_sites.json`.** 323 entries added, with reviewer "independent Claude reviewer
  (coordinator-run), infeasible-review-74, 2026-12-22": libsmartconfig 21, libmesh 9, class L 298;
  3 sites were already listed.

Ledger changes after `ledger_sync` on the regrade (617 of 662 accepted; the libmesh failures are the
known 43 plus esp_mesh_process_options, which is unreproduced):

| Key | Before | After | Hold lifted |
|---|---|---|---|
| `KISS_Get_sequ_data` | 45/53 partial | 45/53 strong | yes |
| `KISS_Deal_with_ht20` | 59/84 partial | 59/84 strong | yes |
| `sc_recv_callback_broadcast` | 43/55 partial | 43/55 strong | yes |
| `sc_set_key` | 1/4 partial | 1/4 strong | yes |
| `sc_ieee80211_data_extract` | 16/28 partial | 16/28 strong | yes |
| `sc_add_bss` | 3/6 partial | 3/6 strong | yes |
| `mesh_send_process_flag` | 8/16 partial | 8/16 strong | yes |
| `esp_mesh_insert_group_addr` | 6/13 partial | 7/13 partial |  |
| `esp_mesh_delete_group_addr` | 7/17 partial | 9/17 partial |  |
| `mesh_set_router` | 7/16 partial | 10/16 partial |  |
| `esp_mesh_lookup_route` | 10/16 partial | 10/16 strong, then held (coordinator) |  |
| `esp_mesh_nwk_redundant_route` | 4/14 partial | 4/14 strong |  |
| `mesh_print_txQ_waiting` | 7/10 partial | 7/10 strong | yes |
| `mesh_get_tx_pending` | 6/24 partial | 6/24 strong | yes |
| `mesh_xon_process_expired` | 8/15 partial | 8/15 strong |  |
| `mesh_nwk_process_nvs_settings` | 14/22 partial | 13/22 partial |  |
| `mesh_connect_to_candidate` | 5/17 partial | 5/17 strong |  |
| `mesh_nwk_process_ie_change` | 34/37 partial | 34/37 strong |  |

Eight more bodies have every one-way site proven but still hit unproven verify.py exemption sites (never executed or out-of-body), so `strength_audit` keeps them partial: esp_mesh_ap_list_clear_invalid, esp_mesh_check_multi_redundant_ack, esp_mesh_combine_multi_redundant_ack, esp_mesh_copy_mgmt_announce, esp_mesh_free_context, esp_mesh_get_root_addr, mesh_add_invalid_rc, mesh_add_option.

**Holds kept** (strong-eligible, but an audit "not checked" item is still open):
- sc_get_ssid_passwd: DOUBT arms 0x256, 0x398, 0x3ee and 0x6d6;
- esp_mesh_ps_duty_cycle_get_process: the duty-field writers;
- mesh_parse_conflict_roots_ie: s_mesh_roots_ie_life, 0xd0/0xdc;
- mesh_ps_control_get_min_duty: the duty-field writer census.

Holds also stay on bodies with unproven one-way sites: esp_mesh_flush_upstream_packets,
esp_mesh_nvs_operate, mesh_get_subnet_nodes_list (P-39), mesh_nwk_process_no_parent,
mesh_nwk_process_nvs_settings and esp_mesh_set_attempts.

## Review 76 (2026-12-22)

- **Approved.** Review 76 approved esp_mesh_insert_group_addr 0x1c and esp_mesh_delete_group_addr 0x24.
- **Approved on the coordinator's ruling.** 0xfe and 0xaa rest on the @param pointer-contract ruling:
  a pointer to N objects must point to N valid objects.
- **Recorded.** All four are in `tools/infeasible_sites.json` with reviewer "independent Claude reviewer
  (coordinator-run), infeasible-review-76, 2026-12-22".
- **Ledger effect.** esp_mesh_insert_group_addr goes from partial to strong at 7/13.
  esp_mesh_delete_group_addr stays partial: 0x108 is unproven.
- **Left to the P-39 lane.** mesh_set_router 0x16 (conditional on P-39; it is dominated by review 22's
  0xa) and mesh_get_subnet_nodes_list.
- **P-39 closed (p39-apply, 2026-12-22).** Review 76's follow-up approved `../libmesh-p39/PROOF-P39.md`.
  - mesh_set_router 0x16 (by dominance under 0xa), mesh_get_subnet_nodes_list 0x8, 0x66 and 0x96, and
    mesh_get_subnet_nodes_num 0x6 are in `tools/infeasible_sites.json` (reviewer "independent Claude
    reviewer (coordinator-run), infeasible-review-76, 2026-12-22").
  - Regrade of the seven affected keys (build host, the same pools and tables;
    `../libmesh-p39/regrade-apply.json`): branch counts unchanged.
  - mesh_get_subnet_nodes_list: hold lifted, partial -> strong at 5/14 (every one-way site proven).
  - mesh_get_subnet_nodes_num stays partial and held: 0x62 is one-way and unproven.
  - mesh_set_router stays partial and held: 0x13a and 0xb4 are one-way and unproven (pre-init twins), and
    its hold (unpublished mesh_cases pools) is not about these sites.
  - mesh_nwk_io_process: every one-way site is now proven, but its hold (unpublished, unscreened
    mesh_cases pools) is unrelated to P-39, so it stays partial.
