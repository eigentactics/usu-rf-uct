/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;

uint32_t esp_mesh_get_max_layer(void)
{
    return g_mesh_max_layer;
}
