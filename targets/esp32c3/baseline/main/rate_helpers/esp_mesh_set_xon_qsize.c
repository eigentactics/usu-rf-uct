/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_xon_cfg_qsize;

uint32_t esp_mesh_set_xon_qsize(uint32_t qsize)
{
    if (qsize <= 15u || qsize > INT32_MAX)
        return 0x4008u;

    g_mesh_xon_cfg_qsize = qsize;
    return 0u;
}
