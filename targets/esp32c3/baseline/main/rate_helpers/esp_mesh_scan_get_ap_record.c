/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern int esp_wifi_scan_get_cur_ap_record(int, void *, void *);

int esp_mesh_scan_get_ap_record(void *arg1, void *arg2)
{
    return esp_wifi_scan_get_cur_ap_record(g_mesh_topology != 0 ? 16 : 1,
                                          arg1, arg2);
}
