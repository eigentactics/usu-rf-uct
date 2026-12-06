/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_parent_rssi_threshold[12];
extern uint32_t esp_mesh_set_rssi_threshold(void *threshold);

uint32_t mesh_set_default_rssi_threshold(void)
{
    const int32_t defaults[3] = { -78, -82, -85 };
    memcpy(s_parent_rssi_threshold, defaults, sizeof defaults);
    return esp_mesh_set_rssi_threshold(s_parent_rssi_threshold);
}
