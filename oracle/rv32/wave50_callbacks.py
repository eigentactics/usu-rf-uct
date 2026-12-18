# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 50/51 callback stubs and data layout for libmesh.a (560 functions across 14 code members)."""
import struct
from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2B000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['_mesh_check_roots_gone', '_mesh_check_window_close_expire', '_mesh_check_window_open_expire', '_mesh_find_root_competitor', '_mesh_remove_gone', '_mesh_reset_window_open_time', '_mesh_roots_num_reach_max', '_mesh_roots_process_announce', '_mesh_roots_process_conflict_table', '_mesh_roots_process_fixed', '_mesh_roots_process_fixed.part.0', '_mesh_roots_process_gone', '_mesh_roots_process_stop', '_mesh_roots_process_yield', '_mesh_set_flag_roots_found', '_mesh_timer_process_announce', '_mesh_timer_process_conflict_root', '_mesh_timer_process_fixed', '_mesh_timer_process_gone', '_mesh_timer_process_yield', '_print_roots_count', '_wifi_vnd_ext_mesh_roots_free', '_wifi_vnd_ext_mesh_roots_free.part.0', '_wifi_vnd_ext_mesh_roots_malloc', 'candidate_monitor_timer_start', 'candidate_monitor_timer_stop', 'discnx_reason_id2str', 'dutytype2str', 'esp_mesh_add_conflict_root', 'esp_mesh_ap_enqueue', 'esp_mesh_ap_list_clear', 'esp_mesh_ap_list_clear_expire', 'esp_mesh_ap_list_clear_invalid', 'esp_mesh_ap_list_find', 'esp_mesh_ap_list_find_expire', 'esp_mesh_ap_list_find_invalid', 'esp_mesh_ap_list_update_invalid', 'esp_mesh_available_txupQ_num', 'esp_mesh_best_effort_tx', 'esp_mesh_channel_enable_jp', 'esp_mesh_check_multi_redundant_ack', 'esp_mesh_check_nonassociated_children', 'esp_mesh_check_vnd_ie', 'esp_mesh_clear_parent', 'esp_mesh_clear_parent.constprop.0.isra.0', 'esp_mesh_clear_parent.part.0', 'esp_mesh_combine_multi_redundant_ack', 'esp_mesh_compute_my_votes', 'esp_mesh_compute_votes', 'esp_mesh_conn_deinit', 'esp_mesh_conn_init', 'esp_mesh_connect', 'esp_mesh_copy_mgmt_announce', 'esp_mesh_create_context', 'esp_mesh_create_mbox', 'esp_mesh_decrypt_vnd_ie', 'esp_mesh_deinit', 'esp_mesh_delete_group_addr', 'esp_mesh_delete_group_id', 'esp_mesh_delete_sub_children', 'esp_mesh_delivery_toDS', 'esp_mesh_delivery_toSelf', 'esp_mesh_disable_ps', 'esp_mesh_discard_context', 'esp_mesh_disconnect', 'esp_mesh_enable_ps', 'esp_mesh_encrypt_vnd_ie', 'esp_mesh_find_conflict_root', 'esp_mesh_fix_root', 'esp_mesh_flush_scan_result', 'esp_mesh_flush_tcpip_queue', 'esp_mesh_flush_upstream_packets', 'esp_mesh_force_txupQ_pending', 'esp_mesh_forward_check_active', 'esp_mesh_forward_packet', 'esp_mesh_free_context', 'esp_mesh_free_mbox', 'esp_mesh_get_announce_interval', 'esp_mesh_get_ap_authmode', 'esp_mesh_get_ap_connections', 'esp_mesh_get_attempts', 'esp_mesh_get_beacon_interval', 'esp_mesh_get_capacity_num', 'esp_mesh_get_child_idx', 'esp_mesh_get_child_idx_lock', 'esp_mesh_get_child_num', 'esp_mesh_get_config', 'esp_mesh_get_conflict_root_state', 'esp_mesh_get_group_list', 'esp_mesh_get_group_num', 'esp_mesh_get_id', 'esp_mesh_get_ie_crypto_key', 'esp_mesh_get_layer', 'esp_mesh_get_max_layer', 'esp_mesh_get_non_mesh_connections', 'esp_mesh_get_optlen', 'esp_mesh_get_parent_bssid', 'esp_mesh_get_passive_scan_time', 'esp_mesh_get_root_addr', 'esp_mesh_get_root_healing_delay', 'esp_mesh_get_router', 'esp_mesh_get_routing_table', 'esp_mesh_get_routing_table_size', 'esp_mesh_get_rssi_threshold', 'esp_mesh_get_rx_pending', 'esp_mesh_get_self_organized', 'esp_mesh_get_sub_capacity', 'esp_mesh_get_subnet_nodes_list', 'esp_mesh_get_subnet_nodes_num', 'esp_mesh_get_switch_parent_paras', 'esp_mesh_get_topology', 'esp_mesh_get_total_children_num', 'esp_mesh_get_total_node_num', 'esp_mesh_get_tx_pending', 'esp_mesh_get_type', 'esp_mesh_get_vnd_ext_assoc_len', 'esp_mesh_get_vnd_roots_len', 'esp_mesh_get_vnd_ssid_len', 'esp_mesh_get_vote_percentage', 'esp_mesh_get_xon_qsize', 'esp_mesh_ie_init', 'esp_mesh_ie_monitor', 'esp_mesh_ie_update_capacity', 'esp_mesh_ie_update_rssi', 'esp_mesh_init', 'esp_mesh_insert_child', 'esp_mesh_insert_group_addr', 'esp_mesh_io_sem_signal', 'esp_mesh_io_sem_wait', 'esp_mesh_is_device_active', 'esp_mesh_is_my_group', 'esp_mesh_is_my_ie_encrypted', 'esp_mesh_is_nwk_inited', 'esp_mesh_is_nwk_running', 'esp_mesh_is_ps_enabled', 'esp_mesh_is_root', 'esp_mesh_is_root_fixed', 'esp_mesh_is_rt_change_debug', 'esp_mesh_is_same_router', 'esp_mesh_is_scan_allowed', 'esp_mesh_is_start_pm_now', 'esp_mesh_is_switch_parent', 'esp_mesh_look_for_network', 'esp_mesh_lookup_route', 'esp_mesh_lookup_sub_route', 'esp_mesh_map_change_beacon_interval', 'esp_mesh_map_probe_response', 'esp_mesh_map_reject_connection', 'esp_mesh_map_stop_beacon', 'esp_mesh_match_self', 'esp_mesh_mcast_cover_node', 'esp_mesh_monitor_nonassociated_children', 'esp_mesh_monitor_parent_candidate_ie', 'esp_mesh_monitor_parent_ie', 'esp_mesh_monitor_vote_candidate_rssi', 'esp_mesh_nvs_deinit', 'esp_mesh_nvs_init', 'esp_mesh_nvs_operate', 'esp_mesh_nvs_set_assoc', 'esp_mesh_nvs_set_layer', 'esp_mesh_nwk_redundant_route', 'esp_mesh_nwk_task_deinit', 'esp_mesh_nwk_task_init', 'esp_mesh_operation_rxseqno', 'esp_mesh_pack_multi_routing_table', 'esp_mesh_pack_rmv_announcement', 'esp_mesh_parent_reselect', 'esp_mesh_parent_select', 'esp_mesh_parse_beacon', 'esp_mesh_parse_conflict_assoc_ie', 'esp_mesh_parse_conflict_roots_ie', 'esp_mesh_parse_ext_assoc_ie', 'esp_mesh_parse_ps_ie', 'esp_mesh_pm_go_to_sleep', 'esp_mesh_pm_go_to_wake', 'esp_mesh_pm_rx_beacon_process', 'esp_mesh_pm_tbtt_timeout_process', 'esp_mesh_pm_tx_data_process', 'esp_mesh_pm_tx_null_process', 'esp_mesh_post_toDS_state', 'esp_mesh_print_route_table', 'esp_mesh_print_rxQ_waiting', 'esp_mesh_print_scan_result', 'esp_mesh_print_txQ_waiting', 'esp_mesh_process_bcast', 'esp_mesh_process_mcast', 'esp_mesh_process_options', 'esp_mesh_process_ps_awake', 'esp_mesh_process_ps_type', 'esp_mesh_process_redundant_subchildren', 'esp_mesh_process_txupQ_pending', 'esp_mesh_process_ucast', 'esp_mesh_ps_control_check_awake', 'esp_mesh_ps_duty_cycle_get_process', 'esp_mesh_ps_duty_cycle_set_process', 'esp_mesh_ps_duty_ext_get_process', 'esp_mesh_ps_get_duties', 'esp_mesh_push_to_ack_state_queue', 'esp_mesh_push_to_myself_queue', 'esp_mesh_push_to_nwk_queue', 'esp_mesh_push_to_ps_tx_queue', 'esp_mesh_push_to_rx_queue', 'esp_mesh_push_to_tcpip_queue', 'esp_mesh_push_to_tx_queue', 'esp_mesh_push_to_wnd_queue', 'esp_mesh_push_to_xmit_state_queue', 'esp_mesh_quick_funcs_deinit', 'esp_mesh_quick_funcs_init', 'esp_mesh_recv', 'esp_mesh_recv_release', 'esp_mesh_recv_toDS', 'esp_mesh_recv_xon', 'esp_mesh_refresh_routing_table', 'esp_mesh_remove_child', 'esp_mesh_remove_children', 'esp_mesh_remove_conflict_root', 'esp_mesh_remove_nonassociated_children', 'esp_mesh_revote_root', 'esp_mesh_root_process_duty_duration_expire', 'esp_mesh_route_deinit', 'esp_mesh_route_init', 'esp_mesh_rt_change_debug', 'esp_mesh_rx_task_deinit', 'esp_mesh_rx_task_init', 'esp_mesh_scan_done', 'esp_mesh_scan_done_get_channel', 'esp_mesh_scan_done_vote', 'esp_mesh_send', 'esp_mesh_send_add_announcement', 'esp_mesh_send_block_deinit', 'esp_mesh_send_block_event', 'esp_mesh_send_block_init', 'esp_mesh_send_block_start', 'esp_mesh_send_block_time', 'esp_mesh_send_mgmt', 'esp_mesh_send_rmv_announcement', 'esp_mesh_send_root_switch', 'esp_mesh_send_rtable_ack', 'esp_mesh_send_rtable_request', 'esp_mesh_send_sem_signal', 'esp_mesh_send_sem_wait', 'esp_mesh_send_stop_vote', 'esp_mesh_send_xon', 'esp_mesh_set_announce_interval', 'esp_mesh_set_ap_authmode', 'esp_mesh_set_ap_connections', 'esp_mesh_set_ap_password', 'esp_mesh_set_attempts', 'esp_mesh_set_beacon_interval', 'esp_mesh_set_capacity_num', 'esp_mesh_set_config', 'esp_mesh_set_group_id', 'esp_mesh_set_id', 'esp_mesh_set_ie', 'esp_mesh_set_ie.constprop.0.isra.0', 'esp_mesh_set_ie_crypto_funcs', 'esp_mesh_set_ie_crypto_key', 'esp_mesh_set_max_layer', 'esp_mesh_set_non_mesh_connections', 'esp_mesh_set_parent', 'esp_mesh_set_parent_candidate_config', 'esp_mesh_set_passive_scan_time', 'esp_mesh_set_root_healing_delay', 'esp_mesh_set_router', 'esp_mesh_set_rssi_threshold', 'esp_mesh_set_self_organized', 'esp_mesh_set_switch_parent_paras', 'esp_mesh_set_topology', 'esp_mesh_set_type', 'esp_mesh_set_vote_percentage', 'esp_mesh_set_xon_qsize', 'esp_mesh_sta_connect', 'esp_mesh_sta_disconnect', 'esp_mesh_sta_monitor_rssi', 'esp_mesh_start', 'esp_mesh_stop', 'esp_mesh_stop_parent_reconnection', 'esp_mesh_switch_channel', 'esp_mesh_sync_interface_tsf', 'esp_mesh_tx_task_deinit', 'esp_mesh_tx_task_init', 'esp_mesh_tx_tid_flush', 'esp_mesh_txupQ_pending', 'esp_mesh_txupQ_pending_clear_xonseq', 'esp_mesh_txupQ_pending_delete_child', 'esp_mesh_txupQ_pending_get_cidx', 'esp_mesh_txupQ_pending_get_xonseq', 'esp_mesh_txupQ_pending_insert_child', 'esp_mesh_update_conflict_root', 'esp_mesh_waive_root', 'esp_mesh_wifi_recv_cb', 'ieee80211_add_ie_esp_mesh_head', 'ieee80211_add_mesh_assoc_ie', 'ieee80211_add_mesh_duty_signaling', 'ieee80211_add_mesh_ext_assoc_ie', 'ieee80211_add_mesh_ps_ie', 'ieee80211_add_mesh_roots_ie', 'ieee80211_add_mesh_ssid_ie', 'ieee80211_init_mesh_assoc_ie', 'ieee80211_is_mesh_roots_announce', 'ieee80211_is_mesh_roots_announce_used', 'ieee80211_is_mesh_roots_fixed', 'ieee80211_is_mesh_roots_gone', 'ieee80211_is_mesh_roots_valid', 'ieee80211_is_mesh_roots_yield', 'ieee80211_is_mesh_roots_yield_used', 'ieee80211_mesh_quick_get', 'ieee80211_mesh_quick_set', 'ieee80211_recv_mesh_duty_signaling', 'ieee80211_vnd_mesh_quick_get', 'ieee80211_vnd_mesh_quick_set', 'ieee80211_vnd_mesh_roots_get', 'ieee80211_vnd_mesh_roots_set', 'io_cfg2str', 'is_esp_mesh_duty_signaling', 'is_esp_mesh_ext_assoc', 'is_esp_mesh_ps', 'is_esp_mesh_roots_announce', 'is_esp_mesh_roots_fixed', 'is_esp_mesh_roots_gone', 'is_esp_mesh_roots_yield', 'is_esp_mesh_ssid', 'is_mesh_child', 'is_mesh_last_parent', 'is_my_ie_encrypted', 'is_self_mac_greater', 'is_zero_addr', 'mesh_add_invalid_rc', 'mesh_add_option', 'mesh_adjust_passive_scan_time', 'mesh_bcn_change_timeout', 'mesh_bcn_change_timeout_process', 'mesh_bcn_change_timer_start', 'mesh_candidate_monitor_timeout', 'mesh_candidate_monitor_timeout_process', 'mesh_chain_header_add_ttl', 'mesh_check_conflict_beacon', 'mesh_check_last_rcandidate', 'mesh_check_rc_expire', 'mesh_check_tid_mbox_full', 'mesh_child_clr_ps_duty', 'mesh_child_set_ps_duty', 'mesh_clear_parent_candidate', 'mesh_coding_ie_key', 'mesh_connect_to_candidate', 'mesh_connect_to_router', 'mesh_construct_rmv_announcement', 'mesh_create_task', 'mesh_csa_set_bssid', 'mesh_deinit_cb', 'mesh_disable_parent_switch_monitor', 'mesh_encrypt_ie_plain_key', 'mesh_fill_rmv_sub_child', 'mesh_find_root_competitor', 'mesh_flush_txQ', 'mesh_flush_upstream_packets', 'mesh_free', 'mesh_get_parent_candidate', 'mesh_get_parent_monitor_config', 'mesh_get_rssi_threshold', 'mesh_get_sub_ie', 'mesh_get_subnet_nodes_list', 'mesh_get_subnet_nodes_num', 'mesh_get_tx_pending', 'mesh_get_vnd_roots_len', 'mesh_ie_monitor_timeout', 'mesh_ie_monitor_timeout_process', 'mesh_ie_type2str', 'mesh_init_cb', 'mesh_init_rcandidate', 'mesh_is_better_parent', 'mesh_is_ie_ignored', 'mesh_is_last_rc_existing', 'mesh_is_new_found_conflict_root', 'mesh_is_new_root_found', 'mesh_is_new_root_invalid', 'mesh_is_yield_root', 'mesh_look_for_network', 'mesh_malloc', 'mesh_malloc_rmv_announcement', 'mesh_mutex_lock', 'mesh_mutex_unlock', 'mesh_node_process_cycle', 'mesh_node_process_disconnect', 'mesh_node_process_healing', 'mesh_nwk_add_conflict_roots', 'mesh_nwk_change_layer', 'mesh_nwk_check_conflict_roots', 'mesh_nwk_check_layer', 'mesh_nwk_check_no_parent_found', 'mesh_nwk_delete_timers', 'mesh_nwk_duty_check_allowed', 'mesh_nwk_duty_check_duration_expire', 'mesh_nwk_duty_clr_master_identity', 'mesh_nwk_duty_clr_remaining', 'mesh_nwk_duty_master_is_root', 'mesh_nwk_duty_post_event', 'mesh_nwk_duty_process_remaining', 'mesh_nwk_duty_set_master_identity', 'mesh_nwk_duty_set_remaining', 'mesh_nwk_find_conflict_roots', 'mesh_nwk_find_conflict_roots.part.0', 'mesh_nwk_io_process', 'mesh_nwk_manual_networking', 'mesh_nwk_process_allow_switch', 'mesh_nwk_process_child_event', 'mesh_nwk_process_conflict_discnx', 'mesh_nwk_process_disconnected', 'mesh_nwk_process_ie_change', 'mesh_nwk_process_leaf', 'mesh_nwk_process_look_for_network', 'mesh_nwk_process_no_parent', 'mesh_nwk_process_nvs_settings', 'mesh_nwk_process_reselect', 'mesh_nwk_process_rootless', 'mesh_nwk_process_scan_done', 'mesh_nwk_process_scan_request', 'mesh_nwk_process_vote_done', 'mesh_nwk_process_yield_roots_announce', 'mesh_nwk_process_yield_roots_monitor', 'mesh_nwk_remove_conflict_roots', 'mesh_nwk_task_deinit', 'mesh_nwk_task_main', 'mesh_pack_rmv_announcement', 'mesh_parent_check_root_conflict', 'mesh_parent_insert_candidate', 'mesh_parent_select_done', 'mesh_parse_conflict_roots_ie', 'mesh_parse_option', 'mesh_parse_ps_entire_rule', 'mesh_parse_ps_uplink_rule', 'mesh_pm_set_null', 'mesh_pm_tbtt_start', 'mesh_post_parent_assoc_ie', 'mesh_post_parent_switch_candidate', 'mesh_post_parent_weak_rssi', 'mesh_print_txQ_waiting', 'mesh_process_child_macconnected', 'mesh_process_mcast_cover_node', 'mesh_process_mgmt_announce', 'mesh_process_mgmt_root_switch', 'mesh_process_mgmt_root_waive', 'mesh_process_mgmt_routing_table', 'mesh_process_parent_organized', 'mesh_process_root_candidate', 'mesh_process_roots_ie', 'mesh_process_roots_ie_ttl', 'mesh_process_same_root_candidate', 'mesh_ps_control_get_min_duty', 'mesh_ps_control_set_awake', 'mesh_ps_control_set_sleep', 'mesh_ps_control_timeout', 'mesh_ps_control_timeout_process', 'mesh_ps_get_duties', 'mesh_ps_set_new_duty', 'mesh_ps_tx', 'mesh_recv', 'mesh_recv_add_option', 'mesh_recv_process_flag', 'mesh_register_timer_cb', 'mesh_remove_myself_from_forwarding', 'mesh_root_connect_timeout', 'mesh_root_connect_timeout_process', 'mesh_root_connect_timer_start', 'mesh_root_process_connect', 'mesh_root_process_disconnect', 'mesh_root_process_roots_ie', 'mesh_route_announce_timeout', 'mesh_rt_change_timeout', 'mesh_rt_change_timeout_process', 'mesh_rt_change_timer_start', 'mesh_rx_task_deinit', 'mesh_rx_task_main', 'mesh_scan_done_process_weak', 'mesh_select_is_better_parent', 'mesh_select_parent', 'mesh_select_parent_compute_rank', 'mesh_select_parent_limit_layer2_cap', 'mesh_select_parent_try_layer', 'mesh_select_parent_try_rssi', 'mesh_select_router', 'mesh_select_set_ignore', 'mesh_send_block_deinit', 'mesh_send_block_main', 'mesh_send_process_flag', 'mesh_send_process_topo', 'mesh_send_roots_fixed', 'mesh_send_roots_gone', 'mesh_send_roots_stop', 'mesh_send_stop_vote', 'mesh_set_default_rssi_threshold', 'mesh_set_id', 'mesh_set_ie_crypto_config', 'mesh_set_ie_crypto_funcs', 'mesh_set_ie_crypto_key', 'mesh_set_io_process', 'mesh_set_parent', 'mesh_set_parent_candidate', 'mesh_set_parent_monitor_config', 'mesh_set_root_candidate', 'mesh_set_root_candidate_ie', 'mesh_set_router', 'mesh_set_rssi_threshold', 'mesh_set_self_organized', 'mesh_set_type', 'mesh_sta_auth_expire_time', 'mesh_stop_recv', 'mesh_switch_channel', 'mesh_timer_bcn_change', 'mesh_timer_candidate_monitor', 'mesh_timer_do_process', 'mesh_timer_mie_monitor', 'mesh_timer_ps_control', 'mesh_timer_root_connect', 'mesh_timer_route_announce', 'mesh_timer_rt_change', 'mesh_topo_get_ttl', 'mesh_tx_cb', 'mesh_tx_task_deinit', 'mesh_tx_task_main', 'mesh_tx_tid_stop', 'mesh_update_current_parent', 'mesh_update_ie_rssi', 'mesh_update_rcandidate_rssi', 'mesh_update_route_table', 'mesh_vote_root_candidate', 'mesh_waive_root', 'mesh_wifi_event_cb', 'mesh_wifi_event_deinit', 'mesh_wifi_event_init', 'mesh_xon_deliver_packet', 'mesh_xon_flush_packets', 'mesh_xon_process_disconnected', 'mesh_xon_process_expired', 'mesh_xon_process_no_wnd', 'mesh_xon_task_main', 'nvs_op2str', 'nwk_event_id2str', 'opt_type2str', 'optype2str', 'print_rc_info', 'print_roots_ie', 'print_txupQ_pending', 'reconnect_type2str', 'roots_type2str', 'route_announce_timeout_process', 'route_announce_timer_start', 'route_announce_timer_stop', 'routetype2str', 'scan_result_print', 'scan_status2str', 'tx_msg_id2str', 'tx_state_id2str', 'tx_task_main', 'tx_wifi_err2str', 'txq_opr2str', 'vote_done2str', 'vote_start2str', 'wifi_event_id2str', 'xon_task_main', 'chm_check_channel_is_valid', 'cnx_node_search', 'crc32_le', 'esp_event_handler_register', 'esp_event_handler_unregister', 'esp_mesh_clear_parent_candidate', 'esp_mesh_get_active_duty_cycle', 'esp_mesh_get_ap_assoc_expire', 'esp_mesh_get_network_duty_cycle', 'esp_mesh_get_router_bssid', 'esp_mesh_get_rssi_threshold_internal', 'esp_mesh_get_running_active_duty_cycle', 'esp_mesh_get_storage', 'esp_mesh_is_root_conflicts_allowed', 'esp_mesh_is_roots_found', 'esp_mesh_map_deauth', 'esp_mesh_send_event_internal', 'esp_mesh_set_active_duty_cycle', 'esp_mesh_set_ie_crypto_funcs_internal', 'esp_mesh_set_ie_crypto_key_internal', 'esp_mesh_set_network_duty_cycle', 'esp_mesh_set_parent_candidate', 'esp_mesh_set_parent_monitor_config', 'esp_mesh_set_router_bssid', 'esp_mesh_set_rssi_threshold_internal', 'esp_mesh_sta_disassoc', 'esp_mesh_switch_channel_internal', 'esp_wifi_ap_get_sta_list', 'esp_wifi_connect', 'esp_wifi_deauth_sta', 'esp_wifi_disconnect', 'esp_wifi_get_beacon_interval', 'esp_wifi_get_config', 'esp_wifi_get_mac', 'esp_wifi_get_mode', 'esp_wifi_get_ps', 'esp_wifi_mesh_reg_rxcb', 'esp_wifi_mesh_tx', 'esp_wifi_scan_get_ap_num', 'esp_wifi_scan_get_cur_ap_info', 'esp_wifi_scan_get_cur_ap_record', 'esp_wifi_scan_sort_ap_records', 'esp_wifi_scan_sort_get_cur_ap_info', 'esp_wifi_scan_sort_get_cur_ap_record', 'esp_wifi_scan_start', 'esp_wifi_scan_stop', 'esp_wifi_set_beacon_interval', 'esp_wifi_set_config', 'esp_wifi_set_country', 'esp_wifi_set_mode', 'esp_wifi_set_non_mesh_connections', 'esp_wifi_set_ps', 'esp_wifi_vnd_mesh_deinit', 'esp_wifi_vnd_mesh_get', 'esp_wifi_vnd_mesh_init', 'esp_wifi_vnd_mesh_set', 'esp_wifi_vnd_roots_set', 'hal_get_tsf_time', 'ic_get_random', 'ieee80211_hostap_send_beacon_process', 'ieee80211_hostapd_beacon_txcb', 'ieee80211_public_action_send_mesh_awake', 'ieee80211_sta_is_connected', 'ieee80211_vnd_mesh_fully_associated', 'ieee80211_vnd_mesh_update_beacon', 'mesh_printf', 'pm_check_state', 'pm_go_to_sleep', 'pm_go_to_wake', 'pm_is_dream', 'pm_is_open', 'pm_is_sleeping', 'pm_is_waked', 'pm_send_nullfunc', 'pm_stop', 'pm_tx_null_data_done_process', 'ppCheckTxQIdle', 'snprintf', 'sprintf', 'wDev_Mesh_Set_TBTT', 'wifi_disconnect_process', 'wifi_get_macaddr', 'wifi_log', 'wifi_mesh_event_post', 'osi_slot_0', 'osi_slot_4', 'osi_slot_8', 'osi_slot_12', 'osi_slot_16', 'osi_slot_20', 'osi_slot_24', 'osi_slot_28', 'osi_slot_32', 'osi_slot_36', 'osi_slot_40', 'osi_slot_44', 'osi_slot_48', 'osi_slot_52', 'osi_slot_56', 'osi_slot_60', 'osi_slot_64', 'osi_slot_68', 'osi_slot_72', 'osi_slot_76', 'osi_slot_80', 'osi_slot_84', 'osi_slot_88', 'osi_slot_92', 'osi_slot_96', 'osi_slot_100', 'osi_slot_104', 'osi_slot_108', 'osi_slot_112', 'osi_slot_116', 'osi_slot_120', 'osi_slot_124', 'osi_slot_128', 'osi_slot_132', 'osi_slot_136', 'osi_slot_140', 'osi_slot_144', 'osi_slot_148', 'osi_slot_152', 'osi_slot_156', 'osi_slot_160', 'osi_slot_164', 'osi_slot_168', 'osi_slot_172', 'osi_slot_176', 'osi_slot_180', 'osi_slot_184', 'osi_slot_188', 'osi_slot_192', 'osi_slot_196', 'osi_slot_200', 'osi_slot_204', 'osi_slot_208', 'osi_slot_212', 'osi_slot_216', 'osi_slot_220', 'osi_slot_224', 'osi_slot_228', 'osi_slot_232', 'osi_slot_236', 'osi_slot_240', 'osi_slot_244', 'osi_slot_248', 'osi_slot_252', 'osi_slot_256', 'osi_slot_260', 'osi_slot_264', 'osi_slot_268', 'osi_slot_272', 'osi_slot_276', 'osi_slot_280', 'osi_slot_284', 'osi_slot_288', 'osi_slot_292', 'osi_slot_296', 'osi_slot_300', 'osi_slot_304', 'osi_slot_308', 'osi_slot_312', 'osi_slot_316', 'osi_slot_320', 'osi_slot_324', 'osi_slot_328', 'osi_slot_332', 'osi_slot_336', 'osi_slot_340', 'osi_slot_344', 'osi_slot_348', 'osi_slot_352', 'osi_slot_356', 'osi_slot_360', 'osi_slot_364', 'osi_slot_368', 'osi_slot_372', 'osi_slot_376', 'osi_slot_380', 'osi_slot_384', 'osi_slot_388', 'osi_slot_392', 'osi_slot_396', 'osi_slot_400', 'osi_slot_404', 'osi_slot_408', 'osi_slot_412', 'osi_slot_416', 'osi_slot_420', 'osi_slot_424', 'osi_slot_428', 'osi_slot_432', 'osi_slot_436', 'osi_slot_440', 'osi_slot_444', 'osi_slot_448', 'osi_slot_452', 'osi_slot_456', 'osi_slot_460', 'osi_slot_464', 'osi_slot_468', 'osi_slot_472', 'osi_slot_476', 'osi_slot_480', 'osi_slot_484', 'osi_slot_488', 'osi_slot_492', 'osi_slot_496', 'osi_slot_500', 'osi_slot_504', 'osi_slot_508', 'mesh_fp_0', 'mesh_fp_4', 'mesh_fp_8', 'mesh_fp_12', 'mesh_fp_16', 'mesh_fp_20', 'mesh_fp_24', 'mesh_fp_28', 'mesh_fp_32', 'mesh_fp_36', 'mesh_fp_40', 'mesh_fp_44', 'mesh_fp_48', 'mesh_fp_52', 'mesh_fp_56', 'mesh_fp_60', '__divsf3', '__eqsf2', '__extendsfdf2', '__floatunsisf', '__gesf2', '__gtsf2', '__lesf2', '__ltsf2']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'g_is_mesh_started': (['.bss.g_is_mesh_started'], 5760, 1), 'g_is_root_fixed': (['.bss.g_is_root_fixed'], 5764, 1), 'g_is_standalone_sta': (['.bss.g_is_standalone_sta'], 5768, 1), 'g_is_wifi_connected': (['.bss.g_is_wifi_connected'], 5772, 1), 'g_is_wifi_connecting': (['.bss.g_is_wifi_connecting'], 5776, 1), 'g_is_wifi_disconnecting': (['.bss.g_is_wifi_disconnecting'], 5780, 1), 'g_mesh_ann_interval': (['.data.g_mesh_ann_interval'], 5784, 8), 'g_mesh_cfg_attemps': (['.bss.g_mesh_cfg_attemps'], 5792, 16), 'g_mesh_cfg_switch_parent': (['.bss.g_mesh_cfg_switch_parent'], 5808, 20), 'g_mesh_cfg_vote_percent': (['.data.g_mesh_cfg_vote_percent'], 5828, 4), 'g_mesh_chain': (['.bss.g_mesh_chain'], 5832, 4), 'g_mesh_conn': (['.bss.g_mesh_conn'], 5840, 712), 'g_mesh_current_parent': (['.bss.g_mesh_current_parent'], 6552, 92), 'g_mesh_dfs_compensation_ms': (['.data.g_mesh_dfs_compensation_ms'], 6644, 4), 'g_mesh_ext_cfg': (['.bss.g_mesh_ext_cfg'], 6648, 208), 'g_mesh_ext_vote_state': (['.bss.g_mesh_ext_vote_state'], 6856, 28), 'g_mesh_ie': (['.bss.g_mesh_ie'], 6884, 58), 'g_mesh_manual_nwk': (['.bss.g_mesh_manual_nwk'], 6944, 8), 'g_mesh_max_layer': (['.data.g_mesh_max_layer'], 6952, 2), 'g_mesh_monitor_parent_beacon_count': (['.data.g_mesh_monitor_parent_beacon_count'], 6956, 4), 'g_mesh_nvs_settings': (['.bss.g_mesh_nvs_settings'], 6960, 4), 'g_mesh_packet_lifetime': (['.data.g_mesh_packet_lifetime'], 6964, 4), 'g_mesh_passive_scan_time': (['.data.g_mesh_passive_scan_time'], 6968, 4), 'g_mesh_rmv_opt': (['.bss.g_mesh_rmv_opt'], 6972, 77), 'g_mesh_root_healing_delay': (['.data.g_mesh_root_healing_delay'], 7052, 4), 'g_mesh_rt_capacity': (['.data.g_mesh_rt_capacity'], 7056, 4), 'g_mesh_self_map_addr': (['.bss.g_mesh_self_map_addr'], 7060, 6), 'g_mesh_self_sta_addr': (['.bss.g_mesh_self_sta_addr'], 7068, 6), 'g_mesh_stop_event_group': (['.bss.g_mesh_stop_event_group'], 7076, 4), 'g_mesh_stop_reconnection': (['.bss.g_mesh_stop_reconnection'], 7080, 4), 'g_mesh_xon_cfg_qsize': (['.bss.g_mesh_xon_cfg_qsize'], 7084, 4), 'libmesh_reversion_git': (['.data.libmesh_reversion_git'], 7088, 4), 'mesh_conn_leave': (['.bss.mesh_conn_leave'], 7096, 712), 'mesh_conn_mutex': (['.bss.mesh_conn_mutex'], 7808, 4), 'mesh_ioctl_sem': (['.bss.mesh_ioctl_sem'], 7812, 4), 'mesh_multi_recv_ack': (['.bss.mesh_multi_recv_ack'], 7816, 240), 'mesh_multi_send_ack': (['.bss.mesh_multi_send_ack'], 8056, 14), 'mesh_myself_mbox': (['.bss.mesh_myself_mbox'], 8072, 12), 'mesh_ps_keep_cnx': (['.bss.mesh_ps_keep_cnx'], 8088, 48), 'mesh_self_xonseq': (['.bss.mesh_self_xonseq'], 8136, 12), 'mesh_tcpip_mbox': (['.bss.mesh_tcpip_mbox'], 8148, 12), 'mesh_timer_info': (['.data.mesh_timer_info'], 8160, 64), 'mesh_xmit_state_mbox': (['.bss.mesh_xmit_state_mbox'], 8224, 12), 'mesh_xon': (['.bss.mesh_xon'], 8236, 16), 's_mesh_beacon_interval': (['.data.s_mesh_beacon_interval'], 8252, 4), 's_mesh_running_channel': (['.bss.s_mesh_running_channel'], 8256, 1), 's_mesh_send_mutex': (['.bss.s_mesh_send_mutex'], 8260, 4), 's_mesh_stop_mutex': (['.bss.s_mesh_stop_mutex'], 8264, 4), 'MESH_ZERO_ADDR': (['.bss.MESH_ZERO_ADDR', '.bss.MESH_ZERO_ADDR', '.data.MESH_ZERO_ADDR'], 8268, 6), 'g_is_mesh_inited': (['.bss.g_is_mesh_inited', '.bss.g_is_mesh_inited', '.data.g_is_mesh_inited'], 8276, 1), 'mesh_xmit_sem': (['.bss.mesh_xmit_sem', '.bss.mesh_xmit_sem', '.data.mesh_xmit_sem'], 8280, 4), 'mesh_w50_option_10': (['.bss.option.10', '.bss.mesh_w50_option_10', '.data.mesh_w50_option_10'], 8284, 7), 's_extra_toDS_qsize': (['.bss.s_extra_toDS_qsize', '.bss.s_extra_toDS_qsize', '.data.s_extra_toDS_qsize'], 8292, 4), 's_extra_toSelf_qsize': (['.bss.s_extra_toSelf_qsize', '.bss.s_extra_toSelf_qsize', '.data.s_extra_toSelf_qsize'], 8296, 4), 's_mesh_ext_crypto_config': (['.bss.s_mesh_ext_crypto_config', '.bss.s_mesh_ext_crypto_config', '.data.s_mesh_ext_crypto_config'], 8300, 36), 's_mesh_group_addr': (['.bss.s_mesh_group_addr', '.bss.s_mesh_group_addr', '.data.s_mesh_group_addr'], 8336, 8), 'mesh_w50_value_11': (['.bss.value.11', '.bss.mesh_w50_value_11', '.data.mesh_w50_value_11'], 8344, 2), 'MESH_BCAST_ADDR': (['.data.MESH_BCAST_ADDR', '.bss.MESH_BCAST_ADDR', '.data.MESH_BCAST_ADDR'], 8348, 6), 's_mesh_ie_crypto_plain_key': (['.data.s_mesh_ie_crypto_plain_key', '.bss.s_mesh_ie_crypto_plain_key', '.data.s_mesh_ie_crypto_plain_key'], 8356, 65), 'mesh_nvs_settings': (['.bss.mesh_nvs_settings', '.bss.mesh_nvs_settings', '.data.mesh_nvs_settings'], 8424, 4), 'mesh_nvs_handle': (['.data.mesh_nvs_handle', '.bss.mesh_nvs_handle', '.data.mesh_nvs_handle'], 8428, 4), 'csa_bssid': (['.bss.csa_bssid', '.bss.csa_bssid', '.data.csa_bssid'], 8432, 6), 's_mesh_io_error': (['.bss.s_mesh_io_error', '.bss.s_mesh_io_error', '.data.s_mesh_io_error'], 8440, 4), 'mesh_xseqno': (['.bss.mesh_xseqno', '.bss.mesh_xseqno', '.data.mesh_xseqno'], 8444, 4), 'mesh_w50_look_for_nwk_count_2': (['.bss.look_for_nwk_count.2', '.bss.mesh_w50_look_for_nwk_count_2', '.data.mesh_w50_look_for_nwk_count_2'], 8448, 4), 'mesh_w50_scan_times_3': (['.bss.scan_times.3', '.bss.mesh_w50_scan_times_3', '.data.mesh_w50_scan_times_3'], 8452, 4), 'is_route_inited': (['.bss.is_route_inited', '.bss.is_route_inited', '.data.is_route_inited'], 8456, 1), 'mesh_route_table': (['.bss.mesh_route_table', '.bss.mesh_route_table', '.data.mesh_route_table'], 8460, 80), 'rt_change_timer': (['.bss.rt_change_timer', '.bss.rt_change_timer', '.data.rt_change_timer'], 8540, 20), 'is_block_running': (['.bss.is_block_running', '.bss.is_block_running', '.data.is_block_running'], 8560, 1), 'is_mesh_tx_started': (['.bss.is_mesh_tx_started', '.bss.is_mesh_tx_started', '.data.is_mesh_tx_started'], 8564, 1), 'mesh_ack_state_mbox': (['.bss.mesh_ack_state_mbox', '.bss.mesh_ack_state_mbox', '.data.mesh_ack_state_mbox'], 8568, 12), 'mesh_be_xmit_seqno': (['.bss.mesh_be_xmit_seqno', '.bss.mesh_be_xmit_seqno', '.data.mesh_be_xmit_seqno'], 8580, 4), 'mesh_new_wnd_mbox': (['.bss.mesh_new_wnd_mbox', '.bss.mesh_new_wnd_mbox', '.data.mesh_new_wnd_mbox'], 8584, 12), 'mesh_reassign_xseqno': (['.bss.mesh_reassign_xseqno', '.bss.mesh_reassign_xseqno', '.data.mesh_reassign_xseqno'], 8596, 4), 'mesh_w50_mesh_tx_fail_cnt_8': (['.bss.mesh_tx_fail_cnt.8', '.bss.mesh_w50_mesh_tx_fail_cnt_8', '.data.mesh_w50_mesh_tx_fail_cnt_8'], 8600, 4), 'mesh_tx_mbox': (['.bss.mesh_tx_mbox', '.bss.mesh_tx_mbox', '.data.mesh_tx_mbox'], 8604, 168), 'mesh_tx_task': (['.bss.mesh_tx_task', '.bss.mesh_tx_task', '.data.mesh_tx_task'], 8772, 48), 'mesh_xreq_seqno': (['.bss.mesh_xreq_seqno', '.bss.mesh_xreq_seqno', '.data.mesh_xreq_seqno'], 8820, 4), 'send_block_flush_mbox': (['.bss.send_block_flush_mbox', '.bss.send_block_flush_mbox', '.data.send_block_flush_mbox'], 8824, 4), 'send_block_mbox': (['.bss.send_block_mbox', '.bss.send_block_mbox', '.data.send_block_mbox'], 8828, 12), 'send_block_task': (['.bss.send_block_task', '.bss.send_block_task', '.data.send_block_task'], 8840, 4), 'mesh_w50_rx_bcn_count_0': (['.bss.rx_bcn_count.0', '.bss.mesh_w50_rx_bcn_count_0', '.data.mesh_w50_rx_bcn_count_0'], 8844, 4), 's_mesh_is_awake_duty': (['.bss.s_mesh_is_awake_duty', '.bss.s_mesh_is_awake_duty', '.data.s_mesh_is_awake_duty'], 8848, 1), 's_mesh_next_awake_tbtt': (['.bss.s_mesh_next_awake_tbtt', '.bss.s_mesh_next_awake_tbtt', '.data.s_mesh_next_awake_tbtt'], 8852, 4), 'mesh_w50_send_null_cnt_1': (['.bss.send_null_cnt.1', '.bss.mesh_w50_send_null_cnt_1', '.data.mesh_w50_send_null_cnt_1'], 8856, 4), 's_mesh_active_duty_cycle': (['.data.s_mesh_active_duty_cycle', '.bss.s_mesh_active_duty_cycle', '.data.s_mesh_active_duty_cycle'], 8860, 4), 'mesh_w50_strid_0': (['.bss.strid.0', '.bss.mesh_w50_strid_0', '.data.mesh_w50_strid_0'], 8864, 16), 'is_rx_running': (['.bss.is_rx_running', '.bss.is_rx_running', '.data.is_rx_running'], 8880, 1), 'mesh_rx_mbox': (['.bss.mesh_rx_mbox', '.bss.mesh_rx_mbox', '.data.mesh_rx_mbox'], 8884, 12), 'mesh_rx_task': (['.bss.mesh_rx_task', '.bss.mesh_rx_task', '.data.mesh_rx_task'], 8896, 4), 'mesh_w50_parent_last_mac_seqno_2': (['.bss.parent_last_mac_seqno.2', '.bss.mesh_w50_parent_last_mac_seqno_2', '.data.mesh_w50_parent_last_mac_seqno_2'], 8900, 2), 'WIFI_EVENT': ([], 8904, 4), 'WIFI_MESH_EVENT': ([], 8908, 4), 'esp_mesh_appie': ([], 8912, 64), 'esp_mesh_ps_duty': ([], 8976, 16), 'esp_mesh_quick_funcs': ([], 8992, 64), 'g_log_level': ([], 9056, 4), 'g_mesh_init_ps_type': ([], 15336, 4), 'g_mesh_is_root': ([], 13948, 1), 'g_mesh_is_started': ([], 9068, 4), 'g_mesh_self_organized': ([], 9072, 4), 'g_mesh_topology': ([], 15328, 4), 'g_wifi_global_lock': ([], 9080, 4), 'is_esp_mesh_assoc': ([], 9084, 4)}

