/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_set_rssi_threshold(void *);

int wifi_mesh_rssi_threshold_set_progress(void *arg)
{
    void *threshold;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&threshold, (const unsigned char *)arg + 12, sizeof threshold);
    mesh_set_rssi_threshold(threshold);
    return 0;
}
