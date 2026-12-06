/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint8_t wifi_vnd_ext_mesh_roots[32];

/* Keep the comparison as a call to the external symbol. */
extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static uint32_t mesh_roots_load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t mesh_roots_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t ieee80211_is_mesh_roots_announce(uint32_t announce_addr,
                                         uint32_t match_result)
{
    if (announce_addr == 0 || (wifi_vnd_ext_mesh_roots[0] & 1u) == 0)
        return 0;

    const uint32_t max_layer_minus_one = (uint32_t)g_mesh_max_layer - 1u;
    const uint32_t count = wifi_vnd_ext_mesh_roots[1];
    uint32_t entry_addr = mesh_roots_load_le32(wifi_vnd_ext_mesh_roots + 4);
    const uint8_t *announce = (const uint8_t *)(uintptr_t)announce_addr;
    const void *announce_id = (const void *)(uintptr_t)(announce_addr + 4u);

    for (uint32_t i = 0; i < count; ++i, entry_addr += 12u) {
        const void *entry_id = (const void *)(uintptr_t)(entry_addr + 4u);
        if (mesh_roots_memcmp(announce_id, entry_id, 6) != 0)
            continue;

        if (match_result != 0)
            return match_result;

        const uint8_t *entry = (const uint8_t *)(uintptr_t)entry_addr;
        const uint32_t announce_layer = mesh_roots_load_le16(announce);
        const uint32_t entry_layer = mesh_roots_load_le16(entry);

        if (entry_layer >= announce_layer && entry_layer == max_layer_minus_one)
            return 1;

        if (entry_layer == announce_layer - 1u &&
            mesh_roots_load_le16(announce + 2) == mesh_roots_load_le16(entry + 2))
            return 1;
    }

    return 0;
}
