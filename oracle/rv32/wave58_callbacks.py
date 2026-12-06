# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 58 callback stubs and data layout for libopenthread_br.a (ALL 205 functions across 21 members)."""
import os

try:
    from unicorn import riscv_const as rv
except ImportError:
    rv = None

CALLBACK_BASE = 0x2B000
STUB_STRIDE = 4
RET_SLOT = 0x400980

CALLBACKS = ['_ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt', '_ZL16infra_if_do_initPv', '_ZL18dhcp6_pd_send_taskPv', '_ZL18infra_if_do_deinitPv', '_ZL18nat64_rebind_netifPv', '_ZL19nat64_netif_do_initPv', '_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr', '_ZL19netif_init_internalP5netif', '_ZL20dhcp6_pd_listen_taskPv', '_ZL20netif_status_handlerP5netif', '_ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL20turn_off_nat64_netifPv', '_ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s', '_ZL23handle_netif_state_taskPv', '_ZL24infra_if_is_self_addressPv', '_ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t', '_ZL25handle_netif_receive_taskPv', '_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t', '_ZL26handle_discovery_subscribePvPKc', '_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s', '_ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t', '_ZL28handle_discovery_unsubscribePvPKc', '_ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t', '_ZL29get_openthread_netif_ip6_addrv', '_ZL30handle_mdns_query_notificationP18mdns_search_once_s', '_ZL30mdns_query_results_free_lockedP13mdns_result_s', '_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s', '_ZL31free_addresses_in_pending_queryP15pending_query_t', '_ZN3idf10TcpSession11FindSessionERK8ip4_addrtt', '_ZN3idf10TcpSession11FindSessionERK8ip6_addrtS3_t', '_ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t', '_ZN3idf10TcpSession16OnSessionTimeoutEPv', '_ZN3idf10TcpSession17FindNextLocalPortEv', '_ZN3idf10TcpSession23remove_all_tcp_sessionsEv', '_ZN3idf10TcpSession5CloseEv', '_ZN3idf10TcpSession7MatchesERK8ip4_addrtt', '_ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t', '_ZN3idf10TcpSession9ForwardV4EPht', '_ZN3idf10TcpSession9ForwardV6EPht', '_ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt', '_ZN3idf10TcpSessionC2EP7raw_pcbRK8ip6_addrtS5_tt', '_ZN3idf10TcpSessionD1Ev', '_ZN3idf10TcpSessionD2Ev', '_ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t', '_ZN3idf10UdpSession16OnSessionTimeoutEPv', '_ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf', '_ZN3idf10UdpSession17OnDestUdpReceivedEPvP7udp_pcbP4pbufPK7ip_addrt', '_ZN3idf10UdpSession23remove_all_udp_sessionsEv', '_ZN3idf10UdpSession4InitEt', '_ZN3idf10UdpSession4SendEPht', '_ZN3idf10UdpSession5CloseEv', '_ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionC2ERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionD1Ev', '_ZN3idf10UdpSessionD2Ev', '_ZN3idf11IcmpSession10Forward2V4EPht', '_ZN3idf11IcmpSession10Forward2V6EPht', '_ZN3idf11IcmpSession11FindSessionERK8ip4_addrt', '_ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr', '_ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr', '_ZN3idf11IcmpSession16OnSessionTimeoutEPv', '_ZN3idf11IcmpSession16get_next_icmp_IDEv', '_ZN3idf11IcmpSession24remove_all_icmp_sessionsEv', '_ZN3idf11IcmpSession5CloseEv', '_ZN3idf11IcmpSession5MatchERK8ip4_addrt', '_ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr', '_ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt', '_ZN3idf11IcmpSessionC2EP7raw_pcbRK8ip6_addrtRK8ip4_addrt', '_ZN3idf11IcmpSessionD1Ev', '_ZN3idf11IcmpSessionD2Ev', '_ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr', '_ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr', '_ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t', '_ZN8Resolver15ForwardResponseEPNS_11TransactionE', '_ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery', '_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh', '_ZN8Resolver4InitEv', '_ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage', '_ZN8Resolver6CancelEP22otPlatDnsUpstreamQuery', '_ZN8Resolver6DeinitEv', '_ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t', '_ZTH5errno', '_ZdlPvj', '__assert_func', '__bswapsi2', 'add_multicast_listener_task', 'alloc_txt_list_with_explicit_value_len', 'append_rio_to_ra', 'br_second_netif_callback', 'calloc', 'close', 'convert_to_ot_srp_error_code', 'esp_border_router_turn_off_nat64_netif', 'esp_event_post', 'esp_log', 'esp_log_timestamp', 'esp_netif_get_dns_info', 'esp_netif_get_handle_from_ifkey', 'esp_netif_get_handle_from_netif_impl', 'esp_netif_get_mac', 'esp_netif_get_netif_impl', 'esp_netif_get_netif_impl_name', 'esp_netif_ip6_get_addr_type', 'esp_netif_tcpip_exec', 'esp_openthread_border_ephemeralkey_callback', 'esp_openthread_border_router_deinit', 'esp_openthread_border_router_init', 'esp_openthread_border_router_second_netif_deinit', 'esp_openthread_border_router_second_netif_init', 'esp_openthread_border_router_state_callback', 'esp_openthread_check_netif_flags_offset', 'esp_openthread_check_netif_gw_offset', 'esp_openthread_check_netif_hostname_offset', 'esp_openthread_check_netif_hwaddr_len_offset', 'esp_openthread_check_netif_hwaddr_offset', 'esp_openthread_check_netif_input_offset', 'esp_openthread_check_netif_ip6_addr_offset', 'esp_openthread_check_netif_ip6_addr_pref_life_offset', 'esp_openthread_check_netif_ip6_addr_state_offset', 'esp_openthread_check_netif_ip6_addr_valid_life_offset', 'esp_openthread_check_netif_ip6_autoconfig_enabled_offset', 'esp_openthread_check_netif_ip_addr_offset', 'esp_openthread_check_netif_linkoutput_offset', 'esp_openthread_check_netif_name_offset', 'esp_openthread_check_netif_netmask_offset', 'esp_openthread_check_netif_num_offset', 'esp_openthread_check_netif_output_offset', 'esp_openthread_check_netif_size', 'esp_openthread_check_netif_state_offset', 'esp_openthread_check_netif_status_callback_offset', 'esp_openthread_discovery_delegate_deinit', 'esp_openthread_discovery_delegate_init', 'esp_openthread_dns_upstream_resolver_deinit', 'esp_openthread_dns_upstream_resolver_init', 'esp_openthread_get_alloc_caps', 'esp_openthread_get_backbone_netif', 'esp_openthread_get_instance', 'esp_openthread_get_lwip_backbone_netif', 'esp_openthread_get_meshcop_instance_name', 'esp_openthread_get_netif', 'esp_openthread_get_second_netif', 'esp_openthread_handle_thread_multicast_listener', 'esp_openthread_infra_if_deinit', 'esp_openthread_infra_if_init', 'esp_openthread_mcast_filter', 'esp_openthread_multicast_forward_packet', 'esp_openthread_multicast_forwarding_set_enabled', 'esp_openthread_multicast_listener_add', 'esp_openthread_multicast_listener_remove', 'esp_openthread_multicast_router_deinit', 'esp_openthread_multicast_router_init', 'esp_openthread_platform_workflow_register', 'esp_openthread_platform_workflow_unregister', 'esp_openthread_probe_backbone_listeners', 'esp_openthread_publish_meshcop_mdns', 'esp_openthread_publish_meshcope_mdns', 'esp_openthread_remove_meshcop_mdns', 'esp_openthread_remove_meshcope_mdns', 'esp_openthread_route_table_add_route_entry', 'esp_openthread_route_table_clear', 'esp_openthread_route_table_remove_route_entry', 'esp_openthread_second_netif_get_prefix', 'esp_openthread_second_netif_nd6_deinit', 'esp_openthread_second_netif_nd6_get_state', 'esp_openthread_second_netif_nd6_init', 'esp_openthread_set_backbone_netif', 'esp_openthread_set_meshcop_instance_name', 'esp_openthread_srp_server_deinit', 'esp_openthread_srp_server_init', 'esp_openthread_task_queue_post', 'esp_openthread_task_switching_lock_acquire', 'esp_openthread_task_switching_lock_release', 'esp_random', 'esp_timer_get_time', 'eventfd', 'find_or_create_netif_listener_list', 'free', 'free_all_netif_listener_list', 'free_multicast_listener', 'free_subtype_list', 'free_txt_list_with_explicit_value_len', 'generate_random_time', 'handle_host_update', 'handle_mld_input', 'handle_mldv2_input', 'handle_service_update', 'heap_caps_calloc', 'heap_caps_free', 'heap_caps_realloc', 'icmp6_raw_recv_handler', 'icmp6_raw_send', 'icmp6_recv_second_handler', 'inet_chksum_pbuf', 'infra_if_raw_send_task', 'ip6_chksum_pseudo', 'ip6_select_source_address', 'ip6addr_aton', 'ip6addr_ntoa', 'ip_chksum_pseudo', 'ipaddr_ntoa', 'is_address_from_netif', 'is_better_route', 'is_openthread_internal_mesh_local_addr', 'leave_multicast_group_on_backbone_netif', 'lwip_do_multicast_deinit', 'lwip_getsockopt', 'lwip_hook_ip6_input', 'lwip_hook_ip6_route', 'lwip_hook_nd6_get_gw', 'lwip_htonl', 'lwip_htons', 'lwip_sendto', 'lwip_setsockopt', 'lwip_socket', 'malloc', 'mdns_delegate_hostname_add', 'mdns_delegate_hostname_remove', 'mdns_delegate_hostname_set_address', 'mdns_hostname_exists', 'mdns_hostname_get', 'mdns_lookup_selfhosted_service', 'mdns_query_async_delete', 'mdns_query_async_get_results', 'mdns_query_async_new', 'mdns_query_results_free', 'mdns_service_add', 'mdns_service_add_for_host', 'mdns_service_exists_with_instance', 'mdns_service_port_set_for_host', 'mdns_service_remove', 'mdns_service_remove_for_host', 'mdns_service_subtype_update_multiple_items_for_host', 'mdns_service_txt_item_set', 'mdns_service_txt_set_for_host', 'mdns_service_txt_set_with_explicit_txt_item_value_len', 'mld6_joingroup_netif', 'multicast_probe_task', 'multicast_router_init_on_lwip_task', 'nat64_get_prefix', 'nat64_init', 'nat64_netif_get', 'nat64_netif_init', 'nat64_remove_all_sessions', 'nd6_append_option', 'nd6_append_option_pio', 'nd6_append_option_rio', 'nd6_append_option_sll', 'nd6_create_ra_with_hdr', 'netif_add', 'netif_add_ip6_address', 'netif_get_by_index', 'netif_ip6_addr_set_state', 'netif_set_down', 'netif_set_link_up', 'netif_set_status_callback', 'netif_set_up', 'notify_lwip_send_ra', 'otBackboneRouterGetState', 'otBackboneRouterSetEnabled', 'otBackboneRouterSetMulticastListenerCallback', 'otBorderAgentEphemeralKeyGetState', 'otBorderAgentEphemeralKeyGetUdpPort', 'otBorderAgentEphemeralKeySetCallback', 'otBorderAgentEphemeralKeyStateToString', 'otBorderAgentGetMeshCoPServiceTxtData', 'otBorderAgentGetUdpPort', 'otBorderAgentSetMeshCoPServiceChangedCallback', 'otBorderRoutingGetNat64Prefix', 'otBorderRoutingGetOmrPrefix', 'otBorderRoutingGetOnLinkPrefix', 'otBorderRoutingInit', 'otBorderRoutingSetEnabled', 'otDnsGetNextTxtEntry', 'otDnsInitTxtEntryIterator', 'otDnssdQueryHandleDiscoveredHost', 'otDnssdQueryHandleDiscoveredServiceInstance', 'otDnssdQuerySetCallbacks', 'otDnssdUpstreamQueryIsEnabled', 'otDnssdUpstreamQuerySetEnabled', 'otIp6GetUnicastAddresses', 'otIp6IsEnabled', 'otLogInfoPlat', 'otMessageAppend', 'otMessageFree', 'otMessageGetLength', 'otMessageRead', 'otNat64SetEnabled', 'otNetDataGetNextOnMeshPrefix', 'otPlatDnsCancelUpstreamQuery', 'otPlatDnsIsUpstreamQueryAvailable', 'otPlatDnsStartUpstreamQuery', 'otPlatDnsUpstreamQueryDone', 'otPlatInfraIfDhcp6PdClientHandleReceived', 'otPlatInfraIfDhcp6PdClientSend', 'otPlatInfraIfDhcp6PdClientSetListeningEnabled', 'otPlatInfraIfDiscoverNat64Prefix', 'otPlatInfraIfDiscoverNat64PrefixDone', 'otPlatInfraIfHasAddress', 'otPlatInfraIfRecvIcmp6Nd', 'otPlatInfraIfSendIcmp6Nd', 'otPlatInfraIfStateChanged', 'otRemoveStateChangeCallback', 'otSetStateChangedCallback', 'otSrpServerHandleServiceUpdateResult', 'otSrpServerHostGetAddresses', 'otSrpServerHostGetFullName', 'otSrpServerHostGetNextService', 'otSrpServerHostIsDeleted', 'otSrpServerServiceGetInstanceName', 'otSrpServerServiceGetNumberOfSubTypes', 'otSrpServerServiceGetPort', 'otSrpServerServiceGetSubTypeServiceNameAt', 'otSrpServerServiceGetTxtData', 'otSrpServerServiceIsDeleted', 'otSrpServerSetEnabled', 'otSrpServerSetServiceUpdateHandler', 'otThreadGetDeviceRole', 'otUdpNewMessage', 'pbuf_add_header', 'pbuf_alloc', 'pbuf_copy_partial', 'pbuf_free', 'pbuf_remove_header', 'pbuf_take', 'pbuf_take_at', 'raw_bind_netif', 'raw_new_ip_type', 'raw_recv', 'raw_remove', 'raw_sendto', 'raw_sendto_if_src', 'read', 'remove_multicast_listener_task', 'route_table_remove_all_routes', 'route_timeout_handler', 'second_netif_do_deinit', 'second_netif_do_init', 'second_netif_ra_send', 'second_netif_status_handler', 'send_mldv2_joinleave_netif', 'send_mldv2_report_netif', 'skip_ipv6_header_and_extensions', 'snprintf', 'strcasecmp', 'strchr', 'strncpy', 'strndup', 'strrchr', 'strstr', 'sys_timeout', 'sys_untimeout', 'tcpip_callback', 'to_underlying_lwip_netif', 'udp_bind', 'udp_connect', 'udp_new', 'udp_new_ip_type', 'udp_recv', 'udp_remove', 'udp_sendto_if', 'udp_sendto_if_src', 'update_mcast_filter_cache_list', 'update_meshcop_mdns', 'write']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

