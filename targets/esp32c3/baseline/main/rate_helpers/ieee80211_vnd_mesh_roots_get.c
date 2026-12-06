/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern void *mesh_roots_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t ieee80211_vnd_mesh_roots_get(uint32_t index, uint32_t destination,
                                    uint32_t capacity)
{
    if (index > 3u)
        return UINT32_MAX;

    const uint8_t *entry = wifi_vnd_ext_mesh_roots + 8u * index;
    uint32_t count = entry[1];

    /* The original compares capacity as a signed RV32 value. */
    if (capacity > (uint32_t)INT32_MAX || capacity < count)
        return UINT32_MAX;

    uint32_t source = (uint32_t)entry[4]
                    | ((uint32_t)entry[5] << 8)
                    | ((uint32_t)entry[6] << 16)
                    | ((uint32_t)entry[7] << 24);

    /* Keep the external call even when count is zero. */
    mesh_roots_memcpy((void *)(uintptr_t)destination,
                      (const void *)(uintptr_t)source, (size_t)count * 12u);
    return 0;
}
