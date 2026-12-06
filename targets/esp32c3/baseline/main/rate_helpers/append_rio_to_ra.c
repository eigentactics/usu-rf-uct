/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t nd6_append_option_rio(uint32_t, const void *, uint32_t,
                                    uint32_t, uint32_t);

uint32_t append_rio_to_ra(uint32_t ra, uint32_t prefix_addr, uint32_t active)
{
    const uint8_t *prefix = (const uint8_t *)(uintptr_t)prefix_addr;
    uint32_t lifetime = active ? 1800u : 0u;
    uint32_t preference = active ? 0u : 3u;
    _Alignas(uint32_t) unsigned char scratch[20];
    _Alignas(uint32_t) unsigned char route_prefix[20];
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    /* The original initializes only the first 16 bytes before the 20-byte copy. */
    copy(scratch, prefix, 16);
    copy(route_prefix, scratch, 20);

    return nd6_append_option_rio(ra, route_prefix, prefix[16],
                                lifetime, preference);
}
