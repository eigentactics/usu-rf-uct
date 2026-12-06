/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_route_table[80];

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_lookup_sub_route(uint32_t address, uint32_t slot)
{
    if (address == 0 || slot >= g_mesh_ext_cfg[189])
        return UINT32_MAX;

    const uint8_t *count_bytes = mesh_route_table + 2u * slot;
    uint32_t count = (uint32_t)count_bytes[0] |
                     ((uint32_t)count_bytes[1] << 8);
    uint32_t routes = load_le32(mesh_route_table + 40u + 4u * slot);

    if (count == 0 || routes == 0)
        return UINT32_MAX;

    const void *key = (const void *)(uintptr_t)address;
    uint8_t adjusted[6];

    /* Keep these as external calls rather than inline library builtins. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    for (uint32_t i = 0; i < count; ++i, routes += 6u) {
        const void *entry = (const void *)(uintptr_t)routes;

        if (compare(key, entry, 6) != 0) {
            copy(adjusted, entry, 6);
            adjusted[5] = (uint8_t)(adjusted[5] + 1u);
            if (compare(key, adjusted, 6) != 0)
                continue;
        }

        return i < 0x8000u ? i : (i | UINT32_C(0xffff0000));
    }

    return UINT32_MAX;
}
