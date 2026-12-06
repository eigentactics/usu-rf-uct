/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern int esp_wifi_scan_get_cur_ap_info(int, void *);

int esp_mesh_scan_get_ap_ie_len(void *ap)
{
    return esp_wifi_scan_get_cur_ap_info(g_mesh_topology != 0 ? 16 : 1, ap);
}
