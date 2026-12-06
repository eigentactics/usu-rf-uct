/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_parent_rssi_threshold[12];
extern uint32_t esp_mesh_get_rssi_threshold_internal(void *, void *,
                                                    uint32_t, uint32_t);

uint32_t esp_mesh_get_rssi_threshold(void *out, void *arg1,
                                    uint32_t arg2, uint32_t arg3)
{
    if (esp_mesh_get_rssi_threshold_internal(out, arg1, arg2, arg3) != 0)
        memcpy(out, s_parent_rssi_threshold, sizeof s_parent_rssi_threshold);

    return 0;
}
