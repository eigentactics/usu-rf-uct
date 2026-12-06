/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t _ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr(
    uint32_t session, uint32_t ipv6, uint32_t icmp_id, uint32_t ipv4)
{
    uintptr_t base = (uintptr_t)session;

    if (memcmp((const void *)(base + 4u),
               (const void *)(uintptr_t)ipv6, 16u) != 0)
        return 0;

    if ((uint32_t)*(const uint16_t *)(base + 24u) != icmp_id)
        return 0;

    return *(const uint32_t *)(uintptr_t)ipv4 ==
           *(const uint32_t *)(base + 28u);
}
