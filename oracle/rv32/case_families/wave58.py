# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave58', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave58_callbacks as w58
    generic = []
    nargs = 0 if params == "void" else len(params.split(","))
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    ptr_map = {sym: w58.ENV_BUF for sym in w58.PTR_4B}
    for idx_c, (v0, v1, v2, v3, mmio_seed, p_fill, ret_v) in enumerate((
        (0, 0, 0, 0, 0x00000000, 0x00, 0),
        (1, 1, 1, 1, 0xffffffff, 0x11, 1),
        (2, 3, 2, 1, 0x12345678, 0x22, 0),
        (0, 1, 0, 2, 0xa5a5a5a5, 0x33, 0xffffffff),
        (3, 0, 1, 0, 0x0000ffff, 0x44, 0),
        (1, 2, 3, 1, 0xffff0000, 0x55, 1),
        (2, 0, 0, 3, 0x55555555, 0x66, 0),
        (3, 2, 1, 2, 0x0f0f0f0f, 0x77, 2),
        (0, 3, 2, 0, 0x80000001, 0x88, 0),
        (1, 0, 3, 3, 0x01020304, 0x99, 1),
        (2, 1, 0, 1, 0xdeadbeef, 0xaa, 0),
        (0, 0, 0, 0, 0x00ff00ff, 0xff, 0),
    )):
        raw_list = [v0, v1, v2, v3, 1, 1, 0, 0]
        p_types = [] if params == "void" else [t.strip() for t in params.split(",")]
        for pi, pt in enumerate(p_types):
            if "*" in pt and pi < len(raw_list):
                raw_list[pi] = bufs[pi % len(bufs)]
        if name in ['_ZL18dhcp6_pd_send_taskPv', '_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr', '_ZL19netif_init_internalP5netif', '_ZL20dhcp6_pd_listen_taskPv', '_ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL25handle_netif_receive_taskPv', '_ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s', '_ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr', '_ZL29get_openthread_netif_ip6_addrv', '_ZL30handle_mdns_query_notificationP18mdns_search_once_s', '_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s', '_ZL31free_addresses_in_pending_queryP15pending_query_t', '_ZN3idf10TcpSession7MatchesERK8ip4_addrtt', '_ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t', '_ZN3idf10TcpSession9ForwardV4EPht', '_ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf', '_ZN3idf10UdpSession4InitEt', '_ZN3idf10UdpSession4SendEPht', '_ZN3idf10UdpSession5CloseEv', '_ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t', '_ZN3idf11IcmpSession10Forward2V4EPht', '_ZN3idf11IcmpSession10Forward2V6EPht', '_ZN3idf11IcmpSession5MatchERK8ip4_addrt', '_ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr', '_ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr', '_ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr', '_ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t', '_ZN8Resolver15ForwardResponseEPNS_11TransactionE', '_ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery', '_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh', '_ZN8Resolver4InitEv', '_ZN8Resolver6DeinitEv', '_ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t', 'alloc_txt_list_with_explicit_value_len', 'append_rio_to_ra', 'esp_openthread_border_router_second_netif_init', 'esp_openthread_discovery_delegate_deinit', 'esp_openthread_handle_thread_multicast_listener', 'esp_openthread_mcast_filter', 'esp_openthread_multicast_listener_add', 'esp_openthread_multicast_listener_remove', 'esp_openthread_probe_backbone_listeners', 'esp_openthread_route_table_add_route_entry', 'esp_openthread_second_netif_nd6_init', 'find_or_create_netif_listener_list', 'free_all_netif_listener_list', 'free_multicast_listener', 'free_subtype_list', 'free_txt_list_with_explicit_value_len', 'icmp6_raw_recv_handler', 'icmp6_raw_send', 'icmp6_recv_second_handler', 'infra_if_raw_send_task', 'is_address_from_netif', 'is_better_route', 'lwip_hook_ip6_input', 'multicast_router_init_on_lwip_task', 'nat64_get_prefix', 'nd6_append_option', 'nd6_append_option_pio', 'nd6_append_option_sll', 'otPlatInfraIfDhcp6PdClientSend', 'otPlatInfraIfHasAddress', 'route_timeout_handler', 'send_mldv2_joinleave_netif', 'send_mldv2_report_netif']:
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        if name in ['_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s', '_ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t', '_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t', '_ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt', '_ZN3idf10TcpSessionC2EP7raw_pcbRK8ip6_addrtS5_tt', '_ZN3idf10TcpSessionD1Ev', '_ZN3idf10TcpSessionD2Ev', '_ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionC2ERK8ip6_addrtS3_t', '_ZN3idf10UdpSessionD1Ev', '_ZN3idf10UdpSessionD2Ev', '_ZN3idf11IcmpSession10Forward2V4EPht', '_ZN3idf11IcmpSession10Forward2V6EPht', '_ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt', '_ZN3idf11IcmpSessionC2EP7raw_pcbRK8ip6_addrtRK8ip4_addrt', '_ZN3idf11IcmpSessionD1Ev', '_ZN3idf11IcmpSessionD2Ev', 'esp_openthread_border_router_second_netif_init', 'esp_openthread_infra_if_init', 'esp_openthread_probe_backbone_listeners', 'esp_openthread_second_netif_get_prefix', 'icmp6_raw_recv_handler', 'nd6_append_option', 'send_mldv2_joinleave_netif']:
            raw_list[0:6] = [bufs[0], bufs[1], bufs[2], bufs[3], bufs[4], bufs[5]]
        if name == "nd6_append_option":
            raw_list[0:3] = [bufs[0], bufs[1], (idx_c & 3) * 4 + 4]
        elif name == "_ZN3idf11IcmpSession10Forward2V6EPht":
            raw_list[0:3] = [bufs[0], bufs[1], 24 + (idx_c & 3) * 4]
        elif name in ("free_subtype_list", "free_txt_list_with_explicit_value_len"):
            raw_list[0:2] = [bufs[0], idx_c & 3]
        if name in ("esp_openthread_second_netif_get_prefix", "esp_openthread_infra_if_init", "esp_openthread_border_router_second_netif_init"):
            nargs = 4
            raw_list[0:4] = [bufs[0], bufs[1], bufs[2], bufs[3]]
        raw_args = tuple(raw_list[:nargs])
        lay_writes = []
        for sym_n, (secs, off, sz) in w58.LAYOUT.items():
            if off >= 0x4000 or (secs and any(s.startswith((".rodata", ".dram1", ".data")) for s in secs)):
                continue
            if sym_n in ptr_map:
                lay_writes.append((arena + off, pack("<I", ptr_map[sym_n])))
            elif sz > 4:
                lay_writes.append((arena + off, bytes(((j * 13 + idx_c * 7 + p_fill) & 0xff) for j in range(sz))))
            else:
                lay_writes.append((arena + off, bytes(sz)))
        buf_writes = [(b, (pack("<IIHH", 0, w58.ENV_BUF, 0, 0) + bytes(0x154)) if name == "nd6_append_option" else (pack("<I", w58.ENV_BUF) * (0x160 // 4) if name in ['_ZL22append_to_query_resultP15pending_query_tP13mdns_result_s', '_ZL25discovery_delegate_updateP33esp_openthread_mainloop_context_t', '_ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t', '_ZN3idf11IcmpSession10Forward2V4EPht', '_ZN3idf11IcmpSession10Forward2V6EPht', 'esp_openthread_probe_backbone_listeners', 'icmp6_raw_recv_handler', 'send_mldv2_joinleave_netif'] else bytes(0x160))) for b in bufs]
        if name == "_ZN3idf11IcmpSession10Forward2V6EPht":
            buf_writes.append((bufs[1] + 20, bytes([idx_c & 1])))
        ret_ptr = 0 if name == "handle_host_update" else (w58.ENV_BUF + 0x800 + (idx_c & 3) * 0x100)
        seed_writes = [(arena + 0x890, pack("<I", mmio_seed)), (w58.RET_SLOT, pack("<I", ret_ptr)), *lay_writes, *buf_writes]
        generic.append(seed_writes)
        yield case(raw_args, seed_writes)
    # Function-specific cases (wave58_cases.json): each starts from one generic
    # case's memory, adds arena writes, the 0x410000-region writes and per-callback
    # return scripts (see wave58_callbacks.encode_ext).
    for extra in w58_extra_cases().get(name, ()):
        ex_args, ex_mem = case(tuple(extra["args"]), [*generic[extra["seed"]], *((a, bytes.fromhex(h)) for a, h in extra["writes"])])
        yield ex_args, ex_mem + w58.encode_ext(extra["high"], extra["script"])
    if name == "handle_mld_input":
        # string_audit: no case made the listener add/remove fail, so the two failure
        # logs (retail: "add" for MLDv1 report type 131, "remove" otherwise) were never
        # compared. lwip_hook_ip6_input passes the IPv6 header, the MLD message, its
        # length and the netif.
        ip_p, mld_p = bufs[0], bufs[1]
        ip = bytes(8) + bytes(range(0x20, 0x30)) + bytes(range(0x30, 0x40))
        for mtype, ret in ((131, 1), (132, 1), (131, 0), (130, 0xffffffff)):
            mld = bytes([mtype, 0, 0, 0, 0, 0, 0, 0]) + bytes([0xff, 0x05] + [0] * 13 + [0x42])
            yield case((ip_p, mld_p, 24, bufs[2]),
                       [*generic[0], (w58.RET_SLOT, pack("<I", ret)), (ip_p, ip), (mld_p, mld)])
    return
    return FALLTHROUGH
