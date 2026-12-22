<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# BT domain screen (i): stub results (bt-audit-2, 2026-12-21)

The coordinator's ruling of 2026-12-21, "BT hook/value audit" (1), asks for a BT domain screen
modelled on libmesh's `targets._w5x_stub_domain`, applied to every case (generic, searched,
hand-written and world cases), with rejected cases labelled and `ledger_sync` applied honestly.
This is screen (i), stub results. Screens (ii), caller arguments, and (iii), the global-writer
census, are not built yet (below). Until all three are in, `strong` for libbtdm_app stays pending
(README).

## How it works

- **Result sets** (`tools/bt_stub_returns.py` → `oracle/rv32/btdm_stub_returns.json`).
  - Inputs: each wave53..57 stub name (3,592 of them). A named callback is that function. An
    `ip_`/`mod_`/`plf_slot_N` is the function the pinned archive's `r_*_funcs_ro` table holds at
    byte N, from its `R_RISCV_32` relocations.
  - `tools/stub_retsets.py` derives each result set over the pinned libbtdm_app.a members. A set is
    **exact** only if it is all constants with no marker: 556 callees.
  - 114 callees are held and left out of the table (held (private); see
    coordinator); they are never screened. The other 2922 are unconstrained, with the reason recorded: OS-adapter,
    coexistence and PHY slots; empty slots; functions the archive does not define; loads, indirect
    calls, entry values or external callees.
  - For ROM-bound callees the set is the archive copy's. That is the ledger unit; ROM equivalence
    is the separate debt.
- **Which callees each body meets** (`tools/bt_stub_callers.py` → `btdm_stub_callers.json`).
  - Most callees are reached through ROM tables, so the tool records the stubs that each body's
    tracked retail runs call, over all its cases, with the most calls in any one run.
  - 206 non-held bodies meet 258 body/callee pairs with an
    exact set (172 distinct callees). Held bodies are not in the tracked table and are not
    screened: held (private); see coordinator.
- **Conditions.** `targets.cases()` attaches one label_realize `stub` condition per such callee to
  every case not already labelled. It does this after the domain-override check, so case digests
  are unchanged. verify.py installs the path-sensitive realizer (review 45 R1, review 47 R-A/R-B)
  for these bodies, as for libmesh. A case is labelled only when the stub delivers a value outside
  the set **and the body uses it**. The labelled case's outcomes roll back (the edge snapshot now
  also covers conditional cases).
- **Twins** (the libmesh rule).
  - A case whose static stub words (its `ret_by_cb` script, else the family's RET_SLOT/RET_MAP
    word) include an out-of-set value gets up to 3 in-domain twins after every other case. Twin j
    answers each such callee with the j-th value of its set.
  - This applies only when every such callee is uncoupled (`tools/bt_stub_coupling.py` →
    `btdm_stub_coupling.json`, via `tools/mesh_stub_coupling.py --args-only`; 115
    twinnable, 32 of the 172 met) and called at most once
    in any run.
  - Twins carry the conditions too.
- All three tables, and label_realize.py, are hashed into the receipts' `oracle_files`.

## Result (all 1,515 bodies regraded on a build host; `screen-1.json`)

- 1488 accepted. 27 fail as "fixture lacks cases, mutant
  detection, or both outcomes": every case realizes a condition, so no in-domain case is left to
  grade them.
- `ledger_sync --without-evidence` was applied to the 138 non-held entries the screen
  changed that are not already `unreproduced` or `revoked`:
  - 81 go **strong → partial**;
  - 25 go **unverified** (prior coverage kept);
  - 222 counted sites are lost in total.
- 28 `unreproduced`/`revoked` entries also changed
  and were left alone. Held bodies changed: 0.
- One partial entry (`r_llm_is_dev_synced`, 4/5 → 5/5 through twins) was kept `partial`: no
  promotion while the screen is incomplete (12-21 BT strength ruling).
- Every changed entry has a dated `notes` line.

Typical case: an HCI wrapper branches on a status or boolean callee
(`r_llm_is_wl_accessible` ∈ {0, 1}). The generic and searched cases answer it with the shared
RET_SLOT pointer word (0x4258xx), and the callee is coupled (it calls other functions), so no twin
is made. The arm stays uncovered until a searched or hand case with real results reaches it.

