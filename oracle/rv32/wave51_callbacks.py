# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 51 callback stubs and data layout for libmesh.a (560 functions across 14 code members)."""
import struct
from unicorn import riscv_const as rv
from image_addrs import is_image_addr

CALLBACK_BASE = 0x2B000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['_mesh_check_roots_gone', '_mesh_check_window_close_expire', '_mesh_check_window_open_expire', '_mesh_find_root_competitor', '_mesh_remove_gone', '_mesh_reset_window_open_time', '_mesh_roots_num_reach_max', '_mesh_roots_process_announce', '_mesh_roots_process_conflict_table', '_mesh_roots_process_fixed', '_mesh_roots_process_fixed.part.0', '_mesh_roots_process_gone', '_mesh_roots_process_stop', '_mesh_roots_process_yield', '_mesh_set_flag_roots_found', '_mesh_timer_process_announce', '_mesh_timer_process_conflict_root', '_mesh_timer_process_fixed', '_mesh_timer_process_gone', '_mesh_timer_process_yield', '_print_roots_count', '_wifi_vnd_ext_mesh_roots_free', '_wifi_vnd_ext_mesh_roots_free.part.0', '_wifi_vnd_ext_mesh_roots_malloc', 'candidate_monitor_timer_start', 'candidate_monitor_timer_stop', 'discnx_reason_id2str', 'dutytype2str', 'esp_mesh_add_conflict_root', 'esp_mesh_ap_enqueue', 'esp_mesh_ap_list_clear', 'esp_mesh_ap_list_clear_expire', 'esp_mesh_ap_list_clear_invalid', 'esp_mesh_ap_list_find', 'esp_mesh_ap_list_find_expire', 'esp_mesh_ap_list_find_invalid', 'esp_mesh_ap_list_update_invalid', 'esp_mesh_available_txupQ_num', 'esp_mesh_best_effort_tx', 'esp_mesh_channel_enable_jp', 'esp_mesh_check_multi_redundant_ack', 'esp_mesh_check_nonassociated_children', 'esp_mesh_check_vnd_ie', 'esp_mesh_clear_parent', 'esp_mesh_clear_parent.constprop.0.isra.0', 'esp_mesh_clear_parent.part.0', 'esp_mesh_combine_multi_redundant_ack', 'esp_mesh_compute_my_votes', 'esp_mesh_compute_votes', 'esp_mesh_conn_deinit', 'esp_mesh_conn_init', 'esp_mesh_connect', 'esp_mesh_copy_mgmt_announce', 'esp_mesh_create_context', 'esp_mesh_create_mbox', 'esp_mesh_decrypt_vnd_ie', 'esp_mesh_deinit', 'esp_mesh_delete_group_addr', 'esp_mesh_delete_group_id', 'esp_mesh_delete_sub_children', 'esp_mesh_delivery_toDS', 'esp_mesh_delivery_toSelf', 'esp_mesh_disable_ps', 'esp_mesh_discard_context', 'esp_mesh_disconnect', 'esp_mesh_enable_ps', 'esp_mesh_encrypt_vnd_ie', 'esp_mesh_find_conflict_root', 'esp_mesh_fix_root', 'esp_mesh_flush_scan_result', 'esp_mesh_flush_tcpip_queue', 'esp_mesh_flush_upstream_packets', 'esp_mesh_force_txupQ_pending', 'esp_mesh_forward_check_active', 'esp_mesh_forward_packet', 'esp_mesh_free_context', 'esp_mesh_free_mbox', 'esp_mesh_get_announce_interval', 'esp_mesh_get_ap_authmode', 'esp_mesh_get_ap_connections', 'esp_mesh_get_attempts', 'esp_mesh_get_beacon_interval', 'esp_mesh_get_capacity_num', 'esp_mesh_get_child_idx', 'esp_mesh_get_child_idx_lock', 'esp_mesh_get_child_num', 'esp_mesh_get_config', 'esp_mesh_get_conflict_root_state', 'esp_mesh_get_group_list', 'esp_mesh_get_group_num', 'esp_mesh_get_id', 'esp_mesh_get_ie_crypto_key', 'esp_mesh_get_layer', 'esp_mesh_get_max_layer', 'esp_mesh_get_non_mesh_connections', 'esp_mesh_get_optlen', 'esp_mesh_get_parent_bssid', 'esp_mesh_get_passive_scan_time', 'esp_mesh_get_root_addr', 'esp_mesh_get_root_healing_delay', 'esp_mesh_get_router', 'esp_mesh_get_routing_table', 'esp_mesh_get_routing_table_size', 'esp_mesh_get_rssi_threshold', 'esp_mesh_get_rx_pending', 'esp_mesh_get_self_organized', 'esp_mesh_get_sub_capacity', 'esp_mesh_get_subnet_nodes_list', 'esp_mesh_get_subnet_nodes_num', 'esp_mesh_get_switch_parent_paras', 'esp_mesh_get_topology', 'esp_mesh_get_total_children_num', 'esp_mesh_get_total_node_num', 'esp_mesh_get_tx_pending', 'esp_mesh_get_type', 'esp_mesh_get_vnd_ext_assoc_len', 'esp_mesh_get_vnd_roots_len', 'esp_mesh_get_vnd_ssid_len', 'esp_mesh_get_vote_percentage', 'esp_mesh_get_xon_qsize', 'esp_mesh_ie_init', 'esp_mesh_ie_monitor', 'esp_mesh_ie_update_capacity', 'esp_mesh_ie_update_rssi', 'esp_mesh_init', 'esp_mesh_insert_child', 'esp_mesh_insert_group_addr', 'esp_mesh_io_sem_signal', 'esp_mesh_io_sem_wait', 'esp_mesh_is_device_active', 'esp_mesh_is_my_group', 'esp_mesh_is_my_ie_encrypted', 'esp_mesh_is_nwk_inited', 'esp_mesh_is_nwk_running', 'esp_mesh_is_ps_enabled', 'esp_mesh_is_root', 'esp_mesh_is_root_fixed', 'esp_mesh_is_rt_change_debug', 'esp_mesh_is_same_router', 'esp_mesh_is_scan_allowed', 'esp_mesh_is_start_pm_now', 'esp_mesh_is_switch_parent', 'esp_mesh_look_for_network', 'esp_mesh_lookup_route', 'esp_mesh_lookup_sub_route', 'esp_mesh_map_change_beacon_interval', 'esp_mesh_map_probe_response', 'esp_mesh_map_reject_connection', 'esp_mesh_map_stop_beacon', 'esp_mesh_match_self', 'esp_mesh_mcast_cover_node', 'esp_mesh_monitor_nonassociated_children', 'esp_mesh_monitor_parent_candidate_ie', 'esp_mesh_monitor_parent_ie', 'esp_mesh_monitor_vote_candidate_rssi', 'esp_mesh_nvs_deinit', 'esp_mesh_nvs_init', 'esp_mesh_nvs_operate', 'esp_mesh_nvs_set_assoc', 'esp_mesh_nvs_set_layer', 'esp_mesh_nwk_redundant_route', 'esp_mesh_nwk_task_deinit', 'esp_mesh_nwk_task_init', 'esp_mesh_operation_rxseqno', 'esp_mesh_pack_multi_routing_table', 'esp_mesh_pack_rmv_announcement', 'esp_mesh_parent_reselect', 'esp_mesh_parent_select', 'esp_mesh_parse_beacon', 'esp_mesh_parse_conflict_assoc_ie', 'esp_mesh_parse_conflict_roots_ie', 'esp_mesh_parse_ext_assoc_ie', 'esp_mesh_parse_ps_ie', 'esp_mesh_pm_go_to_sleep', 'esp_mesh_pm_go_to_wake', 'esp_mesh_pm_rx_beacon_process', 'esp_mesh_pm_tbtt_timeout_process', 'esp_mesh_pm_tx_data_process', 'esp_mesh_pm_tx_null_process', 'esp_mesh_post_toDS_state', 'esp_mesh_print_route_table', 'esp_mesh_print_rxQ_waiting', 'esp_mesh_print_scan_result', 'esp_mesh_print_txQ_waiting', 'esp_mesh_process_bcast', 'esp_mesh_process_mcast', 'esp_mesh_process_options', 'esp_mesh_process_ps_awake', 'esp_mesh_process_ps_type', 'esp_mesh_process_redundant_subchildren', 'esp_mesh_process_txupQ_pending', 'esp_mesh_process_ucast', 'esp_mesh_ps_control_check_awake', 'esp_mesh_ps_duty_cycle_get_process', 'esp_mesh_ps_duty_cycle_set_process', 'esp_mesh_ps_duty_ext_get_process', 'esp_mesh_ps_get_duties', 'esp_mesh_push_to_ack_state_queue', 'esp_mesh_push_to_myself_queue', 'esp_mesh_push_to_nwk_queue', 'esp_mesh_push_to_ps_tx_queue', 'esp_mesh_push_to_rx_queue', 'esp_mesh_push_to_tcpip_queue', 'esp_mesh_push_to_tx_queue', 'esp_mesh_push_to_wnd_queue', 'esp_mesh_push_to_xmit_state_queue', 'esp_mesh_quick_funcs_deinit', 'esp_mesh_quick_funcs_init', 'esp_mesh_recv', 'esp_mesh_recv_release', 'esp_mesh_recv_toDS', 'esp_mesh_recv_xon', 'esp_mesh_refresh_routing_table', 'esp_mesh_remove_child', 'esp_mesh_remove_children', 'esp_mesh_remove_conflict_root', 'esp_mesh_remove_nonassociated_children', 'esp_mesh_revote_root', 'esp_mesh_root_process_duty_duration_expire', 'esp_mesh_route_deinit', 'esp_mesh_route_init', 'esp_mesh_rt_change_debug', 'esp_mesh_rx_task_deinit', 'esp_mesh_rx_task_init', 'esp_mesh_scan_done', 'esp_mesh_scan_done_get_channel', 'esp_mesh_scan_done_vote', 'esp_mesh_send', 'esp_mesh_send_add_announcement', 'esp_mesh_send_block_deinit', 'esp_mesh_send_block_event', 'esp_mesh_send_block_init', 'esp_mesh_send_block_start', 'esp_mesh_send_block_time', 'esp_mesh_send_mgmt', 'esp_mesh_send_rmv_announcement', 'esp_mesh_send_root_switch', 'esp_mesh_send_rtable_ack', 'esp_mesh_send_rtable_request', 'esp_mesh_send_sem_signal', 'esp_mesh_send_sem_wait', 'esp_mesh_send_stop_vote', 'esp_mesh_send_xon', 'esp_mesh_set_announce_interval', 'esp_mesh_set_ap_authmode', 'esp_mesh_set_ap_connections', 'esp_mesh_set_ap_password', 'esp_mesh_set_attempts', 'esp_mesh_set_beacon_interval', 'esp_mesh_set_capacity_num', 'esp_mesh_set_config', 'esp_mesh_set_group_id', 'esp_mesh_set_id', 'esp_mesh_set_ie', 'esp_mesh_set_ie.constprop.0.isra.0', 'esp_mesh_set_ie_crypto_funcs', 'esp_mesh_set_ie_crypto_key', 'esp_mesh_set_max_layer', 'esp_mesh_set_non_mesh_connections', 'esp_mesh_set_parent', 'esp_mesh_set_parent_candidate_config', 'esp_mesh_set_passive_scan_time', 'esp_mesh_set_root_healing_delay', 'esp_mesh_set_router', 'esp_mesh_set_rssi_threshold', 'esp_mesh_set_self_organized', 'esp_mesh_set_switch_parent_paras', 'esp_mesh_set_topology', 'esp_mesh_set_type', 'esp_mesh_set_vote_percentage', 'esp_mesh_set_xon_qsize', 'esp_mesh_sta_connect', 'esp_mesh_sta_disconnect', 'esp_mesh_sta_monitor_rssi', 'esp_mesh_start', 'esp_mesh_stop', 'esp_mesh_stop_parent_reconnection', 'esp_mesh_switch_channel', 'esp_mesh_sync_interface_tsf', 'esp_mesh_tx_task_deinit', 'esp_mesh_tx_task_init', 'esp_mesh_tx_tid_flush', 'esp_mesh_txupQ_pending', 'esp_mesh_txupQ_pending_clear_xonseq', 'esp_mesh_txupQ_pending_delete_child', 'esp_mesh_txupQ_pending_get_cidx', 'esp_mesh_txupQ_pending_get_xonseq', 'esp_mesh_txupQ_pending_insert_child', 'esp_mesh_update_conflict_root', 'esp_mesh_waive_root', 'esp_mesh_wifi_recv_cb', 'ieee80211_add_ie_esp_mesh_head', 'ieee80211_add_mesh_assoc_ie', 'ieee80211_add_mesh_duty_signaling', 'ieee80211_add_mesh_ext_assoc_ie', 'ieee80211_add_mesh_ps_ie', 'ieee80211_add_mesh_roots_ie', 'ieee80211_add_mesh_ssid_ie', 'ieee80211_init_mesh_assoc_ie', 'ieee80211_is_mesh_roots_announce', 'ieee80211_is_mesh_roots_announce_used', 'ieee80211_is_mesh_roots_fixed', 'ieee80211_is_mesh_roots_gone', 'ieee80211_is_mesh_roots_valid', 'ieee80211_is_mesh_roots_yield', 'ieee80211_is_mesh_roots_yield_used', 'ieee80211_mesh_quick_get', 'ieee80211_mesh_quick_set', 'ieee80211_recv_mesh_duty_signaling', 'ieee80211_vnd_mesh_quick_get', 'ieee80211_vnd_mesh_quick_set', 'ieee80211_vnd_mesh_roots_get', 'ieee80211_vnd_mesh_roots_set', 'io_cfg2str', 'is_esp_mesh_duty_signaling', 'is_esp_mesh_ext_assoc', 'is_esp_mesh_ps', 'is_esp_mesh_roots_announce', 'is_esp_mesh_roots_fixed', 'is_esp_mesh_roots_gone', 'is_esp_mesh_roots_yield', 'is_esp_mesh_ssid', 'is_mesh_child', 'is_mesh_last_parent', 'is_my_ie_encrypted', 'is_self_mac_greater', 'is_zero_addr', 'mesh_add_invalid_rc', 'mesh_add_option', 'mesh_adjust_passive_scan_time', 'mesh_bcn_change_timeout', 'mesh_bcn_change_timeout_process', 'mesh_bcn_change_timer_start', 'mesh_candidate_monitor_timeout', 'mesh_candidate_monitor_timeout_process', 'mesh_chain_header_add_ttl', 'mesh_check_conflict_beacon', 'mesh_check_last_rcandidate', 'mesh_check_rc_expire', 'mesh_check_tid_mbox_full', 'mesh_child_clr_ps_duty', 'mesh_child_set_ps_duty', 'mesh_clear_parent_candidate', 'mesh_coding_ie_key', 'mesh_connect_to_candidate', 'mesh_connect_to_router', 'mesh_construct_rmv_announcement', 'mesh_create_task', 'mesh_csa_set_bssid', 'mesh_deinit_cb', 'mesh_disable_parent_switch_monitor', 'mesh_encrypt_ie_plain_key', 'mesh_fill_rmv_sub_child', 'mesh_find_root_competitor', 'mesh_flush_txQ', 'mesh_flush_upstream_packets', 'mesh_free', 'mesh_get_parent_candidate', 'mesh_get_parent_monitor_config', 'mesh_get_rssi_threshold', 'mesh_get_sub_ie', 'mesh_get_subnet_nodes_list', 'mesh_get_subnet_nodes_num', 'mesh_get_tx_pending', 'mesh_get_vnd_roots_len', 'mesh_ie_monitor_timeout', 'mesh_ie_monitor_timeout_process', 'mesh_ie_type2str', 'mesh_init_cb', 'mesh_init_rcandidate', 'mesh_is_better_parent', 'mesh_is_ie_ignored', 'mesh_is_last_rc_existing', 'mesh_is_new_found_conflict_root', 'mesh_is_new_root_found', 'mesh_is_new_root_invalid', 'mesh_is_yield_root', 'mesh_look_for_network', 'mesh_malloc', 'mesh_malloc_rmv_announcement', 'mesh_mutex_lock', 'mesh_mutex_unlock', 'mesh_node_process_cycle', 'mesh_node_process_disconnect', 'mesh_node_process_healing', 'mesh_nwk_add_conflict_roots', 'mesh_nwk_change_layer', 'mesh_nwk_check_conflict_roots', 'mesh_nwk_check_layer', 'mesh_nwk_check_no_parent_found', 'mesh_nwk_delete_timers', 'mesh_nwk_duty_check_allowed', 'mesh_nwk_duty_check_duration_expire', 'mesh_nwk_duty_clr_master_identity', 'mesh_nwk_duty_clr_remaining', 'mesh_nwk_duty_master_is_root', 'mesh_nwk_duty_post_event', 'mesh_nwk_duty_process_remaining', 'mesh_nwk_duty_set_master_identity', 'mesh_nwk_duty_set_remaining', 'mesh_nwk_find_conflict_roots', 'mesh_nwk_find_conflict_roots.part.0', 'mesh_nwk_io_process', 'mesh_nwk_manual_networking', 'mesh_nwk_process_allow_switch', 'mesh_nwk_process_child_event', 'mesh_nwk_process_conflict_discnx', 'mesh_nwk_process_disconnected', 'mesh_nwk_process_ie_change', 'mesh_nwk_process_leaf', 'mesh_nwk_process_look_for_network', 'mesh_nwk_process_no_parent', 'mesh_nwk_process_nvs_settings', 'mesh_nwk_process_reselect', 'mesh_nwk_process_rootless', 'mesh_nwk_process_scan_done', 'mesh_nwk_process_scan_request', 'mesh_nwk_process_vote_done', 'mesh_nwk_process_yield_roots_announce', 'mesh_nwk_process_yield_roots_monitor', 'mesh_nwk_remove_conflict_roots', 'mesh_nwk_task_deinit', 'mesh_nwk_task_main', 'mesh_pack_rmv_announcement', 'mesh_parent_check_root_conflict', 'mesh_parent_insert_candidate', 'mesh_parent_select_done', 'mesh_parse_conflict_roots_ie', 'mesh_parse_option', 'mesh_parse_ps_entire_rule', 'mesh_parse_ps_uplink_rule', 'mesh_pm_set_null', 'mesh_pm_tbtt_start', 'mesh_post_parent_assoc_ie', 'mesh_post_parent_switch_candidate', 'mesh_post_parent_weak_rssi', 'mesh_print_txQ_waiting', 'mesh_process_child_macconnected', 'mesh_process_mcast_cover_node', 'mesh_process_mgmt_announce', 'mesh_process_mgmt_root_switch', 'mesh_process_mgmt_root_waive', 'mesh_process_mgmt_routing_table', 'mesh_process_parent_organized', 'mesh_process_root_candidate', 'mesh_process_roots_ie', 'mesh_process_roots_ie_ttl', 'mesh_process_same_root_candidate', 'mesh_ps_control_get_min_duty', 'mesh_ps_control_set_awake', 'mesh_ps_control_set_sleep', 'mesh_ps_control_timeout', 'mesh_ps_control_timeout_process', 'mesh_ps_get_duties', 'mesh_ps_set_new_duty', 'mesh_ps_tx', 'mesh_recv', 'mesh_recv_add_option', 'mesh_recv_process_flag', 'mesh_register_timer_cb', 'mesh_remove_myself_from_forwarding', 'mesh_root_connect_timeout', 'mesh_root_connect_timeout_process', 'mesh_root_connect_timer_start', 'mesh_root_process_connect', 'mesh_root_process_disconnect', 'mesh_root_process_roots_ie', 'mesh_route_announce_timeout', 'mesh_rt_change_timeout', 'mesh_rt_change_timeout_process', 'mesh_rt_change_timer_start', 'mesh_rx_task_deinit', 'mesh_rx_task_main', 'mesh_scan_done_process_weak', 'mesh_select_is_better_parent', 'mesh_select_parent', 'mesh_select_parent_compute_rank', 'mesh_select_parent_limit_layer2_cap', 'mesh_select_parent_try_layer', 'mesh_select_parent_try_rssi', 'mesh_select_router', 'mesh_select_set_ignore', 'mesh_send_block_deinit', 'mesh_send_block_main', 'mesh_send_process_flag', 'mesh_send_process_topo', 'mesh_send_roots_fixed', 'mesh_send_roots_gone', 'mesh_send_roots_stop', 'mesh_send_stop_vote', 'mesh_set_default_rssi_threshold', 'mesh_set_id', 'mesh_set_ie_crypto_config', 'mesh_set_ie_crypto_funcs', 'mesh_set_ie_crypto_key', 'mesh_set_io_process', 'mesh_set_parent', 'mesh_set_parent_candidate', 'mesh_set_parent_monitor_config', 'mesh_set_root_candidate', 'mesh_set_root_candidate_ie', 'mesh_set_router', 'mesh_set_rssi_threshold', 'mesh_set_self_organized', 'mesh_set_type', 'mesh_sta_auth_expire_time', 'mesh_stop_recv', 'mesh_switch_channel', 'mesh_timer_bcn_change', 'mesh_timer_candidate_monitor', 'mesh_timer_do_process', 'mesh_timer_mie_monitor', 'mesh_timer_ps_control', 'mesh_timer_root_connect', 'mesh_timer_route_announce', 'mesh_timer_rt_change', 'mesh_topo_get_ttl', 'mesh_tx_cb', 'mesh_tx_task_deinit', 'mesh_tx_task_main', 'mesh_tx_tid_stop', 'mesh_update_current_parent', 'mesh_update_ie_rssi', 'mesh_update_rcandidate_rssi', 'mesh_update_route_table', 'mesh_vote_root_candidate', 'mesh_waive_root', 'mesh_wifi_event_cb', 'mesh_wifi_event_deinit', 'mesh_wifi_event_init', 'mesh_xon_deliver_packet', 'mesh_xon_flush_packets', 'mesh_xon_process_disconnected', 'mesh_xon_process_expired', 'mesh_xon_process_no_wnd', 'mesh_xon_task_main', 'nvs_op2str', 'nwk_event_id2str', 'opt_type2str', 'optype2str', 'print_rc_info', 'print_roots_ie', 'print_txupQ_pending', 'reconnect_type2str', 'roots_type2str', 'route_announce_timeout_process', 'route_announce_timer_start', 'route_announce_timer_stop', 'routetype2str', 'scan_result_print', 'scan_status2str', 'tx_msg_id2str', 'tx_state_id2str', 'tx_task_main', 'tx_wifi_err2str', 'txq_opr2str', 'vote_done2str', 'vote_start2str', 'wifi_event_id2str', 'xon_task_main', 'chm_check_channel_is_valid', 'cnx_node_search', 'crc32_le', 'esp_event_handler_register', 'esp_event_handler_unregister', 'esp_mesh_clear_parent_candidate', 'esp_mesh_get_active_duty_cycle', 'esp_mesh_get_ap_assoc_expire', 'esp_mesh_get_network_duty_cycle', 'esp_mesh_get_router_bssid', 'esp_mesh_get_rssi_threshold_internal', 'esp_mesh_get_running_active_duty_cycle', 'esp_mesh_get_storage', 'esp_mesh_is_root_conflicts_allowed', 'esp_mesh_is_roots_found', 'esp_mesh_map_deauth', 'esp_mesh_send_event_internal', 'esp_mesh_set_active_duty_cycle', 'esp_mesh_set_ie_crypto_funcs_internal', 'esp_mesh_set_ie_crypto_key_internal', 'esp_mesh_set_network_duty_cycle', 'esp_mesh_set_parent_candidate', 'esp_mesh_set_parent_monitor_config', 'esp_mesh_set_router_bssid', 'esp_mesh_set_rssi_threshold_internal', 'esp_mesh_sta_disassoc', 'esp_mesh_switch_channel_internal', 'esp_wifi_ap_get_sta_list', 'esp_wifi_connect', 'esp_wifi_deauth_sta', 'esp_wifi_disconnect', 'esp_wifi_get_beacon_interval', 'esp_wifi_get_config', 'esp_wifi_get_mac', 'esp_wifi_get_mode', 'esp_wifi_get_ps', 'esp_wifi_mesh_reg_rxcb', 'esp_wifi_mesh_tx', 'esp_wifi_scan_get_ap_num', 'esp_wifi_scan_get_cur_ap_info', 'esp_wifi_scan_get_cur_ap_record', 'esp_wifi_scan_sort_ap_records', 'esp_wifi_scan_sort_get_cur_ap_info', 'esp_wifi_scan_sort_get_cur_ap_record', 'esp_wifi_scan_start', 'esp_wifi_scan_stop', 'esp_wifi_set_beacon_interval', 'esp_wifi_set_config', 'esp_wifi_set_country', 'esp_wifi_set_mode', 'esp_wifi_set_non_mesh_connections', 'esp_wifi_set_ps', 'esp_wifi_vnd_mesh_deinit', 'esp_wifi_vnd_mesh_get', 'esp_wifi_vnd_mesh_init', 'esp_wifi_vnd_mesh_set', 'esp_wifi_vnd_roots_set', 'hal_get_tsf_time', 'ic_get_random', 'ieee80211_hostap_send_beacon_process', 'ieee80211_hostapd_beacon_txcb', 'ieee80211_public_action_send_mesh_awake', 'ieee80211_sta_is_connected', 'ieee80211_vnd_mesh_fully_associated', 'ieee80211_vnd_mesh_update_beacon', 'mesh_printf', 'pm_check_state', 'pm_go_to_sleep', 'pm_go_to_wake', 'pm_is_dream', 'pm_is_open', 'pm_is_sleeping', 'pm_is_waked', 'pm_send_nullfunc', 'pm_stop', 'pm_tx_null_data_done_process', 'ppCheckTxQIdle', 'snprintf', 'sprintf', 'wDev_Mesh_Set_TBTT', 'wifi_disconnect_process', 'wifi_get_macaddr', 'wifi_log', 'wifi_mesh_event_post', 'osi_slot_0', 'osi_slot_4', 'osi_slot_8', 'osi_slot_12', 'osi_slot_16', 'osi_slot_20', 'osi_slot_24', 'osi_slot_28', 'osi_slot_32', 'osi_slot_36', 'osi_slot_40', 'osi_slot_44', 'osi_slot_48', 'osi_slot_52', 'osi_slot_56', 'osi_slot_60', 'osi_slot_64', 'osi_slot_68', 'osi_slot_72', 'osi_slot_76', 'osi_slot_80', 'osi_slot_84', 'osi_slot_88', 'osi_slot_92', 'osi_slot_96', 'osi_slot_100', 'osi_slot_104', 'osi_slot_108', 'osi_slot_112', 'osi_slot_116', 'osi_slot_120', 'osi_slot_124', 'osi_slot_128', 'osi_slot_132', 'osi_slot_136', 'osi_slot_140', 'osi_slot_144', 'osi_slot_148', 'osi_slot_152', 'osi_slot_156', 'osi_slot_160', 'osi_slot_164', 'osi_slot_168', 'osi_slot_172', 'osi_slot_176', 'osi_slot_180', 'osi_slot_184', 'osi_slot_188', 'osi_slot_192', 'osi_slot_196', 'osi_slot_200', 'osi_slot_204', 'osi_slot_208', 'osi_slot_212', 'osi_slot_216', 'osi_slot_220', 'osi_slot_224', 'osi_slot_228', 'osi_slot_232', 'osi_slot_236', 'osi_slot_240', 'osi_slot_244', 'osi_slot_248', 'osi_slot_252', 'osi_slot_256', 'osi_slot_260', 'osi_slot_264', 'osi_slot_268', 'osi_slot_272', 'osi_slot_276', 'osi_slot_280', 'osi_slot_284', 'osi_slot_288', 'osi_slot_292', 'osi_slot_296', 'osi_slot_300', 'osi_slot_304', 'osi_slot_308', 'osi_slot_312', 'osi_slot_316', 'osi_slot_320', 'osi_slot_324', 'osi_slot_328', 'osi_slot_332', 'osi_slot_336', 'osi_slot_340', 'osi_slot_344', 'osi_slot_348', 'osi_slot_352', 'osi_slot_356', 'osi_slot_360', 'osi_slot_364', 'osi_slot_368', 'osi_slot_372', 'osi_slot_376', 'osi_slot_380', 'osi_slot_384', 'osi_slot_388', 'osi_slot_392', 'osi_slot_396', 'osi_slot_400', 'osi_slot_404', 'osi_slot_408', 'osi_slot_412', 'osi_slot_416', 'osi_slot_420', 'osi_slot_424', 'osi_slot_428', 'osi_slot_432', 'osi_slot_436', 'osi_slot_440', 'osi_slot_444', 'osi_slot_448', 'osi_slot_452', 'osi_slot_456', 'osi_slot_460', 'osi_slot_464', 'osi_slot_468', 'osi_slot_472', 'osi_slot_476', 'osi_slot_480', 'osi_slot_484', 'osi_slot_488', 'osi_slot_492', 'osi_slot_496', 'osi_slot_500', 'osi_slot_504', 'osi_slot_508', 'mesh_fp_0', 'mesh_fp_4', 'mesh_fp_8', 'mesh_fp_12', 'mesh_fp_16', 'mesh_fp_20', 'mesh_fp_24', 'mesh_fp_28', 'mesh_fp_32', 'mesh_fp_36', 'mesh_fp_40', 'mesh_fp_44', 'mesh_fp_48', 'mesh_fp_52', 'mesh_fp_56', 'mesh_fp_60', '__divsf3', '__eqsf2', '__extendsfdf2', '__floatunsisf', '__gesf2', '__gtsf2', '__lesf2', '__ltsf2']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'g_is_mesh_started': (['.bss.g_is_mesh_started'], 5632, 1), 'g_is_root_fixed': (['.bss.g_is_root_fixed'], 5636, 1), 'g_is_standalone_sta': (['.bss.g_is_standalone_sta'], 5640, 1), 'g_is_wifi_connected': (['.bss.g_is_wifi_connected'], 5644, 1), 'g_is_wifi_connecting': (['.bss.g_is_wifi_connecting'], 5648, 1), 'g_is_wifi_disconnecting': (['.bss.g_is_wifi_disconnecting'], 5652, 1), 'g_mesh_ann_interval': (['.data.g_mesh_ann_interval'], 5656, 8), 'g_mesh_cfg_attemps': (['.bss.g_mesh_cfg_attemps'], 5664, 16), 'g_mesh_cfg_switch_parent': (['.bss.g_mesh_cfg_switch_parent'], 5680, 20), 'g_mesh_cfg_vote_percent': (['.data.g_mesh_cfg_vote_percent'], 5700, 4), 'g_mesh_chain': (['.bss.g_mesh_chain'], 5704, 4), 'g_mesh_conn': (['.bss.g_mesh_conn'], 5712, 712), 'g_mesh_current_parent': (['.bss.g_mesh_current_parent'], 6424, 92), 'g_mesh_dfs_compensation_ms': (['.data.g_mesh_dfs_compensation_ms'], 6516, 4), 'g_mesh_ext_cfg': (['.bss.g_mesh_ext_cfg'], 6520, 208), 'g_mesh_ext_vote_state': (['.bss.g_mesh_ext_vote_state'], 6728, 28), 'g_mesh_ie': (['.bss.g_mesh_ie'], 6756, 58), 'g_mesh_manual_nwk': (['.bss.g_mesh_manual_nwk'], 6816, 8), 'g_mesh_max_layer': (['.data.g_mesh_max_layer'], 6824, 2), 'g_mesh_monitor_parent_beacon_count': (['.data.g_mesh_monitor_parent_beacon_count'], 6828, 4), 'g_mesh_nvs_settings': (['.bss.g_mesh_nvs_settings'], 6832, 4), 'g_mesh_packet_lifetime': (['.data.g_mesh_packet_lifetime'], 6836, 4), 'g_mesh_passive_scan_time': (['.data.g_mesh_passive_scan_time'], 6840, 4), 'g_mesh_rmv_opt': (['.bss.g_mesh_rmv_opt'], 6844, 77), 'g_mesh_root_healing_delay': (['.data.g_mesh_root_healing_delay'], 6924, 4), 'g_mesh_rt_capacity': (['.data.g_mesh_rt_capacity'], 6928, 4), 'g_mesh_self_map_addr': (['.bss.g_mesh_self_map_addr'], 6932, 6), 'g_mesh_self_sta_addr': (['.bss.g_mesh_self_sta_addr'], 6940, 6), 'g_mesh_stop_event_group': (['.bss.g_mesh_stop_event_group'], 6948, 4), 'g_mesh_stop_reconnection': (['.bss.g_mesh_stop_reconnection'], 6952, 4), 'g_mesh_xon_cfg_qsize': (['.bss.g_mesh_xon_cfg_qsize'], 6956, 4), 'libmesh_reversion_git': (['.data.libmesh_reversion_git'], 6960, 4), 'mesh_conn_leave': (['.bss.mesh_conn_leave'], 6968, 712), 'mesh_conn_mutex': (['.bss.mesh_conn_mutex'], 7680, 4), 'mesh_ioctl_sem': (['.bss.mesh_ioctl_sem'], 7684, 4), 'mesh_multi_recv_ack': (['.bss.mesh_multi_recv_ack'], 7688, 240), 'mesh_multi_send_ack': (['.bss.mesh_multi_send_ack'], 7928, 14), 'mesh_myself_mbox': (['.bss.mesh_myself_mbox'], 7944, 12), 'mesh_ps_keep_cnx': (['.bss.mesh_ps_keep_cnx'], 7960, 48), 'mesh_self_xonseq': (['.bss.mesh_self_xonseq'], 8008, 12), 'mesh_tcpip_mbox': (['.bss.mesh_tcpip_mbox'], 8020, 12), 'mesh_timer_info': (['.data.mesh_timer_info'], 8032, 64), 'mesh_xmit_state_mbox': (['.bss.mesh_xmit_state_mbox'], 8096, 12), 'mesh_xon': (['.bss.mesh_xon'], 8108, 16), 's_mesh_beacon_interval': (['.data.s_mesh_beacon_interval'], 8124, 4), 's_mesh_running_channel': (['.bss.s_mesh_running_channel'], 8128, 1), 's_mesh_send_mutex': (['.bss.s_mesh_send_mutex'], 8132, 4), 's_mesh_stop_mutex': (['.bss.s_mesh_stop_mutex'], 8136, 4), 'MESH_ZERO_ADDR': (['.bss.MESH_ZERO_ADDR'], 8140, 6), 'MESH_BCAST_ADDR': (['.data.MESH_BCAST_ADDR'], 8148, 6), 'esp_mesh_remain_nwk_duty': (['.bss.esp_mesh_remain_nwk_duty', '.bss.esp_mesh_remain_nwk_duty', '.data.esp_mesh_remain_nwk_duty'], 8156, 15), 'mesh_w51_is_roots_found_13': (['.bss.is_roots_found.13', '.bss.mesh_w51_is_roots_found_13', '.data.mesh_w51_is_roots_found_13'], 8172, 1), 'iv': (['.bss.iv', '.bss.iv', '.data.iv'], 8176, 16), 'mesh_w51_last_parent_layer_2': (['.bss.last_parent_layer.2', '.bss.mesh_w51_last_parent_layer_2', '.data.mesh_w51_last_parent_layer_2'], 8192, 2), 'mesh_w51_max_ie_len_11': (['.bss.max_ie_len.11', '.bss.mesh_w51_max_ie_len_11', '.data.mesh_w51_max_ie_len_11'], 8196, 4), 'mesh_w51_mesh_sub_ie_3': (['.bss.mesh_sub_ie.3', '.bss.mesh_w51_mesh_sub_ie_3', '.data.mesh_w51_mesh_sub_ie_3'], 8200, 16), 'mesh_w51_monitor_count_1': (['.bss.monitor_count.1', '.bss.mesh_w51_monitor_count_1', '.data.mesh_w51_monitor_count_1'], 8216, 1), 'mesh_w51_monitor_time_start_5': (['.bss.monitor_time_start.5', '.bss.mesh_w51_monitor_time_start_5', '.data.mesh_w51_monitor_time_start_5'], 8224, 8), 'mesh_w51_post_event_time_14': (['.bss.post_event_time.14', '.bss.mesh_w51_post_event_time_14', '.data.mesh_w51_post_event_time_14'], 8232, 8), 'mesh_w51_post_event_time_7': (['.bss.post_event_time.7', '.bss.mesh_w51_post_event_time_7', '.data.mesh_w51_post_event_time_7'], 8240, 8), 'mesh_w51_roots_found_time_12': (['.bss.roots_found_time.12', '.bss.mesh_w51_roots_found_time_12', '.data.mesh_w51_roots_found_time_12'], 8248, 8), 'mesh_w51_rx_bcn_count_0': (['.bss.rx_bcn_count.0', '.bss.mesh_w51_rx_bcn_count_0', '.data.mesh_w51_rx_bcn_count_0'], 8256, 4), 's_is_probe_requested': (['.bss.s_is_probe_requested', '.bss.s_is_probe_requested', '.data.s_is_probe_requested'], 8260, 1), 's_mesh_conflict_roots': (['.bss.s_mesh_conflict_roots', '.bss.s_mesh_conflict_roots', '.data.s_mesh_conflict_roots'], 8264, 4), 's_mesh_ie_crypto_funcs': (['.bss.s_mesh_ie_crypto_funcs', '.bss.s_mesh_ie_crypto_funcs', '.data.s_mesh_ie_crypto_funcs'], 8268, 8), 's_mesh_ie_crypto_key': (['.bss.s_mesh_ie_crypto_key', '.bss.s_mesh_ie_crypto_key', '.data.s_mesh_ie_crypto_key'], 8276, 32), 's_mesh_monitor_parent_cfg': (['.bss.s_mesh_monitor_parent_cfg', '.bss.s_mesh_monitor_parent_cfg', '.data.s_mesh_monitor_parent_cfg'], 8308, 2), 's_mesh_parent_candidate': (['.bss.s_mesh_parent_candidate', '.bss.s_mesh_parent_candidate', '.data.s_mesh_parent_candidate'], 8312, 184), 's_mesh_roots_ie_life': (['.bss.s_mesh_roots_ie_life', '.bss.s_mesh_roots_ie_life', '.data.s_mesh_roots_ie_life'], 8496, 32), 's_mesh_rssi_threshold': (['.bss.s_mesh_rssi_threshold', '.bss.s_mesh_rssi_threshold', '.data.s_mesh_rssi_threshold'], 8528, 12), 's_parent_monitor_assoc_time': (['.bss.s_parent_monitor_assoc_time', '.bss.s_parent_monitor_assoc_time', '.data.s_parent_monitor_assoc_time'], 8544, 8), 's_parent_monitor_weak_time': (['.bss.s_parent_monitor_weak_time', '.bss.s_parent_monitor_weak_time', '.data.s_parent_monitor_weak_time'], 8552, 8), 's_parent_worse_rssi_time': (['.bss.s_parent_worse_rssi_time', '.bss.s_parent_worse_rssi_time', '.data.s_parent_worse_rssi_time'], 8560, 8), 's_ps_device_duty': (['.bss.s_ps_device_duty', '.bss.s_ps_device_duty', '.data.s_ps_device_duty'], 8568, 1), 's_ps_device_duty_type': (['.bss.s_ps_device_duty_type', '.bss.s_ps_device_duty_type', '.data.s_ps_device_duty_type'], 8572, 1), 's_ps_parent_duty': (['.bss.s_ps_parent_duty', '.bss.s_ps_parent_duty', '.data.s_ps_parent_duty'], 8576, 1), 's_ps_parent_duty_type': (['.bss.s_ps_parent_duty_type', '.bss.s_ps_parent_duty_type', '.data.s_ps_parent_duty_type'], 8580, 1), 's_recv_bcn_count': (['.bss.s_recv_bcn_count', '.bss.s_recv_bcn_count', '.data.s_recv_bcn_count'], 8584, 4), 'mesh_w51_signaling_token_8': (['.bss.signaling_token.8', '.bss.mesh_w51_signaling_token_8', '.data.mesh_w51_signaling_token_8'], 8588, 4), 'wifi_vnd_ext_mesh_roots': (['.bss.wifi_vnd_ext_mesh_roots', '.bss.wifi_vnd_ext_mesh_roots', '.data.wifi_vnd_ext_mesh_roots'], 8592, 32), 'mesh_w51_candidate_rssi_4': (['.data.candidate_rssi.4', '.bss.mesh_w51_candidate_rssi_4', '.data.mesh_w51_candidate_rssi_4'], 8624, 1), 'ann_time_start': (['.bss.ann_time_start', '.bss.ann_time_start', '.data.ann_time_start'], 8632, 8), 'bcn_change_timer': (['.bss.bcn_change_timer', '.bss.bcn_change_timer', '.data.bcn_change_timer'], 8640, 20), 'candidate_monitor_timer': (['.bss.candidate_monitor_timer', '.bss.candidate_monitor_timer', '.data.candidate_monitor_timer'], 8660, 20), 'mesh_w51_cnx_backoff_30': (['.bss.cnx_backoff.30', '.bss.mesh_w51_cnx_backoff_30', '.data.mesh_w51_cnx_backoff_30'], 8680, 1), 'g_mesh_last_parent': (['.bss.g_mesh_last_parent', '.bss.g_mesh_last_parent', '.data.g_mesh_last_parent'], 8684, 116), 'g_mesh_last_parent_chain': (['.bss.g_mesh_last_parent_chain', '.bss.g_mesh_last_parent_chain', '.data.g_mesh_last_parent_chain'], 8800, 4), 'g_mesh_last_parent_ie': (['.bss.g_mesh_last_parent_ie', '.bss.g_mesh_last_parent_ie', '.data.g_mesh_last_parent_ie'], 8804, 58), 'is_nwk_running': (['.bss.is_nwk_running', '.bss.is_nwk_running', '.data.is_nwk_running'], 8864, 1), 'mesh_w51_last_event_id_1': (['.bss.last_event_id.1', '.bss.mesh_w51_last_event_id_1', '.data.mesh_w51_last_event_id_1'], 8868, 4), 'mesh_w51_max_voter_num_33': (['.bss.max_voter_num.33', '.bss.mesh_w51_max_voter_num_33', '.data.mesh_w51_max_voter_num_33'], 8872, 4), 'mesh_nwk_mbox': (['.bss.mesh_nwk_mbox', '.bss.mesh_nwk_mbox', '.data.mesh_nwk_mbox'], 8876, 12), 'mesh_nwk_task': (['.bss.mesh_nwk_task', '.bss.mesh_nwk_task', '.data.mesh_nwk_task'], 8888, 4), 'mesh_ps_cnt': (['.bss.mesh_ps_cnt', '.bss.mesh_ps_cnt', '.data.mesh_ps_cnt'], 8892, 6), 'mesh_ps_control': (['.bss.mesh_ps_control', '.bss.mesh_ps_control', '.data.mesh_ps_control'], 8904, 80), 'mesh_timer_func': (['.bss.mesh_timer_func', '.bss.mesh_timer_func', '.data.mesh_timer_func'], 8984, 4), 'mie_log_time_start': (['.bss.mie_log_time_start', '.bss.mie_log_time_start', '.data.mie_log_time_start'], 8988, 4), 'mie_monitor_timer': (['.bss.mie_monitor_timer', '.bss.mie_monitor_timer', '.data.mie_monitor_timer'], 8992, 20), 'ps_control_timer': (['.bss.ps_control_timer', '.bss.ps_control_timer', '.data.ps_control_timer'], 9012, 20), 'retry_attemps': (['.bss.retry_attemps', '.bss.retry_attemps', '.data.retry_attemps'], 9032, 4), 'root_connect_timer': (['.bss.root_connect_timer', '.bss.root_connect_timer', '.data.root_connect_timer'], 9036, 20), 'route_announce_timer': (['.bss.route_announce_timer', '.bss.route_announce_timer', '.data.route_announce_timer'], 9056, 20), 's_extra_scan_attempts': (['.bss.s_extra_scan_attempts', '.bss.s_extra_scan_attempts', '.data.s_extra_scan_attempts'], 9076, 4), 'mesh_w51_s_final_struggle_32': (['.bss.s_final_struggle.32', '.bss.mesh_w51_s_final_struggle_32', '.data.mesh_w51_s_final_struggle_32'], 9080, 1), 's_first_short_time_retries': (['.bss.s_first_short_time_retries', '.bss.s_first_short_time_retries', '.data.s_first_short_time_retries'], 9084, 4), 's_history_root_backoff': (['.bss.s_history_root_backoff', '.bss.s_history_root_backoff', '.data.s_history_root_backoff'], 9088, 1), 's_is_parent_set': (['.bss.s_is_parent_set', '.bss.s_is_parent_set', '.data.s_is_parent_set'], 9092, 1), 's_layer_backoff_times': (['.bss.s_layer_backoff_times', '.bss.s_layer_backoff_times', '.data.s_layer_backoff_times'], 9096, 1), 's_mesh_last_layer': (['.bss.s_mesh_last_layer', '.bss.s_mesh_last_layer', '.data.s_mesh_last_layer'], 9100, 2), 's_mesh_last_rcandidate': (['.bss.s_mesh_last_rcandidate', '.bss.s_mesh_last_rcandidate', '.data.s_mesh_last_rcandidate'], 9104, 12), 's_mesh_print_scan_result_enable': (['.bss.s_mesh_print_scan_result_enable', '.bss.s_mesh_print_scan_result_enable', '.data.s_mesh_print_scan_result_enable'], 9116, 1), 's_mesh_rcandidate': (['.bss.s_mesh_rcandidate', '.bss.s_mesh_rcandidate', '.data.s_mesh_rcandidate'], 9120, 10), 's_mesh_root_addr': (['.bss.s_mesh_root_addr', '.bss.s_mesh_root_addr', '.data.s_mesh_root_addr'], 9132, 6), 's_mesh_rt_change_dbg': (['.bss.s_mesh_rt_change_dbg', '.bss.s_mesh_rt_change_dbg', '.data.s_mesh_rt_change_dbg'], 9140, 1), 's_mesh_scan_req': (['.bss.s_mesh_scan_req', '.bss.s_mesh_scan_req', '.data.s_mesh_scan_req'], 9144, 1), 's_monitor_timer_interval': (['.bss.s_monitor_timer_interval', '.bss.s_monitor_timer_interval', '.data.s_monitor_timer_interval'], 9148, 4), 's_parent_cyclic_list': (['.bss.s_parent_cyclic_list', '.bss.s_parent_cyclic_list', '.data.s_parent_cyclic_list'], 9152, 8), 's_parent_idle_list': (['.bss.s_parent_idle_list', '.bss.s_parent_idle_list', '.data.s_parent_idle_list'], 9160, 8), 's_parent_map_list': (['.bss.s_parent_map_list', '.bss.s_parent_map_list', '.data.s_parent_map_list'], 9168, 8), 's_parent_root_children_list': (['.bss.s_parent_root_children_list', '.bss.s_parent_root_children_list', '.data.s_parent_root_children_list'], 9176, 8), 's_parent_rssi_threshold': (['.bss.s_parent_rssi_threshold', '.bss.s_parent_rssi_threshold', '.data.s_parent_rssi_threshold'], 9184, 12), 's_root_connect_timer_armed': (['.bss.s_root_connect_timer_armed', '.bss.s_root_connect_timer_armed', '.data.s_root_connect_timer_armed'], 9196, 4), 's_rssi_backoff_times': (['.bss.s_rssi_backoff_times', '.bss.s_rssi_backoff_times', '.data.s_rssi_backoff_times'], 9200, 1), 's_sta_cnx_times': (['.bss.s_sta_cnx_times', '.bss.s_sta_cnx_times', '.data.s_sta_cnx_times'], 9204, 4), 's_sta_discnx_times': (['.bss.s_sta_discnx_times', '.bss.s_sta_discnx_times', '.data.s_sta_discnx_times'], 9208, 4), 's_vote_expire_list': (['.bss.s_vote_expire_list', '.bss.s_vote_expire_list', '.data.s_vote_expire_list'], 9212, 8), 's_vote_invalid_list': (['.bss.s_vote_invalid_list', '.bss.s_vote_invalid_list', '.data.s_vote_invalid_list'], 9220, 8), 's_vote_ps_times': (['.bss.s_vote_ps_times', '.bss.s_vote_ps_times', '.data.s_vote_ps_times'], 9228, 4), 's_vote_rc_times': (['.bss.s_vote_rc_times', '.bss.s_vote_rc_times', '.data.s_vote_rc_times'], 9232, 4), 's_vote_scan_times': (['.bss.s_vote_scan_times', '.bss.s_vote_scan_times', '.data.s_vote_scan_times'], 9236, 4), 'vote_log_time_start': (['.bss.vote_log_time_start', '.bss.vote_log_time_start', '.data.vote_log_time_start'], 9240, 8), 'vote_log_time_stop': (['.bss.vote_log_time_stop', '.bss.vote_log_time_stop', '.data.vote_log_time_stop'], 9248, 8), 's_mesh_scan_done': (['.data.s_mesh_scan_done', '.bss.s_mesh_scan_done', '.data.s_mesh_scan_done'], 9256, 1), 's_monitor_parent_config': (['.data.s_monitor_parent_config', '.bss.s_monitor_parent_config', '.data.s_monitor_parent_config'], 9260, 2), 'WIFI_EVENT': ([], 9264, 4), 'WIFI_MESH_EVENT': ([], 9268, 4), 'esp_mesh_appie': ([], 15296, 4), 'esp_mesh_ps_duty': ([], 15300, 27), 'esp_mesh_quick_funcs': ([], 15104, 176), 'g_log_level': ([], 9416, 4), 'g_mesh_init_ps_type': ([], 15336, 4), 'g_mesh_is_root': ([], 13948, 1), 'g_mesh_is_started': ([], 15332, 1), 'g_mesh_self_organized': ([], 9432, 4), 'g_mesh_topology': ([], 15328, 4), 'g_wifi_global_lock': ([], 2116, 4), 'is_esp_mesh_assoc': ([], 9444, 4)}

