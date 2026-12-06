/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_rt_change_dbg;

uint32_t esp_mesh_is_rt_change_debug(void)
{
    return (uint32_t)s_mesh_rt_change_dbg;
}
