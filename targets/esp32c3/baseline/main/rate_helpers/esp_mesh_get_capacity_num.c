/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_rt_capacity;

uint32_t esp_mesh_get_capacity_num(void)
{
    return g_mesh_rt_capacity;
}
