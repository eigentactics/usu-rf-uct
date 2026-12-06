/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_mesh_quick_deinit(void *);

int wifi_mesh_ie_deinit_progress(void *arg)
{
    uint32_t value;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&value, (const unsigned char *)arg + 12, sizeof value);
    return ieee80211_mesh_quick_deinit((void *)(uintptr_t)value);
}