ARITY = {
    # arity sweep (verifier-audit-02/arity): retail mesh_xon_task_main sets a3; the C definition takes four.
    "mesh_xon_process_disconnected": 4,
    "wifi_log": 0,
    "osi_slot_120": 1,
    "osi_slot_152": 1,
    "esp_mesh_send_rtable_ack": 2,
    "esp_mesh_free_mbox": 1,
    "mesh_tx_tid_stop": 1,
    "esp_wifi_get_mode": 1,
    "esp_wifi_set_mode": 1,
    "mesh_rx_task_deinit": 0,
    "mesh_send_block_deinit": 0,
    "esp_mesh_send_sem_signal": 0,
    "esp_mesh_print_txQ_waiting": 0,
    "esp_mesh_print_rxQ_waiting": 0,
    "esp_mesh_tx_task_deinit": 0,
    "mesh_flush_txQ": 1,
    "mesh_printf": 0,
    "osi_slot_72": 0,
    "osi_slot_76": 0,
    "osi_slot_340": 0,
    "osi_slot_84": 1,
    "osi_slot_88": 1,
    "osi_slot_176": 1,
    "osi_slot_228": 1,
    "osi_slot_232": 1,
    "osi_slot_360": 1,
    "osi_slot_372": 1,
    "hal_get_tsf_time": 0,
    "ic_get_random": 0,
    "ieee80211_sta_is_connected": 0,
    "pm_is_dream": 0,
    "pm_is_open": 0,
    "pm_is_sleeping": 0,
    "pm_is_waked": 0,
    "ppCheckTxQIdle": 0,
    "esp_mesh_is_root_conflicts_allowed": 0,
    "esp_mesh_is_roots_found": 0,
    "esp_mesh_get_ap_assoc_expire": 0,
    "esp_mesh_get_active_duty_cycle": 0,
    "esp_mesh_get_network_duty_cycle": 0,
    "esp_mesh_get_running_active_duty_cycle": 0,
}