| Body | Before | After | Sites lost |
|---|---|---|---:|
| `ble_ll_reset_rand_addr` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `coex_schm_btdm_callback` | 2/2 strong (candidate) | 0/2 partial | 2 |
| `esp_ble_adv_aa_setting` | None strong (candidate) | unverified (prior candidate) | — |
| `esp_ble_clear_all_rxerr_cnt` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `esp_ble_clear_rand_addr` | None strong (candidate) | unverified (prior candidate) | — |
| `esp_ble_internal_test_reset` | 1/1 strong (whole) | unverified (prior whole) | — |
| `esp_ble_rxerr_record_en` | None strong (candidate) | unverified (prior candidate) | — |
| `esp_ble_scan_aa_setting` | None strong (candidate) | unverified (prior candidate) | — |
| `hci_le_add_dev_to_rslv_list_cmd_handler` | 4/4 strong (whole) | 3/4 partial | 1 |
| `hci_le_clear_adv_sets_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_clear_wlst_cmd_handler` | 4/4 strong (candidate) | 0/4 partial | 4 |
| `hci_le_create_con_cancel_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_create_con_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_enc_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_enh_rx_test_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_enh_tx_test_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_generate_dhkey_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_ltk_req_neg_reply_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_ltk_req_reply_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rd_loc_rslv_addr_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rd_local_p256_public_key_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rd_max_adv_data_len_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rd_nb_supp_adv_sets_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rd_peer_rslv_addr_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rmv_adv_set_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_rx_test_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_adv_set_rand_addr_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_ext_adv_data_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_ext_adv_en_cmd_handler` | 2/2 strong (candidate) | 1/2 partial | 1 |
| `hci_le_set_per_adv_data_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_per_adv_en_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_per_adv_param_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_phy_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_scan_en_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_set_scan_param_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_start_enc_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_test_end_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_le_tx_test_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_set_ctrl_to_host_flow_ctrl_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_set_evt_mask_cmd_handler` | None strong (whole) | unverified (prior whole) | — |
| `hci_set_evt_mask_page_2_cmd_handler` | None strong (whole) | unverified (prior whole) | — |
| `hci_vendor_ble_clear_adv_cmd_handler` | None strong (candidate) | unverified (prior candidate) | — |
| `hci_vendor_ble_init_adv_flow_control_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_vendor_ble_qa_test_cmd_handler` | 4/4 strong (candidate) | 3/4 partial | 1 |
| `hci_vendor_ble_update_adv_report_flow_control_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `hci_vs_ble_qa_clear_rand_addr_cmd_handler` | None strong (candidate) | unverified (prior candidate) | — |
| `hci_vs_ble_qa_set_scan_aa_cmd_handler` | 0/1 partial (candidate) | unverified (prior candidate) | — |
| `hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler` | None strong (candidate) | unverified (prior candidate) | — |
| `hci_wr_auth_payl_to_cmd_handler` | 4/4 strong (candidate) | 3/4 partial | 1 |
| `ll_enc_req_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_enc_rsp_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_pause_enc_rsp_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_phy_rsp_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_ping_rsp_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_start_enc_req_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `ll_start_enc_rsp_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_auth_payl_nearly_to_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_auth_payl_real_to_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_encrypt_ind_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_op_encrypt_ind_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_op_le_ping_ind_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `llc_op_phy_upd_ind_handler` | 2/2 strong (candidate) | 1/2 partial | 1 |
| `llc_rem_llcp_rsp_to_handler` | None strong (candidate) | unverified (prior candidate) | — |
| `lld_adv_rep_ind_handler_hack` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `lld_peer_rpa_res` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `lld_peer_rpa_to_id` | 7/7 strong (candidate) | 6/7 partial | 1 |
| `lld_phy_upd_cfm_handler` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `lld_scan_end_ind_handler_hack` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `lld_wl_rpa_res` | 7/7 strong (candidate) | 5/7 partial | 2 |
| `llm_adv_reports_list_remove` | 7/7 strong (candidate) | 3/7 partial | 4 |
| `llm_scan_period_to_handler_hack` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_aes_cmac_start` | None strong (candidate) | unverified (prior candidate) | — |
| `r_aes_k1_continue` | 2/2 strong (candidate) | 0/2 partial | 2 |
| `r_aes_k3_continue` | 2/2 strong (candidate) | 0/2 partial | 2 |
| `r_aes_k4_continue` | 2/2 strong (candidate) | 0/2 partial | 2 |
| `r_ble_util_data_rx_buf_reset` | 2/2 strong (candidate) | 1/2 partial | 1 |
| `r_btdm_task_post_from_isr_hack` | 1/1 strong (whole) | unverified (prior whole) | — |
| `r_btdm_task_post_hack` | 1/1 strong (whole) | 0/1 partial | 1 |
| `r_btdm_vnd_offload_post` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_btdm_vnd_offload_post_from_isr` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_emi_init` | None strong (whole) | unverified (prior whole) | — |
| `r_flash_init` | 0/1 partial (candidate) | unverified (prior candidate) | — |
| `r_hci_init` | 2/2 strong (whole) | 0/2 partial | 2 |
| `r_hci_tl_init` | 1/1 strong (whole) | 0/1 partial | 1 |
| `r_hci_tl_send` | 2/2 strong (whole) | 1/2 partial | 1 |
| `r_ke_task_init` | None strong (whole) | unverified (prior whole) | — |
| `r_ke_task_schedule_hack` | 2/8 partial (whole) | unverified (prior whole) | — |
| `r_ke_timer_init` | None strong (whole) | unverified (prior whole) | — |
| `r_llc_hci_command_handler_pre` | 2/2 strong (whole) | 1/2 partial | 1 |
| `r_llc_llcp_pdu_handler_pre` | 2/2 strong (whole) | 0/2 partial | 2 |
| `r_llc_rem_con_upd_proc_continue_hack` | 15/15 strong (whole) | 14/15 partial | 1 |
| `r_lld_init_start_hack` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_llm_activity_free_get` | 3/3 strong (whole) | 1/3 partial | 2 |
| `r_llm_adv_set_release` | 9/9 strong (whole) | unverified (prior whole) | — |
| `r_llm_env_adv_dup_filt_init_eco` | 2/2 strong (candidate) | 1/2 partial | 1 |
| `r_nvds_browse_tag` | 0/3 partial (candidate) | unverified (prior candidate) | — |
| `r_nvds_erase` | None strong (candidate) | unverified (prior candidate) | — |
| `r_nvds_purge` | 0/3 partial (candidate) | unverified (prior candidate) | — |
| `r_nvds_read` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_nvds_write` | 1/1 strong (candidate) | 0/1 partial | 1 |
| `r_sch_alarm_clear` | 2/2 strong (candidate) | 1/2 partial | 1 |
| `r_sch_arb_remove` | 5/5 strong (whole) | 4/5 partial | 1 |
| `r_sch_plan_rem` | None strong (whole) | unverified (prior whole) | — |
| `r_sch_slice_fg_remove` | 3/3 strong (candidate) | 2/3 partial | 1 |
| `sdk_config_set_derived_opts` | None strong (whole) | unverified (prior whole) | — |