LAYOUT = {'OPENTHREAD_EVENT': ([], 65536, 256), '_ZL10g_resolver': (['.sbss._ZL10g_resolver'], 4608, 4), '_ZL13s_nat64_netif': (['.bss._ZL13s_nat64_netif'], 65792, 768), '_ZL14s_dhcp6_pd_pcb': (['.sbss._ZL14s_dhcp6_pd_pcb'], 4612, 4), '_ZL15s_mdns_event_fd': (['.sdata._ZL15s_mdns_event_fd'], 4616, 4), '_ZL17s_pending_queries': (['.bss._ZL17s_pending_queries'], 66560, 1024), '_ZL18s_backbone_raw_pcb': (['.sbss._ZL18s_backbone_raw_pcb'], 4620, 4), '_ZL23s_backbone_icmp_raw_pcb': (['.sbss._ZL23s_backbone_icmp_raw_pcb'], 4624, 4), '_ZL25s_completed_searches_head': (['.sbss._ZL25s_completed_searches_head'], 4628, 4), '_ZL25s_completed_searches_tail': (['.sbss._ZL25s_completed_searches_tail'], 4632, 4), '_ZL25s_nat64_netif_initialized': (['.sbss._ZL25s_nat64_netif_initialized'], 4636, 4), '_ZL3TAG': (['.rodata._ZL3TAG'], 6144, 12), '_ZL7s_netif': (['.sbss._ZL7s_netif'], 4640, 4), '_ZL9s_raw_pcb': (['.sbss._ZL9s_raw_pcb'], 4644, 4), '_ZN3idf10TcpSession11s_next_portE': (['.sdata._ZN3idf10TcpSession11s_next_portE'], 4648, 4), '_ZN3idf10TcpSession14s_session_listE': (['.sbss._ZN3idf10TcpSession14s_session_listE'], 4652, 4), '_ZN3idf10UdpSession14s_session_listE': (['.sbss._ZN3idf10UdpSession14s_session_listE'], 4656, 4), '_ZN3idf11IcmpSession14s_next_icmp_IDE': (['.sbss._ZN3idf11IcmpSession14s_next_icmp_IDE'], 4660, 4), '_ZN3idf11IcmpSession19s_icmp_session_listE': (['.sbss._ZN3idf11IcmpSession19s_icmp_session_listE'], 4664, 4), 'errno': ([], 67584, 256), 'ip_addr_any_type': ([], 67840, 256), 'ip_data': ([], 68096, 256), 's_backbone_netif': (['.sbss.s_backbone_netif'], 4668, 4), 's_e_service_published': (['.sbss.s_e_service_published'], 4672, 4), 's_icmp_send_pcb': (['.sbss.s_icmp_send_pcb'], 4676, 4), 's_meshcop_instance_name': (['.sbss.s_meshcop_instance_name'], 4680, 4), 's_mf_cache_list': (['.sbss.s_mf_cache_list'], 4684, 4), 's_multicast_forwarding_enabled': (['.sbss.s_multicast_forwarding_enabled'], 4688, 4), 's_multicast_router_initialized': (['.sbss.s_multicast_router_initialized'], 4692, 4), 's_nat64_initialized': (['.sbss.s_nat64_initialized'], 4696, 4), 's_netif': (['.sbss.s_netif'], 4700, 4), 's_netif_listener_lists': (['.sbss.s_netif_listener_lists'], 4704, 4), 's_netif_prefix': (['.bss.s_netif_prefix'], 68352, 256), 's_netif_ra_enabled': (['.sbss.s_netif_ra_enabled'], 4708, 4), 's_ra_moment_last': (['.sbss.s_ra_moment_last'], 68608, 256), 's_ra_txCount': (['.sbss.s_ra_txCount'], 4712, 4), 's_raw_pcb': (['.sbss.s_raw_pcb'], 4716, 4), 's_route_entries': (['.bss.s_route_entries'], 68864, 768), 's_second_netif': (['.sbss.s_second_netif'], 4720, 4), 's_service_published': (['.sbss.s_service_published'], 4724, 4), 's_udp_send_pcb': (['.sbss.s_udp_send_pcb'], 4728, 4), 'tcpip_input': ([], 69632, 256)}
SECTION_MAP = {'_ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt': '.text._ZN3idf11IcmpSessionC2EP7raw_pcbRK8ip6_addrtRK8ip4_addrt', '_ZN3idf11IcmpSessionD1Ev': '.text._ZN3idf11IcmpSessionD2Ev', '_ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt': '.text._ZN3idf10TcpSessionC2EP7raw_pcbRK8ip6_addrtS5_tt', '_ZN3idf10TcpSessionD1Ev': '.text._ZN3idf10TcpSessionD2Ev', '_ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t': '.text._ZN3idf10UdpSessionC2ERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionD1Ev': '.text._ZN3idf10UdpSessionD2Ev'}
SYM_OWNER = {'s_nat64_initialized': 'esp_openthread_border_router.c.obj', 's_meshcop_instance_name': 'esp_openthread_border_router.c.obj', 's_backbone_netif': 'esp_openthread_border_router.c.obj', 's_second_netif': 'esp_openthread_border_router.c.obj', '_ZL15s_mdns_event_fd': 'esp_openthread_discovery.cpp.obj', '_ZL25s_completed_searches_tail': 'esp_openthread_discovery.cpp.obj', '_ZL25s_completed_searches_head': 'esp_openthread_discovery.cpp.obj', '_ZL17s_pending_queries': 'esp_openthread_discovery.cpp.obj', '_ZL3TAG': 'esp_openthread_dns_upstream_resolver.cpp.obj', '_ZL10g_resolver': 'esp_openthread_dns_upstream_resolver.cpp.obj', '_ZL7s_netif': 'esp_openthread_infra_if.cpp.obj', '_ZL9s_raw_pcb': 'esp_openthread_infra_if.cpp.obj', '_ZL14s_dhcp6_pd_pcb': 'esp_openthread_infra_if.cpp.obj', 's_ra_txCount': 'esp_openthread_infra_if_second.c.obj', 's_ra_moment_last': 'esp_openthread_infra_if_second.c.obj', 's_netif': 'esp_openthread_infra_if_second.c.obj', 's_raw_pcb': 'esp_openthread_infra_if_second.c.obj', 's_netif_ra_enabled': 'esp_openthread_infra_if_second.c.obj', 's_netif_prefix': 'esp_openthread_infra_if_second.c.obj', 's_service_published': 'esp_openthread_meshcop_mdns.c.obj', 's_e_service_published': 'esp_openthread_meshcop_mdns.c.obj', 's_mf_cache_list': 'esp_openthread_multicast_cache.c.obj', 's_icmp_send_pcb': 'esp_openthread_multicast_router.c.obj', 's_netif_listener_lists': 'esp_openthread_multicast_router.c.obj', 's_udp_send_pcb': 'esp_openthread_multicast_router.c.obj', 's_multicast_forwarding_enabled': 'esp_openthread_multicast_router.c.obj', 's_multicast_router_initialized': 'esp_openthread_multicast_router.c.obj', 's_route_entries': 'esp_openthread_route_table.c.obj', '_ZN3idf11IcmpSession19s_icmp_session_listE': 'nat64_icmp_session.cpp.obj', '_ZN3idf11IcmpSession14s_next_icmp_IDE': 'nat64_icmp_session.cpp.obj', '_ZL18s_backbone_raw_pcb': 'nat64_netif.cpp.obj', '_ZL23s_backbone_icmp_raw_pcb': 'nat64_netif.cpp.obj', '_ZL13s_nat64_netif': 'nat64_netif.cpp.obj', '_ZL25s_nat64_netif_initialized': 'nat64_netif.cpp.obj', '_ZN3idf10TcpSession14s_session_listE': 'nat64_tcp_session.cpp.obj', '_ZN3idf10TcpSession11s_next_portE': 'nat64_tcp_session.cpp.obj', '_ZN3idf10UdpSession14s_session_listE': 'nat64_udp_session.cpp.obj'}
PTR_4B = ['_ZL7s_netif', 's_backbone_netif', 's_icmp_send_pcb', 's_netif', 's_second_netif']
ARITY = {'esp_openthread_platform_workflow_unregister': 1, 'esp_openthread_border_router_state_callback': 1, 'multicast_probe_task': 0, 'esp_openthread_border_ephemeralkey_callback': 0, 'esp_openthread_set_backbone_netif': 1, 'esp_openthread_set_meshcop_instance_name': 1, 'esp_openthread_get_meshcop_instance_name': 0, 'esp_openthread_border_router_init': 0, 'esp_openthread_border_router_deinit': 0, 'esp_openthread_get_backbone_netif': 0, 'esp_openthread_border_router_second_netif_init': 1, 'esp_openthread_border_router_second_netif_deinit': 0, 'esp_openthread_get_second_netif': 0, 'esp_openthread_check_netif_ip_addr_offset': 1, 'esp_openthread_check_netif_netmask_offset': 1, 'esp_openthread_check_netif_gw_offset': 1, 'esp_openthread_check_netif_ip6_addr_offset': 1, 'esp_openthread_check_netif_ip6_addr_state_offset': 1, 'esp_openthread_check_netif_ip6_addr_valid_life_offset': 1, 'esp_openthread_check_netif_ip6_addr_pref_life_offset': 1, 'esp_openthread_check_netif_input_offset': 1, 'esp_openthread_check_netif_output_offset': 1, 'esp_openthread_check_netif_linkoutput_offset': 1, 'esp_openthread_check_netif_status_callback_offset': 1, 'esp_openthread_check_netif_state_offset': 1, 'esp_openthread_check_netif_hostname_offset': 1, 'esp_openthread_check_netif_hwaddr_offset': 1, 'esp_openthread_check_netif_hwaddr_len_offset': 1, 'esp_openthread_check_netif_flags_offset': 1, 'esp_openthread_check_netif_name_offset': 1, 'esp_openthread_check_netif_num_offset': 1, 'esp_openthread_check_netif_ip6_autoconfig_enabled_offset': 1, 'esp_openthread_check_netif_size': 1, '_ZL28handle_discovery_unsubscribePvPKc': 0, '_ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t': 1, '_ZL29get_openthread_netif_ip6_addrv': 0, '_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s': 1, '_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s': 1, '_ZL30mdns_query_results_free_lockedP13mdns_result_s': 1, '_ZL30handle_mdns_query_notificationP18mdns_search_once_s': 1, '_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s': 2, '_ZL31free_addresses_in_pending_queryP15pending_query_t': 1, '_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t': 2, '_ZL26handle_discovery_subscribePvPKc': 2, 'esp_openthread_discovery_delegate_init': 0, 'esp_openthread_discovery_delegate_deinit': 0, '_ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t': 1, '_ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t': 0, '_ZN8Resolver4InitEv': 1, '_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh': 3, '_ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage': 3, '_ZN8Resolver15ForwardResponseEPNS_11TransactionE': 2, '_ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery': 2, '_ZN8Resolver6DeinitEv': 1, '_ZN8Resolver6CancelEP22otPlatDnsUpstreamQuery': 2, '_ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t': 2, '_ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t': 2, 'esp_openthread_dns_upstream_resolver_init': 0, 'esp_openthread_dns_upstream_resolver_deinit': 0, 'otPlatDnsIsUpstreamQueryAvailable': 0, 'otPlatDnsStartUpstreamQuery': 0, 'otPlatDnsCancelUpstreamQuery': 0, '_ZL16infra_if_do_initPv': 0, '_ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr': 3, '_ZL20netif_status_handlerP5netif': 0, '_ZL25handle_netif_receive_taskPv': 1, '_ZL18infra_if_do_deinitPv': 0, '_ZL24infra_if_is_self_addressPv': 0, '_ZL20dhcp6_pd_listen_taskPv': 1, '_ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt': 4, '_ZL18dhcp6_pd_send_taskPv': 1, '_ZL23handle_netif_state_taskPv': 0, 'esp_openthread_infra_if_init': 0, 'esp_openthread_infra_if_deinit': 0, 'otPlatInfraIfHasAddress': 3, 'otPlatInfraIfSendIcmp6Nd': 4, 'esp_openthread_get_lwip_backbone_netif': 0, 'otPlatInfraIfDiscoverNat64Prefix': 0, 'otPlatInfraIfDhcp6PdClientSetListeningEnabled': 3, 'otPlatInfraIfDhcp6PdClientSend': 4, 'append_rio_to_ra': 3, 'second_netif_do_init': 0, 'icmp6_recv_second_handler': 3, 'second_netif_status_handler': 0, 'second_netif_do_deinit': 0, 'br_second_netif_callback': 1, 'notify_lwip_send_ra': 1, 'generate_random_time': 2, 'second_netif_ra_send': 1, 'esp_openthread_second_netif_nd6_init': 3, 'esp_openthread_second_netif_nd6_deinit': 0, 'esp_openthread_second_netif_get_prefix': 0, 'esp_openthread_second_netif_nd6_get_state': 0, 'handle_mld_input': 4, 'handle_mldv2_input': 4, 'lwip_hook_ip6_input': 2, 'update_meshcop_mdns': 0, 'esp_openthread_publish_meshcop_mdns': 0, 'esp_openthread_remove_meshcop_mdns': 0, 'esp_openthread_publish_meshcope_mdns': 1, 'esp_openthread_remove_meshcope_mdns': 0, 'remove_multicast_listener_task': 1, 'add_multicast_listener_task': 1, 'esp_openthread_handle_thread_multicast_listener': 3, 'update_mcast_filter_cache_list': 1, 'esp_openthread_mcast_filter': 4, 'send_mldv2_joinleave_netif': 3, 'leave_multicast_group_on_backbone_netif': 2, 'free_multicast_listener': 1, 'free_all_netif_listener_list': 0, 'lwip_do_multicast_deinit': 0, 'multicast_router_init_on_lwip_task': 0, 'find_or_create_netif_listener_list': 1, 'esp_openthread_multicast_forward_packet': 2, 'send_mldv2_report_netif': 0, 'esp_openthread_multicast_listener_add': 3, 'esp_openthread_multicast_listener_remove': 3, 'esp_openthread_multicast_router_deinit': 0, 'esp_openthread_multicast_forwarding_set_enabled': 1, 'esp_openthread_multicast_router_init': 0, 'esp_openthread_probe_backbone_listeners': 0, 'nd6_append_option': 3, 'infra_if_raw_send_task': 1, 'nd6_create_ra_with_hdr': 1, 'nd6_append_option_pio': 4, 'nd6_append_option_rio': 4, 'nd6_append_option_sll': 2, 'is_address_from_netif': 2, 'icmp6_raw_recv_handler': 4, 'icmp6_raw_send': 4, 'to_underlying_lwip_netif': 0, 'skip_ipv6_header_and_extensions': 3, 'free_txt_list_with_explicit_value_len': 2, 'alloc_txt_list_with_explicit_value_len': 3, 'route_table_remove_all_routes': 0, 'route_timeout_handler': 1, 'is_better_route': 2, 'esp_openthread_route_table_add_route_entry': 1, 'esp_openthread_route_table_remove_route_entry': 1, 'lwip_hook_ip6_route': 2, 'lwip_hook_nd6_get_gw': 2, 'esp_openthread_route_table_clear': 0, 'convert_to_ot_srp_error_code': 1, 'free_subtype_list': 2, 'handle_host_update': 2, 'handle_service_update': 2, 'esp_openthread_srp_server_init': 0, 'esp_openthread_srp_server_deinit': 0, 'nat64_init': 0, 'nat64_get_prefix': 1, 'nat64_remove_all_sessions': 0, '_ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr': 1, '_ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr': 2, '_ZN3idf11IcmpSessionC2EP7raw_pcbRK8ip6_addrtRK8ip4_addrt': 4, '_ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt': 4, '_ZN3idf11IcmpSessionD2Ev': 1, '_ZN3idf11IcmpSessionD1Ev': 1, '_ZN3idf11IcmpSession5CloseEv': 1, '_ZN3idf11IcmpSession16OnSessionTimeoutEPv': 0, '_ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr': 4, '_ZN3idf11IcmpSession5MatchERK8ip4_addrt': 3, '_ZN3idf11IcmpSession16get_next_icmp_IDEv': 0, '_ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr': 3, '_ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr': 4, '_ZN3idf11IcmpSession11FindSessionERK8ip4_addrt': 2, '_ZN3idf11IcmpSession10Forward2V4EPht': 3, '_ZN3idf11IcmpSession10Forward2V6EPht': 3, '_ZN3idf11IcmpSession24remove_all_icmp_sessionsEv': 0, '_ZL18nat64_rebind_netifPv': 0, '_ZL19nat64_netif_do_initPv': 0, '_ZL19netif_init_internalP5netif': 1, '_ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr': 3, '_ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr': 4, '_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr': 3, '_ZL20turn_off_nat64_netifPv': 0, 'nat64_netif_init': 0, 'nat64_netif_get': 0, 'esp_border_router_turn_off_nat64_netif': 0, '_ZN3idf10TcpSessionC2EP7raw_pcbRK8ip6_addrtS5_tt': 4, '_ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt': 4, '_ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t': 4, '_ZN3idf10TcpSession7MatchesERK8ip4_addrtt': 4, '_ZN3idf10TcpSession9ForwardV4EPht': 3, '_ZN3idf10TcpSession16OnSessionTimeoutEPv': 0, '_ZN3idf10TcpSession9ForwardV6EPht': 3, '_ZN3idf10TcpSessionD2Ev': 1, '_ZN3idf10TcpSessionD1Ev': 1, '_ZN3idf10TcpSession5CloseEv': 1, '_ZN3idf10TcpSession17FindNextLocalPortEv': 0, '_ZN3idf10TcpSession11FindSessionERK8ip6_addrtS3_t': 4, '_ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t': 4, '_ZN3idf10TcpSession11FindSessionERK8ip4_addrtt': 3, '_ZN3idf10TcpSession23remove_all_tcp_sessionsEv': 0, '_ZN3idf10UdpSessionC2ERK8ip6_addrtS3_t': 4, '_ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t': 4, '_ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t': 4, '_ZN3idf10UdpSession4SendEPht': 3, '_ZN3idf10UdpSession16OnSessionTimeoutEPv': 0, '_ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf': 2, '_ZN3idf10UdpSession17OnDestUdpReceivedEPvP7udp_pcbP4pbufPK7ip_addrt': 3, '_ZN3idf10UdpSessionD2Ev': 1, '_ZN3idf10UdpSessionD1Ev': 1, '_ZN3idf10UdpSession5CloseEv': 1, '_ZN3idf10UdpSession4InitEt': 2, '_ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t': 4, '_ZN3idf10UdpSession23remove_all_udp_sessionsEv': 0, 'esp_log_timestamp': 0, 'free': 1, 'pbuf_alloc': 3, 'esp_openthread_task_switching_lock_release': 0, 'esp_openthread_get_instance': 0}

