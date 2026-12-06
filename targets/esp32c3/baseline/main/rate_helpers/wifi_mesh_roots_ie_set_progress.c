/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_vnd_mesh_roots_set(uint32_t, void *, uint8_t);

int wifi_mesh_roots_ie_set_progress(void *arg)
{
    const uint8_t *params;
    uint32_t flags;
    uint32_t root_index;
    void *data;
    uint8_t length;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&params, (const uint8_t *)arg + 12, sizeof params);
    if (params == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&flags, params, sizeof flags);
    root_index = (flags >> 1) & 0x7fu;
    if (root_index > 3u)
        return ESP_ERR_INVALID_ARG;

    memcpy(&data, params + 4, sizeof data);
    if (data == NULL)
        return ESP_ERR_INVALID_ARG;

    length = params[1];
    if (length == 0)
        return ESP_ERR_INVALID_ARG;

    return ieee80211_vnd_mesh_roots_set(root_index, data, length);
}