ARITY = {
    # arity sweep (verifier-audit-02/arity): registers retail callers set up that the C definitions take.
    "esp_mesh_find_conflict_root": 3,
    "esp_mesh_remove_conflict_root": 3,
    "esp_mesh_update_conflict_root": 4,
    "wifi_log": 0,
    "osi_slot_264": 0,
    "osi_slot_184": 0,
    "esp_mesh_get_router_bssid": 1,
    "esp_mesh_set_router_bssid": 1,
    "esp_mesh_get_ap_connections": 0,
    "esp_wifi_disconnect": 0,
    "mesh_nwk_duty_clr_remaining": 0,
    "esp_mesh_get_child_num": 0,
    "route_announce_timer_stop": 0,
    "mesh_nwk_delete_timers": 0,
    "esp_mesh_set_rssi_threshold": 1,
    "esp_mesh_match_self": 1,
    "esp_mesh_ie_update_rssi": 1,
    "esp_mesh_set_ie.constprop.0.isra.0": 1,
    "mesh_set_root_candidate_ie": 1,
    "esp_mesh_clear_parent.constprop.0.isra.0": 0,
    "esp_mesh_clear_parent.part.0": 1,
    "osi_slot_120": 1,
    "osi_slot_152": 1,
    "esp_mesh_send_rtable_ack": 1,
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
# mesh_set_root_candidate_ie remains a0-only in ARITY by default, but the opt-in table below
# records a0..a3 for its real callers. Retail reads a1 as the candidate RSSI (`sb a1,15(sp)`),
# a2 as the byte stored at g_mesh_ie+45, and a3 in the +0x22 slot-selection branch.
import json as _json
from pathlib import Path as _Path
LIVE_ARGS = _json.loads((_Path(__file__).resolve().parent / "mesh_live_args.json").read_text())


# Only these retail bodies call mesh_set_root_candidate_ie. Opting them in keeps fabricated
# calls from any other target at ARITY's old a0-only observation while recording the a1..a3
# values the retail callee actually reads (libmesh-callee-args-01).
ROOT_CANDIDATE_ARGS_TARGETS = frozenset({
    "esp_mesh_clear_parent.part.0",
    "esp_mesh_parent_select",
    "mesh_check_rc_expire",
    "mesh_nwk_manual_networking",
    "mesh_nwk_process_rootless",
    "mesh_nwk_process_vote_done",
    "mesh_nwk_task_main",
    "mesh_parent_select_done",
    "mesh_process_root_candidate",
    "mesh_vote_root_candidate",
})


def recorded_args(machine, callback):
    """Argument registers recorded for CALLBACK in MACHINE's target body."""
    if callback == "mesh_set_root_candidate_ie" and machine.name in ROOT_CANDIDATE_ARGS_TARGETS:
        return LIVE_ARGS[callback]
    if callback in ARITY or callback.endswith("2str") or callback not in LIVE_ARGS:
        return list(range(4))[:1 if callback.endswith("2str") else ARITY.get(callback, 2)]
    return LIVE_ARGS[callback]


def stub_asm(selected):
    lines = ['.section .wave51_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w51_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


# Scan-result feed (opt-in, lane D 2026-11-29). The generic stubs return one RET slot
# per callee and never fill the caller's buffers, so a caller's loop over the net80211
# scan-result getters (esp_wifi_scan[_sort]_get_cur_ap_info/_record) never saw an AP.
# A case of a SCAN_FEED_TARGETS body that writes SCAN_FEED_MAGIC at arena+SCAN_FEED_OFF
# instead gets those getters' behaviour (targets/esp32c3/baseline/main/rate_helpers/
# esp_wifi_scan[_sort]_get_cur_ap_{info,record}.c) over a table of up to SCAN_FEED_MAX
# BSS entries, fetched in order. No existing case holds the magic, so their streams and
# observations are unchanged. wave50_callbacks uses the same functions.
# Entry layout (SCAN_FEED_ENTRY bytes, after the magic and count words): bssid[6],
# ssid_len, ssid[32], primary (record +39), second (record +40, word), rssi (record +44),
# authmode (record +48, word), flags (bit 0: mesh IE present, bit 1: mesh assoc/router
# IE present), mesh IE[62], assoc IE[13].
SCAN_FEED_TARGETS = frozenset({"esp_mesh_scan_done"})
SCAN_FEED_OFF = 0x2b00
SCAN_FEED_MAGIC = 0x46454544
SCAN_FEED_MAX = 3
SCAN_FEED_ENTRY = 120
SCAN_FEED_INFO = ("esp_wifi_scan_sort_get_cur_ap_info", "esp_wifi_scan_get_cur_ap_info")
SCAN_FEED_RECORD = ("esp_wifi_scan_sort_get_cur_ap_record", "esp_wifi_scan_get_cur_ap_record")


def scan_feed_snapshot(memory):
    """The feed of one case, read once from its initial arena image (verify.py's
    Machine.run calls this before each run, identically for retail and candidate). The
    stubs serve only this copy, never the live words, so code under test cannot change
    its own stubs' answers by writing the feed region (which lies inside the compared
    arena). None: no feed (also whenever the CPU is driven without Machine.run, e.g. by
    seqdiff, which never sets machine.scan_feed)."""
    memory = bytes(memory)
    if memory[SCAN_FEED_OFF:SCAN_FEED_OFF + 4] != SCAN_FEED_MAGIC.to_bytes(4, "little"):
        return None
    count = min(int.from_bytes(memory[SCAN_FEED_OFF + 4:SCAN_FEED_OFF + 8], "little"), SCAN_FEED_MAX)
    start = SCAN_FEED_OFF + 8
    return count, memory[start:start + SCAN_FEED_MAX * SCAN_FEED_ENTRY]


def scan_feed_handles(callback, machine):
    return callback in SCAN_FEED_INFO + SCAN_FEED_RECORD and getattr(machine, "scan_feed", None) is not None


def scan_feed_serve(machine, callback, arena, cpu, a0, a1, a2):
    """Return value of one getter call; fills *a1 (info) or a1/a2 (record) like net80211."""
    count, table = machine.scan_feed
    fetched = sum(1 for c in machine.band_calls if c[0] in SCAN_FEED_RECORD)
    if callback in SCAN_FEED_RECORD:
        fetched -= 1  # this call is already in band_calls
    if fetched >= count:
        return 0xffffffff  # no BSS left: both getters return -1
    e = table[fetched * SCAN_FEED_ENTRY:(fetched + 1) * SCAN_FEED_ENTRY]
    mesh, assoc = e[43] & 1, e[43] & 2
    size = 58 if a0 in (1, 9) else 62
    if callback in SCAN_FEED_INFO:
        if not 0x400000 <= a1 < 0x900000:
            return 258 if callback == SCAN_FEED_INFO[0] else 0
        n = 0
        if a0 in (1, 9, 16, 24):
            n = (size if mesh else 0) + (13 if a0 in (9, 24) and assoc else 0)
        elif a0 == 8:
            n = 13 if assoc else 0
        cpu.mem_write(a1, struct.pack("<I", n))
        return 0
    if 0x400000 <= a1 < 0x900000:
        rec = bytearray(92)
        ssid_len = min(e[6], 32)
        rec[6:6 + ssid_len] = e[7:7 + ssid_len]
        rec[0:6] = e[0:6]
        rec[39] = e[39]
        rec[40:44] = struct.pack("<I", e[40])
        rec[44] = e[41]
        rec[48:52] = struct.pack("<I", e[42])
        cpu.mem_write(a1, bytes(rec))
    elif callback == SCAN_FEED_RECORD[0]:
        return 258
    if 0x400000 <= a2 < 0x900000:
        if a0 in (1, 9, 16, 24) and mesh:
            cpu.mem_write(a2, e[44:44 + size])
            if a0 in (9, 24) and assoc:
                cpu.mem_write(a2 + size, e[106:119])
        elif a0 == 8 and assoc:
            cpu.mem_write(a2, e[106:119])
    return 0
    if not 0x400000 <= a1 < 0x900000:
        return 258
    rec = bytearray(92)
    ssid_len = min(e[6], 32)
    rec[6:6 + ssid_len] = e[7:7 + ssid_len]
    rec[0:6] = e[0:6]
    rec[39] = e[39]
    rec[40:44] = struct.pack("<I", e[40])
    rec[44] = e[41]
    rec[48:52] = struct.pack("<I", e[42])
    cpu.mem_write(a1, bytes(rec))
    if 0x400000 <= a2 < 0x900000:
        if a0 in (1, 9, 16, 24) and mesh:
            cpu.mem_write(a2, e[44:44 + size])
            if a0 in (9, 24) and router:
                cpu.mem_write(a2 + size, e[106:119])
        elif a0 == 8 and router:
            cpu.mem_write(a2, e[106:119])
    return 0


# Vote-count feed (opt-in, coord-2 2026-11-30, evidence/libmesh-votes-01). The
# generic stubs for mesh_find_root_competitor and mesh_process_root_candidate return a RET
# slot and never write the vote counters their caller passes, so esp_mesh_parent_select's
# vote paths always saw 0 votes of 0 voters. A case of a VOTE_FEED_TARGETS body that
# writes VOTE_FEED_MAGIC at arena+VOTE_FEED_OFF instead gets the retail callees' effect
# on those counters (libmesh mesh_parent.o; offsets in the fixture README):
#   mesh_find_root_competitor(type, list, list, u16 *votes /a3/, u16 *voters /a4/, flag)
#     a4 == 0: returns 0x4008 and writes nothing (+0x1a); otherwise returns 0 (+0x194).
#     The counters change only in esp_mesh_compute_votes, once per candidate node
#     (_mesh_find_root_competitor +0x29e): *voters += 1, and *votes += 1 when the
#     node's candidate is this node (+0xd0, +0xe8). So both only grow, by d_votes <=
#     d_voters <= 510 (two lists of at most 255 nodes, count byte at +4).
#   mesh_process_root_candidate(type, u16 *votes /a1/, u16 *voters /a2/)
#     a2 == 0: returns 0x4008 and writes nothing (+0x12); otherwise returns 0 (+0x1aa),
#     after at most one esp_mesh_compute_votes over its own IE (+0x11a): the counters
#     grow by (0, 0), (0, 1) or (1, 1).
# Counters are u16 (lhu/addi/sh, so they wrap) and the writes skip a NULL pointer, as
# esp_mesh_compute_votes does (+0xcc, +0xda). The deltas come from the case's initial
# arena (u16 d_votes, d_voters per callee, after the magic), read once before the run:
# never the live words. No existing case holds the magic, so other streams are unchanged.
VOTE_FEED_TARGETS = frozenset({"esp_mesh_parent_select"})
VOTE_FEED_OFF = 0x2c80  # bufs[3]: esp_mesh_parent_select ignores a2/a3 (retail never reads them)
VOTE_FEED_MAGIC = 0x45544f56  # "VOTE"
# Finders whose retail result is a 0/1 flag, not a node (review 47 R-G): esp_mesh_ap_list_find_expire
# returns 0 at +0x4, +0x40 and +0x4c and 1 at +0x50 (libmesh mesh_common.o). The generic `*_find_*` model
# below returns a node pointer, which the screen-(i) set {0, 1} then counts as out of domain.
ZERO_ONE_FINDERS = ("esp_mesh_ap_list_find_expire",)
VOTE_FEED_CALLEES = {"mesh_find_root_competitor": (3, 4), "mesh_process_root_candidate": (1, 2)}


def vote_feed_snapshot(memory):
    """{callee: (d_votes, d_voters)} of one case, or None without the magic. Raises
    ValueError for deltas outside what the retail callees can produce."""
    memory = bytes(memory)
    if memory[VOTE_FEED_OFF:VOTE_FEED_OFF + 4] != VOTE_FEED_MAGIC.to_bytes(4, "little"):
        return None
    fv, ft, pv, pt = struct.unpack_from("<HHHH", memory, VOTE_FEED_OFF + 4)
    if not fv <= ft <= 510 or (pv, pt) not in ((0, 0), (0, 1), (1, 1)):
        raise ValueError(f"vote feed outside the retail callees' range: {(fv, ft, pv, pt)}")
    return {"mesh_find_root_competitor": (fv, ft), "mesh_process_root_candidate": (pv, pt)}


def vote_feed_handles(callback, machine):
    return (callback in VOTE_FEED_CALLEES and machine.name in VOTE_FEED_TARGETS
            and getattr(machine, "vote_feed", None) is not None)


def vote_feed_serve(machine, callback, cpu):
    """Return value of one call; adds the case's deltas to the caller's u16 counters."""
    rv_, rt = VOTE_FEED_CALLEES[callback]
    votes, voters = (cpu.reg_read(rv.UC_RISCV_REG_A0 + r) for r in (rv_, rt))
    if voters == 0:
        return 0x4008
    dv, dt = machine.vote_feed[callback]
    for ptr, d in ((voters, dt), (votes, dv)):
        if ptr and d:
            cur = int.from_bytes(cpu.mem_read(ptr, 2), "little")
            cpu.mem_write(ptr, ((cur + d) & 0xffff).to_bytes(2, "little"))
    return 0


# Router-BSSID feed (opt-in, coord-2 2026-11-30, evidence/libmesh-callee-args-01). The
# generic stub for esp_mesh_get_router_bssid returns its RET slot and leaves the caller's
# 6-byte buffer as it was, so mesh_parent_select_done always compared the parent's router
# BSSID against zeros. Retail (libnet80211 ieee80211_api.o):
#   esp_mesh_get_router_bssid(uint8_t *bssid /a0/)
#     wifi_init_completed() == 0: returns 0x3001 and writes nothing (+0x10, +0x50);
#     bssid == NULL: returns 258 (+0x12, +0x5c);
#     otherwise posts an ioctl (wifi_mesh_router_bssid_get_progress) that copies the
#     configured router BSSID, the one esp_mesh_set_router_bssid last stored (all zero
#     until one is set), to a0 and returns its result, 0 (+0x48 tail call).
# Mesh runs only after esp_wifi_init, so the in-domain answers are a copy of 6 bytes and 0,
# or 258 for a NULL buffer. A case of a ROUTER_FEED_TARGETS body that writes
# ROUTER_FEED_MAGIC at arena+ROUTER_FEED_OFF, followed by the 6 configured bytes, gets that
# behaviour; the bytes are read once from the case's initial arena (never the live words).
# No existing case holds the magic, so other streams are unchanged.
ROUTER_FEED_TARGETS = frozenset({"mesh_parent_select_done"})
ROUTER_FEED_OFF = 0x2c80  # bufs[3]: mesh_parent_select_done takes three arguments (retail reads a0..a2)
ROUTER_FEED_MAGIC = 0x53534252  # "RBSS"


def router_feed_snapshot(memory):
    """The 6 configured router BSSID bytes of one case, or None without the magic."""
    memory = bytes(memory)
    if memory[ROUTER_FEED_OFF:ROUTER_FEED_OFF + 4] != ROUTER_FEED_MAGIC.to_bytes(4, "little"):
        return None
    return memory[ROUTER_FEED_OFF + 4:ROUTER_FEED_OFF + 10]


def router_feed_handles(callback, machine):
    return (callback == "esp_mesh_get_router_bssid" and machine.name in ROUTER_FEED_TARGETS
            and getattr(machine, "router_feed", None) is not None)


def router_feed_serve(machine, cpu, a0):
    """Return value of one call; copies the snapshot's BSSID to a0 as net80211 does."""
    if a0 == 0:
        return 258
    cpu.mem_write(a0, machine.router_feed)
    return 0


def observe(machine, callback, arena, cpu, rv_mod):
    """Run the stub, then give a1 a defined value: a callee may clobber it, and the
    64-bit getters (osi_slot_264 _esp_timer_get_time, hal_get_tsf_time) return their
    high word there. Left alone, a1 kept whatever each image last put in it, so a
    retail and a candidate caller could compute different times from the same case."""
    _observe(machine, callback, arena, cpu, rv_mod)
    if callback != "__extendsfdf2":
        # A scripted 64-bit result (ret_by_cb step {"ret", "hi"}) sets the high word; else 0.
        cpu.reg_write(rv.UC_RISCV_REG_A1, machine.__dict__.pop("_w51_ret_hi", 0))


# Scripted network-task queue (mesh_nwk_task_main only). A case opts in by carrying
# ret_by_cb={"nwk": spec} (targets.CaseMemory); every other case, and every other
# target, keeps the stub behaviour below unchanged.
#   spec["queue"]: messages for successive xQueueReceive calls (osi slot +116): a hex
#       string (padded with zeros to the 184-byte item of esp_mesh_nwk_task_init's
#       mbox) is copied to the receive buffer and the call returns 1 (pdTRUE); None
#       makes the call return 0 (nothing received). After the script, the stop event
#       45 is delivered, so the task leaves its loop.
#   spec["ret"]: {callback: value or [value per call]} results (last value repeats).
#   spec["out"]: {callback: [[(arg, offset, hex), ...] per call]} bytes the callee
#       stores through a pointer argument before it returns.
# Each callback with a pointer into the task's frame also records the bytes from that
# pointer to the end of its frame object (offsets from retail's sp after `addi sp,sp,-864`;
# mesh_nwk_task_main.c's frame[] mirrors them), so a callee's view of the received
# message, the next message (+616) and the event notice (+304) is compared.
NWK_ITEM = 184
# Callees whose recorded argument registers (ARITY above) are dead in retail; scripted
# cases record only the live ones. esp_mesh_ie_update_rssi (mesh_parent.o) takes no
# argument: its first a0 use is the write `addi a0,sp,4` at +0x8.
# mesh_nwk_process_conflict_discnx (mesh_parent.o) reads only a0: a1 is first written at
# +0x26 (lui a1,%hi(g_mesh_chain)) or +0x48 (lui a1,0x1) and a2 never, although
# mesh_live_args.json lists a0..a2 (the event-10 call site passes sp+208 in a1).
# esp_mesh_send_event_internal(event_id, event_data, event_data_size) is ESP-IDF C
# (components/esp_wifi/src/mesh_event.c), absent from mesh_live_args.json; the size
# (a2) says how many bytes of the notice are posted.
NWK_LIVE = {"esp_mesh_ie_update_rssi": 0, "mesh_nwk_process_conflict_discnx": 1, "esp_mesh_send_event_internal": 3}
# Bodies whose esp_mesh_push_to_nwk_queue call also records the queued message's bytes
# (libmesh-unreached-01): the message is what they produce, and the a0 class alone ("SP")
# hid every field of it. Opt-in by target, so no other body's observation changes.
NWK_MSG_TARGETS = frozenset({"mesh_wifi_event_cb", "mesh_parent_select_done"})
NWK_FRAME_OBJECTS = ((191, 192), (192, 304), (304, 360), (360, 432), (432, 616), (616, 800))


def _arg_class(machine, r):
    """A recorded callee argument: a stack address is "SP"; an address into the image
    (code/rodata window [0x10000, 0x20000)) is "RODATA", because retail and candidate lay
    out their images differently. When MACHINE carries image_addrs (verify.Machine for
    wave50/wave51) only a real address into its own image becomes "RODATA"
    (image_addrs.py); other values in the window, such as packed words, compare exactly,
    as for the BT families (verifier-gaps 2, 50552adc)."""
    if 0x700000 <= r <= 0x900000:
        return "SP"
    return "RODATA" if is_image_addr(machine, r, 0x10000, 0x20000) else r


def _nwk_script(machine, callback, cpu, live):
    spec = (getattr(machine, "ret_by_cb", None) or {}).get("nwk")
    if spec is None or machine.name != "mesh_nwk_task_main":
        return False
    if callback in NWK_LIVE or callback in LIVE_ARGS:
        # Record every argument register the retail callee reads (mesh_live_args.json,
        # from retail object code), not ARITY's narrower count: e.g. ARITY gives
        # mesh_set_root_candidate_ie one argument, but it reads a0..a3.
        live = list(range(NWK_LIVE[callback])) if callback in NWK_LIVE else recorded_args(machine, callback)
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in live]
        regs = [_arg_class(machine, r) for r in regs]
        machine.band_calls[-1] = (callback, *regs)
    calls = sum(1 for c in machine.band_calls if c[0] == callback) - 1
    args = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
    if callback == "osi_slot_116" and calls == 0:
        # The first receive is the first call that takes a frame pointer (P(432)).
        machine._nwk_frame = args[1] - 432
    frame = getattr(machine, "_nwk_frame", None)
    for i in live if frame is not None else ():
        off = args[i] - frame
        for lo, hi in NWK_FRAME_OBJECTS:
            if lo <= off < hi:
                machine.band_calls.append(("nwk_frame", callback, i, off, bytes(cpu.mem_read(args[i], hi - off)).hex()))
    outs = spec.get("out", {}).get(callback, ())
    for arg, offset, data in (outs[calls] or ()) if calls < len(outs) else ():
        cpu.mem_write(args[arg] + offset, bytes.fromhex(data))
    if callback == "osi_slot_116":
        queue = spec["queue"]
        message = queue[calls] if calls < len(queue) else (45).to_bytes(4, "little").hex()
        if message is None:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
            return True
        item = bytes.fromhex(message)
        cpu.mem_write(args[1], item + bytes(NWK_ITEM - len(item)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return True
    if callback in spec.get("ret", {}):
        value = spec["ret"][callback]
        if isinstance(value, list):
            value = value[calls] if calls < len(value) else value[-1]
        cpu.reg_write(rv.UC_RISCV_REG_A0, value & 0xffffffff)
        return True
    return False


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
    live = recorded_args(machine, callback)
    regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in live]
    regs = [_arg_class(machine, r) for r in regs]
    machine.band_calls.append((callback, *regs))
    if callback == "esp_mesh_push_to_nwk_queue" and machine.name in NWK_MSG_TARGETS and 0x400000 <= a0 < 0x900000:
        # The queued 184-byte message (mesh_nwk_task_main's mbox item) is the body's output.
        machine.band_calls[-1] += (bytes(cpu.mem_read(a0, NWK_ITEM)).hex(),)
    if _nwk_script(machine, callback, cpu, live):
        return
    script = getattr(machine, "ret_by_cb", None)
    if script and callback != "nwk" and callback in script:
        # Scripted callee, as wave50_callbacks (c3-snowball-08 callee-return search; only cases
        # that carry ret_by_cb with this callback's name; no stored or generic case sets it).
        # Each entry is one step or a list of per-call steps (the last repeats). A step is a
        # return value, or (ret, writes): writes are (reg, offset, bytes) stores at a{reg} +
        # offset (an output argument) or, with reg None, at offset.
        step = script[callback]
        if isinstance(step, list):
            n = sum(1 for c in machine.band_calls if c[0] == callback) - 1
            step = step[n] if n < len(step) else step[-1]
        if isinstance(step, dict):  # {"ret": lo, "hi": hi}: a 64-bit result (JSON has no tuples)
            ret, writes, machine._w51_ret_hi = step["ret"], (), step.get("hi", 0)
        else:
            ret, writes = (step, ()) if isinstance(step, int) else step
        for reg, offset, data in writes:
            base = 0 if reg is None else cpu.reg_read(rv.UC_RISCV_REG_A0 + reg)
            cpu.mem_write(base + offset, bytes(data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, ret & 0xffffffff)
        return
    if callback == "osi_slot_116" and 0x400000 <= a1 < 0x900000:
        cpu.mem_write(a1, (arena + 0x2f80).to_bytes(4, "little"))
    if callback == "esp_mesh_get_child_idx" and machine.name == "esp_mesh_monitor_nonassociated_children":
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0xffffffff)
        return
    if callback in ("osi_slot_120", "osi_slot_116") and machine.name in ("tx_task_main", "xon_task_main"):
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
        return
    if machine.name in SCAN_FEED_TARGETS and scan_feed_handles(callback, machine):
        cpu.reg_write(rv.UC_RISCV_REG_A0, scan_feed_serve(machine, callback, arena, cpu, a0, a1, a2))
        return
    if router_feed_handles(callback, machine):
        cpu.reg_write(rv.UC_RISCV_REG_A0, router_feed_serve(machine, cpu, a0))
        return
    if vote_feed_handles(callback, machine):
        cpu.reg_write(rv.UC_RISCV_REG_A0, vote_feed_serve(machine, callback, cpu))
        return
    if callback in ("esp_wifi_scan_get_cur_ap_record", "esp_wifi_scan_sort_get_cur_ap_record"):
        if sum(1 for c in machine.band_calls if c[0] == callback) >= 2:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 1)
            return
    if callback in ("osi_slot_116", "osi_slot_120", "osi_slot_112"):
        if sum(1 for c in machine.band_calls if c[0] == callback) >= 2:
            for flag_sym in ("is_nwk_running",):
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
    if (callback == "ieee80211_mesh_quick_get" and machine.name == "mesh_root_process_roots_ie"
            and a1 == 0 and 0x400000 <= a2 < 0x900000):
        # string_audit: the body continues only when the quick-IE flag it reads back
        # (field 0, one byte at a2) is 1; the case's return word supplies that byte.
        cpu.mem_write(a2, bytes([_u32(cpu, RET_MAP[callback]) & 0xff]))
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
    if callback == "mesh_get_sub_ie" and machine.name == "_mesh_set_flag_roots_found":
        cpu.reg_write(rv.UC_RISCV_REG_A0, arena + 0x2f80)
        return
    if callback in ZERO_ONE_FINDERS:
        # review 47 R-G: retail returns only 0 or 1 (ZERO_ONE_FINDERS), never a node pointer
        cpu.reg_write(rv.UC_RISCV_REG_A0, 1 if _u32(cpu, RET_MAP[callback]) else 0)
        return
    if (callback in ("esp_mesh_ap_list_find", "esp_mesh_ap_list_find_expire",
                     "esp_mesh_ap_list_find_invalid", "esp_mesh_create_context", "esp_mesh_get_storage",
                     "cnx_node_search", "esp_mesh_route_search", "esp_mesh_find_route",
                     "esp_mesh_find_conflict_root", "mesh_get_sub_ie", "_mesh_find_root_competitor",
                     "mesh_find_root_competitor", "esp_mesh_get_parent_candidate", "mesh_get_parent_candidate",
                     "esp_mesh_find_parent_candidate", "mesh_find_parent_candidate")
        or (callback.endswith("_find") or "_find_" in callback)):
        base = _u32(cpu, RET_MAP[callback])
        cpu.reg_write(rv.UC_RISCV_REG_A0, (arena + 0x2f80) if base else 0)
        return
    if callback in ("osi_slot_360", "osi_slot_368", "osi_slot_372", "mesh_malloc", "mesh_calloc", "mesh_zalloc"):
        base = _u32(cpu, RET_MAP[callback])
        if base == 0:
            cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        else:
            bump = getattr(machine, "_w51_bump", 0)
            addr = arena + 0x3900 + bump
            step = max(32, min(0x180, ((a0 + 15) & ~15)))
            if addr + step > arena + 0x3d80:
                addr = arena + 0x3900
                bump = 0
            machine._w51_bump = bump + step
            cpu.mem_write(addr, b"\x00" * step)
            cpu.reg_write(rv.UC_RISCV_REG_A0, addr)
        return
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))