# Read-only LAYOUT objects (.rodata.*) live here, in the code map (read/execute, never
# written by a case) above the callback stubs, instead of at ARENA + offset.
RODATA_BASE = 0x2F000
RODATA_END = 0x30000


def rodata_layout():
    """{symbol: address} for the read-only LAYOUT objects, in LAYOUT order."""
    out, at = {}, RODATA_BASE
    for sym, (secs, _off, size) in LAYOUT.items():
        if secs and all(s.startswith(".rodata.") for s in secs):
            out[sym] = at
            at += (size + 3) & ~3
        elif any(s.startswith((".rodata.", ".dram1.")) for s in secs):
            raise ValueError(f"wave58 LAYOUT {sym}: mixed read-only and writable sections {secs}")
    if at > RODATA_END:
        raise ValueError("wave58 read-only LAYOUT objects overflow the code map")
    return out


ENV_BUF = 0x425000
RET64 = {"esp_timer_get_time"}
# esp_log(level, tag, format, ...) and otLogInfoPlat(format, ...): index of the format argument.
STRICT_LOG_FMT = {"esp_log": 2, "otLogInfoPlat": 0}
ARG_MASKS = {"pbuf_alloc": (0xffffffff, 0xffff, 0xffffffff)}
# Per-target additions to the call record, keyed by the target under test, so no other
# target's observations change. TARGET_ARITY records more argument registers than ARITY;
# TARGET_DEREF records what a pointer argument points at: (argument index, byte count) or
# (argument index, "str") for a C string. Byte counts are what the callee reads.
TARGET_ARITY = {
    # second_netif_ra_send: lwIP sys_timeout(msecs, handler, arg) gets arg 1 or 2 in a2
    # (retail +0xf0 li a2,2 / +0x2b2 li a2,1); the PIO's preferred lifetime is a4 (+0x136).
    "second_netif_ra_send": {"sys_timeout": 3, "nd6_append_option_pio": 5},
}
TARGET_DEREF = {
    # second_netif_ra_send passes stack buffers: the PIO prefix (nd6_append_option_pio copies
    # 16 bytes), the RIO prefix and length (append_rio_to_ra reads prefix[0..16]), the MAC
    # (nd6_append_option_sll reads 6), the all-nodes address with its zone (icmp6_raw_send
    # copies the ip6_addr_t; bytes 17..19 are padding) and ip6addr_aton's text.
    "second_netif_ra_send": {
        "nd6_append_option_pio": ((1, 16),), "append_rio_to_ra": ((1, 17),),
        "nd6_append_option_sll": ((1, 6),), "icmp6_raw_send": ((1, 17),),
        "ip6addr_aton": ((0, "str"),),
    },
}

