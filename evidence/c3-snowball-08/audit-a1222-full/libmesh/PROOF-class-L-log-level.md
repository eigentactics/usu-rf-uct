<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Class L: libmesh log-level guards in bodies reached only through an init gate

Author: a1222-scmesh, 2026-12-22. This is revised after
[review 74](../REVIEW-74.md), which rejected the first version (306 sites): its premise 2 was false for
two bodies. Changes (a) to (e) of that review are applied here. Archive: the pinned C3 `libmesh.a`;
offsets are from each named function.

## Claim

There are 298 sites in 120 bodies, listed in `classl-sites.json`. At each site, the outcome named
`infeasible` never happens in domain.

## Argument

1. **The value is 3 after init.** After `esp_wifi_init` returns, `g_log_level` is 3 in a default
   build, and nothing stores it again. Before the first `esp_wifi_init` it is 0.
   [G_LOG_LEVEL.md](G_LOG_LEVEL.md) gives this; review 74 A1 approved it (review 70 likewise).
2. **Every app-callable path to these bodies passes an init gate.** This is a checked property, not an
   assumption:
   - **The frontier.** [frontier-74.json](frontier-74.json) lists every edge from an app-callable
     libmesh function (all 85 are in public headers) into the backward closure of the class-L bodies.
     There are 51 edges, over the relocation graph of all 17 pinned archives: CALL plus every non-branch
     relocation.
   - **The gate on each edge:**
     - `g_is_mesh_inited`: set_config, set_id, set_type, set_parent, set_ie_crypto_*, start, stop,
       recv, recv_toDS;
     - `g_is_mesh_started`: send, get_subnet_nodes_*, ps_get_duties, get_tx_pending,
       print_txQ_waiting;
     - `g_mesh_is_root`: switch_channel, waive_root;
     - `esp_mesh_init`: it faults before init at +0x56 ([P-abort-PMP]).
   - **Why the gates hold.** `g_is_mesh_inited` and `g_is_mesh_started` become nonzero only through
     esp_mesh_init and esp_mesh_start, which need the adapter (review 40 item 5).
   - **Ungated edges.** Four edges have no gate: esp_mesh_set_self_organized → mesh_set_self_organized,
     esp_mesh_set_router → mesh_set_router, esp_mesh_set_group_id → esp_mesh_insert_group_addr, and
     esp_mesh_delete_group_id → esp_mesh_delete_group_addr. Those four bodies are
     `w5x_global_overrides.json` `pre_init_bodies`. The screen keeps level 0 and the NULL adapter in
     domain for them, and classl.py excludes them. The coordinator ruled on 2026-12-22 that
     set_router's @attention is not a precondition.
   - **Closure.** The forward closure of the four bodies reaches no class-L body. No other archive
     calls into the closure, and the ESP-IDF sources name none of its functions (review 74). Timer
     callbacks and task mains are armed only by init or start.

   Hence every call to a listed body is entered after an `esp_wifi_init` has completed, so it reads 3.
3. **The site tests the loaded value against a constant.** For each listed site, `classl.py` checks
   the following:
   - one operand of the conditional branch is defined, in the same basic block, by an `lw` carrying
     `R_RISCV_LO12_I g_log_level`;
   - the other operand is a `li` constant or `zero`;
   - no label (local `.L` symbol or branch/jump target), branch, jump or call lies between either
     definition and the site, the site included;
   - nothing else writes either register.

   The base pairing: for 267 sites the tool traces the `lw`'s base register to a
   an upper-address load carrying R_RISCV_HI20 g_log_level in the same block (`hi_pairing` "checked"). For the other 31 the
   `lui` sits in an earlier block (a callee-saved register, or a5 across a branch), and the standard
   HI20/LO12 pairing is assumed. Review 74 traced the only suspicious one, mesh_nwk_task_main 0x2f06,
   by hand: `.L3326` is reached only after the upper-address load of g_log_level into a5 at 0x2de8.

   With the value 3, the branch outcome is fixed: `feasible` is that outcome and `infeasible` the
   other. Review 74 reproduced the site set independently (`mycheck.py`), checked a hand sample of 30
   and rejected 8 planted mutants.