# Argument registers of each callee, derived from retail object code by
# mesh_live_args.py (ARITY above takes precedence; unknown callees keep a0/a1).
import json as _json
import wave51_callbacks as _w51  # the opt-in scan-result feed (SCAN_FEED_* there)

# Bodies whose cases may enable the scan-result feed (see wave51_callbacks).
SCAN_FEED_TARGETS = frozenset({"esp_mesh_scan_done_get_channel"})
from pathlib import Path as _Path
LIVE_ARGS = _json.loads((_Path(__file__).resolve().parent / "mesh_live_args.json").read_text())


def stub_asm(selected):
    lines = ['.section .wave50_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w50_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


# esp_mesh_forward_check_active return-slot tag used only by mesh_ps_tx's domain cases
# (case_families/wave50.py): the stub then writes the callee's two result bytes.
PS_TX_CHECK = 0x5ce50000


# tx_msg_id2str's names (libmesh mesh_utilities.o .LANCHOR4 table; ids > 16 give "max").
TX_MSG_NAMES = ("up be", "down", "down be", "toSelf", "toDS", "mgmt", "xon request", "xon response",
                "bcast", "ctx max", "ps tx", "ps xon", "tx ps active", "xon ps active", "max", "stop",
                "flush upQ")


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv_mod):
    """Run the stub, then give a1 a defined value: a callee may clobber it, and the
    64-bit getters (osi_slot_264 _esp_timer_get_time, hal_get_tsf_time) return their
    high word there. Left alone, a1 kept whatever each image last put in it, so a
    retail and a candidate caller could compute different times from the same case."""
    _observe(machine, callback, arena, cpu, rv_mod)
    if callback != "__extendsfdf2":
        # A scripted 64-bit result (ret_by_cb step ((lo, hi), writes)) sets the high word.
        cpu.reg_write(rv.UC_RISCV_REG_A1, machine.__dict__.pop("_w50_ret_hi", 0))