(The 32 partial entries that only lost sites are in `screen-1.json`.)

## Not done (screens (ii) and (iii))

**Update (bt-screen2, 2026-12-22).** Screens (ii) and (iii) are built and applied: `../screen-2/SCREEN-2.md`.

- **(ii) Caller arguments.** Most libbtdm_app bodies are entered from mask ROM or through
  `r_*_funcs_ro` tables, so `tools/mesh_caller_args.py`'s direct-call census would leave them
  unconstrained (`address_taken`). HCI handlers take any HCI parameter (BT ruling). A
  ROM-caller argument census is the open piece.
- **(iii) Globals.** Most globals these bodies read are ROM-bound (`r_*_funcs_p`, `p_llm_env`,
  `btdm_env_p`, ...), and ROM stores are outside `tools/mesh_global_writers.py`'s census. A
  CFG-based ROM writer census (bt-strength `romcfg.py`) is needed first.
- **Coupling is conservative.** A callee that calls anything outside the scanned `.text`
  sections counts as coupled, so most status callees get no twin. A ROM-aware coupling census, or
  searched cases constrained to real results, would restore arms that are in domain.
- **The counted-arms census** (`counted-arms.json`) predates this screen.


## Update, bt-audit-3 (2026-12-22): pair-level coupling, imported fixtures hashed, held holds

The coordinator's rulings of 2026-12-22 ("BT domain screen") change three things.

