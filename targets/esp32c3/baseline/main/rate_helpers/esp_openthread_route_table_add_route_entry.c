/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t s_route_entries[];

extern void route_timeout_handler(void *arg);
extern void sys_timeout(uint32_t milliseconds, void (*handler)(void *), void *arg);
extern void sys_untimeout(void (*handler)(void *), void *arg);

static uint32_t route_load_u32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void route_store_u32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t esp_openthread_route_table_add_route_entry(uint32_t route)
{
    if (route == 0)
        return 0;

    const uint8_t *src = (const uint8_t *)(uintptr_t)route;
    uint8_t *entry;

    for (size_t i = 0; i < 10; ++i) {
        entry = s_route_entries + i * 56;
        uint32_t netif = route_load_u32(entry + 52);
        if (netif == 0 || netif != route_load_u32(src + 52))
            continue;

        uint8_t prefix_len = entry[20];
        if (prefix_len != src[20])
            continue;
        if (memcmp(entry + 24, src + 24, 16) != 0)
            continue;
        if (memcmp(entry, src, prefix_len >> 3) != 0)
            continue;

        sys_untimeout(route_timeout_handler, entry);
        goto update;
    }

    for (size_t i = 0; i < 10; ++i) {
        entry = s_route_entries + i * 56;
        if (route_load_u32(entry + 52) != 0)
            continue;

        uint32_t netif = route_load_u32(src + 52);
        route_store_u32(entry + 52, netif);
        memcpy(entry + 24, src + 24, 20);

        uint8_t zone = 0;
        if ((route_load_u32(entry + 24) & UINT32_C(0xc0ff)) ==
            UINT32_C(0x80fe)) {
            const uint8_t *iface = (const uint8_t *)(uintptr_t)netif;
            zone = (uint8_t)(iface[530] + 1u);
        }
        entry[40] = zone;

        memcpy(entry, src, 20);
        entry[20] = src[20];
        goto update;
    }

    return 0;

update:
    entry[44] = src[44];
    uint32_t lifetime = route_load_u32(src + 48);
    route_store_u32(entry + 48, lifetime);

    if (lifetime != UINT32_MAX) {
        uint32_t milliseconds = lifetime > UINT32_C(0x10624d)
                              ? UINT32_C(0x3ffffcc8)
                              : lifetime * UINT32_C(1000);
        sys_timeout(milliseconds, route_timeout_handler, entry);
    }

    return (uint32_t)(uintptr_t)entry;
}
