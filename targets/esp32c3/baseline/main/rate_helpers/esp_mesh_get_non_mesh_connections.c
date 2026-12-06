/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];

uint32_t esp_mesh_get_non_mesh_connections(void)
{
    return g_mesh_ext_cfg[0xbc];
}
