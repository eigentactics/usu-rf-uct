/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_mesh_self_map_addr[6];

uint32_t esp_mesh_match_self(uint32_t addr)
{
    if (addr == 0)
        return 0;

    const void *mac = (const void *)(uintptr_t)addr;

    if (memcmp(mac, MESH_ZERO_ADDR, 6) == 0)
        return 0;
    if (memcmp(mac, g_mesh_self_sta_addr, 6) == 0)
        return 1;

    return memcmp(mac, g_mesh_self_map_addr, 6) == 0;
}
