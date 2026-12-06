/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t s_route_entries[];
extern int is_better_route(const void *candidate, const void *current);

uint32_t lwip_hook_nd6_get_gw(uint32_t netif, uint32_t destination)
{
    const uint8_t *best = NULL;

    for (size_t i = 0; i < 10; ++i) {
        const uint8_t *entry = s_route_entries + i * 56;
        uint32_t route_netif = (uint32_t)entry[52]
                             | ((uint32_t)entry[53] << 8)
                             | ((uint32_t)entry[54] << 16)
                             | ((uint32_t)entry[55] << 24);

        if (route_netif != netif || route_netif == 0)
            continue;

        if (memcmp((const void *)(uintptr_t)destination, entry,
                   (size_t)(entry[20] >> 3)) != 0)
            continue;

        if (is_better_route(entry, best) != 0)
            best = entry;
    }

    return best == NULL ? 0 : (uint32_t)(uintptr_t)(best + 24);
}
