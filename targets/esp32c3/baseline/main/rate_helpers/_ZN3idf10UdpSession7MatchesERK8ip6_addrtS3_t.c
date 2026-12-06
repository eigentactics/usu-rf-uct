/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t);

uint32_t _ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t(
    uint32_t session, uint32_t src_addr, uint32_t src_port,
    uint32_t dst_addr, uint32_t dst_port)
{
    uintptr_t base = (uintptr_t)session;

    if (memcmp((const void *)base, (const void *)(uintptr_t)src_addr, 16) != 0)
        return 0;

    if (*(const uint16_t *)(base + 20) != src_port)
        return 0;

    uint32_t stored_ip4 = *(const uint32_t *)(base + 24);
    uint32_t embedded_ip4 =
        _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(dst_addr);

    if (stored_ip4 != embedded_ip4)
        return 0;

    return *(const uint16_t *)(base + 28) == dst_port;
}
