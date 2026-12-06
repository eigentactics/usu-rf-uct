/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_init_ps_type;
extern uint32_t s_mesh_beacon_interval;

extern uint32_t esp_mesh_is_roots_found(void);
extern void mesh_adjust_passive_scan_time(uint32_t interval);
extern int32_t esp_wifi_set_beacon_interval(uint32_t interval);

uint32_t esp_mesh_set_beacon_interval(uint32_t interval)
{
    const int32_t threshold = g_mesh_init_ps_type != 0 ? 300 : 1000;

    if ((int32_t)interval >= threshold && esp_mesh_is_roots_found() != 0)
        return 0;

    s_mesh_beacon_interval = interval;
    mesh_adjust_passive_scan_time(interval);
    (void)esp_wifi_set_beacon_interval(interval);

    return 0;
}
