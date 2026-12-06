/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_topology;

uint32_t esp_mesh_set_topology(uint32_t topology)
{
    if (g_is_mesh_started != 0)
        return 0x4006u;

    if (topology > 1u)
        return 0x4008u;

    g_mesh_topology = topology;
    return 0u;
}