# Function-specific fixture cases carry an extension after the 16 KiB arena image:
# EXT_MAGIC + JSON {"high": [[address, hex], ...], "script": {callback: [value, ...]}}.
# "high" initialises the 0x410000 region (large .bss objects and ENV_BUF); the verifier
# compares HIGH_BASE..HIGH_BASE+HIGH_BYTES after every case as well as the arena.
EXT_MAGIC = b"W58X"
HIGH_BASE = 0x410000
HIGH_BYTES = 0x18000


def encode_ext(high=(), script=None):
    import json
    return EXT_MAGIC + json.dumps({"high": [list(w) for w in high], "script": script or {}},
                                  sort_keys=True, separators=(",", ":")).encode()


def decode_ext(blob):
    import json
    if not blob.startswith(EXT_MAGIC):
        raise ValueError("wave58 fixture extension lacks its magic")
    return json.loads(blob[len(EXT_MAGIC):].decode())


def stub_asm(selected):
    lines = ['.section .wave58_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w58_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


# Callees whose string arguments (by register index) are compared by content: the
# literal's address differs between images and the text must not (string_audit).
STRING_ARG_CALLEES = {
    "esp_openthread_platform_workflow_register": (2,), "esp_openthread_platform_workflow_unregister": (0,),
    "ip6addr_aton": (0,), "ipaddr_aton": (0,), "strstr": (0, 1), "strcmp": (0, 1), "strncmp": (0, 1),
    "strcasecmp": (0, 1),
    # update_meshcop_mdns's MeshCoP TXT record (its only caller in the archive): the
    # service, protocol, key and value strings go on the wire.
    "mdns_service_txt_set_with_explicit_txt_item_value_len": (0, 1),
    "mdns_service_txt_item_set": (0, 1, 2, 3),
}
# Registers recorded for callees whose string arguments lie beyond ARITY's default.
STRING_ARG_ARITY = {"mdns_service_txt_item_set": 4}

# esp_openthread_platform_workflow_register(update, process, name): the name is a2,
# recorded as text.
WORKFLOW_REGISTER_ARITY = 3


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def observe(machine, callback, arena, cpu, rv_mod):
    if callback in ("snprintf", "vsnprintf"):
        # The format's text (string_audit), compared by content as the string
        # arguments of STRING_ARG_CALLEES are.
        fmt = cpu.reg_read(rv.UC_RISCV_REG_A2)
        machine.band_calls.append((callback, ("STR", machine.c_string(fmt, 256)) if fmt >= 0x10000 else fmt))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback in ("esp_log_write", "esp_log_writev", "ets_printf", "printf", "puts", "putchar"):
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if callback == "__popcountsi2":
        cpu.reg_write(rv.UC_RISCV_REG_A0, bin(a0 & 0xffffffff).count("1"))
        return
    if callback == "__clzsi2":
        v = a0 & 0xffffffff
        cpu.reg_write(rv.UC_RISCV_REG_A0, 32 if v == 0 else (32 - v.bit_length()))
        return
    if callback in STRICT_LOG_FMT and os.environ.get("C3_STRICT_LOGS") == "1":
        # Strict logs: compare the ESP_LOG / otLogInfoPlat tag, format and printed values.
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(8)]
        index = STRICT_LOG_FMT[callback]
        fmt, values = machine.decode_log(cpu, regs, index)
        tag = machine.c_string(regs[1]) if index == 2 else ""
        # Same shape as the OS adapter _log_write record, so the strict-log tools apply.
        machine.band_calls.append(("log_write", regs[0] if index == 2 else 0, tag, 0, fmt, tuple(values)))
        machine.log_sites.append(cpu.reg_read(rv.UC_RISCV_REG_RA))
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_SLOT))
        return
    n = ARITY.get(callback, 2)
    if callback == "esp_openthread_platform_workflow_register":
        n = WORKFLOW_REGISTER_ARITY
    n = STRING_ARG_ARITY.get(callback, n)
    regs = [a0, a1, a2, a3][:n]
    # Per-target observation additions (TARGET_ARITY, TARGET_DEREF): only that target's stream changes.
    wide = TARGET_ARITY.get(machine.name, {}).get(callback)
    if wide is not None:
        regs = [cpu.reg_read(rv.UC_RISCV_REG_A0 + i) for i in range(wide)]
    pointed = [cpu.mem_read(regs[i], k).hex() if isinstance(k, int) else machine.c_string(regs[i])
               for i, k in TARGET_DEREF.get(machine.name, {}).get(callback, ())]
    # Narrow parameters: the callee only sees the low bits (pbuf_alloc's u16 length).
    regs = [r & m for r, m in zip(regs, ARG_MASKS.get(callback, (0xffffffff,) * len(regs)))]
    strings = STRING_ARG_CALLEES.get(callback, ())
    regs = [("STR", machine.c_string(r)) if i in strings and r >= 0x10000 else
            "SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r)
            for i, r in enumerate(regs)]
    machine.band_calls.append((callback, *regs, *pointed))
    queue = getattr(machine, "w58_script", {}).get(callback)
    if queue:
        # Fixture script: successive calls of this callback return these values;
        # an entry [value, n, hex] also writes the bytes through argument register a<n>
        # (n < 8) or at absolute address n (the callee's effect on a global, such as
        # Close() unlinking the session list head).
        entry = queue.pop(0)
        if isinstance(entry, dict) and "record" in entry:
            # {"ret": v, "record": [n | [n, offset, length], ...]}: return v and also
            # record argument register a<n>, or `length` bytes at a<n> + offset (a
            # stack-built struct the callee reads, such as udp_sendto_if's ip_addr_t),
            # beyond the ARITY registers recorded above. Opt-in per scripted call, so
            # cases without it record exactly what they did before.
            extra = []
            for spec in entry["record"]:
                if isinstance(spec, int):
                    r = cpu.reg_read(rv.UC_RISCV_REG_A0 + spec)
                    extra.append("SP" if 0x700000 <= r <= 0x900000 else ("RODATA" if 0x10000 <= r < 0x20000 else r))
                else:
                    reg, offset, length = spec
                    address = cpu.reg_read(rv.UC_RISCV_REG_A0 + reg) + offset
                    extra.append(bytes(cpu.mem_read(address, length)).hex())
            machine.band_calls.append(("record", callback, *extra))
            entry = entry.get("ret", 0)
        elif isinstance(entry, dict) and "ret" in entry:
            # {"ret": v, "regs": [n, ...], "dump": [[n, length], ...]} (opt-in, only cases that
            # use it): also record argument registers a<n> beyond ARITY and the bytes the callee
            # reads through a<n>, e.g. an address the caller builds on its stack and passes by
            # pointer. Stack addresses are recorded as "SP", as above.
            extra = [cpu.reg_read(rv.UC_RISCV_REG_A0 + n) for n in entry.get("regs", ())]
            extra = ["SP" if 0x700000 <= r <= 0x900000 else r for r in extra]
            dumps = [bytes(cpu.mem_read(cpu.reg_read(rv.UC_RISCV_REG_A0 + n), length)).hex()
                     for n, length in entry.get("dump", ())]
            machine.band_calls.append(("w58_args", callback, tuple(extra), tuple(dumps)))
            entry = entry["ret"]
        elif isinstance(entry, dict):
            # {"arg": n, "plus": k}: return a<n> + k, e.g. strchr()/strstr() finding a
            # character inside a caller's stack buffer, whose address differs per image.
            entry = cpu.reg_read(rv.UC_RISCV_REG_A0 + entry["arg"]) + entry["plus"]
        elif isinstance(entry, list):
            entry, target, data = entry
            address = cpu.reg_read(rv.UC_RISCV_REG_A0 + target) if target < 8 else target
            cpu.mem_write(address, bytes.fromhex(data))
        cpu.reg_write(rv.UC_RISCV_REG_A0, entry & 0xffffffff)
        if callback in RET64:
            cpu.reg_write(rv.UC_RISCV_REG_A1, (entry >> 32) & 0xffffffff)
        return
    ret_v = _u32(cpu, RET_SLOT)
    cpu.reg_write(rv.UC_RISCV_REG_A0, ret_v)
    if callback in RET64:
        # 64-bit results return their high word in a1; without this a1 keeps
        # whatever the caller left there, which differs between images.
        cpu.reg_write(rv.UC_RISCV_REG_A1, 0)
