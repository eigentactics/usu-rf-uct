/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_get_rssi_threshold(void *);

int wifi_mesh_rssi_threshold_get_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    uint32_t threshold_addr;
    memcpy(&threshold_addr, (const unsigned char *)arg + 12,
           sizeof threshold_addr);
    mesh_get_rssi_threshold((void *)(uintptr_t)threshold_addr);
    return 0;
}
