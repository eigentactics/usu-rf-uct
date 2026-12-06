# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL pointer arguments for the libmesh generic cases (wave50, wave51).

The libmesh catalog prototypes were corrected against retail on 2026-11-30
(evidence/libmesh-arity-01): registers retail reads that the catalog
dropped were added, and registers retail dereferences were retyped as pointers.
The generic cases pass a buffer for every pointer parameter, so a parameter that
used to be an integer (0..3, zero in several cases) lost its zero, and with it
one outcome of retail's own NULL check. NULL_ARGS lists, per body whose prototype
changed, the pointer parameters retail tests against zero (a beqz/bnez on the
entry register or a mv/addi copy of it: extern_arity_audit --catalog-retail's
"nullchecks"). Retail checks them, so NULL is a handled input there. A parameter
retail checks on one path but stores through unchecked on another faults retail
when NULL (evidence/libmesh-arity-01/null_faults.py) and is left out:
esp_mesh_forward_check_active a2 (sb at +0x26 when not awake).
esp_mesh_get_parent_bssid is left out too: wave50's own rule (from libmesh-layout-01)
already passes it NULL or a buffer.

The j-th listed parameter is NULL in the two generic cases NULL_CASES[j], one NULL
per case, so a check reached only after an earlier pointer passed its own check also
sees both outcomes. Each of the first three pairs holds one case with idx & 3 == 3 and one
without:
the base cases write g_log_level = idx & 3, and retail's NULL paths log only above
level 2 (bgeu at 0x14 in esp_mesh_set_router and its siblings), as the old integer
arguments (zero in cases 0, 3, 7 and 11) did.
"""

NULL_CASES = ((0, 3), (4, 7), (8, 11), (1, 10))

# Per-body case pairs where the default ones put a NULL only in cases whose other inputs
# already decide the outcome, so a retail check main's integer arguments did exercise lost
# a mutant kill (libmesh-arity-01, before/after sweeps):
# - esp_mesh_scan_done, mesh_nwk_check_conflict_roots and mesh_add_invalid_rc log a NULL
#   argument only when g_log_level > 2; levels 0 and 3 (cases 0/3, 4/7) leave `> 2` and
#   `>= 2` alike, so the NULL cases sit at levels 2 and 3;
# - _mesh_check_roots_gone returns 2 in cases 4 and 7 whatever len_addr is (case 4's
#   conflict-root state, case 7's type 3), so len_addr is NULL in case 5 (type 1) instead.
NULL_CASES_BY_BODY = {
    '_mesh_check_roots_gone': ((0, 3), (5, 7)),
    'esp_mesh_scan_done': ((2, 3), (6, 7)),
    # a1 is the caller's optional address list; keep its NULL path at log level 2.
    'esp_mesh_remove_nonassociated_children': ((2, 3),),
    'mesh_nwk_check_conflict_roots': ((2, 3), (6, 7)),
    'mesh_add_invalid_rc': ((2, 3),),
    # libmesh-ints-01: a1 NULL where a0 (checked first) is nonzero; a3 NULL also at log level 3.
    'esp_mesh_parse_ext_assoc_ie': ((1, 5),),
    'mesh_nwk_process_yield_roots_monitor': ((0, 3), (4, 7), (8, 11), (1, 11)),
}

NULL_ARGS = {
    '_mesh_check_roots_gone': (0, 1),
    '_mesh_check_window_open_expire': (1,),
    '_mesh_find_root_competitor': (1, 2, 4),
    '_mesh_roots_process_fixed.part.0': (0,),
    '_mesh_roots_process_gone': (1,),
    '_mesh_roots_process_stop': (0,),
    '_mesh_timer_process_fixed': (0,),
    '_mesh_timer_process_gone': (0,),
    '_mesh_timer_process_yield': (0,),
    'esp_mesh_ap_enqueue': (0, 1),
    'esp_mesh_ap_list_clear': (0,),
    'esp_mesh_ap_list_clear_expire': (0, 1),
    'esp_mesh_ap_list_clear_invalid': (0, 1),
    'esp_mesh_ap_list_find': (0, 1),
    'esp_mesh_ap_list_find_expire': (0, 1),
    'esp_mesh_ap_list_find_invalid': (1, 2),
    'esp_mesh_check_vnd_ie': (0, 1),
    'esp_mesh_copy_mgmt_announce': (0, 1, 2),
    'esp_mesh_create_mbox': (0,),
    'esp_mesh_delete_group_addr': (0, 1),
    'esp_mesh_delete_group_id': (0,),
    'esp_mesh_decrypt_vnd_ie': (2, 3),
    'esp_mesh_discard_context': (0,),
    'esp_mesh_encrypt_vnd_ie': (2, 3),
    'esp_mesh_force_txupQ_pending': (0,),
    'esp_mesh_free_context': (0,),
    'esp_mesh_free_mbox': (0,),
    'esp_mesh_get_attempts': (0,),
    'esp_mesh_get_child_idx': (0,),
    'esp_mesh_get_config': (0,),
    'esp_mesh_get_conflict_root_state': (0, 1, 3),
    'esp_mesh_get_id': (0,),
    'esp_mesh_get_ie_crypto_key': (0,),
    'esp_mesh_get_optlen': (0,),
    'esp_mesh_get_root_addr': (0,),
    'esp_mesh_get_router': (0,),
    'esp_mesh_get_subnet_nodes_list': (0, 1),
    'esp_mesh_get_subnet_nodes_num': (0,),
    'esp_mesh_get_switch_parent_paras': (0,),
    'esp_mesh_insert_child': (1,),
    'esp_mesh_lookup_route': (0, 1, 2),
    'esp_mesh_lookup_sub_route': (0,),
    'esp_mesh_map_reject_connection': (0, 1),
    'esp_mesh_match_self': (0,),
    'esp_mesh_mcast_cover_node': (0, 2),
    'esp_mesh_monitor_parent_candidate_ie': (0, 1),
    'esp_mesh_monitor_vote_candidate_rssi': (0, 1),
    'esp_mesh_nwk_redundant_route': (0,),
    'esp_mesh_operation_rxseqno': (1, 2, 3, 4),
    'esp_mesh_pack_multi_routing_table': (1, 2),
    'esp_mesh_parse_beacon': (1,),
    'esp_mesh_parse_conflict_assoc_ie': (0,),
    'esp_mesh_parse_conflict_roots_ie': (0, 1, 2),
    'esp_mesh_ps_get_duties': (0,),
    'esp_mesh_push_to_ack_state_queue': (0,),
    'esp_mesh_push_to_nwk_queue': (0,),
    'esp_mesh_push_to_rx_queue': (0,),
    'esp_mesh_push_to_wnd_queue': (0,),
    'esp_mesh_push_to_xmit_state_queue': (0,),
    'esp_mesh_recv': (0, 1),
    'esp_mesh_recv_toDS': (0, 1, 2),
    'esp_mesh_refresh_routing_table': (0,),
    'esp_mesh_remove_child': (1,),
    'esp_mesh_remove_children': (1,),
    'esp_mesh_remove_nonassociated_children': (1,),
    'esp_mesh_scan_done': (0, 1),
    'esp_mesh_send': (0, 1, 3),
    'esp_mesh_send_block_event': (0,),
    'esp_mesh_send_block_start': (2,),
    'esp_mesh_send_mgmt': (0, 2),
    'esp_mesh_send_rmv_announcement': (1,),
    'esp_mesh_send_rtable_ack': (1,),
    'esp_mesh_send_rtable_request': (0,),
    'esp_mesh_send_xon': (0,),
    'esp_mesh_set_ap_password': (0,),
    'esp_mesh_set_attempts': (0,),
    'esp_mesh_set_config': (0,),
    'esp_mesh_set_group_id': (0,),
    'esp_mesh_set_ie_crypto_key': (0,),
    'esp_mesh_set_parent': (0,),
    'esp_mesh_set_router': (0,),
    'esp_mesh_set_switch_parent_paras': (0,),
    'esp_mesh_txupQ_pending': (0,),
    'esp_mesh_txupQ_pending_get_cidx': (0,),
    'esp_mesh_txupQ_pending_get_xonseq': (1,),
    'esp_mesh_txupQ_pending_insert_child': (0,),
    'esp_mesh_update_conflict_root': (0,),
    'esp_mesh_waive_root': (0,),
    'esp_mesh_wifi_recv_cb': (1,),
    'ieee80211_add_mesh_assoc_ie': (0, 1),
    'ieee80211_add_mesh_duty_signaling': (0, 4),
    'ieee80211_add_mesh_ext_assoc_ie': (0, 1),
    'ieee80211_add_mesh_roots_ie': (0, 1),
    'ieee80211_add_mesh_ssid_ie': (0, 1, 2),
    'ieee80211_init_mesh_assoc_ie': (0, 1),
    'ieee80211_is_mesh_roots_announce': (0,),
    'ieee80211_is_mesh_roots_fixed': (0,),
    'ieee80211_is_mesh_roots_gone': (0,),
    'ieee80211_is_mesh_roots_valid': (1,),
    'ieee80211_is_mesh_roots_yield': (0,),
    'mesh_add_invalid_rc': (1,),
    'mesh_check_conflict_beacon': (0,),
    'mesh_check_last_rcandidate': (0,),
    'mesh_check_rc_expire': (1, 2),
    'mesh_get_tx_pending': (0,),
    'mesh_is_new_found_conflict_root': (0, 1),
    'mesh_is_new_root_found': (1, 2),
    'mesh_malloc_rmv_announcement': (0,),
    'mesh_node_process_healing': (2,),
    'mesh_nwk_check_conflict_roots': (1, 2),
    'mesh_nwk_check_no_parent_found': (2,),
    'mesh_nwk_duty_process_remaining': (1,),
    'mesh_nwk_find_conflict_roots': (0, 1),
    'mesh_nwk_io_process': (0,),
    'mesh_nwk_process_reselect': (2,),
    'mesh_nwk_process_yield_roots_announce': (0, 1, 2),
    'mesh_pack_rmv_announcement': (1,),
    'mesh_parse_option': (0, 2),
    'mesh_parse_ps_entire_rule': (2,),
    'mesh_process_mgmt_announce': (0, 1),
    'mesh_process_mgmt_routing_table': (0, 1),
    'mesh_process_root_candidate': (1, 2),
    'mesh_process_roots_ie': (2, 3),
    'mesh_process_roots_ie_ttl': (1,),
    'mesh_ps_set_new_duty': (1,),
    'mesh_recv': (1, 4),
    'mesh_recv_add_option': (0, 1),
    'mesh_recv_process_flag': (0, 1),
    'mesh_root_process_connect': (0, 1),
    'mesh_root_process_disconnect': (2,),
    'mesh_root_process_roots_ie': (1,),
    'mesh_select_is_better_parent': (1, 2),
    'mesh_select_parent': (0, 1, 2),
    'mesh_select_parent_try_rssi': (0, 1, 3),
    'mesh_select_set_ignore': (0, 1, 2),
    'mesh_send_process_flag': (0,),
    'mesh_set_id': (0,),
    'mesh_set_io_process': (0,),
    'mesh_set_parent': (0, 1),
    'mesh_set_parent_candidate': (0, 1, 2),
    'mesh_set_router': (0,),
    'mesh_waive_root': (1,),
    'mesh_xon_deliver_packet': (0,),
    'mesh_xon_process_disconnected': (0, 1, 2),
}


# libmesh-ints-01: the deferred libmesh-arity-01 bodies, once their retail prototypes
# applied (integer a1/a3 now vary, so the old integer zero no longer stands in for NULL).
NULL_ARGS.update({
    'esp_mesh_get_group_list': (0,),
    'esp_mesh_parse_ext_assoc_ie': (1,),
    'esp_mesh_parse_ps_ie': (1, 2, 3),
    'esp_mesh_scan_done_get_channel': (1, 2),
    'ieee80211_add_mesh_ps_ie': (1, 2),
    'ieee80211_mesh_quick_get': (0, 2),
    'ieee80211_mesh_quick_set': (0, 2),
    'mesh_add_option': (0, 2),
    'mesh_coding_ie_key': (0, 1),
    'mesh_nwk_process_yield_roots_monitor': (0, 1, 2, 3),
    'scan_result_print': (1,),
})


def apply(name, idx_c, raw_list):
    """Set the NULL argument of generic case IDX_C of NAME in RAW_LIST (in place)."""
    pairs = NULL_CASES_BY_BODY.get(name, NULL_CASES)
    for j, pos in enumerate(NULL_ARGS.get(name, ())):
        if idx_c in pairs[j % len(pairs)]:
            raw_list[pos] = 0


# Bodies whose new pointer arguments point at structs with pointer fields: with the
# generic buffer contents (small integers in each word) retail loads through 1..3 and
# faults, which the verifier treats as a fixture failure. Their argument buffers 0..3
# get wave51's existing pointer fill (the first 128 bytes hold bufs[5], whose words
# point at bufs[3]), as wave51 already does for buffers 0 and 1 of its PTR bodies.
PTR_FILL = frozenset({
    'mesh_select_is_better_parent',
    'scan_result_print',  # libmesh-ints-01: reads a pointer at a1+92 (mesh_parent.o +0x76)
})


def fill(name, idx_c, bi2, ba, bufs):
    """Argument buffer BI2 of generic case IDX_C, with any opt-in pointer-field fill."""
    if name not in PTR_FILL or bi2 > 3:
        return ba
    from struct import pack
    # scan_result_print's retail callers pass a zeroed 108-byte local scan record to
    # esp_wifi_scan_sort_get_cur_ap_record, then pass that record here.  The callee may
    # leave its mesh-IE pointer at record+92 NULL.  Cases 4/7 exercise that in-domain
    # state with log levels 0/3.  Only buffers 0/1 are ever record arguments needing a
    # valid field in the generic and stored cases; buffer 3 is the IE reached from the
    # stored cases and must retain their byte pattern (including the +0x1c6 outcome).
    if name == 'scan_result_print' and bi2 > 1:
        return ba
    ba = bytearray(0x160)
    for k in range(0, 128, 4):
        ba[k:k + 4] = pack("<I", bufs[5])
    if name == 'scan_result_print' and bi2 == 0 and idx_c in (2, 4, 7):
        ba[92:96] = bytes(4)
    return ba
