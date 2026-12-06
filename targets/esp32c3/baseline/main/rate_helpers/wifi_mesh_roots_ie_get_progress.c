/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_vnd_mesh_roots_get(uint32_t, void *, uint8_t);

int wifi_mesh_roots_ie_get_progress(void *arg)
{
    if (arg == 0)
        return ESP_ERR_INVALID_ARG;

    const uint8_t *params;
    memcpy(&params, (const uint8_t *)arg + 12, sizeof params);
    if (params == 0)
        return ESP_ERR_INVALID_ARG;

    uint32_t header;
    memcpy(&header, params, sizeof header);
    uint32_t index = (header >> 1) & 0x7fu;
    if (index > 4u)
        return ESP_ERR_INVALID_ARG;

    void *out;
    memcpy(&out, params + 4, sizeof out);
    if (out == 0)
        return ESP_ERR_INVALID_ARG;

    uint8_t length = params[1];
    if (length == 0)
        return ESP_ERR_INVALID_ARG;

    return ieee80211_vnd_mesh_roots_get(index, out, length);
}