def _observe(machine, callback, arena, cpu, rv_mod):
    if callback in ("wifi_log", "mesh_printf", "osi_slot_332"):
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if callback in ("__gtsf2", "__ltsf2", "__gesf2", "__lesf2", "__eqsf2", "__divsf3", "__floatunsisf", "__extendsfdf2"):
        f0 = struct.unpack("<f", struct.pack("<I", a0 & 0xffffffff))[0]
        f1 = struct.unpack("<f", struct.pack("<I", a1 & 0xffffffff))[0]
        if callback == "__floatunsisf":
            res = struct.unpack("<I", struct.pack("<f", float(a0 & 0xffffffff)))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == "__divsf3":
            val = (f0 / f1) if f1 != 0.0 else 0.0
            res = struct.unpack("<I", struct.pack("<f", val))[0]
            cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        elif callback == "__extendsfdf2":
            lo, hi = struct.unpack("<II", struct.pack("<d", float(f0)))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        else:
            if f0 < f1: c = -1
            elif f0 > f1: c = 1
            else: c = 0
            cpu.reg_write(rv.UC_RISCV_REG_A0, c & 0xffffffff)
        return
    if callback == "strnlen":
        if a0 >= 0x10000:
            raw = bytes(cpu.mem_read(a0, min(a1, 256)))
            n = raw.find(b"\x00")
            res = min(a1, len(raw)) if n < 0 else n
        else:
            res = 0
        cpu.reg_write(rv.UC_RISCV_REG_A0, res)
        return
    if callback in ("snprintf", "sprintf"):
        machine.band_calls.append((callback,))
        if a0 >= 0x400000 and a0 < 0x404000:
            cpu.mem_write(a0, b"mesh\x00")
        cpu.reg_write(rv.UC_RISCV_REG_A0, 4)
        return
    if callback in ARITY or callback.endswith("2str") or callback not in LIVE_ARGS:
        n = 1 if callback.endswith("2str") else ARITY.get(callback, 2)
        regs = [a0, a1, a2, a3][:n]
    else:
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in LIVE_ARGS[callback]]
    regs = [_w51._arg_class(machine, r) for r in regs]
    machine.band_calls.append((callback, *regs))
    if (callback == "esp_mesh_forward_check_active" and machine.name == "mesh_ps_tx"
            and _u32(cpu, RET_MAP[callback]) & ~0xff == PS_TX_CHECK):
        # Only mesh_ps_tx's own domain cases set PS_TX_CHECK: model the real callee
        # (libmesh mesh_schedule.o): awake (low byte 0) -> *a1 = 0, *a2 = 1; else *a2 = 0.
        if _u32(cpu, RET_MAP[callback]) & 0xff == 0:
            cpu.mem_write(a1, b"\x00")
            cpu.mem_write(a2, b"\x01")
        elif a2:
            cpu.mem_write(a2, b"\x00")
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "tx_msg_id2str" and machine.name == "esp_mesh_push_to_tx_queue":
        # Model the real callee (mesh_utilities.o): a pointer to the message's name, ids
        # above 16 naming "max". The RET_MAP value it returned before is a code address
        # whose bytes differ between the retail and candidate images, so strict-log
        # decoding of the "tid:%s" argument compared image bytes, not the caller.
        name = TX_MSG_NAMES[a0] if a0 < len(TX_MSG_NAMES) else "max"
        cpu.mem_write(arena + 0x3fc0, name.encode() + b"\x00")
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x3fc0)
        return
    script = getattr(machine, "ret_by_cb", None)
    if script and callback in script:
        # Scripted callee (only cases built as targets.CaseMemory with ret_by_cb set; no stored
        # or generic case sets it). Each entry is one step or a list of per-call steps (the
        # last repeats). A step is a return value, or (ret, writes): writes are (reg, offset,
        # bytes) stores at a{reg} + offset (an output argument) or, with reg None, at offset;
        # ret may be (lo, hi) for a 64-bit result.
        step = script[callback]
        if isinstance(step, list):
            n = sum(1 for c in machine.band_calls if c[0] == callback) - 1
            step = step[n] if n < len(step) else step[-1]
        if isinstance(step, dict):  # {"ret": lo, "hi": hi} (JSON-stored cases have no tuples)
            step = ((step["ret"], step.get("hi", 0)), ())
        ret, writes = (step, ()) if isinstance(step, int) else step
        if isinstance(ret, tuple):
            ret, machine._w50_ret_hi = ret
        for reg, offset, data in writes:
            base = 0 if reg is None else cpu.reg_read(rv.UC_RISCV_REG_A0 + reg)
            cpu.mem_write(base + offset, bytes(data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret & 0xffffffff)
        return
    if machine.name in SCAN_FEED_TARGETS and _w51.scan_feed_handles(callback, machine):
        cpu.reg_write(rv.UC_RISCV_REG_A0, _w51.scan_feed_serve(machine, callback, arena, cpu, a0, a1, a2))
        return
    if callback == "osi_slot_116" and 0x400000 <= a1 < 0x900000:
        cpu.mem_write(a1, (arena + 0x2f80).to_bytes(4, "little"))
    if callback == "esp_mesh_get_child_idx" and machine.name == "esp_mesh_monitor_nonassociated_children":
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0xffffffff)
        return
    if callback in ("osi_slot_120", "osi_slot_116") and machine.name in ("tx_task_main", "xon_task_main"):
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return
    if callback in ("osi_slot_116", "osi_slot_120", "osi_slot_112"):
        if sum(1 for c in machine.band_calls if c[0] == callback) >= 2:
            for flag_sym in ("is_rx_running", "is_block_running", "is_mesh_tx_started", "mesh_tx_task"):
                if flag_sym in LAYOUT:
                    cpu.mem_write(arena + LAYOUT[flag_sym][1], b"\x00" * LAYOUT[flag_sym][2])
            if callback == "osi_slot_116" and machine.name in ("tx_task_main", "xon_task_main"):
                if 0x400000 <= a1 < 0x900000:
                    cpu.mem_write(a1, (arena + 0x2f80).to_bytes(4, "little"))
                cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
                return
            ret_val = 1 if (callback == "osi_slot_120" and machine.name == "esp_mesh_tx_task_deinit") else 0
            cpu.reg_write(rv.UC_RISCV_REG_A0, ret_val)
            return
    if callback == "esp_mesh_lookup_route":
        base = _u32(cpu, RET_MAP[callback])
        if 0x400000 <= a2 < 0x900000:
            if base == 0:
                cpu.mem_write(a2, struct.pack("<bbh", 0, 0, 0))
            else:
                cpu.mem_write(a2, struct.pack("<bbh", -1, 0, -1))
        if machine.name == "esp_mesh_monitor_nonassociated_children":
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0xffffffff)
            return
        cpu.reg_write(rv.UC_RISCV_REG_A0, base)
        return
    if callback in ("esp_mesh_ap_list_find", "esp_mesh_ap_list_find_expire",
                    "esp_mesh_ap_list_find_invalid", "esp_mesh_create_context", "esp_mesh_get_storage",
                    "cnx_node_search", "esp_mesh_route_search", "esp_mesh_find_route"):
        base = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, (arena + 0x2f80) if base else 0)
        return
    if callback in ("osi_slot_360", "osi_slot_368", "osi_slot_372", "mesh_malloc", "mesh_calloc", "mesh_zalloc"):
        base = _u32(cpu, RET_MAP[callback])
        if base == 0:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        else:
            bump = getattr(machine, "_w50_bump", 0)
            addr = arena + 0x3900 + bump
            step = max(32, min(0x180, ((a0 + 15) & ~15)))
            if addr + step > arena + 0x3d80:
                addr = arena + 0x3900
                bump = 0
            machine._w50_bump = bump + step
            cpu.mem_write(addr, b"\x00" * step)
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
        return
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
