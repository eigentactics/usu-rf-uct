/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;

uint32_t esp_mesh_set_max_layer(uint32_t layer)
{
    if (g_is_mesh_started != 0)
        return 0x4006u;

    if (layer == 0 || layer > INT32_MAX)
        return 0x4008u;

    const uint32_t limit = g_mesh_topology == 0 ? 25u : 1000u;
    if (layer > limit)
        return 0x4008u;

    g_mesh_max_layer = (uint16_t)layer;
    return 0;
}
