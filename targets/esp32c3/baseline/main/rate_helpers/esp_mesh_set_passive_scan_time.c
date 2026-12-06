/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_passive_scan_time;

uint32_t esp_mesh_set_passive_scan_time(uint32_t scan_time)
{
    if (scan_time < 100u || scan_time > 1599u)
        return 0x4008u;

    g_mesh_passive_scan_time = scan_time;
    return 0u;
}
