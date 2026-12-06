/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int32_t esp_wifi_scan_get_cur_ap_record(void *, void *, void *);

uint32_t esp_mesh_flush_scan_result(void)
{
    while (esp_wifi_scan_get_cur_ap_record(0, 0, 0) == 0) {
    }

    return 0;
}
