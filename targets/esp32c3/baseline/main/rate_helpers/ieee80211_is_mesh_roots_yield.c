/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t ieee80211_is_mesh_roots_yield(uint32_t addr)
{
    if (addr == 0)
        return 0;

    const uint8_t *roots = wifi_vnd_ext_mesh_roots;
    if ((roots[8] & 1u) == 0 || roots[9] != 2u)
        return 0;

    uint32_t entry = (uint32_t)roots[12]
                   | ((uint32_t)roots[13] << 8)
                   | ((uint32_t)roots[14] << 16)
                   | ((uint32_t)roots[15] << 24);

    return mesh_roots_memcmp((const void *)(uintptr_t)addr,
                            (const void *)(uintptr_t)(entry + 4u), 6) == 0;
}