4. **Consistent with the regrade.** At every listed site, the in-domain cases of this branch's
   regrade reach only `feasible`. All 298 sites are one-way.

## Sites outside class L

- **Dropped; now in-domain arms with pre-init twins.** mesh_set_self_organized 0x80 and mesh_set_router
  0xb4 and 0x13a. Their twins hold level 0 and a NULL adapter (`domain_overrides.json`).
- **Argument facts, for review** (`argument-fact-sites.json`):
  - **mesh_set_router 0x16 (a0 NULL).** Dominated by the approved review-22 site 0xa: 0x16 lies only in
    0xa's a0 == NULL arm. mesh_set_router has two references, both calls: esp_mesh_set_router +0x7e
    (after its own NULL return at +0x8) and mesh_nwk_io_process `.L168` (subtype 9). The only producer
    of subtype 9 is esp_mesh_set_router +0xa0..+0xa6, which stores the same checked argument; that rests
    on P-39, approved in review 76's follow-up (`../../libmesh-p39/PROOF-P39.md`). Approved (review 76
    1a, by dominance).
  - **esp_mesh_insert_group_addr 0x1c and 0xfe, esp_mesh_delete_group_addr 0x24 and 0xaa (NULL
    arguments).** The wrappers pass a0 = `&.LANCHOR45` (the group table) and a1 = addr + 6·i, with addr
    checked non-NULL; an array that wraps through 0 is not an object.

## Effect if approved

The libmesh bodies (36) whose one-way sites would then all be proven:
esp_mesh_ap_list_clear_invalid, esp_mesh_channel_enable_jp, esp_mesh_check_multi_redundant_ack, esp_mesh_combine_multi_redundant_ack, esp_mesh_copy_mgmt_announce, esp_mesh_create_mbox, esp_mesh_free_context, esp_mesh_free_mbox, esp_mesh_get_optlen, esp_mesh_get_root_addr, esp_mesh_lookup_route, esp_mesh_nwk_redundant_route, esp_mesh_remove_children, esp_mesh_send_rtable_request, esp_mesh_set_non_mesh_connections, esp_mesh_set_parent_candidate_config, mesh_add_invalid_rc, mesh_add_option, mesh_connect_to_candidate, mesh_flush_upstream_packets, mesh_get_tx_pending, mesh_nwk_check_layer, mesh_nwk_check_no_parent_found, mesh_nwk_io_process, mesh_nwk_process_ie_change, mesh_nwk_remove_conflict_roots, mesh_print_txQ_waiting, mesh_ps_control_get_min_duty, mesh_scan_done_process_weak, mesh_send_roots_fixed, mesh_send_roots_gone, mesh_send_roots_stop, mesh_set_id, mesh_topo_get_ttl, mesh_update_current_parent, mesh_xon_process_expired.

Three of them have no caller in any archive or in ESP-IDF, and are counted in the README's
no-c3-caller column (c3_dispositions): esp_mesh_ap_list_clear_invalid, esp_mesh_get_root_addr, mesh_flush_upstream_packets. So are esp_mesh_select_parent_limit_layer2_cap
and mesh_select_parent_try_layer, which have class-L sites but other unproven sites. Held entries stay
partial until their holds are lifted.

## Not covered

- **Bodies an app can call directly, and the four `pre_init_bodies`.** Their level-0 arms are reachable
  before init.
- **Guards the block-local check does not establish.** For example, the level is loaded in another
  block or reaches the site past a label.

## Regenerating

    python3 classl.py $IDF_PATH/components/esp_wifi/lib/esp32c3/libmesh.a oracle/rv32/w5x_caller_args.json \
        CASE_EDGES_DIR REGRESS_REPORT.json OUT.json oracle/rv32/w5x_global_overrides.json
