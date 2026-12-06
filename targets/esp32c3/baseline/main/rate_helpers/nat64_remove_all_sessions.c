/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _ZN3idf10TcpSession23remove_all_tcp_sessionsEv(void);
extern void _ZN3idf11IcmpSession24remove_all_icmp_sessionsEv(void);
extern void _ZN3idf10UdpSession23remove_all_udp_sessionsEv(void);

uint32_t nat64_remove_all_sessions(void)
{
    _ZN3idf10TcpSession23remove_all_tcp_sessionsEv();
    _ZN3idf11IcmpSession24remove_all_icmp_sessionsEv();
    _ZN3idf10UdpSession23remove_all_udp_sessionsEv();
    return 0;
}
