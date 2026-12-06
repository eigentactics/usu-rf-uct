/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

uint32_t ieee80211_is_mesh_roots_gone(uint32_t addr)
{
    if (addr == 0 || (wifi_vnd_ext_mesh_roots[24] & 1u) == 0)
        return 0;

    uint32_t entry = (uint32_t)wifi_vnd_ext_mesh_roots[28]
                   | ((uint32_t)wifi_vnd_ext_mesh_roots[29] << 8)
                   | ((uint32_t)wifi_vnd_ext_mesh_roots[30] << 16)
                   | ((uint32_t)wifi_vnd_ext_mesh_roots[31] << 24);
    const unsigned count = wifi_vnd_ext_mesh_roots[25];
    const void *key = (const void *)(uintptr_t)addr;

    entry += 4u;
    for (unsigned i = 0; i < count; ++i, entry += 12u) {
        if (memcmp(key, (const void *)(uintptr_t)entry, 6) == 0)
            return 1;
    }

    return 0;
}
