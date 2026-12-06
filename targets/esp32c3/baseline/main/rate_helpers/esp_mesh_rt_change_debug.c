/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_rt_change_dbg;

void esp_mesh_rt_change_debug(uint32_t value)
{
    s_mesh_rt_change_dbg = (uint8_t)value;
}
