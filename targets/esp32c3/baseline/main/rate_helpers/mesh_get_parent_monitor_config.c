/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t s_mesh_monitor_parent_cfg;

uint32_t mesh_get_parent_monitor_config(void *config)
{
    if (!config)
        return 258u;

    const unsigned char *src = (const unsigned char *)&s_mesh_monitor_parent_cfg;
    unsigned char *dst = config;
    unsigned char lo = src[0];
    unsigned char hi = src[1];

    dst[0] = lo;
    dst[1] = hi;
    return 0u;
}