- **Coupling.** A twin is allowed only for a (body, callee) pair that the bt-slots ROM
  read/write-set census marks `uncoupled`. The census is
  `evidence/c3-snowball-08/libbtdm_app/slots/coupling.json` at bt-slots 9de5ad5a, with the
  printf ruling applied. It has 18 of 253 pairs uncoupled.
  - `tools/bt_stub_coupling.py` copies those pairs, with the census's commit and SHA-256, into
    `oracle/rv32/btdm_stub_coupling.json`.
  - The earlier `mesh_stub_coupling --args-only` list is retired. It allowed twins for callees
    that read state the case determines.
  - The in-loop rule still applies (no twin for a callee called more than once in a run).
  - Three uncoupled pairs are therefore still not twinned, because the callee is called 3, 4
    and 44 times in a run.
- **Fixture hashes.** verify.py's `oracle_files` now hashes every fixture module a body imports,
  transitively (`btdm_app_fixtures.paths`), for example `_llm_scan` and
  `f_hci_le_set_ext_adv_en_cmd_handler` as imported by other bodies. Before, only the body's own
  module was hashed.
- **Held bodies.** Screen (i) was run privately with the held callees included. 46 held
  bodies realize labels or lose every in-domain case. Each now carries `strength_hold`
  "pending domain check (held)"; 29 of them go strong →
  partial. No labels are tracked for them, and the case list stays private.

All 1,515 bodies were regraded. 26 non-held entries changed (`screen-1b.json`). Most lose
arms that the retired coupling list's twins had reached. Six `unverified` entries come back:
uncoupled census pairs now give them in-domain twins. One entry becomes `unverified`. Partial
entries that reach every site again stay partial until the screen is complete.

| Body | Before | After |
|---|---|---|
| `ble_txpwr_set` | 7/10 partial (candidate) | 5/10 partial (candidate) |
| `bt_rf_coex_hook_st_set` | 8/8 strong (whole) | 5/8 partial (whole) |
| `coex_schm_btdm_callback` | 0/2 partial (candidate) | 2/2 partial (candidate) |
| `esp_ble_adv_aa_setting` | —  (unverified) | — strong (candidate) |
| `esp_ble_clear_all_rxerr_cnt` | 0/1 partial (candidate) | 1/1 partial (candidate) |
| `esp_ble_clear_rand_addr` | —  (unverified) | — strong (candidate) |
| `esp_ble_rxerr_record_en` | —  (unverified) | — strong (candidate) |
| `f_hci_le_generate_dhkey_cmd_handler` | 2/2 strong (candidate) | 1/2 partial (candidate) |
| `hci_host_buf_size_cmd_handler` | — strong (candidate) | —  (unverified) |
| `hci_le_set_rslv_priv_addr_to_cmd_handler` | 2/2 strong (candidate) | 1/2 partial (candidate) |
| `lld_wl_search` | 4/4 strong (candidate) | 3/4 partial (candidate) |
| `llm_rpa_renew_timer_start` | 1/1 strong (candidate) | 0/1 partial (candidate) |
| `r_bt_bb_isr_hack` | 8/12 partial (candidate) | 11/12 partial (candidate) |
| `r_ke_task_init` | —  (unverified) | — strong (whole) |
| `r_ke_task_schedule_hack` | 2/8  (unverified) | 0/8 partial (whole) |
| `r_ke_timer_init` | —  (unverified) | — strong (whole) |
| `r_lld_adv_adv_data_update_hack` | 5/5 strong (candidate) | 4/5 partial (candidate) |
| `r_lld_adv_dynamic_pti_process` | 5/5 strong (candidate) | 2/5 partial (candidate) |
| `r_lld_adv_scan_rsp_data_update_hack` | 5/5 strong (candidate) | 4/5 partial (candidate) |
| `r_lld_conn_dynamic_pti_process_hack` | 19/19 strong (whole) | 1/19 partial (whole) |
| `r_lld_per_adv_dynamic_pti_process` | 7/15 partial (whole) | 1/15 partial (whole) |
| `r_lld_ral_search` | 4/4 strong (whole) | 3/4 partial (whole) |
| `r_llm_dev_list_search` | 4/4 strong (whole) | 3/4 partial (whole) |
| `r_llm_is_dev_synced` | 5/5 partial (whole) | 1/5 partial (whole) |
| `r_sch_arb_elt_cancel` | 11/11 strong (whole) | 6/11 partial (whole) |
| `rw_pre_main` | 0/6 partial (whole) | 3/6 partial (whole) |
