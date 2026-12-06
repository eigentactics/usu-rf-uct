/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_vnd_mesh_quick_set(void *, void *);

int wifi_mesh_ie_set_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const uint8_t *bytes = arg;
    void *first;
    memcpy(&first, bytes + 12, sizeof first);
    if (first == NULL)
        return ESP_ERR_INVALID_ARG;

    void *second;
    memcpy(&second, bytes + 20, sizeof second);
    return ieee80211_vnd_mesh_quick_set(first, second);
}
